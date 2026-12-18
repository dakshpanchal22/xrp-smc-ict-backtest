"""
Checks that are not the headline: data integrity, the fill-precedence invariant, and the
cost decomposition. Writes results/checks.md.

  python src/checks.py

The invariant check is the important one. If it fails, the look-ahead documented in
BUG.md is back and every number in results/ is wrong.
"""
import json, os
import numpy as np
import pandas as pd
import smc

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA, RES = os.path.join(HERE, 'data'), os.path.join(HERE, 'results')
COSTS = dict(entry_cost=0.0005, exit_cost=0.0005, stop_slip=0.0002)


def data_checks(path, label, lines):
    df = smc.load(path)
    dt = pd.to_datetime(df['ts'], unit='ms', utc=True)
    gaps = int((dt.diff().dropna() != pd.Timedelta(hours=1)).sum()) if label != '4h' else None
    flat = int(((df['h'] == df['l'])).sum())
    dup = int(df['ts'].duplicated().sum())
    lines.append(f"- {label}: {len(df)} bars, {dt.iloc[0]} to {dt.iloc[-1]}, "
                 f"{dup} duplicate timestamps, {flat} bars with no range"
                 + (f", {gaps} irregular intervals" if gaps is not None else ""))
    return df


def invariant_check(lines):
    """A resting order fills before the close can cancel it.

    Built by hand: a zigzag that leaves a confirmed swing low at 102.8, a bar that sweeps
    it and closes back above, a bar that leaves a gap above it, then a bar that trades
    through the gap midpoint and closes below the bottom of the gap. The corrected engine
    must take that trade; the legacy ordering must not.
    """
    pat = [(104.0, 104.6, 103.4, 104.2), (104.2, 105.0, 103.8, 104.4),
           (104.4, 104.4, 102.8, 103.0), (103.0, 105.0, 103.8, 104.6)]
    px = [pat[i % 4] for i in range(60)]
    px += [(103.6, 103.9, 103.2, 103.5),   # quiet bar
           (103.5, 103.6, 102.2, 103.4),   # sweep below the swing low, closes back above
           (103.4, 104.6, 104.0, 104.4),   # gap: low above the high two bars back
           (104.4, 104.45, 103.5, 103.6)]  # fills the midpoint, closes below the gap bottom
    px += [(103.6, 103.7, 102.0, 102.2)] * 4 + [(102.2, 102.4, 102.0, 102.3)] * 6
    bars = [dict(ts=1_600_000_000_000 + i * 3_600_000, o=o, h=h, l=l, c=c, vol=1)
            for i, (o, h, l, c) in enumerate(px)]
    df = pd.DataFrame(bars)
    df['dt'] = pd.to_datetime(df['ts'], unit='ms', utc=True)
    ctx = smc.build_ctx(df)
    p = dict(COSTS)
    p.update(fill_before_invalidation=True, warmup=5, min_risk_pct=0.0)
    corrected = smc.simulate(ctx, p)
    p_bug = dict(p)
    p_bug['fill_before_invalidation'] = False
    legacy = smc.simulate(ctx, p_bug)
    ok = len(corrected) > len(legacy)
    lines.append("- fill precedence: the invariant takes {} trade(s), the look-ahead takes {}. {}".format(
        len(corrected), len(legacy), "PASS" if ok else "**FAIL: the look-ahead is back**"))
    return ok


def costs(lines):
    df = smc.load(os.path.join(DATA, 'xrp_1h.csv'))
    ctx = smc.build_ctx(df)
    tr = smc.simulate(ctx, dict(COSTS))
    if not tr:
        return
    t = pd.DataFrame(tr)
    gross, cost = t['gross_R'].mean(), (t['cost_R'] + t['funding_R']).mean()
    lines.append(f"- costs: {cost:.3f}R a trade against a gross edge of {gross:.3f}R, "
                 f"which is {100 * cost / gross:.0f}% of the edge.")


def main():
    lines = ["# Checks", "", "## Data", ""]
    data_checks(os.path.join(DATA, 'xrp_1h.csv'), 'XRP 1h', lines)
    if os.path.exists(os.path.join(DATA, 'eth_1h.csv')):
        data_checks(os.path.join(DATA, 'eth_1h.csv'), 'ETH 1h', lines)
    lines += ["", "## The fill-precedence invariant", "",
              "Within one bar: fills on resting orders, then clock cancels, then structure "
              "invalidations that depend on the close. Any change that reorders these brings "
              "back the look-ahead in BUG.md.", ""]
    invariant_check(lines)
    lines += ["", "## Cost decomposition", ""]
    costs(lines)
    lines += ["", "## What is not checked", "",
              "- Real fills. Nothing here has run against a matching engine with real money.",
              "- The venue's own candle construction. If OKX's bars differ from a trader's, "
              "the fills differ too.", ""]
    os.makedirs(RES, exist_ok=True)
    open(os.path.join(RES, 'checks.md'), 'w').write("\n".join(lines))
    print("\n".join(lines))


if __name__ == '__main__':
    main()
