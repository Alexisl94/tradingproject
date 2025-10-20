"""Test multi-exchange symbol support."""
from data_feed.ccxt_feed import get_exchange_for_symbol, fetch_ohlcv_smart, normalize_symbol_for_exchange
from utils.logger import get_logger
from utils.asset_config import get_asset_type

log = get_logger()


def test_symbol(symbol: str):
    """Test fetching data for a symbol."""
    print(f"\n{'='*80}")
    print(f"Testing: {symbol}")
    print(f"{'='*80}")

    try:
        # Get asset type
        asset_type = get_asset_type(symbol)
        print(f"Asset type: {asset_type}")

        # Get exchange
        ex = get_exchange_for_symbol(symbol)
        exchange_name = ex.id if hasattr(ex, 'id') else 'unknown'
        print(f"Exchange: {exchange_name}")

        # Get normalized symbol
        normalized = normalize_symbol_for_exchange(symbol, exchange_name)
        print(f"Normalized symbol: {normalized}")

        # Try to fetch data
        print(f"Fetching 15m data...")
        df = fetch_ohlcv_smart(symbol, '15m', limit=10)

        print(f"✅ SUCCESS: Fetched {len(df)} candles")
        print(f"Latest close price: {df['close'].iloc[-1]:.2f}")
        print(f"Timestamp: {df['timestamp'].iloc[-1]}")

        return True

    except Exception as e:
        print(f"❌ ERROR: {type(e).__name__}: {e}")
        return False


def main():
    """Test all problematic symbols."""
    symbols = [
        # Crypto (should work on Binance)
        'BTC/USDT',

        # Forex (should work on Kraken)
        'EUR/USD',
        'GBP/USD',

        # Commodities (should work on Kraken)
        'XAU/USD',

        # Indices (should work on OKX)
        'DE40',
        'US100',
        'US500',
    ]

    results = {}

    print("\n" + "="*80)
    print("MULTI-EXCHANGE SYMBOL TEST")
    print("="*80)

    for symbol in symbols:
        results[symbol] = test_symbol(symbol)

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)

    success_count = sum(results.values())
    total_count = len(results)

    for symbol, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {symbol}")

    print(f"\nTotal: {success_count}/{total_count} symbols working")

    if success_count == total_count:
        print("\n🎉 All symbols working correctly!")
    else:
        print(f"\n⚠️  {total_count - success_count} symbol(s) need attention")


if __name__ == "__main__":
    main()
