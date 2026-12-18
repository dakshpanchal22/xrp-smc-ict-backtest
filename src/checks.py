"""
Robustness checks that are not the headline. Writes results/checks.md.

  python src/checks.py
"""
import json, os
import numpy as np
import pandas as pd
import smc

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA, RES = os.path.join(HERE, 'data'), os.path.join(HERE, 'results')
RISK = 0.01
BASE = dict(variant='fvg', rmult=2.0)


def brief(tr):
    r = np.array([x['net_R'] for x in tr])
    if len(r) == 0:
        return dict(n=0, win_rate=0.0, expectancy_R=0.0)
    return dict(n=int(len(r)), win_rate=round(100 * float((r > 0).mean()), 1),
                expectancy_R=round(float(r.mean()), 3),
                t_stat=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2))


def main():
    L = ['# Robustness checks\n\nWritten by `src/checks.py`.\n']
    for lab in ['1h', '4h']:
        df = smc.load(os.path.join(DATA, f'xrp_{lab}.csv'))
        ctx = smc.build_ctx(df, 2)
        L.append(f'\n## XRP {lab}\n')

        L.append('\n### Limit-order fill assumption\n')
        L.append('A fill needs only the low (long) or high (short) to touch the limit. '
                 'Requiring price to trade *through* the limit by 2, 5 and 10 bp tests whether '
                 'the result depends on optimistic fills.\n')
        L.append('| fill requires | trades | win rate | expectancy R | t-stat |')
        L.append('|---|---|---|---|---|')
        for fm in [0.0, 0.0002, 0.0005, 0.001]:
            b = brief(smc.simulate(ctx, dict(BASE, fill_margin=fm)))
            L.append(f'| touch the limit | {b["n"]} | {b["win_rate"]}% | {b["expectancy_R"]} | {b["t_stat"]} |'
                     if fm == 0 else
                     f'| {fm*1e4:.0f} bp through | {b["n"]} | {b["win_rate"]}% | {b["expectancy_R"]} | {b["t_stat"]} |')

        L.append('\n### Minimum stop distance\n')
        L.append('Measured in ATR(14) at entry. A very tight stop inflates the R multiple of a '
                 'small move, so this tests whether the edge survives a normal-sized stop.\n')
        L.append('| minimum risk | trades | win rate | expectancy R | t-stat |')
        L.append('|---|---|---|---|---|')
        for mra in [0.0, 0.5, 1.0]:
            b = brief(smc.simulate(ctx, dict(BASE, min_risk_atr=mra)))
            L.append(f'| {mra:g} ATR | {b["n"]} | {b["win_rate"]}% | {b["expectancy_R"]} | {b["t_stat"]} |')

        L.append('\n### Components, at a comparable stop size (0.5 ATR minimum)\n')
        L.append('`fvg_nosweep` is the same FVG retest with no liquidity sweep in front of it; '
                 '`fvg_mss` adds a market-structure break; `ob` enters at the order block instead '
                 'of the gap midpoint.\n')
        L.append('| variant | trend filter | trades | win rate | expectancy R | t-stat |')
        L.append('|---|---|---|---|---|---|')
        for v in ['fvg', 'fvg_mss', 'ob', 'fvg_nosweep']:
            for tf in [False, True]:
                b = brief(smc.simulate(ctx, dict(BASE, variant=v, use_trend=tf, min_risk_atr=0.5)))
                L.append(f'| {v} | {"on" if tf else "off"} | {b["n"]} | {b["win_rate"]}% | '
                         f'{b["expectancy_R"]} | {b["t_stat"]} |')

        L.append('\n### Exit sequencing\n')
        b1 = brief(smc.simulate(ctx, dict(BASE)))
        b2 = brief(smc.simulate(ctx, dict(BASE, same_bar_stop=True)))
        L.append('When a bar touches both the stop and the target the stop is taken. '
                 'Allowing a stop on the entry bar itself changes '
                 f'{b1["n"]} trades / {b1["expectancy_R"]}R to {b2["n"]} / {b2["expectancy_R"]}R.\n')

        L.append('\n### Costs\n')
        L.append('| costs | trades | expectancy R | profit factor |')
        L.append('|---|---|---|---|')
        for name, over in [('none', dict(fee=0, slip=0, funding_8h=0)),
                           ('fees only (0.05%/side)', dict(fee=0.0005, slip=0, funding_8h=0)),
                           ('fees + 2bp slippage + funding', dict()),
                           ('double that', dict(fee=0.001, slip=0.0004, funding_8h=0.0002))]:
            m = smc.metrics(smc.simulate(ctx, dict(BASE, **over)), ctx,
                            df['dt'].iloc[0], df['dt'].iloc[-1] + pd.Timedelta(hours=1), RISK)
            L.append(f'| {name} | {m["n"]} | {m["expectancy_R"]} | {m["profit_factor"]} |')

    open(os.path.join(RES, 'checks.md'), 'w').write('\n'.join(L) + '\n')
    print('wrote results/checks.md')


if __name__ == '__main__':
    main()
