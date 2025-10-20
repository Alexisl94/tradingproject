"""Asset-specific configuration for different markets."""


# Asset type mappings
ASSET_TYPES = {
    # Forex Major pairs
    'EUR/USD': 'forex',
    'GBP/USD': 'forex',
    'USD/JPY': 'forex',
    'AUD/USD': 'forex',
    'USD/CAD': 'forex',
    'USD/CHF': 'forex',
    'NZD/USD': 'forex',

    # Indices
    'DAX': 'indices',
    'DE40': 'indices',  # DAX alternative symbol
    'GDAXI': 'indices',  # DAX alternative symbol
    'SPX': 'indices',
    'SP500': 'indices',
    'ES': 'indices',  # E-mini S&P 500
    'NDX': 'indices',
    'NASDAQ': 'indices',
    'NQ': 'indices',  # E-mini Nasdaq
    'US100': 'indices',  # Nasdaq alternative
    'FTSE': 'indices',
    'UK100': 'indices',
    'CAC': 'indices',
    'DJI': 'indices',
    'DOW': 'indices',

    # Commodities
    'XAU/USD': 'commodities',
    'XAUUSD': 'commodities',
    'GOLD': 'commodities',
    'XAG/USD': 'commodities',
    'XAGUSD': 'commodities',
    'SILVER': 'commodities',
    'CL': 'commodities',  # Crude Oil
    'WTI': 'commodities',
    'BRENT': 'commodities',

    # Crypto
    'BTC/USDT': 'crypto',
    'BTC/USD': 'crypto',
    'BTCUSDT': 'crypto',
    'BTCUSD': 'crypto',
    'ETH/USDT': 'crypto',
    'ETH/USD': 'crypto',
    'ETHUSDT': 'crypto',
    'ETHUSD': 'crypto',
}


def get_asset_type(symbol: str) -> str:
    """
    Get asset type for symbol.

    Args:
        symbol: Asset symbol

    Returns:
        Asset type: 'forex', 'indices', 'crypto', 'commodities'
    """
    # Normalize symbol
    symbol_clean = symbol.upper().replace(' ', '')

    # Direct match
    if symbol_clean in ASSET_TYPES:
        return ASSET_TYPES[symbol_clean]

    # Fuzzy matching
    if 'BTC' in symbol_clean or 'ETH' in symbol_clean or 'USDT' in symbol_clean:
        return 'crypto'

    if any(x in symbol_clean for x in ['DAX', 'SPX', 'NDX', 'SP500', 'NASDAQ', 'FTSE', 'CAC', 'DOW', 'DJI']):
        return 'indices'

    if 'XAU' in symbol_clean or 'GOLD' in symbol_clean or 'XAG' in symbol_clean or 'SILVER' in symbol_clean:
        return 'commodities'

    if '/' in symbol_clean and ('USD' in symbol_clean or 'EUR' in symbol_clean or 'GBP' in symbol_clean):
        return 'forex'

    # Default
    return 'forex'


def get_asset_config(symbol: str) -> dict:
    """
    Get optimized configuration for specific asset.

    Returns asset-specific parameters like:
    - ATR multipliers for SL/TP
    - Minimum confidence score
    - Optimal sessions
    - Risk percentage

    Args:
        symbol: Asset symbol

    Returns:
        Dictionary with asset-specific configuration
    """
    asset_type = get_asset_type(symbol)
    symbol_clean = symbol.upper()

    # Default configuration
    config = {
        'asset_type': asset_type,
        'sl_atr_multiplier': 1.5,
        'tp1_atr_multiplier': 2.0,
        'tp2_atr_multiplier': 3.5,
        'min_confidence_score': 3,  # Out of 5
        'min_atr_percent': 0.3,
        'max_atr_percent': 5.0,
        'max_spread_multiplier': 2.5,
        'volume_threshold': 1.2,
        'adx_min': 25,
        'risk_percent': 1.0,
    }

    # Forex specific
    if asset_type == 'forex':
        config.update({
            'sl_atr_multiplier': 1.5,
            'tp1_atr_multiplier': 2.0,
            'tp2_atr_multiplier': 3.0,
            'min_confidence_score': 3,
            'min_atr_percent': 0.05,
            'max_atr_percent': 0.5,
            'adx_min': 20,
            'risk_percent': 1.0,
        })

        # EUR/USD: Very tight, high volume
        if 'EUR/USD' in symbol_clean or 'EURUSD' in symbol_clean:
            config.update({
                'sl_atr_multiplier': 1.2,
                'tp1_atr_multiplier': 2.0,
                'tp2_atr_multiplier': 3.5,
                'min_confidence_score': 3,
                'adx_min': 20,
            })

        # GBP/USD: More volatile
        if 'GBP/USD' in symbol_clean or 'GBPUSD' in symbol_clean:
            config.update({
                'sl_atr_multiplier': 1.8,
                'tp1_atr_multiplier': 2.5,
                'tp2_atr_multiplier': 4.0,
                'min_confidence_score': 3,
                'adx_min': 25,
            })

    # Indices specific
    elif asset_type == 'indices':
        config.update({
            'sl_atr_multiplier': 1.5,
            'tp1_atr_multiplier': 2.5,
            'tp2_atr_multiplier': 4.0,
            'min_confidence_score': 3,
            'min_atr_percent': 0.1,
            'max_atr_percent': 2.0,
            'adx_min': 25,
            'risk_percent': 1.0,
        })

        # DAX: Very volatile
        if 'DAX' in symbol_clean or 'DE40' in symbol_clean:
            config.update({
                'sl_atr_multiplier': 2.0,
                'tp1_atr_multiplier': 3.0,
                'tp2_atr_multiplier': 5.0,
                'min_confidence_score': 3,
                'adx_min': 30,
                'risk_percent': 0.75,  # Lower risk due to higher volatility
            })

        # S&P 500 / Nasdaq: Moderate volatility
        if any(x in symbol_clean for x in ['SPX', 'SP500', 'ES', 'NDX', 'NASDAQ', 'NQ']):
            config.update({
                'sl_atr_multiplier': 1.5,
                'tp1_atr_multiplier': 2.5,
                'tp2_atr_multiplier': 4.0,
                'min_confidence_score': 3,
                'adx_min': 25,
            })

    # Commodities specific
    elif asset_type == 'commodities':
        config.update({
            'sl_atr_multiplier': 1.8,
            'tp1_atr_multiplier': 2.5,
            'tp2_atr_multiplier': 4.0,
            'min_confidence_score': 3,
            'min_atr_percent': 0.2,
            'max_atr_percent': 2.0,
            'adx_min': 25,
            'risk_percent': 1.0,
        })

        # Gold: Moderate volatility
        if 'XAU' in symbol_clean or 'GOLD' in symbol_clean:
            config.update({
                'sl_atr_multiplier': 1.5,
                'tp1_atr_multiplier': 2.5,
                'tp2_atr_multiplier': 4.0,
                'min_confidence_score': 3,
                'adx_min': 25,
            })

    # Crypto specific
    elif asset_type == 'crypto':
        config.update({
            'sl_atr_multiplier': 2.0,
            'tp1_atr_multiplier': 3.0,
            'tp2_atr_multiplier': 5.0,
            'min_confidence_score': 4,  # Higher threshold due to volatility
            'min_atr_percent': 0.5,
            'max_atr_percent': 5.0,
            'adx_min': 30,
            'risk_percent': 0.75,  # Lower risk due to higher volatility
        })

        # BTC: High volatility but liquid
        if 'BTC' in symbol_clean:
            config.update({
                'sl_atr_multiplier': 2.0,
                'tp1_atr_multiplier': 3.0,
                'tp2_atr_multiplier': 6.0,
                'min_confidence_score': 4,
                'adx_min': 30,
            })

    return config


def get_position_size_params(symbol: str, account_balance: float) -> dict:
    """
    Get position sizing parameters for asset.

    Args:
        symbol: Asset symbol
        account_balance: Account balance in base currency

    Returns:
        Dictionary with position sizing params
    """
    config = get_asset_config(symbol)

    risk_amount = account_balance * (config['risk_percent'] / 100)

    return {
        'risk_percent': config['risk_percent'],
        'risk_amount': risk_amount,
        'asset_type': config['asset_type']
    }


def should_trade_asset(symbol: str, timestamp_ms: int) -> dict:
    """
    Check if asset should be traded at this time.

    Combines asset config with session filters.

    Args:
        symbol: Asset symbol
        timestamp_ms: Current timestamp in milliseconds

    Returns:
        Dictionary with trading decision
    """
    from filters.session import check_session_filter

    config = get_asset_config(symbol)
    session_check = check_session_filter(timestamp_ms, symbol)

    result = {
        'should_trade': session_check['allow_trade'],
        'reason': '',
        'config': config,
        'session': session_check
    }

    if not session_check['allow_trade']:
        result['reason'] = f"Outside optimal sessions. Current: {session_check['current_session']}, Optimal: {session_check['optimal_sessions']}"

    return result
