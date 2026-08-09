# Pipeline 1 — Multi-Horizon Momentum

**Hypothesis** (stated before running any backtest): Multi-horizon momentum over
windows [20, 60, 120, 250] with volatility filtering might produce a meaningful
signal and a positive risk-adjusted return. Whether it beats buy-and-hold after
costs is the open question.

**Method**: Four lookback windows as stated above. Raw momentum over each window
is the rolling sum of log returns, divided by `sigma_daily * sqrt(w)` to put the
four horizons on a comparable scale. Each normalised signal is then demeaned over
a 250-day expanding window — this was added only after inspecting the raw signal
distribution and finding it structurally long-biased (mean +1.05 sigma at the
250-day horizon, minimum -0.72, i.e. never strongly negative). The four demeaned
signals are averaged with equal weights, and a 0.5-sigma threshold converts the
combined signal into three states (long / flat / short). A volatility-ratio
filter at 1.4 forces the position flat during high-volatility regimes. Signal is
lagged one day before application.

## Results

All five evaluation gates fail.

| Gate | Result | Verdict |
|---|---|---|
| Baseline (beat buy & hold) | Strategy Sharpe -1.01 vs benchmark +0.57 | FAIL |
| Edge (directional skill) | Hit rate 48.9% on active days | FAIL |
| Cost | Break-even -16.8 bps (loses before costs) | FAIL |
| Economic | Sharpe -1.01, Calmar -0.10, max DD -42.5% | FAIL |
| Robustness | Both halves negative: -1.42, -0.82 | FAIL |

**Full dashboard**

| Metric | Strategy | Benchmark (SPY) |
|---|---|---|
| Annualised return | -4.32% | +12.44% |
| Annualised vol | 8.24% | — |
| Sharpe | -1.009 | +0.573 |
| Sortino | -0.932 | — |
| Max drawdown | -42.5% | — |
| Calmar | -0.102 | — |
| Hit rate (active days) | 48.9% | — |
| Time in market | 45.2% | 100% |
| Profit factor | 0.869 | — |
| Longest drawdown | 1665 days | — |
| Trades / year | 12.9 | — |

Sub-period split:

| Period | Strategy Sharpe | Benchmark Sharpe | Hit rate |
|---|---|---|---|
| First half | -1.423 | +0.623 | 46.8% |
| Second half | -0.816 | +0.519 | 49.8% |

**Cumulative returns.** The strategy ends below its starting value while the
benchmark compounds to roughly 3x.

![Equity curve](figures/equity_curve.png)

**Drawdown.** Near-continuous. The longest single underwater stretch is 1665
trading days — about six and a half years of the ten-year sample.

![Drawdown](figures/drawdown.png)

**Signal state.** Flat 54.5% of the time. Note the asymmetry between long and
short occupancy created by the volatility filter (see "Where this fails").

![Signal state](figures/signal_state.png)

## What did work

Signal construction behaved as designed. Mean pairwise correlation across the
four horizons is **0.519**, decaying monotonically with horizon separation
(20↔60: 0.548, 20↔250: 0.348) — the horizons measure genuinely distinct
phenomena rather than one signal at four resolutions.

The ensemble variance equation predicts the combined signal's dispersion to
within 3%: predicted std 0.637, actual 0.619 (mean individual std 0.797,
rho 0.519, M=4). Averaging horizons cut signal variance by ~40%.

## Where this fails

**1. No directional edge.** Hit rate on active days is 48.9% — a coin flip.
Consistent with the finding that daily directional prediction on liquid
equity indices has no exploitable structure, linear or nonlinear.

**2. Asymmetric payoffs drive the bleed.** Profit factor 0.869 at a 48.9%
hit rate implies an average win / average loss ratio of ~0.91: wins are 9%
smaller than losses. A coin flip with asymmetric payoffs bleeds steadily,
which is why annualised loss is near-identical across both sub-periods
(-4.45%, -4.19%) rather than varying.

**3. The volatility filter caused the asymmetry.** Applying the vol-ratio
filter changed the position mix from 27.4% long / 23.0% short / 49.6% flat
to 27.4% / 18.1% / 54.5% — it removed short positions exclusively and left
long positions completely untouched. This is the leverage effect: volatility
spikes coincide with falling prices, so a volatility-based filter is
direction-correlated by construction. The filter suppressed shorts precisely
during the periods when a correct short pays most, keeping small wins and
removing large ones.

This is not a threshold calibration issue. Any volatility-derived regime
filter on equities will preferentially remove shorts; changing the 1.4 cutoff
changes the magnitude, not the sign, of the effect.

## What I would do differently

- Replace the volatility filter with a regime measure uncorrelated with
  direction — realised range, volatility-of-volatility, or a trend-strength
  measure such as ADX.
- Test the fixed-window vs matched-window volatility scaling comparison
  (currently the vol estimate for each horizon uses that same horizon's
  window, so the four signals differ in both trend horizon and scaling
  responsiveness).
- Momentum is a directional bet, and the evidence says direction is the wrong
  target at this frequency. The productive direction is volatility modelling
  and position sizing rather than direction prediction.

## Process notes

- All parameters (lookback windows, 0.5-sigma threshold, 1.4 vol cutoff) were
  chosen from convention and reasoning **before** running any backtest, and
  were not tuned after seeing results.
- Demeaning was added mid-construction after inspecting the raw signal
  distribution, which showed structurally positive momentum (mean +1.05 sigma
  at the 250-day horizon, minimum -0.72 — never strongly negative). Without
  it the strategy would have been long-biased by construction and
  indistinguishable from beta.
- The threshold and vol-ratio baseline both use expanding windows rather than
  full-sample statistics, so no future information enters the signal.
- Signal is lagged one day before application (`backtest_signal`, lag=1).
- A hit-rate bug was found and fixed during this project: the original
  implementation counted flat days as losses, reporting 22.1% instead of the
  correct 48.9%. Three-state strategies require hit rate over active periods
  and `pct_time_active` reported alongside.