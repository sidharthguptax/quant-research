"""Data loading, cleaning, and validation."""

import numpy as np
import pandas as pd
import yfinance as yf


def load_prices(ticker, start, end, verbose=True):
    """
    Load adjusted OHLCV data with sanity checks.

    Returns a DataFrame with a flat column index and a 'log_return' column.
    Always uses adjusted prices — corporate actions create fake signals
    in raw series.
    """
    raw = yf.download(ticker, start=start, end=end,
                      auto_adjust=True, progress=False)

    if raw.empty:
        raise ValueError(f"No data returned for {ticker}")

    # yfinance returns MultiIndex columns in recent versions
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)

    report = validate(raw, ticker, verbose=verbose)

    raw = raw.ffill().dropna()
    raw = raw[raw['Volume'] > 0]
    raw = raw[~raw.index.duplicated(keep='first')]

    raw['log_return'] = np.log(raw['Close'] / raw['Close'].shift(1))
    raw = raw.dropna()

    return raw, report


def validate(df, ticker='', sigma_threshold=5.0, verbose=True):
    """
    Run data quality checks. Returns a dict; does not modify the input.

    Anomalies are flagged, never auto-removed — a 5-sigma day may be a
    data error or may be a real crash. That distinction needs a human.
    """
    r = np.log(df['Close'] / df['Close'].shift(1)).dropna()
    anomalies = r[np.abs(r - r.mean()) > sigma_threshold * r.std()]

    report = {
        'ticker': ticker,
        'rows': len(df),
        'start': df.index[0].date(),
        'end': df.index[-1].date(),
        'missing': int(df.isnull().sum().sum()),
        'zero_volume_days': int((df['Volume'] == 0).sum()),
        'duplicate_timestamps': int(df.index.duplicated().sum()),
        'anomaly_dates': list(anomalies.index.date),
        'n_anomalies': len(anomalies),
    }

    if verbose:
        print(f"[{ticker}] {report['rows']} rows | "
              f"{report['start']} to {report['end']}")
        print(f"  missing={report['missing']}  "
              f"zero_vol={report['zero_volume_days']}  "
              f"dupes={report['duplicate_timestamps']}  "
              f"{sigma_threshold}σ anomalies={report['n_anomalies']}")
        if report['n_anomalies']:
            print(f"  anomaly dates: {report['anomaly_dates']}")

    return report