"""The four figures. Called by src/study.py."""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

BG = '#ffffff'; FG = '#251f21'; MUTED = '#585254'; ACC = '#2f6f4f'; BAD = '#a8412f'
plt.rcParams.update({
    'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG,
    'text.color': FG, 'axes.labelcolor': FG, 'xtick.color': MUTED, 'ytick.color': MUTED,
    'axes.edgecolor': '#eae9ea', 'grid.color': '#eae9ea', 'font.size': 9,
    'axes.grid': True, 'grid.linewidth': 0.8, 'figure.dpi': 180,
})


def _clean(ax):
    ax.spines[['top', 'right']].set_visible(False)


def equity(trades, summary, out):
    t = pd.DataFrame(trades).copy()
    t['exit_dt'] = pd.to_datetime(t['exit_time'])
    t = t.sort_values('exit_dt')
    eq = (1 + 0.01 * t['net_R']).cumprod()
    peak = np.maximum.accumulate(eq)
    dd = (eq / peak - 1) * 100
    fig, ax = plt.subplots(2, 1, figsize=(7.2, 4.2), sharex=True,
                           gridspec_kw={'height_ratios': [3, 1], 'hspace': 0.12})
    ax[0].plot(t['exit_dt'], eq, color=ACC, lw=1.6)
    ax[0].fill_between(t['exit_dt'], 1, eq, color=ACC, alpha=0.08)
    ax[0].axhline(1, color=MUTED, lw=0.8, ls=':')
    ax[0].set_ylabel('Equity (start = 1.00)')
    f = summary['1h']['full']
    ax[0].set_title(f"XRP perp 1h, corrected rules, 1% risk per trade  ·  {f['n']} trades  ·  "
                    f"{f['expectancy_R']:+.3f}R a trade", loc='left', fontsize=10, pad=10)
    ax[0].annotate(f'x{eq.iloc[-1]:.2f}', xy=(t['exit_dt'].iloc[-1], eq.iloc[-1]), xytext=(6, 0),
                   textcoords='offset points', color=ACC, fontweight='bold', va='center')
    ax[1].fill_between(t['exit_dt'], dd, 0, color=BAD, alpha=0.75, lw=0)
    ax[1].set_ylabel('Drawdown %')
    ax[1].set_ylim(min(dd) * 1.15, 0.4)
    ax[1].xaxis.set_major_formatter(mdates.DateFormatter('%b %y'))
    for a in ax:
        _clean(a)
    plt.tight_layout()
    plt.savefig(os.path.join(out, 'figures', 'equity_1h.png'), bbox_inches='tight')
    plt.close()


def winrate(summary, out):
    w = summary['winrate_vs_target']
    x = [d['rmult'] for d in w]
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    ax.plot(x, [d['win_rate'] for d in w], '-o', color=MUTED, lw=1.6, ms=5)
    ax.set_ylabel('Win rate %', color=MUTED)
    ax.set_ylim(30, 90)
    ax2 = ax.twinx()
    ax2.plot(x, [d['expectancy_R'] for d in w], '-o', color=ACC, lw=1.8, ms=5)
    ax2.axhline(0, color=BAD, lw=0.8, ls=':')
    ax2.set_ylabel('R per trade', color=ACC)
    ax2.grid(False)
    ax.set_xlabel('Target, in multiples of the stop distance (R)')
    ax.set_title('Win rate and expectancy by target  ·  corrected rules, 1h', loc='left', fontsize=10, pad=8)
    for a in (ax, ax2):
        a.spines[['top']].set_visible(False)
    plt.tight_layout()
    plt.savefig(os.path.join(out, 'figures', 'winrate_vs_target.png'), bbox_inches='tight')
    plt.close()


def grid(summary, out):
    import pandas as pd
    g = pd.read_csv(os.path.join(out, 'grid_1h.csv'))
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    ax.scatter(g['is_exp'], g['oos_exp'], s=16, color=ACC, alpha=0.75)
    lim = [-0.15, 0.35]
    ax.plot(lim, lim, color=MUTED, lw=0.8, ls=':')
    ax.axhline(0, color=BAD, lw=0.8)
    ax.axvline(0, color=BAD, lw=0.8)
    ax.set_xlim(*lim)
    ax.set_ylim(*lim)
    ax.set_xlabel('In-sample expectancy, R')
    ax.set_ylabel('Out-of-sample, R')
    ax.set_title(f"{len(g)} parameter settings  ·  {summary['1h']['grid']['positive_both']} positive in both",
                 loc='left', fontsize=10, pad=8)
    _clean(ax)
    plt.tight_layout()
    plt.savefig(os.path.join(out, 'figures', 'parameter_grid.png'), bbox_inches='tight')
    plt.close()


def yearly(summary, out):
    y = summary['yearly']
    ks = list(y)
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    ax.bar(ks, [y[k] for k in ks], color=[ACC if y[k] > 0 else BAD for k in ks], width=0.65)
    ax.axhline(0, color=FG, lw=0.8)
    ax.set_ylabel('R')
    ax.set_title('Total R by year, corrected rules', loc='left', fontsize=10, pad=8)
    _clean(ax)
    plt.tight_layout()
    plt.savefig(os.path.join(out, 'figures', 'yearly.png'), bbox_inches='tight')
    plt.close()


def all_figures(trades, summary, out):
    os.makedirs(os.path.join(out, 'figures'), exist_ok=True)
    equity(trades['1h'], summary, out)
    winrate(summary, out)
    grid(summary, out)
    yearly(summary, out)
