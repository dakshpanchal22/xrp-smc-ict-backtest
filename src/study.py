"""
The whole study, reproducibly. Reads data/*.csv, writes results/ and results/tables.md.

  python src/study.py

The engine defaults are the executable rules: a resting order fills before anything the
bar's close can tell you, and the stop and target are live from the fill bar. Do not
change those defaults. See BUG.md.

Data files, from src/download.py:

  data/xrp_1h.csv     OKX XRP-USDT-SWAP 1h
  data/eth_1h.csv     OKX ETH-USDT-SWAP 1h

4h bars are resampled from the 1h series on UTC boundaries, so the two books cannot
disagree about a price.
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

COSTS = dict(entry_cost=0.0005, exit_cost=0.0005, stop_slip=0.0002)


def windows(ctx, frac=0.7):
    start = pd.Timestamp(ctx['dt'][0]).tz_localize('UTC')
    end = pd.Timestamp(ctx['dt'][-1]).tz_localize('UTC') + pd.Timedelta(hours=1)
    split = pd.Timestamp(ctx['dt'][int(ctx['n'] * frac)]).tz_localize('UTC')
    return start, split, end


def m(ctx, trades, part=None):
    start, split, end = windows(ctx)
    if part == 'is':
        sel, a, b = [t for t in trades if pd.Timestamp(t['entry_time']) < split], start, split
    elif part == 'oos':
        sel, a, b = [t for t in trades if pd.Timestamp(t['entry_time']) >= split], split, end
    else:
        sel, a, b = trades, start, end
    return smc.metrics(sel, ctx, a, b, risk_frac=RISK)


def resample_4h(path):
    df = smc.load(path).set_index('dt')
    r = df.resample('4h').agg({'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last', 'vol': 'sum'}).dropna().reset_index()
    r['ts'] = (r['dt'].astype('int64') // 10 ** 6)
    return smc.build_ctx(r[['ts', 'o', 'h', 'l', 'c', 'vol', 'dt']])


def book(ctx, label, grid=True):
    trades = smc.simulate(ctx, dict(COSTS))
    out = dict(full=m(ctx, trades), is_=m(ctx, trades, 'is'), oos=m(ctx, trades, 'oos'),
               split=str(windows(ctx)[1]))
    pd.DataFrame(trades).to_csv(os.path.join(RES, f'trades_{label}.csv'), index=False)
    t = pd.DataFrame(trades)
    if len(t):
        t['exit_dt'] = pd.to_datetime(t['exit_time'])
        t = t.sort_values('exit_dt')
        t['equity'] = (1 + RISK * t['net_R']).cumprod()
        t[['exit_dt', 'equity', 'net_R']].to_csv(os.path.join(RES, f'equity_{label}.csv'), index=False)
    if grid:
        rows = []
        for fw, ew, sb, rm in itertools.product([4, 8, 12], [8, 16], [0.05, 0.1, 0.2], [1.5, 2.0, 2.5]):
            p = dict(COSTS); p.update(fvg_window=fw, entry_window=ew, stop_buffer_atr=sb, rmult=rm)
            tr = smc.simulate(ctx, p)
            i, o = m(ctx, tr, 'is'), m(ctx, tr, 'oos')
            rows.append(dict(fvg_window=fw, entry_window=ew, stop_buffer_atr=sb, rmult=rm,
                             is_exp=i.get('expectancy_R'), oos_exp=o.get('expectancy_R'),
                             n=(i.get('n') or 0) + (o.get('n') or 0)))
        pd.DataFrame(rows).to_csv(os.path.join(RES, f'grid_{label}.csv'), index=False)
        out['grid'] = dict(configs=len(rows),
                           positive_both=sum(1 for r in rows if (r['is_exp'] or 0) > 0 and (r['oos_exp'] or 0) > 0),
                           median_oos=float(np.median([r['oos_exp'] for r in rows])))
    return out, trades


def write_tables(S):
    L = ["# Tables", "", "Every number below comes from the corrected engine, where a resting order "
         "fills before anything the bar's close can tell you. The superseded version of this file "
         "reported +0.219R on 587 trades for 1h. See BUG.md.", "",
         "## Headline", "", "| Book | Trades | Win rate | Expectancy | Profit factor | Max DD (1% risk) | Sharpe | t | 95% CI |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, label in [("1h", "XRP 1h"), ("4h", "XRP 4h"), ("eth", "ETH 1h")]:
        if k not in S:
            continue
        f = S[k]["full"]
        L.append("| {} | {} | {}% | {:+.3f}R | {:.2f} | {}% | {} | {} | {} |".format(
            label, f["n"], f["win_rate"], f["expectancy_R"], f["profit_factor"],
            f["max_dd_pct"], f["sharpe"], f["t_stat"], f["expectancy_ci95"]))
    L += ["", "## In sample and out of sample", "",
          "| Book | Split | Trades | Win rate | Expectancy | Profit factor | Max DD | t |",
          "|---|---|---|---|---|---|---|---|"]
    for k, label in [("1h", "XRP 1h"), ("4h", "XRP 4h"), ("eth", "ETH 1h")]:
        if k not in S:
            continue
        for part, pl in [("is_", "in sample"), ("oos", "out of sample")]:
            x = S[k][part]
            L.append("| {} | {} | {} | {}% | {:+.3f}R | {:.2f} | {}% | {} |".format(
                label, pl, x["n"], x["win_rate"], x["expectancy_R"], x["profit_factor"],
                x["max_dd_pct"], x["t_stat"]))
    L += ["", "## Win rate against target, XRP 1h", "",
          "| Target | Trades | Win rate | Expectancy | t |", "|---|---|---|---|---|"]
    for w in S["winrate_vs_target"]:
        L.append("| {}R | {} | {}% | {:+.3f}R | {} |".format(
            w["rmult"], w["n"], w["win_rate"], w["expectancy_R"], w["t_stat"]))
    L += ["", "## Parameter grid, XRP 1h", "", json.dumps(S["1h"]["grid"], indent=1), "",
          "Under the superseded rule all 54 were positive in and out of sample. That was the tell.", "",
          "## By year, XRP 1h", "", "| Year | Total R |", "|---|---|"]
    for y, v in S["yearly"].items():
        L.append("| {} | {:+.1f} |".format(y, v))
    L.append("")
    L.append("Months: {} up, {} down, {} total.".format(
        S["months"]["up"], S["months"]["down"], S["months"]["total"]))
    open(os.path.join(RES, "tables.md"), "w").write("\n".join(L) + "\n")


def main():
    S, T = {}, {}
    c1 = smc.build_ctx(smc.load(os.path.join(DATA, 'xrp_1h.csv')))
    S['1h'], T['1h'] = book(c1, '1h')
    c4 = resample_4h(os.path.join(DATA, 'xrp_1h.csv'))
    S['4h'], T['4h'] = book(c4, '4h', grid=True)
    eth_path = os.path.join(DATA, 'eth_1h.csv')
    if os.path.exists(eth_path):
        ce = smc.build_ctx(smc.load(eth_path))
        S['eth'], T['eth'] = book(ce, 'eth_1h', grid=False)

    # win rate against target, on the 1h book
    wr = []
    for rm in [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
        p = dict(COSTS); p['rmult'] = rm
        x = m(c1, smc.simulate(c1, p))
        wr.append(dict(rmult=rm, n=x.get('n'), win_rate=x.get('win_rate'),
                       expectancy_R=x.get('expectancy_R'), t_stat=x.get('t_stat')))
    S['winrate_vs_target'] = wr

    t = pd.DataFrame(T['1h']); t['exit_dt'] = pd.to_datetime(t['exit_time'])
    S['yearly'] = {str(y): round(float(g['net_R'].sum()), 1) for y, g in t.groupby(t['exit_dt'].dt.year)}
    mo = t.groupby(t['exit_dt'].dt.to_period('M'))['net_R'].sum()
    S['months'] = dict(total=int(len(mo)), up=int((mo > 0).sum()), down=int((mo < 0).sum()))

    json.dump(S, open(os.path.join(RES, 'summary.json'), 'w'), indent=1, default=float)
    write_tables(S)
    figures.all_figures(T, S, RES)
    print(json.dumps({k: {kk: S[k]['full'].get(kk) for kk in ('n', 'win_rate', 'expectancy_R', 't_stat')}
                      for k in ('1h', '4h', 'eth') if k in S}, indent=1))


if __name__ == '__main__':
    main()
