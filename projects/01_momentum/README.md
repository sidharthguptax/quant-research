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
signals are averaged with equal weights, and a 0.5-sigma threshold on the
combined signal's own expanding standard deviation converts it into three states
(long / flat / short). A volatility-ratio filter at 1.4 forces the position flat
during high-volatility regimes. Signal is lagged one day before application.

**Data**: SPY, 2010-01-01 to 2019-12-31, adjusted close. Nested warm-up windows
(250-day momentum, 250-day demeaning, 250-day expanding threshold) consume roughly
three years, leaving 1767 tradeable days out of 2515.

## Results

All five evaluation gates fail.

| Gate | Result | Verdict |
|---|---|---|
| Baseline (beat buy & hold) | Strategy Sharpe -1.03 vs benchmark +0.74 | FAIL |
| Edge (directional skill) | Hit rate 48.9% on active days | FAIL |
| Cost | Break-even -16.8 bps (loses money before any costs) | FAIL |
| Economic | Sharpe -1.03, Calmar -0.14, max DD -42.5% | FAIL |
| Robustness | Both sub-periods negative; loss concentrated in first half | FAIL |

**Full dashboard**

| Metric | Strategy | Benchmark (SPY) |
|---|---|---|
| Annualised return | -6.15% | +13.56% |
| Annualised vol | 9.83% | — |
| Sharpe | -1.032 | +0.744 |
| Sortino | -1.136 | — |
| Max drawdown | -42.5% | — |
| Calmar | -0.145 | — |
| Hit rate (active days) | 48.9% | — |
| Time in market | 64.3% | 100% |
| Profit factor | 0.869 | — |
| Days below previous peak | 98.7% | — |
| Longest drawdown | 1665 days (94% of sample) | — |
| Trades / year | 18.3 | — |
| Periods | 1767 | — |

**Position mix** (1767 tradeable days):

| State | Pre-filter | Post-filter |
|---|---|---|
| Long | 38.97% | 38.97% |
| Flat | 28.28% | 35.29% |
| Short | 32.75% | 25.74% |

**Sub-period split:**

| Period | Strategy Sharpe | Strategy AnnRet | Hit rate | Benchmark Sharpe |
|---|---|---|---|---|
| First half | -1.431 | -11.81% | 46.7% | +0.571 |
| Second half | -0.532 | -0.49% | 51.2% | +0.929 |

**Cumulative returns.** The strategy ends below its starting value while the
benchmark compounds substantially.

![Equity curve](figures/equity_curve.png)

**Drawdown.** Near-continuous. The strategy is below a previous high-water mark
on 98.7% of days, with a single unbroken underwater stretch covering 94% of the
sample.

![Drawdown](figures/drawdown.png)

**Signal state.** Note the asymmetry between long and short occupancy created by
the volatility filter (see "Where this fails").

![Signal state](figures/signal_state.png)

## What did work

Signal construction behaved as designed. Mean pairwise correlation across the
four horizons is **0.519**, decaying monotonically with horizon separation
(20↔60: 0.548, 60↔120: 0.608, 20↔250: 0.348) — the horizons measure genuinely
distinct phenomena rather than one signal at four resolutions.

The ensemble variance equation predicts the combined signal's dispersion to
within 3%: predicted std 0.637, actual 0.619 (mean individual std 0.797,
rho 0.519, M=4). Averaging horizons cut signal variance by ~40%.

## Where this fails

**1. No directional edge.** Hit rate on active days is 48.9% — a coin flip.
Consistent with the broader finding that daily directional prediction on liquid
equity indices has no exploitable structure, linear or nonlinear.

**2. Asymmetric payoffs drive the bleed.** Profit factor 0.869 at a 48.9% hit
rate implies an average win / average loss ratio of ~0.91: wins are 9% smaller
than losses. A coin flip with asymmetric payoffs loses steadily. The loss is
concentrated in the first half of the sample (-11.81% annualised); the second
half is roughly flat (-0.49%) but still loses badly to a benchmark that itself
improved (+0.571 to +0.929 Sharpe).

**3. The volatility filter caused the asymmetry.** The filter changed the
position mix from 38.97 / 28.28 / 32.75 (long/flat/short) to 38.97 / 35.29 /
25.74. Long occupancy is **identical to six decimal places** — every position
the filter removed was a short. This is the leverage effect: volatility spikes
coincide with falling prices, so a volatility-based filter is direction-
correlated by construction. The filter suppressed shorts precisely during the
periods when a correct short pays most — keeping small wins and removing large
ones.

This is not a threshold calibration issue. Any volatility-derived regime filter
on equities will preferentially remove shorts; changing the 1.4 cutoff changes
the magnitude, not the sign, of the effect.

**4. The design is expensive in data.** Three nested 250-day windows consume
roughly 30% of the sample before the strategy can take its first position.

## What I would do differently

- Replace the volatility filter with a regime measure uncorrelated with direction
  — realised range, volatility-of-volatility, or a trend-strength measure such as
  ADX.
- Test fixed-window vs matched-window volatility scaling (currently the vol
  estimate for each horizon uses that same horizon's window, so the four signals
  differ in both trend horizon and scaling responsiveness).
- Shorten the warm-up. The nested 250-day windows are conservative and cost three
  years of tradeable history.
- Momentum is a directional bet, and the evidence says direction is the wrong
  target at this frequency. The productive direction is volatility modelling and
  position sizing rather than direction prediction.

## Process notes

- All parameters (lookback windows, 0.5-sigma threshold, 1.4 vol cutoff) were
  chosen from convention and reasoning **before** running any backtest, and were
  not tuned after seeing results.
- Demeaning was added mid-construction after inspecting the raw signal
  distribution. Without it the strategy would have been long-biased by
  construction and indistinguishable from beta.
- The threshold and the volatility baseline both use expanding windows rather
  than full-sample statistics, so no future information enters the signal.
- Signal is lagged one day before application (`backtest_signal`, lag=1).

### Bugs found and fixed

Two classes of bug were found during this project. **Every one of them inflated
reported performance**, which is the reason they were worth hunting.

- **Hit rate counted flat days as losses.** The original implementation divided
  wins by total periods rather than active periods, reporting 22.1% instead of
  the correct 48.9%. Three-state strategies require hit rate over active days,
  with `pct_time_active` reported alongside.

- **NaN coercion produced phantom flat positions.** `np.where(NaN > x, 1, ...)`
  evaluates the comparison as `False` and silently falls through to the
  else-branch, so every warm-up row was labelled "flat" rather than excluded.
  This occurred at two levels (the raw signal, then the expanding threshold), and
  a subsequent `.loc[]` volatility filter then overwrote the corrective mask —
  a filter should only be able to *remove* a position, never create one.

  Cumulative effect: the initial run reported Sharpe -1.009 against a benchmark
  of +0.573, with 69% of days underwater. The corrected figures are -1.032
  against +0.744, with 98.7% of days underwater. Each successive fix made the
  strategy look worse, which is the expected direction — silent data-handling
  errors, like lookahead bias, tend to flatter.