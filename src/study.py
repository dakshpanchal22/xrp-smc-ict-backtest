"""
The whole study, reproducibly. Reads data/*.csv, writes results/ and results/tables.md.

  python src/study.py
"""
import itertools, json, os
import numpy as np
import pandas as pd
import smc
import figures

RISK = 0.01
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, 'data')
RES = os.path.join(HERE, 'results')
os.makedirs(RES, exist_ok=True)

BASE = dict(variant='fvg', rmult=2.0)


def windows(df, frac=0.7):
    start = df['dt'].iloc[0]
    end = df['dt'].iloc[-1] + pd.Timedelta(hours=1)
    split = df['dt'].iloc[int(len(df) * frac)]
    return start, split, end


def one(path, label, with_grid=True):
    df = smc.load(path)
    ctxs = {k: smc.build_ctx(df, k) for k in (2, 3)}
    start, split, end = windows(df)
    r = dict(label=label, bars=int(len(df)), first=str(start), last=str(df['dt'].iloc[-1]),
             split=str(split), oos_bars=int((df['dt'] >= split).sum()))
    tr = smc.simulate(ctxs[2], BASE)
    r['base_full'] = smc.metrics(tr, ctxs[2], start, end, RISK)
    r['base_is'] = smc.metrics(tr, ctxs[2], start, split, RISK)
    r['base_oos'] = smc.metrics(tr, ctxs[2], split, end, RISK)
    r['base_full'].update(_extra(tr, ctxs[2], start, end))
    pd.DataFrame(tr).to_csv(f'{RES}/trades_{label}.csv', index=False)
    smc.equity_curve(tr, RISK).to_csv(f'{RES}/equity_{label}.csv', index=False)

    r['rmult_table'] = []
    for rm in [0.5, 1.0, 1.5, 2.0, 3.0, 5.0]:
        t = smc.simulate(ctxs[2], dict(BASE, rmult=rm))
        r['rmult_table'].append(dict(rmult=rm, full=smc.metrics(t, ctxs[2], start, end, RISK),
                                     is_=smc.metrics(t, ctxs[2], start, split, RISK),
                                     oos=smc.metrics(t, ctxs[2], split, end, RISK)))
    r['variants'] = []
    for v in ['fvg', 'fvg_mss', 'ob', 'fvg_nosweep']:
        for tf in [False, True]:
            for mra in [0.0, 0.5]:
                t = smc.simulate(ctxs[2], dict(BASE, variant=v, use_trend=tf, min_risk_atr=mra))
                r['variants'].append(dict(variant=v, trend_filter=tf, min_risk_atr=mra,
                                          full=smc.metrics(t, ctxs[2], start, end, RISK),
                                          oos=smc.metrics(t, ctxs[2], split, end, RISK)))
    r['costs'] = []
    for name, over in [('zero costs', dict(fee=0, slip=0, funding_8h=0)),
                       ('fees only', dict(fee=0.0005, slip=0, funding_8h=0)),
                       ('fees + slippage + funding', dict()),
                       ('double costs', dict(fee=0.001, slip=0.0004, funding_8h=0.0002))]:
        t = smc.simulate(ctxs[2], dict(BASE, **over))
        r['costs'].append(dict(scenario=name, full=smc.metrics(t, ctxs[2], start, end, RISK),
                               oos=smc.metrics(t, ctxs[2], split, end, RISK)))
    yr = []
    d = pd.DataFrame(tr)
    d['year'] = pd.to_datetime(d['entry_time']).dt.year
    for y, g in d.groupby('year'):
        yr.append(dict(year=int(y), n=int(len(g)), win_rate=round(100 * (g['net_R'] > 0).mean(), 1),
                       expectancy_R=round(float(g['net_R'].mean()), 3),
                       total_R=round(float(g['net_R'].sum()), 2)))
    r['yearly'] = yr
    bh = df.set_index('dt')['c']
    dr = bh.pct_change().dropna()
    r['buy_hold'] = dict(return_pct=round(float(bh.iloc[-1] / bh.iloc[0] - 1) * 100, 1),
                         max_dd_pct=round(float((bh / bh.cummax() - 1).min()) * 100, 1),
                         sharpe=round(float(dr.mean() / dr.std() * np.sqrt(365)), 2))
    r['random_baseline'] = _random_baseline(ctxs[2], tr)
    if with_grid:
        grid = []
        for k, fw, ew, rm, tf in itertools.product([2, 3], [4, 8], [8, 16], [1.0, 2.0, 3.0], [False, True]):
            p = dict(BASE, pivot_k=k, fvg_window=fw, entry_window=ew, rmult=rm, use_trend=tf)
            t = smc.simulate(ctxs[k], p)
            grid.append(dict(k=k, fvg_window=fw, entry_window=ew, rmult=rm, trend=tf,
                             is_=smc.metrics(t, ctxs[k], start, split, RISK),
                             oos=smc.metrics(t, ctxs[k], split, end, RISK)))
        r['grid'] = grid
        pd.DataFrame([dict(k=g['k'], fvg_window=g['fvg_window'], entry_window=g['entry_window'],
                           rmult=g['rmult'], trend=g['trend'],
                           is_n=g['is_'].get('n', 0), is_win_rate=g['is_'].get('win_rate', 0),
                           is_expectancy_R=g['is_'].get('expectancy_R', 0),
                           oos_n=g['oos'].get('n', 0), oos_win_rate=g['oos'].get('win_rate', 0),
                           oos_expectancy_R=g['oos'].get('expectancy_R', 0)) for g in grid]
                      ).to_csv(f'{RES}/grid_{label}.csv', index=False)
    return r


def _extra(tr, ctx, start, end):
    r = np.array([x['net_R'] for x in tr])
    mx = cur = 0
    for v in r:
        cur = cur + 1 if v <= 0 else 0
        mx = max(mx, cur)
    eq = (1 + RISK * r).cumprod()
    peak = np.maximum.accumulate(eq)
    dd = eq / peak - 1
    i = int(dd.argmin())
    peak_i = int(eq[:i + 1].argmax())
    rec = np.where(eq[i:] >= eq[peak_i])[0]
    t = pd.to_datetime([x['exit_time'] for x in tr])
    return dict(exposure_pct=round(100 * sum(x['bars_held'] for x in tr) / ctx['n'], 1),
                max_consec_losses=mx,
                best_trade_R=round(float(r.max()), 2),
                worst_trade_R=round(float(r.min()), 2),
                median_risk_pct=round(float(np.median([x['risk_pct_of_price'] for x in tr])), 2),
                underwater_pct=round(100 * float((dd < -0.005).mean()), 1),
                dd_peak=str(t[peak_i].date()), dd_trough=str(t[i].date()),
                dd_recovered=str(t[i + rec[0]].date()) if len(rec) else 'not yet')


def _random_baseline(ctx, tr, n=4000, seed=7):
    rng = np.random.default_rng(seed)
    o, h, l, c = ctx['o'], ctx['h'], ctx['l'], ctx['c']
    risk_pct = float(np.median([x['risk_pct_of_price'] for x in tr])) / 100
    out = []
    for _ in range(n):
        t = int(rng.integers(300, len(c) - 200))
        d = 1 if rng.random() < 0.5 else -1
        entry = c[t]
        risk = entry * risk_pct
        stop, tgt = entry - d * risk, entry + d * 2 * risk
        for j in range(t + 1, min(t + 400, len(c))):
            if (l[j] <= stop) if d > 0 else (h[j] >= stop):
                out.append(-1.0)
                break
            if (h[j] >= tgt) if d > 0 else (l[j] <= tgt):
                out.append(2.0)
                break
    r = np.array(out) - 2 * (0.0005 + 0.0002) / risk_pct
    return dict(n=int(len(r)), win_rate=round(100 * float((r > 0).mean()), 1),
                expectancy_R=round(float(r.mean()), 4),
                note=f'random entries, same 2R geometry, stop {risk_pct*100:.2f}% of price (median of real trades), same costs')


def md_tables(S):
    L = []
    a = L.append
    a('# Generated result tables\n\nWritten by `src/study.py`. Do not edit by hand.\n')
    for lab in ['1h', '4h']:
        r = S[lab]
        a(f'## {lab}\n')
        a(f'{r["bars"]:,} bars, {r["first"][:10]} to {r["last"][:10]}. Split {r["split"][:10]} '
          f'({r["oos_bars"]:,} out-of-sample bars).\n')
        a('| window | trades | win rate | expectancy R | profit factor | total R | max DD | Sharpe | t-stat | expectancy 95% CI |')
        a('|---|---|---|---|---|---|---|---|---|---|')
        for k, name in [('base_full', 'all'), ('base_is', 'in-sample'), ('base_oos', 'out-of-sample')]:
            m = r[k]
            a(f'| {name} | {m["n"]} | {m["win_rate"]}% | {m["expectancy_R"]} | {m["profit_factor"]} | '
              f'{m["total_R"]} | {m["max_dd_pct"]}% | {m["sharpe"]} | {m["t_stat"]} | {m["expectancy_ci95"]} |')
        a(f'\nWin-rate 95% CI {r["base_full"]["win_rate_ci95"]}, {r["base_full"]["trades_per_year"]} trades/yr, '
          f'{r["base_full"]["exposure_pct"]}% of the time in a position, longest losing run '
          f'{r["base_full"]["max_consec_losses"]}. Buy and hold: {r["buy_hold"]}. '
          f'Random baseline: {r["random_baseline"]}.\n')
        a('| target | trades | win rate | expectancy R | profit factor | max DD | OOS trades | OOS win rate | OOS expectancy |')
        a('|---|---|---|---|---|---|---|---|---|')
        for x in r['rmult_table']:
            f, o = x['full'], x['oos']
            a(f'| {x["rmult"]:g}R | {f["n"]} | {f["win_rate"]}% | {f["expectancy_R"]} | {f["profit_factor"]} | '
              f'{f["max_dd_pct"]}% | {o["n"]} | {o["win_rate"]}% | {o["expectancy_R"]} |')
        a('')
        if 'grid' in r:
            g = pd.DataFrame([dict(is_exp=x['is_'].get('expectancy_R', 0), oos_exp=x['oos'].get('expectancy_R', 0),
                                   is_wr=x['is_'].get('win_rate', 0), oos_wr=x['oos'].get('win_rate', 0),
                                   is_n=x['is_'].get('n', 0), oos_n=x['oos'].get('n', 0)) for x in r['grid']])
            both = int(((g.is_exp > 0) & (g.oos_exp > 0)).sum())
            a(f'Parameter grid, 48 sets: {both}/48 positive in-sample and out-of-sample. '
              f'IS expectancy median {g.is_exp.median():.3f} (range {g.is_exp.min():.3f} to {g.is_exp.max():.3f}), '
              f'OOS median {g.oos_exp.median():.3f} (range {g.oos_exp.min():.3f} to {g.oos_exp.max():.3f}), '
              f'correlation of IS to OOS {g.is_exp.corr(g.oos_exp):.2f}. '
              f'Best-IS five sets average {g.sort_values("is_exp", ascending=False).head(5).oos_exp.mean():.3f} out of sample '
              f'against {g.oos_exp.mean():.3f} for all sets.\n')
    return '\n'.join(L)


if __name__ == '__main__':
    S = {}
    for f, lab, grid in [('xrp_1h.csv', '1h', True), ('xrp_4h.csv', '4h', True)]:
        S[lab] = one(os.path.join(DATA, f), lab, grid)
        print(lab, json.dumps(S[lab]['base_full'], default=str))
    if os.path.exists(os.path.join(DATA, 'eth_1h.csv')):
        S['eth_1h'] = one(os.path.join(DATA, 'eth_1h.csv'), 'eth_1h', False)
        print('eth_1h', json.dumps(S['eth_1h']['base_full'], default=str))
    json.dump(S, open(f'{RES}/summary.json', 'w'), indent=1, default=str)
    open(f'{RES}/tables.md', 'w').write(md_tables(S))
    figures.make(S, RES)
    print('wrote results/summary.json, results/tables.md, results/figures/*')
