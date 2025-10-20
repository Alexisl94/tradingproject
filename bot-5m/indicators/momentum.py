"""Momentum Indicators - RSI, MACD, Stochastic, ADX."""
import pandas as pd
import numpy as np


def calculate_rsi(df: pd.DataFrame, period: int = 14, col: str = 'close') -> pd.Series:
    """
    Calculate Relative Strength Index (RSI).

    RSI measures momentum and overbought/oversold conditions.
    - RSI > 70: Overbought
    - RSI < 30: Oversold
    - RSI > 50: Bullish momentum
    - RSI < 50: Bearish momentum

    Args:
        df: DataFrame with price data
        period: RSI period (default 14)
        col: Column to use for calculation

    Returns:
        Series with RSI values
    """
    delta = df[col].diff()

    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    return rsi


def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9, col: str = 'close') -> pd.DataFrame:
    """
    Calculate MACD (Moving Average Convergence Divergence).

    MACD shows trend direction and momentum.
    - MACD line crosses above signal: Bullish
    - MACD line crosses below signal: Bearish
    - Histogram > 0: Bullish momentum
    - Histogram < 0: Bearish momentum

    Args:
        df: DataFrame with price data
        fast: Fast EMA period (default 12)
        slow: Slow EMA period (default 26)
        signal: Signal line period (default 9)
        col: Column to use for calculation

    Returns:
        DataFrame with MACD line, signal line, and histogram
    """
    ema_fast = df[col].ewm(span=fast, adjust=False).mean()
    ema_slow = df[col].ewm(span=slow, adjust=False).mean()

    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line

    result = pd.DataFrame({
        'macd': macd_line,
        'macd_signal': signal_line,
        'macd_histogram': histogram
    })

    return result


def calculate_stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3, smooth: int = 3) -> pd.DataFrame:
    """
    Calculate Stochastic Oscillator.

    Stochastic shows where price is relative to high/low range.
    - Stoch > 80: Overbought
    - Stoch < 20: Oversold
    - %K crosses above %D in oversold: Bullish signal
    - %K crosses below %D in overbought: Bearish signal

    Args:
        df: DataFrame with OHLC data
        k_period: %K period (default 14)
        d_period: %D period (default 3)
        smooth: Smoothing period (default 3)

    Returns:
        DataFrame with %K and %D lines
    """
    low_min = df['low'].rolling(window=k_period).min()
    high_max = df['high'].rolling(window=k_period).max()

    k = 100 * ((df['close'] - low_min) / (high_max - low_min))
    k_smooth = k.rolling(window=smooth).mean()
    d = k_smooth.rolling(window=d_period).mean()

    result = pd.DataFrame({
        'stoch_k': k_smooth,
        'stoch_d': d
    })

    return result


def calculate_adx(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    Calculate Average Directional Index (ADX).

    ADX measures trend strength (not direction).
    - ADX > 25: Strong trend
    - ADX > 50: Very strong trend
    - ADX < 20: Weak trend / ranging market
    - +DI > -DI: Uptrend
    - -DI > +DI: Downtrend

    Args:
        df: DataFrame with OHLC data
        period: ADX period (default 14)

    Returns:
        DataFrame with ADX, +DI, and -DI
    """
    high = df['high']
    low = df['low']
    close = df['close']

    # Calculate True Range
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    # Calculate Directional Movement
    up_move = high - high.shift(1)
    down_move = low.shift(1) - low

    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0)

    plus_dm = pd.Series(plus_dm, index=df.index)
    minus_dm = pd.Series(minus_dm, index=df.index)

    # Smooth with Wilder's moving average
    atr = tr.rolling(window=period).mean()
    plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)

    # Calculate DX and ADX
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
    adx = dx.rolling(window=period).mean()

    result = pd.DataFrame({
        'adx': adx,
        'plus_di': plus_di,
        'minus_di': minus_di
    })

    return result


def add_momentum_indicators(df: pd.DataFrame,
                            rsi_period: int = 14,
                            macd_fast: int = 12,
                            macd_slow: int = 26,
                            macd_signal: int = 9,
                            stoch_k: int = 14,
                            stoch_d: int = 3,
                            adx_period: int = 14) -> pd.DataFrame:
    """
    Add all momentum indicators to DataFrame.

    Args:
        df: DataFrame with OHLC data
        rsi_period: RSI period
        macd_fast: MACD fast period
        macd_slow: MACD slow period
        macd_signal: MACD signal period
        stoch_k: Stochastic K period
        stoch_d: Stochastic D period
        adx_period: ADX period

    Returns:
        DataFrame with all momentum indicators added
    """
    out = df.copy()

    # RSI
    out['rsi'] = calculate_rsi(out, rsi_period)

    # MACD
    macd = calculate_macd(out, macd_fast, macd_slow, macd_signal)
    out['macd'] = macd['macd']
    out['macd_signal'] = macd['macd_signal']
    out['macd_histogram'] = macd['macd_histogram']

    # Stochastic
    stoch = calculate_stochastic(out, stoch_k, stoch_d)
    out['stoch_k'] = stoch['stoch_k']
    out['stoch_d'] = stoch['stoch_d']

    # ADX
    adx = calculate_adx(out, adx_period)
    out['adx'] = adx['adx']
    out['plus_di'] = adx['plus_di']
    out['minus_di'] = adx['minus_di']

    return out


def check_momentum_confirmation(row: pd.Series, direction: str) -> dict:
    """
    Check if momentum indicators confirm the trade direction.

    Args:
        row: DataFrame row with momentum indicators
        direction: 'long' or 'short'

    Returns:
        Dictionary with confirmation results
    """
    result = {
        'rsi_ok': False,
        'macd_ok': False,
        'stoch_ok': False,
        'adx_ok': False,
        'score': 0,
        'details': {}
    }

    # RSI checks
    if direction == 'long':
        result['rsi_ok'] = row['rsi'] > 50 and row['rsi'] < 70
        result['macd_ok'] = row['macd_histogram'] > 0
        result['stoch_ok'] = row['stoch_k'] > row['stoch_d'] and row['stoch_k'] < 80
        result['adx_ok'] = row['adx'] > 25 and row['plus_di'] > row['minus_di']
    else:  # short
        result['rsi_ok'] = row['rsi'] < 50 and row['rsi'] > 30
        result['macd_ok'] = row['macd_histogram'] < 0
        result['stoch_ok'] = row['stoch_k'] < row['stoch_d'] and row['stoch_k'] > 20
        result['adx_ok'] = row['adx'] > 25 and row['minus_di'] > row['plus_di']

    # Calculate score (0-4)
    result['score'] = sum([
        result['rsi_ok'],
        result['macd_ok'],
        result['stoch_ok'],
        result['adx_ok']
    ])

    # Store values for debugging
    result['details'] = {
        'rsi': float(row['rsi']),
        'macd_histogram': float(row['macd_histogram']),
        'stoch_k': float(row['stoch_k']),
        'stoch_d': float(row['stoch_d']),
        'adx': float(row['adx']),
        'plus_di': float(row['plus_di']),
        'minus_di': float(row['minus_di'])
    }

    return result
