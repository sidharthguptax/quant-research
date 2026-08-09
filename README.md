# quant-research

Financial ML research pipelines with an emphasis on honest evaluation —
purged walk-forward backtesting, explicit baselines, and cost analysis.

## Structure

- `src/` — shared library: data loading, feature engineering, backtesting,
  metrics, transaction costs
- `projects/` — self-contained research projects, each importing from `src/`

## Projects

| Project | Question | Headline finding |
|---|---|---|
| [01 — Multi-Horizon Momentum](projects/01_momentum/) | Does multi-horizon momentum with volatility filtering beat buy-and-hold on SPY? | No. 48.9% hit rate on active days; the volatility filter removes shorts exclusively via the leverage effect. |