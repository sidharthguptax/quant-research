"""
Purged, embargoed walk-forward backtesting.

The entire purpose of this module is to make lookahead bias structurally
difficult. Every design decision below exists to close a specific leak.
"""

import numpy as np
import pandas as pd


def walk_forward_splits(n, n_folds=8, embargo=2, min_train=252):
    """
    Generate (train_idx, test_idx) pairs that move strictly forward in time.

    Expanding window: each fold trains on everything before the test block.
    This mirrors reality — at any point you have all history up to now,
    and nothing after.

    embargo: rows dropped from the END of train and skipped before test
    starts. Two separate leaks this closes:
      1. If labels look h periods ahead, the last h training labels are
         computed from data inside the test period. Purging removes them.
      2. Serial correlation means the last training row and first test row
         are near-duplicates even without label overlap.
    Set embargo >= label horizon.
    """
    fold_size = n // (n_folds + 1)
    for i in range(1, n_folds + 1):
        train_end = fold_size * i
        test_start = train_end + embargo
        test_end = min(train_end + fold_size, n)

        if train_end - embargo < min_train or test_start >= test_end:
            continue

        # PURGE: drop the last `embargo` rows of train
        train_idx = np.arange(0, train_end - embargo)
        test_idx = np.arange(test_start, test_end)
        yield train_idx, test_idx


def backtest_signal(signal, returns, lag=1):
    """
    Convert a signal series into strategy returns.

    lag=1 enforces the rule that governs everything: a signal computed
    using data through day t can only be acted on at t+1. Without this
    you are trading at the price you used to make the decision — the
    most common and most flattering bug in retail backtests.

    Returns (strategy_returns, position). `position` is what you actually
    held, i.e. the lagged signal — costs are charged on ITS changes,
    not the raw signal's.
    """
    position = signal.shift(lag)
    strategy_returns = position * returns
    return strategy_returns.dropna(), position.reindex(strategy_returns.index)


def run_walk_forward(df, feature_cols, label_col, model_factory,
                     n_folds=8, embargo=2, scaler=None):
    """
    Fit a model fold by fold, collecting out-of-sample predictions only.

    model_factory: a callable returning a FRESH model per fold. Must be a
    factory, not an instance — reusing one model across folds means fold 3
    is predicting on data that shaped its weights in folds 1-2.

    scaler: optional sklearn-style scaler CLASS (not instance). Fitted on
    train only, per fold. Fitting on the full series leaks test-period
    mean/variance into training — silent and common.

    Returns a Series of OOS predictions, NaN where no fold covered.
    """
    n = len(df)
    oos = pd.Series(index=df.index, dtype=float)

    for train_idx, test_idx in walk_forward_splits(n, n_folds, embargo):
        train, test = df.iloc[train_idx], df.iloc[test_idx]

        X_train, X_test = train[feature_cols], test[feature_cols]
        if scaler is not None:
            sc = scaler().fit(X_train)          # TRAIN ONLY
            X_train, X_test = sc.transform(X_train), sc.transform(X_test)

        model = model_factory()                 # fresh model, every fold
        model.fit(X_train, train[label_col])

        if hasattr(model, 'predict_proba'):
            pred = model.predict_proba(X_test)[:, 1]
        else:
            pred = model.predict(X_test)

        oos.iloc[test_idx] = pred

    return oos


def edge_over_baseline(predictions, truth, threshold=0.5):
    """
    THE FIRST GATE. Everything downstream is meaningless if this fails.

    Compares accuracy against the majority-class rate. A model that can't
    beat "always predict the more common class" has no skill, and any
    Sharpe it produces is beta or luck, not alpha.
    """
    p = predictions.dropna()
    y = truth.reindex(p.index)
    pred_class = (p > threshold).astype(int)

    accuracy = (pred_class == y).mean()
    majority = max(y.mean(), 1 - y.mean())

    return {
        'accuracy': accuracy,
        'majority_baseline': majority,
        'edge': accuracy - majority,
        'n_samples': len(p),
        'passes_gate': accuracy > majority,
    }