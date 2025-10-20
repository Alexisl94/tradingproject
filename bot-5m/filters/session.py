"""Trading session filters - London, New York, Asia sessions."""
from datetime import datetime, timezone
import pandas as pd


def get_current_session(timestamp_ms: int) -> str:
    """
    Get the current trading session based on timestamp.

    Args:
        timestamp_ms: Timestamp in milliseconds

    Returns:
        Session name: 'london', 'newyork', 'asia', or 'overlap'
    """
    dt = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
    hour = dt.hour

    # Trading sessions (UTC time)
    # London: 07:00 - 16:00 UTC
    # New York: 12:00 - 21:00 UTC
    # Asia: 23:00 - 08:00 UTC
    # London/NY Overlap: 12:00 - 16:00 UTC (best liquidity)

    # Check for overlap first (highest priority)
    if 12 <= hour < 16:
        return 'overlap'  # London + New York overlap (best)

    # Individual sessions
    if 7 <= hour < 12:
        return 'london'

    if 16 <= hour < 21:
        return 'newyork'

    # Asia session (23:00 - 08:00 UTC, wraps around midnight)
    if hour >= 23 or hour < 7:
        return 'asia'

    # Off hours
    return 'none'


def is_high_liquidity_session(timestamp_ms: int) -> bool:
    """
    Check if current time is during high liquidity session.

    High liquidity sessions:
    - London/NY overlap: 12:00-16:00 UTC (BEST)
    - London session: 07:00-16:00 UTC
    - NY session: 12:00-21:00 UTC

    Low liquidity sessions:
    - Asia session: 23:00-08:00 UTC (AVOID for Forex/Indices)

    Args:
        timestamp_ms: Timestamp in milliseconds

    Returns:
        True if high liquidity session
    """
    session = get_current_session(timestamp_ms)
    return session in ['overlap', 'london', 'newyork']


def is_trading_allowed(timestamp_ms: int, asset_type: str = 'forex') -> bool:
    """
    Check if trading is allowed for the asset type at this time.

    Args:
        timestamp_ms: Timestamp in milliseconds
        asset_type: 'forex', 'indices', 'crypto', 'commodities'

    Returns:
        True if trading is allowed
    """
    session = get_current_session(timestamp_ms)

    # Crypto: 24/7 trading, but prefer high liquidity sessions
    if asset_type == 'crypto':
        return session in ['overlap', 'london', 'newyork', 'asia']  # Allow all, but prefer high liquidity

    # Forex: Avoid Asia session (low liquidity, wide spreads)
    if asset_type == 'forex':
        return session in ['overlap', 'london', 'newyork']

    # Indices: Depends on specific index
    # DAX: Best during European hours (7-16 UTC)
    # S&P/Nasdaq: Best during US hours (12-21 UTC)
    if asset_type == 'indices':
        return session in ['overlap', 'london', 'newyork']

    # Commodities (Gold, Oil, etc): Similar to forex
    if asset_type == 'commodities':
        return session in ['overlap', 'london', 'newyork']

    # Default: allow high liquidity sessions
    return session in ['overlap', 'london', 'newyork']


def get_asset_optimal_sessions(symbol: str) -> list:
    """
    Get optimal trading sessions for specific asset.

    Args:
        symbol: Asset symbol (e.g., 'EUR/USD', 'BTC/USDT', 'DAX', etc.)

    Returns:
        List of optimal session names
    """
    # Normalize symbol
    symbol = symbol.upper()

    # Crypto: 24/7 but prefer high liquidity
    if 'BTC' in symbol or 'ETH' in symbol or 'USDT' in symbol:
        return ['overlap', 'london', 'newyork']

    # EUR pairs: Best during London and overlap
    if 'EUR' in symbol:
        return ['overlap', 'london']

    # GBP pairs: Best during London and overlap
    if 'GBP' in symbol or 'POUND' in symbol:
        return ['overlap', 'london']

    # USD pairs: Best during NY and overlap
    if 'USD' in symbol and not ('EUR' in symbol or 'GBP' in symbol):
        return ['overlap', 'newyork']

    # European indices (DAX, FTSE, CAC, etc.)
    if any(x in symbol for x in ['DAX', 'FTSE', 'CAC', 'STOXX', 'SMI']):
        return ['overlap', 'london']

    # US indices (S&P, Nasdaq, Dow)
    if any(x in symbol for x in ['SPX', 'SP500', 'NDX', 'NASDAQ', 'NQ', 'DOW', 'DJI', 'ES', 'NQ']):
        return ['overlap', 'newyork']

    # Gold (XAUUSD): Active during all major sessions
    if 'XAU' in symbol or 'GOLD' in symbol:
        return ['overlap', 'london', 'newyork']

    # Default: overlap and major sessions
    return ['overlap', 'london', 'newyork']


def check_session_filter(timestamp_ms: int, symbol: str) -> dict:
    """
    Check if current session is optimal for trading this symbol.

    Args:
        timestamp_ms: Timestamp in milliseconds
        symbol: Asset symbol

    Returns:
        Dictionary with session filter results
    """
    current_session = get_current_session(timestamp_ms)
    optimal_sessions = get_asset_optimal_sessions(symbol)

    result = {
        'current_session': current_session,
        'optimal_sessions': optimal_sessions,
        'is_optimal': current_session in optimal_sessions,
        'allow_trade': current_session in optimal_sessions
    }

    return result


def add_session_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add session information to DataFrame.

    Args:
        df: DataFrame with timestamp column

    Returns:
        DataFrame with session column added
    """
    out = df.copy()

    out['session'] = out['timestamp'].apply(get_current_session)
    out['high_liquidity'] = out['timestamp'].apply(is_high_liquidity_session)

    return out


def filter_by_session(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """
    Filter DataFrame to only include optimal trading sessions for symbol.

    Args:
        df: DataFrame with timestamp column
        symbol: Asset symbol

    Returns:
        Filtered DataFrame
    """
    optimal_sessions = get_asset_optimal_sessions(symbol)

    df_with_session = add_session_column(df)
    filtered = df_with_session[df_with_session['session'].isin(optimal_sessions)]

    return filtered
