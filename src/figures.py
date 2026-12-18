"""The four figures. Called by src/study.py."""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, NullFormatter, FixedLocator

BG = '#ffffff'; FG = '#251f21'; MUTED = '#585254'; ACC = '#73a89a'; WARN = '#251f21'
BAD = '#ed313e'; GOOD = '#73a89a'
plt.rcParams.update({
    'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG,
    'text.color': FG, 'axes.labelcolor': FG, 'xtick.color': MUTED, 'ytick.color': MUTED,
    'axes.edgecolor': '#eae9ea', 'grid.color': '#eae9ea', 'font.size': 15,
    'axes.titlesize': 16, 'axes.titleweight': 'bold', 'legend.frameon': False,
})


def _clean(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.grid(True, lw=0.6, alpha=0.7)


def make(S, res_dir):
    out = os.path.join(res_dir, 'figures')
    os.makedirs(out, exist_ok=True)

    # 1. equity and drawdown, 1h
    tr = pd.read_csv(os.path.join(res_dir, 'trades_1h.csv'), parse_dates=['entry_time', 'exit_time'])
    tr = tr.sort_values('exit_time')
    eq = (1 + 0.01 * tr['net_R']).cumprod()
    dd = (eq / eq.cummax() - 1) * 100
    split = pd.Timestamp(S['1h']['split'])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.6, 4.9), sharex=True,
                                 gridspec_kw={'height_ratios': [3, 1], 'hspace': 0.16})
    a1.plot(tr['exit_time'], eq, color=ACC, lw=1.4)
    a1.axvspan(split, tr['exit_time'].iloc[-1], color='#f4efec', alpha=1.0, zorder=0)
    a1.text(split, eq.max() * 0.97, '  out-of-sample', color=MUTED, fontsize=11, va='top')
    a1.set_ylabel('equity (x)')
    a1.set_yscale('log')
    a1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:.1f}x'))
    a1.yaxis.set_minor_formatter(NullFormatter())
    a1.yaxis.set_major_locator(FixedLocator([1.0, 1.5, 2.0, 2.5, 3.0, 3.5]))
    a1.yaxis.set_minor_locator(FixedLocator([]))
    a1.set_title('XRP perp, 1h, 587 trades')
    _clean(a1)
    a2.fill_between(tr['exit_time'], dd, 0, color=BAD, alpha=0.35, lw=0)
    a2.set_ylabel('drawdown %')
    a2.set_ylim(min(dd.min() * 1.1, -1), 0.5)
    a2.axvspan(split, tr['exit_time'].iloc[-1], color='#f4efec', alpha=1.0, zorder=0)
    _clean(a2)
    fig.tight_layout()
    fig.savefig(f'{out}/equity_1h.png', dpi=170)
    plt.close(fig)

    # 2. win rate vs target
    rt = S['1h']['rmult_table']
    x = np.arange(len(rt))
    fig, ax = plt.subplots(figsize=(7.4, 4.5))
    ax.bar(x - 0.19, [r['full']['win_rate'] for r in rt], width=0.36, color='#c0bebf', label='win rate %')
    ax.bar(x + 0.19, [r['oos']['win_rate'] for r in rt], width=0.36, color=ACC,
           label='win rate % (out-of-sample)')
    ax.set_xticks(x)
    ax.set_xticklabels([f'{r["rmult"]:g}R' for r in rt])
    ax.set_ylabel('win rate %')
    ax.set_ylim(0, 100)
    ax2 = ax.twinx()
    ax2.plot(x, [r['full']['expectancy_R'] for r in rt], color=FG, marker='o', lw=2, label='expectancy R')
    ax2.plot(x, [r['oos']['expectancy_R'] for r in rt], color=ACC, marker='o', lw=1.6, ls='--',
             label='expectancy R (OOS)')
    ax2.axhline(0, color=FG, lw=0.6, alpha=0.4)
    ax2.set_ylabel('expectancy per trade (R)')
    for i, r in enumerate(rt):
        ax.text(i - 0.19, r['full']['win_rate'] + 2, f'{r["full"]["win_rate"]:.0f}', ha='center',
                color=FG, fontsize=11)
        ax2.text(i, r['full']['expectancy_R'] + 0.028, f'{r["full"]["expectancy_R"]:.2f}',
                 color=FG, fontsize=11, ha='center')
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc='upper center', bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=11)
    ax.set_title('Win rate is a dial')
    _clean(ax)
    ax2.spines['top'].set_visible(False)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(f'{out}/winrate_vs_target.png', dpi=170)
    plt.close(fig)

    # 3. parameter grid
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 4.3), sharex=True, sharey=True)
    for ax, lab, title in zip(axes, ['4h', '1h'], ['4h', '1h']):
        g = pd.read_csv(os.path.join(res_dir, f'grid_{lab}.csv'))
        ok = (g.is_expectancy_R > 0) & (g.oos_expectancy_R > 0)
        ax.scatter(g.loc[ok, 'is_expectancy_R'], g.loc[ok, 'oos_expectancy_R'], s=34, color=GOOD,
                   alpha=0.8, label=f'positive both ({int(ok.sum())}/{len(g)})')
        ax.scatter(g.loc[~ok, 'is_expectancy_R'], g.loc[~ok, 'oos_expectancy_R'], s=34, color=BAD,
                   alpha=0.8, label=f'not both ({int((~ok).sum())}/{len(g)})')
        ax.axhline(0, color=FG, lw=0.7, alpha=0.5)
        ax.axvline(0, color=FG, lw=0.7, alpha=0.5)
        ax.set_title(title)
        ax.set_xlabel('in-sample expectancy (R)')
        ax.legend(fontsize=9, loc='lower right')
        _clean(ax)
    axes[0].set_ylabel('out-of-sample expectancy (R)')
    fig.text(0.5, 0.005, 'out-of-sample against in-sample expectancy, 48 settings each',
             fontsize=11, color=MUTED, ha='center')
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(f'{out}/parameter_grid.png', dpi=170)
    plt.close(fig)

    # 4. yearly
    y1 = pd.DataFrame(S['1h']['yearly'])
    y4 = pd.DataFrame(S['4h']['yearly'])
    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    x = np.arange(len(y1))
    ax.bar(x - 0.2, y1['expectancy_R'], width=0.4, color=ACC, label='1h expectancy (R/trade)')
    ax.bar(x + 0.2, y4['expectancy_R'], width=0.4, color='#c0bebf', label='4h expectancy (R/trade)')
    for i in range(len(y1)):
        ax.text(i - 0.2, y1['expectancy_R'][i] + 0.012, f'{y1["n"][i]}', ha='center', fontsize=10,
                color=MUTED)
    ax.axhline(0, color=FG, lw=0.7, alpha=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(y1['year'])
    ax.set_ylabel('expectancy (R)')
    ax.legend(fontsize=11)
    ax.set_title('Expectancy by year')
    _clean(ax)
    fig.tight_layout()
    fig.savefig(f'{out}/yearly.png', dpi=170)
    plt.close(fig)
    print('figures:', sorted(os.listdir(out)))
