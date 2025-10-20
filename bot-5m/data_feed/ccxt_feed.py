"""Market data fetching module using CCXT."""
import ccxt
import pandas as pd
import time
from utils.logger import get_logger

log = get_logger()

# Exchange instances cache
_exchange_cache = {}


def get_exchange_for_symbol(symbol: str):
    """
    Get appropriate exchange client for symbol.

    Different exchanges support different asset types:
    - Binance: Crypto (BTC/USDT, ETH/USDT, etc.)
    - Kraken: Forex (EUR/USD, GBP/USD), Commodities (XAU/USD), SPX Index
    - OKX: Other indices (when available)

    Args:
        symbol: Trading pair symbol

    Returns:
        CCXT exchange instance
    """
    from utils.asset_config import get_asset_type

    symbol_upper = symbol.upper()
    asset_type = get_asset_type(symbol)

    # Special handling for specific symbols
    # US500/SPX/SP500 available on Kraken
    if any(x in symbol_upper for x in ['US500', 'SPX', 'SP500']):
        exchange_name = 'kraken'

    # US100/US30/DE40 not easily available - fallback to trying OKX
    elif any(x in symbol_upper for x in ['US100', 'US30', 'DE40', 'NDX', 'NASDAQ', 'DAX', 'DOW']):
        # These traditional indices are not available on most crypto exchanges
        # You may need a traditional broker or specific CFD provider
        log.warning(f"{symbol}: Traditional indices like Nasdaq, DAX are not available on crypto exchanges. "
                   f"Consider using US500 (SPX) instead, or use a traditional broker.")
        exchange_name = 'okx'  # Try OKX, but will likely fail

    # Map asset type to exchange
    elif asset_type == 'crypto':
        exchange_name = 'binance'
    elif asset_type in ['forex', 'commodities']:
        exchange_name = 'kraken'
    elif asset_type == 'indices':
        exchange_name = 'kraken'  # Try Kraken first for indices
    else:
        exchange_name = 'binance'  # Default

    # Return cached instance or create new one
    if exchange_name not in _exchange_cache:
        _exchange_cache[exchange_name] = _create_exchange_client(exchange_name)

    return _exchange_cache[exchange_name]


def _create_exchange_client(exchange_name: str):
    """
    Create exchange client with appropriate configuration.

    Args:
        exchange_name: Exchange name (binance, kraken, okx)

    Returns:
        CCXT exchange instance
    """
    common_config = {
        "enableRateLimit": True,
        "timeout": 30000,
    }

    if exchange_name == 'binance':
        return ccxt.binance({
            **common_config,
            "options": {
                "defaultType": "spot",
                "adjustForTimeDifference": True,
            }
        })

    elif exchange_name == 'kraken':
        return ccxt.kraken({
            **common_config,
            "options": {
                "adjustForTimeDifference": True,
            }
        })

    elif exchange_name == 'okx':
        return ccxt.okx({
            **common_config,
            "options": {
                "defaultType": "swap",  # For indices CFD
            }
        })

    else:
        log.warning(f"Unknown exchange {exchange_name}, defaulting to Binance")
        return ccxt.binance(common_config)


def make_public_client():
    """
    Create and return Binance public client with rate limiting and timeout.

    DEPRECATED: Use get_exchange_for_symbol() instead for multi-exchange support.
    """
    return _create_exchange_client('binance')


def normalize_symbol_for_exchange(symbol: str, exchange_name: str) -> str:
    """
    Normalize symbol format for specific exchange.

    Different exchanges use different symbol formats:
    - Kraken: EUR/USD -> 'EUR/USD', XAU/USD -> 'XAUT/USD', SPX -> 'SPX/USD'
    - OKX: Indices use SPX/USDT:USDT format
    - Bybit: Similar to OKX

    Args:
        symbol: Original symbol
        exchange_name: Exchange name

    Returns:
        Normalized symbol for exchange
    """
    symbol_upper = symbol.upper()

    if exchange_name == 'okx':
        # OKX indices mapping (available in swap format)
        indices_map = {
            'US500': 'SPX/USDT:USDT',   # S&P 500
            'SPX': 'SPX/USDT:USDT',     # S&P 500
            'SP500': 'SPX/USDT:USDT',   # S&P 500
        }
        return indices_map.get(symbol_upper, symbol)

    elif exchange_name == 'bybit':
        # Bybit indices mapping
        indices_map = {
            'US500': 'SPX/USDT:USDT',   # S&P 500
            'SPX': 'SPX/USDT:USDT',     # S&P 500
            'SP500': 'SPX/USDT:USDT',   # S&P 500
        }
        return indices_map.get(symbol_upper, symbol)

    elif exchange_name == 'kraken':
        # Kraken forex/commodities/indices mapping
        kraken_map = {
            # Forex
            'EUR/USD': 'EUR/USD',
            'EURUSD': 'EUR/USD',
            'GBP/USD': 'GBP/USD',
            'GBPUSD': 'GBP/USD',
            'USD/JPY': 'USD/JPY',
            'USDJPY': 'USD/JPY',
            'AUD/USD': 'AUD/USD',
            'AUDUSD': 'AUD/USD',
            'USD/CAD': 'USD/CAD',
            'USDCAD': 'USD/CAD',

            # Commodities (Kraken uses XAUT for gold token)
            'XAU/USD': 'XAUT/USD',  # Tether Gold
            'XAUUSD': 'XAUT/USD',
            'GOLD': 'XAUT/USD',

            # Indices (Kraken has SPX token)
            'US500': 'SPX/USD',  # S&P 500 Index Token
            'SPX': 'SPX/USD',
            'SP500': 'SPX/USD',
        }
        return kraken_map.get(symbol_upper, symbol)

    # Binance doesn't need normalization for crypto
    return symbol


def fetch_ohlcv_df(ex, symbol, timeframe, limit=300, max_retries=3):
    """
    Fetch OHLCV data and return as pandas DataFrame with retry logic.

    Args:
        ex: CCXT exchange instance (or None to auto-select)
        symbol: Trading pair symbol (e.g., 'BTC/USDT')
        timeframe: Candle timeframe (e.g., '5m', '15m', '1h')
        limit: Number of candles to fetch
        max_retries: Maximum number of retry attempts

    Returns:
        DataFrame with columns: timestamp, open, high, low, close, volume

    Raises:
        Exception: If all retry attempts fail
    """
    # Auto-select exchange if not provided
    if ex is None:
        ex = get_exchange_for_symbol(symbol)

    # Get exchange name for symbol normalization
    exchange_name = ex.id if hasattr(ex, 'id') else 'binance'

    # Normalize symbol for exchange
    normalized_symbol = normalize_symbol_for_exchange(symbol, exchange_name)

    last_exception = None

    for attempt in range(max_retries):
        try:
            ohlcv = ex.fetch_ohlcv(normalized_symbol, timeframe=timeframe, limit=limit)
            df = pd.DataFrame(ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"])

            # Log success after retry or symbol normalization
            if attempt > 0:
                log.info(f"{symbol} {timeframe}: Fetched successfully on attempt {attempt + 1}/{max_retries}")
            elif normalized_symbol != symbol:
                log.debug(f"{symbol} -> {normalized_symbol} ({exchange_name}): Fetched successfully")

            return df

        except ccxt.RequestTimeout as e:
            last_exception = e
            log.warning(f"{symbol} {timeframe}: Timeout (attempt {attempt + 1}/{max_retries})")
            if attempt < max_retries - 1:
                # Exponential backoff: 2s, 4s, 8s...
                wait_time = 2 ** attempt
                log.info(f"{symbol} {timeframe}: Retrying in {wait_time}s...")
                time.sleep(wait_time)

        except ccxt.NetworkError as e:
            last_exception = e
            log.warning(f"{symbol} {timeframe}: Network error (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt
                log.info(f"{symbol} {timeframe}: Retrying in {wait_time}s...")
                time.sleep(wait_time)

        except ccxt.ExchangeError as e:
            # Don't retry on exchange errors (invalid symbol, rate limit, etc.)
            log.error(f"{symbol} {timeframe}: Exchange error: {e}")
            raise

        except Exception as e:
            last_exception = e
            log.error(f"{symbol} {timeframe}: Unexpected error: {type(e).__name__}: {e}")
            raise

    # All retries exhausted
    log.error(f"{symbol} {timeframe}: Failed after {max_retries} attempts")
    raise last_exception


def fetch_ohlcv_smart(symbol: str, timeframe: str, limit=300, max_retries=3):
    """
    Smart OHLCV fetching with automatic exchange selection.

    This is the recommended function to use for multi-exchange support.

    Args:
        symbol: Trading pair symbol (e.g., 'BTC/USDT', 'EUR/USD', 'US100')
        timeframe: Candle timeframe (e.g., '5m', '15m', '1h')
        limit: Number of candles to fetch
        max_retries: Maximum number of retry attempts

    Returns:
        DataFrame with columns: timestamp, open, high, low, close, volume
    """
    ex = get_exchange_for_symbol(symbol)
    return fetch_ohlcv_df(ex, symbol, timeframe, limit, max_retries)
