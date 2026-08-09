"""Performance metrics. Every metric is meaningless without a benchmark."""

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def drawdown_series(returns):
    """Drawdown at every point, as a fraction below the running peak."""
    cum = returns.cumsum().apply(np.exp)
    return (cum - cum.cummax()) / cum.cummax()


def max_drawdown_duration(returns):
    """Longest consecutive stretch underwater, in periods."""
    dd = drawdown_series(returns)
    underwater = (dd < 0).astype(int)
    # length of the longest run of 1s
    groups = (underwater != underwater.shift()).cumsum()
    runs = underwater.groupby(groups).sum()
    return int(runs.max()) if len(runs) else 0


def evaluate(returns, risk_free=0.04, benchmark=None, turnover=None):
    """
    Full performance dashboard for a return series.

    returns   : strategy log returns (already net of costs if applicable)
    benchmark : optional benchmark log returns for comparison
    turnover  : optional per-period position change, for break-even cost
    """
    r = returns.dropna()
    ann_return = r.mean() * TRADING_DAYS
    ann_vol = r.std() * np.sqrt(TRADING_DAYS)

    downside = r[r < 0]
    downside_vol = downside.std() * np.sqrt(TRADING_DAYS)

    dd = drawdown_series(r)
    max_dd = dd.min()

    wins, losses = r[r > 0], r[r < 0]

    out = {
        'ann_return': ann_return,
        'ann_vol': ann_vol,
        'sharpe': (ann_return - risk_free) / ann_vol if ann_vol else np.nan,
        'sortino': (ann_return - risk_free) / downside_vol if downside_vol else np.nan,
        'max_drawdown': max_dd,
        'calmar': ann_return / abs(max_dd) if max_dd else np.nan,
        'hit_rate': (r[r != 0] > 0).mean() if (r != 0).any() else np.nan,
        'pct_time_active': (r != 0).mean(),
        'profit_factor': wins.sum() / abs(losses.sum()) if len(losses) else np.nan,
        'pct_days_underwater': (dd < 0).mean(),
        'longest_drawdown_days': max_drawdown_duration(r),
        'n_periods': len(r),
    }

    if turnover is not None:
        t = turnover.reindex(r.index).fillna(0)
        total_turn = t.sum()
        out['trades_per_year'] = total_turn / 2 / (len(r) / TRADING_DAYS)
        out['breakeven_cost_bps'] = (r.sum() / total_turn * 10000) if total_turn else np.nan

    if benchmark is not None:
        b = benchmark.reindex(r.index).dropna()
        b_ann = b.mean() * TRADING_DAYS
        b_vol = b.std() * np.sqrt(TRADING_DAYS)
        out['benchmark_ann_return'] = b_ann
        out['benchmark_sharpe'] = (b_ann - risk_free) / b_vol if b_vol else np.nan
        out['excess_return'] = ann_return - b_ann

    return out


def report(metrics, title="STRATEGY PERFORMANCE"):
    """Print a metrics dict as a formatted dashboard."""
    print("=" * 52)
    print(f"   {title}")
    print("=" * 52)
    fmt = {
        'ann_return': '{:.4f}', 'ann_vol': '{:.4f}', 'sharpe': '{:.4f}',
        'sortino': '{:.4f}', 'max_drawdown': '{:.4f}', 'calmar': '{:.4f}',
        'hit_rate': '{:.4f}', 'pct_time_active': '{:.4f}',
        'profit_factor': '{:.4f}',
        'pct_days_underwater': '{:.4f}', 'longest_drawdown_days': '{:.0f}',
        'n_periods': '{:.0f}', 'trades_per_year': '{:.1f}',
        'breakeven_cost_bps': '{:.2f}', 'benchmark_ann_return': '{:.4f}',
        'benchmark_sharpe': '{:.4f}', 'excess_return': '{:+.4f}',
    }
    for k, v in metrics.items():
        f = fmt.get(k, '{}')
        print(f"{k:<26}{f.format(v)}")
    print("=" * 52)