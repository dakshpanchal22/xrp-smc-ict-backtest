"""
XRP perpetual futures: mechanical SMC / ICT strategy backtest.

Data: OKX XRP-USDT-SWAP public klines (no key). Costs: taker fee + slippage per side,
plus perp funding for the days a position is held.

Every rule here is deterministic and stated in README.md. No discretionary step.
"""
import numpy as np
import pandas as pd
import json


# ---------------------------------------------------------------- data

def load(path, unit='s'):
    df = pd.read_csv(path)
    df = df.rename(columns={'open':'o','high':'h','low':'l','close':'c','volume':'vol'})
    df['ts'] = df['ts'].astype('int64')
    if unit == 's':
        df['ts'] = df['ts'] * 1000
    df = df.drop_duplicates('ts').sort_values('ts').reset_index(drop=True)
    df['dt'] = pd.to_datetime(df['ts'], unit='ms', utc=True)
    for col in ['o', 'h', 'l', 'c', 'vol']:
        df[col] = df[col].astype(float)
    return df


def atr_wilder(h, l, c, n=14):
    tr = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    out = np.full(len(h), np.nan)
    if len(tr) < n:
        return out
    a = np.empty(len(tr))
    a[:] = np.nan
    a[n - 1] = tr[:n].mean()
    for i in range(n, len(tr)):
        a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    out[1:] = a
    return out


def daily_trend(df, ema_n=50):
    """+1 if previous completed UTC day closed above its EMA50, -1 below, 0 unknown."""
    d = df.set_index('dt')['c'].resample('1D').last().dropna()
    ema = d.ewm(span=ema_n, adjust=False).mean()
    sig = np.where(d.values > ema.values, 1, -1)
    prev = pd.Series(sig, index=d.index).shift(1)          # only completed days
    day = df['dt'].dt.floor('1D')
    return day.map(prev).fillna(0).astype(int).values


def build_ctx(df, k=2):
    o, h, l, c = (df[x].values for x in ('o', 'h', 'l', 'c'))
    n = len(c)
    ph = np.zeros(n, bool)
    pl = np.zeros(n, bool)
    for i in range(k, n - k):
        if h[i] > h[i - k:i].max() and h[i] > h[i + 1:i + k + 1].max():
            ph[i] = True
        if l[i] < l[i - k:i].min() and l[i] < l[i + 1:i + k + 1].min():
            pl[i] = True
    last_sh = np.full(n, -1)
    last_sl = np.full(n, -1)
    ch = cl = -1
    for t in range(n):
        j = t - k
        if j >= 0:
            if ph[j]:
                ch = j
            if pl[j]:
                cl = j
        last_sh[t] = ch
        last_sl[t] = cl
    return dict(df=df, o=o, h=h, l=l, c=c, ts=df['ts'].values, dt=df['dt'].values,
                hour=df['dt'].dt.hour.values,
                n=n, k=k, atr=atr_wilder(h, l, c, 14), last_sh=last_sh, last_sl=last_sl,
                trend=daily_trend(df))


# ---------------------------------------------------------------- engine

DEFAULTS = dict(
    pivot_k=2,
    fvg_window=8,        # bars after the sweep in which the FVG must form
    entry_window=16,     # bars the limit order stays live
    rmult=2.0,           # target in R
    variant='fvg',       # 'fvg' | 'fvg_mss' | 'ob' | 'fvg_nosweep'
    use_trend=False,
    min_gap_atr=0.0,     # FVG must be at least this many ATR wide
    stop_buffer_atr=0.10,
    min_risk_pct=0.0025, # skip setups whose stop distance is under 0.25% of price
    max_hold=None,       # bars; None = exit only at stop/target
    fee=0.0005,          # taker, per side (legacy symmetric cost)
    slip=0.0002,         # per side
    entry_cost=None,     # fraction of notional, all-in (fee incl tax). None -> fee
    exit_cost=None,      # fraction of notional, all-in (fee incl tax). None -> fee
    stop_slip=0.0002,    # extra slippage on market exits (stop / forced flat)
    funding_8h=0.0001,   # per 8h funding event, paid by longs when positive
    flat_hour=None,      # UTC hour at whose bar close every position is forced flat
    entry_cutoff_h=0,    # no new entries in this many hours before flat_hour
    daily_loss_limit_R=None,  # stop trading for the UTC day after this many R lost
    weekly_loss_limit_R=None, # stop trading for the UTC week after this many R lost
    consec_loss_halt=None,    # after this many losses in a row, stand down to the next UTC week
    same_bar_stop=True,   # the stop and target are live from the fill bar onwards
    fill_before_invalidation=True,   # THE INVARIANT: a resting order fills before a close-based cancel.
                                     # Set False only to reproduce the look-ahead documented in BUG.md.
    zone_invalidate_exit=False,      # after a fill, leave at the close of a bar that closes through the zone
    flat_on_fill_bar=True,           # a fill on the flat-hour bar is closed at that bar's close
    allow_setup_on_exit_bar=True,    # a trade that closes on bar t can be followed by a new setup at t's close
    entry_at_close=False,            # no resting order: enter at the close of the confirming bar
    breakeven_at_R=None,  # move the stop to entry once this much R is seen (applied next bar)
    fill_margin=0.0,      # price must trade this far through the limit for a fill
    min_risk_atr=0.0,     # stop distance must be at least this many ATR
    warmup=300,
)


def simulate(ctx, p=None, trades_out=None):
    q = dict(DEFAULTS)
    if p:
        q.update(p)
    o, h, l, c, ts, atr = ctx['o'], ctx['h'], ctx['l'], ctx['c'], ctx['ts'], ctx['atr']
    last_sh, last_sl, trend = ctx['last_sh'], ctx['last_sl'], ctx['trend']
    n = ctx['n']
    fee_slip = q['fee'] + q['slip']
    trades = []
    pos = None
    pend = None
    start = max(q['warmup'], 20)
    hour = ctx['hour']
    day_of = pd.to_datetime(ctx['ts'], unit='ms', utc=True).floor('1D')
    day_R = {}
    week_of = pd.to_datetime(ctx['ts'], unit='ms', utc=True).to_period('W').values
    week_R = {}
    consec = [0]
    halt_week = [None]
    blocked_hours = set()
    if q['flat_hour'] is not None:
        for hh in range(q['entry_cutoff_h'] + 1):
            blocked_hours.add((q['flat_hour'] - hh) % 24)

    def is_blocked(t):
        return q['flat_hour'] is not None and hour[t] in blocked_hours

    ec = q['entry_cost'] if q['entry_cost'] is not None else q['fee']
    xc = q['exit_cost'] if q['exit_cost'] is not None else q['fee']
    def close_trade(t, exit_px, reason):
        slip_x = q['stop_slip'] if reason in ('stop', 'flat') else 0.0
        d = pos['dir']
        risk = pos['risk']
        gross = d * (exit_px - pos['entry']) / risk
        cost = (ec + xc + slip_x) * pos['entry'] / risk
        # funding: events at 00/08/16 UTC inside the hold
        t0, t1 = pos['entry_ts'], ts[t]
        nf = 0
        if t1 > t0:
            nf = int(t1 // 28800000) - int(t0 // 28800000)
        fund = q['funding_8h'] * nf * pos['entry'] / risk * d
        net = gross - cost - fund
        day_R[day_of[t]] = day_R.get(day_of[t], 0.0) + net
        week_R[week_of[t]] = week_R.get(week_of[t], 0.0) + net
        if net > 0:
            consec[0] = 0
        else:
            consec[0] += 1
            if q['consec_loss_halt'] and consec[0] >= q['consec_loss_halt']:
                halt_week[0] = week_of[t]
        trades.append(dict(
            entry_time=str(pd.Timestamp(pos['entry_ts'], unit='ms', tz='UTC')),
            exit_time=str(pd.Timestamp(ts[t], unit='ms', tz='UTC')),
            dir='long' if d > 0 else 'short',
            entry=round(pos['entry'], 5), stop=round(pos['stop'], 5),
            target=round(pos['target'], 5), exit=round(exit_px, 5),
            risk_pct_of_price=round(risk / pos['entry'] * 100, 3),
            gross_R=round(gross, 4), cost_R=round(cost, 4), funding_R=round(fund, 4),
            net_R=round(net, 4), bars_held=int(t - pos['entry_bar']),
            hours_held=round((ts[t] - pos['entry_ts']) / 3.6e6, 1),
            reason=reason, variant=q['variant'],
            sweep_time=str(pd.Timestamp(pos['sweep_ts'], unit='ms', tz='UTC')),
        ))

    for t in range(start, n):
        # ---------------- open position ----------------
        if pos is not None:
            d = pos['dir']
            stop, tgt = pos['stop'], pos['target']
            hit_stop = (l[t] <= stop) if d > 0 else (h[t] >= stop)
            hit_tgt = (h[t] >= tgt) if d > 0 else (l[t] <= tgt)
            exit_px = reason = None
            if hit_stop:
                exit_px = min(stop, o[t]) if (d > 0 and o[t] < stop) else (
                    max(stop, o[t]) if (d < 0 and o[t] > stop) else stop)
                reason = 'stop'
            elif hit_tgt:
                exit_px = max(tgt, o[t]) if (d > 0 and o[t] > tgt) else (
                    min(tgt, o[t]) if (d < 0 and o[t] < tgt) else tgt)
                reason = 'target'
            elif q['zone_invalidate_exit'] and ((d > 0 and c[t] < pos.get('zone_bot', -np.inf)) or
                                                (d < 0 and c[t] > pos.get('zone_top', np.inf))):
                exit_px, reason = c[t], 'invalidate'
            elif q['flat_hour'] is not None and hour[t] == q['flat_hour']:
                exit_px, reason = c[t], 'flat'
            elif q['max_hold'] and (t - pos['entry_bar']) >= q['max_hold']:
                exit_px, reason = c[t], 'time'
            if exit_px is not None:
                close_trade(t, exit_px, reason)
                pos = None
                if q['allow_setup_on_exit_bar']:
                    pass                      # fall through: a new setup may arm at this close
                else:
                    continue
            else:
                if q['breakeven_at_R'] and not pos.get('be_moved'):
                    d0 = pos['dir']
                    fav = (h[t] - pos['entry']) if d0 > 0 else (pos['entry'] - l[t])
                    if fav >= q['breakeven_at_R'] * pos['risk']:
                        pos['stop'] = pos['entry']
                        pos['be_moved'] = True
                continue

        # ---------------- pending setup ----------------
        if pend is not None:
            d = pend['dir']
            if is_blocked(t) and (not q['fill_before_invalidation'] or pend['stage'] != 'retest'):
                pend = None
                continue
            if q['fill_before_invalidation'] and pend['stage'] == 'retest':
                _filled = (l[t] <= pend['limit']) if d > 0 else (h[t] >= pend['limit'])
                if _filled:
                    entry = min(o[t], pend['limit']) if d > 0 else max(o[t], pend['limit'])
                    stop = pend.get('stop') if pend.get('stop') is not None else pend['sweep_ext'] - d * q['stop_buffer_atr'] * atr[t]
                    risk = (entry - stop) * d
                    if risk > 0 and risk >= q['min_risk_atr'] * atr[t]:
                        pos = dict(dir=d, entry=entry, stop=stop, risk=risk,
                                   target=entry + d * q['rmult'] * risk,
                                   entry_bar=t, entry_ts=ts[t], sweep_ts=pend['sweep_ts'],
                                   zone_bot=pend['zone_bot'], zone_top=pend['zone_top'])
                        if q['same_bar_stop'] and ((l[t] <= stop) if d > 0 else (h[t] >= stop)):
                            close_trade(t, stop, 'stop')
                            pos = None
                        elif q['same_bar_stop'] and ((h[t] >= pos['target']) if d > 0 else (l[t] <= pos['target'])):
                            close_trade(t, pos['target'], 'target')
                            pos = None
                    pend = None
                    continue
                if is_blocked(t):
                    pend = None
                    continue
            # invalidation: structure broken before the order filled
            if d > 0:
                if c[t] < pend['zone_bot'] or l[t] < pend['sweep_ext']:
                    pend = None
                    continue
            else:
                if c[t] > pend['zone_top'] or h[t] > pend['sweep_ext']:
                    pend = None
                    continue
            if pend['stage'] == 'fvg':
                fvg = None
                if t - 2 >= 0:
                    if d > 0 and l[t] > h[t - 2]:
                        fvg = (h[t - 2], l[t])
                    elif d < 0 and h[t] < l[t - 2]:
                        fvg = (h[t], l[t - 2])
                if fvg is not None and (fvg[1] - fvg[0]) >= q['min_gap_atr'] * atr[t]:
                    ok = True
                    if q['variant'] == 'fvg_mss':
                        j = last_sh[t] if d > 0 else last_sl[t]
                        ok = (j >= 0) and ((c[t] > h[j]) if d > 0 else (c[t] < l[j]))
                    if q['variant'] == 'ob':
                        ob = None
                        for b in range(t - 1, pend['sweep_bar'] - 1, -1):
                            if (d > 0 and c[b] < o[b]) or (d < 0 and c[b] > o[b]):
                                ob = b
                                break
                        if ob is not None:
                            fvg = (min(o[ob], c[ob]), max(o[ob], c[ob]))
                        ok = True
                    if ok:
                        zb, zt = fvg
                        _lim = (zb + zt) / 2
                        _stop = pend['sweep_ext'] - d * q['stop_buffer_atr'] * atr[t]
                        if abs(_lim - _stop) / _lim < q['min_risk_pct']:
                            pend = None
                            continue
                        pend.update(stage='retest', zone_bot=zb, zone_top=zt,
                                    limit=_lim, expiry=t + q['entry_window'], stop=_stop)
                        if q['entry_at_close']:
                            entry = c[t]
                            stop = pend['sweep_ext'] - d * q['stop_buffer_atr'] * atr[t]
                            risk = (entry - stop) * d
                            if risk > 0 and risk / entry >= q['min_risk_pct']:
                                pos = dict(dir=d, entry=entry, stop=stop, risk=risk,
                                           target=entry + d * q['rmult'] * risk,
                                           entry_bar=t, entry_ts=ts[t], sweep_ts=pend['sweep_ts'],
                                           zone_bot=zb, zone_top=zt)
                            pend = None
                            continue
                elif t - pend['sweep_bar'] > q['fvg_window']:
                    pend = None
                continue
            # retest stage: limit order live
            filled = (l[t] <= pend['limit'] * (1 - q['fill_margin'])) if d > 0 else (h[t] >= pend['limit'] * (1 + q['fill_margin']))
            if filled:
                entry = min(o[t], pend['limit']) if d > 0 else max(o[t], pend['limit'])
                stop = pend.get('stop') if pend.get('stop') is not None else pend['sweep_ext'] - d * q['stop_buffer_atr'] * atr[t]
                risk = (entry - stop) * d
                if risk > 0 and risk >= q['min_risk_atr'] * atr[t]:
                    pos = dict(dir=d, entry=entry, stop=stop, risk=risk,
                               target=entry + d * q['rmult'] * risk,
                               entry_bar=t, entry_ts=ts[t], sweep_ts=pend['sweep_ts'],
                               zone_bot=pend['zone_bot'], zone_top=pend['zone_top'])
                    if q['same_bar_stop'] and ((l[t] <= stop) if d > 0 else (h[t] >= stop)):
                        close_trade(t, stop, 'stop')
                        pos = None
                if pos is not None and q['flat_on_fill_bar'] and q['flat_hour'] is not None and hour[t] == q['flat_hour']:
                    close_trade(t, c[t], 'flat')
                    pos = None
                pend = None
                continue
            if t >= pend['expiry']:
                pend = None
            continue

        # ---------------- flat: look for a setup ----------------
        if is_blocked(t):
            continue
        if q['daily_loss_limit_R'] is not None and day_R.get(day_of[t], 0.0) <= -q['daily_loss_limit_R']:
            continue
        if q['weekly_loss_limit_R'] is not None and week_R.get(week_of[t], 0.0) <= -q['weekly_loss_limit_R']:
            continue
        if halt_week[0] is not None and week_of[t] == halt_week[0]:
            continue
        if q['use_trend']:
            tr = trend[t]
        else:
            tr = 0
        d = 0
        ext = None
        if q['variant'] == 'fvg_nosweep':
            # ablation: FVG retest with no liquidity sweep at all
            if t - 2 >= 0:
                if l[t] > h[t - 2]:
                    d, ext, zb, zt = 1, h[t - 2], h[t - 2], l[t]
                elif h[t] < l[t - 2]:
                    d, ext, zb, zt = -1, l[t - 2], h[t], l[t - 2]
            if d and ((tr > 0 and d < 0) or (tr < 0 and d > 0)):
                d = 0
            if d:
                if (zt - zb) < q['min_gap_atr'] * atr[t]:
                    d = 0
                else:
                    pend = dict(dir=d, stage='retest', zone_bot=zb, zone_top=zt,
                                limit=(zb + zt) / 2, sweep_ext=ext, sweep_bar=t,
                                sweep_ts=ts[t], expiry=t + q['entry_window'])
            continue

        jl, js = last_sl[t], last_sh[t]
        if jl >= 0 and l[t] < l[jl] and c[t] > l[jl]:
            d, ext = 1, l[t]
        elif js >= 0 and h[t] > h[js] and c[t] < h[js]:
            d, ext = -1, h[t]
        if d == 0:
            continue
        if (tr > 0 and d < 0) or (tr < 0 and d > 0):
            continue
        pend = dict(dir=d, stage='fvg', sweep_ext=ext, sweep_bar=t, sweep_ts=ts[t],
                    zone_bot=ext if d < 0 else -np.inf, zone_top=-np.inf if d < 0 else ext,
                    expiry=t + q['fvg_window'] + q['entry_window'])
        # zone_bot/top are placeholders until the FVG exists; invalidation uses sweep_ext too
        pend['zone_bot'] = -np.inf
        pend['zone_top'] = np.inf

    if trades_out is not None:
        trades_out.extend(trades)
    return trades


# ---------------------------------------------------------------- metrics

def metrics(trades, ctx, start_ts, end_ts, risk_frac=0.01, col='net_R'):
    if not trades:
        return dict(n=0)
    tr = pd.DataFrame(trades)
    tr = tr[(pd.to_datetime(tr['entry_time']) >= start_ts) & (pd.to_datetime(tr['entry_time']) < end_ts)]
    if len(tr) == 0:
        return dict(n=0)
    r = tr[col].values
    eq = np.cumprod(1 + risk_frac * r)
    peak = np.maximum.accumulate(eq)
    dd = (eq / peak - 1).min() * 100
    wins = r[r > 0]
    losses = r[r <= 0]
    days = (end_ts - start_ts).days
    trades_per_year = len(r) / (days / 365.25)
    # daily equity curve for Sharpe
    tr['exit_dt'] = pd.to_datetime(tr['exit_time'])
    s = pd.Series(1 + risk_frac * r, index=tr['exit_dt'].values).sort_index()
    curve = s.cumprod().resample('1D').ffill().fillna(1.0)
    dret = curve.pct_change().dropna()
    sharpe = float(dret.mean() / dret.std() * np.sqrt(365)) if len(dret) > 5 and dret.std() > 0 else np.nan
    return dict(
        n=int(len(r)),
        win_rate=round(100 * (r > 0).mean(), 1),
        expectancy_R=round(float(r.mean()), 4),
        avg_win_R=round(float(wins.mean()), 3) if len(wins) else 0.0,
        avg_loss_R=round(float(losses.mean()), 3) if len(losses) else 0.0,
        profit_factor=round(float(wins.sum() / abs(losses.sum())), 2) if len(losses) and losses.sum() != 0 else np.nan,
        total_R=round(float(r.sum()), 1),
        max_dd_pct=round(float(dd), 1),
        cagr_pct=round(float((eq[-1] ** (365.25 / days) - 1) * 100), 1) if days > 0 else np.nan,
        sharpe=round(sharpe, 2) if sharpe == sharpe else None,
        avg_hours=round(float(tr['hours_held'].mean()), 1),
        trades_per_year=round(trades_per_year, 1),
        pct_target=round(100 * (tr['reason'] == 'target').mean(), 1),
        pct_stop=round(100 * (tr['reason'] == 'stop').mean(), 1),
        long_share=round(100 * (tr['dir'] == 'long').mean(), 1),
        gross_expectancy_R=round(float(tr['gross_R'].mean()), 4),
        t_stat=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2) if len(r) > 2 and r.std(ddof=1) > 0 else None,
        expectancy_ci95=_boot(r),
        win_rate_ci95=[round(100*float(x),1) for x in _boot_prop(r>0)],
        cost_per_trade_R=round(float((tr['cost_R'] + tr['funding_R']).mean()), 4),
        exposure_pct=round(100 * float(tr['hours_held'].sum()) / max(1.0, (end_ts - start_ts).total_seconds() / 3600), 1),
        max_consec_losses=_max_consec(r <= 0),
        worst_day_R=round(float(_worst_day(tr)), 3),
        underwater_pct=round(100 * float(_underwater(eq)), 1),
        n_days=int(len(dret)),
    )


def _max_consec(mask):
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0
        best = max(best, cur)
    return int(best)


def _worst_day(tr):
    g = tr.groupby(pd.to_datetime(tr['exit_time']).dt.floor('1D'))['net_R'].sum()
    return g.min() if len(g) else 0.0


def _underwater(eq):
    peak = np.maximum.accumulate(eq)
    return float((eq < peak).mean())


def _boot(r, n=10000, seed=3):
    rng = np.random.default_rng(seed)
    m = rng.choice(r, size=(n, len(r)), replace=True).mean(axis=1)
    return [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def _boot_prop(x, n=10000, seed=4):
    rng = np.random.default_rng(seed)
    m = rng.choice(x.astype(float), size=(n, len(x)), replace=True).mean(axis=1)
    return [np.percentile(m, 2.5), np.percentile(m, 97.5)]


def equity_curve(trades, risk_frac=0.01, col='net_R'):
    tr = pd.DataFrame(trades)
    tr['exit_dt'] = pd.to_datetime(tr['exit_time'])
    tr = tr.sort_values('exit_dt')
    tr['equity'] = (1 + risk_frac * tr[col]).cumprod()
    return tr[['exit_dt', 'equity', 'net_R']]
