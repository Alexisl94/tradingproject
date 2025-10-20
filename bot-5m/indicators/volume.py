"""Volume indicator calculations."""
import pandas as pd
from utils.config import CFG


def volume_confirmation(df: pd.DataFrame) -> pd.Series:
    """
    Check if volume exceeds configured percentile threshold.

    Args:
        df: DataFrame with 'volume' column

    Returns:
        Series with 1 if volume is above threshold, 0 otherwise
    """
    win = CFG["volume_window"]
    perc = CFG["volume_percentile"] / 100.0

    vol = df["volume"].copy()
    # Calculate rolling quantile threshold
    thresh = vol.rolling(win, min_periods=win).quantile(perc)

    return (vol >= thresh).astype(int)
