"""Test simplified strategy to verify it generates signals."""
import time
from utils.config import CFG
from utils.logger import get_logger
from data_feed.ccxt_feed import fetch_ohlcv_smart
from strategy.entry_rules_simple import detect_signals_simple

log = get_logger()


def test_strategy():
    """Test the simplified strategy on all symbols."""
    print("\n" + "="*80)
    print("TESTING SIMPLIFIED PRO STRATEGY")
    print("="*80)
    print(f"\nSymbols: {', '.join(CFG['pairs'])}")
    print("\nCore Strategy:")
    print("  1. TREND: Market Structure (HTF)")
    print("  2. MOMENTUM: RSI + ADX")
    print("  3. ENTRY: Break + Supertrend")
    print("\n" + "="*80)

    for symbol in CFG['pairs']:
        print(f"\nTesting {symbol}...")

        try:
            # Fetch data
            df_entry = fetch_ohlcv_smart(symbol, CFG['tf_entry'], 400)
            df_htf_fast = fetch_ohlcv_smart(symbol, CFG['tf_trend_fast'], 300)
            df_htf_slow = fetch_ohlcv_smart(symbol, CFG['tf_trend_slow'], 300)

            # Detect signals
            signals = detect_signals_simple(df_entry, df_htf_fast, df_htf_slow, symbol)

            if signals:
                for sig in signals:
                    print(f"✅ SIGNAL: {symbol} {sig['side'].upper()}")
                    print(f"   Price: {sig['price']:.2f}")
                    print(f"   Confidence: {sig['confidence_score']}/5 ({sig['confidence_score']/5*100:.0f}%)")
                    print(f"   Trend: {sig['trend_direction']} ({sig['htf_source']})")
                    print(f"   RSI: {sig['rsi']:.1f} | ADX: {sig['adx']:.1f}")
                    print(f"   BOS: {'Yes' if sig['has_bos'] else 'No'}")
            else:
                print(f"⚪ No signal currently")

            time.sleep(0.5)

        except Exception as e:
            print(f"❌ Error: {e}")

    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)


if __name__ == "__main__":
    test_strategy()
