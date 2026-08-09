"""Multi-horizon momentum signal construction."""

import numpy as np
import pandas as pd


def build_momentum_signal(returns, lookbacks=(20, 60, 120, 250),
                          ref_window=250, threshold_sigma=0.5,
                          vol_short=20, vol_cutoff=1.4):
    """
    Three-state momentum signal: +1 long, 0 flat, -1 short, NaN during warm-up.

    Each lookback's raw momentum (rolling sum of log returns) is divided by
    sigma_daily * sqrt(w) so horizons are comparably scaled, then demeaned over
    ref_window to remove accumulated drift. The demeaned signals are averaged
    equally; positions are taken beyond +/- threshold_sigma of the combined
    signal's own expanding std. A volatility-ratio filter forces flat when
    short-window vol exceeds vol_cutoff times the long-run baseline.

    All statistics use rolling or expanding windows only, so the signal is
    causal. Warm-up periods return NaN rather than 0 — a flat position is a
    decision, an undefined signal is not.

    returns : Series of log returns
    """
    momentum = {}
    for w in lookbacks:
        raw = returns.rolling(w).sum()
        scale = returns.rolling(w).std() * np.sqrt(w)
        z = raw / scale
        momentum[f"momentum_{w}"] = z - z.rolling(ref_window).mean()

    mom = pd.DataFrame(momentum)

    # skipna=False so the signal has one consistent definition throughout
    signal_raw = mom.mean(axis=1, skipna=False)

    threshold = signal_raw.expanding(ref_window).std() * threshold_sigma

    signal = pd.Series(
        np.where(signal_raw > threshold, 1,
                 np.where(signal_raw < -threshold, -1, 0)),
        index=returns.index,
        dtype=float
    )

    # np.where maps NaN comparisons to the else-branch, so warm-up rows come
    # back as 0. Mask them explicitly.
    signal[signal_raw.isna() | threshold.isna()] = np.nan

    # Volatility regime filter. The notna() guard means the filter can only
    # remove a position, never create one. NOTE: direction-correlated by
    # construction — removes shorts exclusively (leverage effect), see README.
    vol_ratio = returns.rolling(vol_short).std() / returns.expanding(ref_window).std()
    signal[(vol_ratio > vol_cutoff) & signal.notna()] = 0

    return signal