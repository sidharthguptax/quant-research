# quant-research

Financial machine learning research with an emphasis on honest evaluation.
Every project is gated on the same sequence: beat an explicit baseline, show a
statistically distinguishable edge, survive realistic transaction costs, produce
acceptable economic metrics, and hold up across sub-periods. Negative results are
reported as findings, not buried.

## Structure

```
src/                  shared library, imported by every project
├── data.py           loading, cleaning, validation
├── features.py       feature engineering
├── labels.py         fixed-horizon and triple-barrier labelling
├── backtest.py       purged, embargoed walk-forward engine
├── metrics.py        performance dashboard
└── costs.py          turnover, break-even cost, cost sweeps

projects/             self-contained research projects
└── 01_momentum/
```

## Projects

| # | Project | Question | Finding |
|---|---|---|---|
| 01 | [Multi-Horizon Momentum](projects/01_momentum/) | Does multi-horizon momentum with volatility filtering beat buy-and-hold on SPY? | **No.** Sharpe -1.03 vs benchmark +0.74. Hit rate 48.9% on active days — a coin flip. The volatility filter removes short positions exclusively (leverage effect), keeping small wins and discarding large ones. |

## Setup

```bash
conda create -n quant python=3.11
conda activate quant
pip install -r requirements.txt
```

numpy is pinned to 1.26.4 — several dependencies build against the 1.x ABI and
break silently under numpy 2.x.