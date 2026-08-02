"""Transaction cost modeling. Costs are charged on position *changes*."""

import numpy as np
import pandas as pd


def turnover(position):
    """
    Position change per period. A flip from +1 to -1 is turnover 2.0
    (you closed a long and opened a short — two transactions).
    """
    return position.diff().abs().fillna(0)


def apply_costs(gross_returns, position, cost_bps):
    """Net returns after charging cost_bps per unit of turnover."""
    t = turnover(position).reindex(gross_returns.index).fillna(0)
    return gross_returns - (cost_bps / 10000) * t


def breakeven_cost(gross_returns, position):
    """
    Cost level (bps) at which cumulative gross return hits zero.

    Assumption-free diagnostic: rather than guessing execution quality,
    ask how large costs would need to be to kill the strategy.
    """
    t = turnover(position).reindex(gross_returns.index).fillna(0)
    total = t.sum()
    return (gross_returns.sum() / total * 10000) if total else np.nan


def cost_sweep(gross_returns, position, levels=(0, 1, 2, 5, 10, 20),
               risk_free=0.04):
    """Metrics across a range of cost assumptions. Returns a DataFrame."""
    rows = []
    for bps in levels:
        net = apply_costs(gross_returns, position, bps)
        ann = net.mean() * 252
        vol = net.std() * np.sqrt(252)
        rows.append({
            'cost_bps': bps,
            'ann_return': ann,
            'sharpe': (ann - risk_free) / vol if vol else np.nan,
        })
    return pd.DataFrame(rows).set_index('cost_bps')