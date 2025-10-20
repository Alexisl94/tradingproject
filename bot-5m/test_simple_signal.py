"""
Simple test to see if signal generation works with relaxed filters.
This temporarily bypasses some strict filters to verify the bot works.
"""
import time
from datetime import datetime
from utils.config import CFG
from utils.logger import get_logger
from utils.asset_config import should_trade_asset, get_asset_config
from data_feed.ccxt_feed import fetch_ohlcv_smart
from strategy.entry_rules import add_all_indicators
from indicators.market_structure import detect_market_structure
from indicators.momentum import check_momentum_confirmation
from notify.telegram import send as notify

log = get_logger()

# ⚠️  RELAXED PARAMETERS FOR TESTING
TEST_PARAMS = {
    'min_volume_ratio': 0.1,  # Was 0.5 (too strict)
    'min_confidence': 2,  # Was 3-4
    'min_adx': 15,  # Was 20-30
    'min_smc_score': 0,  # Was 1
    'min_momentum_score': 2,  # Was 3
    'allow_neutral_structure': True,  # New
    'ignore_session_filter': False,  # Keep session filter
}


def detect_simple_signal(symbol: str):
    """Detect signals with relaxed criteria for testing."""
    try:
        # Fetch data
        df_entry = fetch_ohlcv_smart(symbol, CFG['tf_entry'], 400)
        df_htf_fast = fetch_ohlcv_smart(symbol, CFG['tf_trend_fast'], 300)
        df_htf_slow = fetch_ohlcv_smart(symbol, CFG['tf_trend_slow'], 300)

        # Add indicators
        d_entry = add_all_indicators(df_entry.copy())
        d_fast = add_all_indicators(df_htf_fast.copy())
        d_slow = add_all_indicators(df_htf_slow.copy())

        # Use second-to-last candle
        i = len(d_entry) - 2
        row = d_entry.iloc[i]
        prev = d_entry.iloc[i - 1]

        # Get asset config
        asset_config = get_asset_config(symbol)

        # Check session filter (keep this one)
        if not TEST_PARAMS['ignore_session_filter']:
            timestamp_ms = int(row['timestamp'])
            session_check = should_trade_asset(symbol, timestamp_ms)
            if not session_check['should_trade']:
                log.debug(f"{symbol}: Outside trading session")
                return None

        # Market Structure (RELAXED: allow neutral)
        ms_fast = detect_market_structure(d_fast, lookback=5)
        ms_slow = detect_market_structure(d_slow, lookback=5)

        if not TEST_PARAMS['allow_neutral_structure']:
            if ms_fast['structure'] == 'neutral' or ms_slow['structure'] == 'neutral':
                return None

        # Determine direction (prefer HTF slow if fast is neutral)
        if ms_slow['structure'] in ['bullish', 'bearish']:
            direction = ms_slow['structure']
        elif ms_fast['structure'] in ['bullish', 'bearish']:
            direction = ms_fast['structure']
        else:
            direction = 'neutral'

        if direction == 'neutral':
            return None

        trade_direction = 'long' if direction == 'bullish' else 'short'

        # Momentum check (RELAXED: min 2/4 instead of 3/4)
        momentum_check = check_momentum_confirmation(row, trade_direction)
        if momentum_check['score'] < TEST_PARAMS['min_momentum_score']:
            log.debug(f"{symbol}: Momentum too weak ({momentum_check['score']}/4)")
            return None

        # ADX check (RELAXED: min 15 instead of 20-30)
        if momentum_check['details']['adx'] < TEST_PARAMS['min_adx']:
            log.debug(f"{symbol}: ADX too low ({momentum_check['details']['adx']:.1f})")
            return None

        # Entry trigger: Break of previous candle
        entry_trigger = False
        if trade_direction == 'long' and row['close'] > prev['high']:
            entry_trigger = True
        elif trade_direction == 'short' and row['close'] < prev['low']:
            entry_trigger = True

        if not entry_trigger:
            log.debug(f"{symbol}: No entry trigger")
            return None

        # Calculate simple confidence (out of 5 for testing)
        confidence = 0
        if ms_fast['structure'] == direction:
            confidence += 1
        if ms_slow['structure'] == direction:
            confidence += 1
        confidence += min(momentum_check['score'] - 1, 2)  # 0-2 points from momentum

        if confidence < TEST_PARAMS['min_confidence']:
            log.debug(f"{symbol}: Confidence too low ({confidence}/5)")
            return None

        # BUILD SIGNAL
        signal = {
            'symbol': symbol,
            'side': trade_direction,
            'price': float(row['close']),
            'confidence': confidence,
            'max_confidence': 5,
            'ms_structure': direction,
            'momentum_score': momentum_check['score'],
            'rsi': momentum_check['details']['rsi'],
            'adx': momentum_check['details']['adx'],
            'timestamp': int(row['timestamp']),
        }

        return signal

    except Exception as e:
        log.error(f"Error processing {symbol}: {e}")
        return None


def format_test_message(signal: dict) -> str:
    """Format test signal message."""
    icon = "🟢" if signal['side'] == "long" else "🔴"
    direction = "ACHAT" if signal['side'] == "long" else "VENTE"

    msg = (
        f"⚠️  TEST MODE ⚠️\n"
        f"\n"
        f"{icon} {direction} {signal['symbol']}\n"
        f"{'─'*30}\n"
        f"\n"
        f"💰 Prix: {signal['price']:.2f}\n"
        f"📊 Confiance: {signal['confidence']}/5 ({signal['confidence']/5*100:.0f}%)\n"
        f"📈 Tendance: {signal['ms_structure'].upper()}\n"
        f"💪 Momentum: {signal['momentum_score']}/4\n"
        f"📉 RSI: {signal['rsi']:.1f}\n"
        f"🎯 ADX: {signal['adx']:.1f}\n"
        f"\n"
        f"⚠️  CRITÈRES ASSOUPLIS - TEST UNIQUEMENT ⚠️\n"
    )

    return msg


def run_test():
    """Run test mode with relaxed filters."""
    log.info("=" * 80)
    log.info("⚠️  TEST MODE - RELAXED FILTERS ⚠️")
    log.info("=" * 80)
    log.info(f"Symbols: {', '.join(CFG['pairs'])}")
    log.info(f"Relaxed parameters: {TEST_PARAMS}")
    log.info("")
    log.info("This will run for 5 minutes to test signal generation...")
    log.info("=" * 80)

    scan_count = 0
    signal_count = 0
    start_time = time.time()
    max_runtime = 300  # 5 minutes

    while time.time() - start_time < max_runtime:
        try:
            for symbol in CFG['pairs']:
                try:
                    scan_count += 1
                    signal = detect_simple_signal(symbol)

                    if signal:
                        signal_count += 1
                        msg = format_test_message(signal)
                        notify(msg)
                        log.info(f"🎯 TEST SIGNAL: {symbol} {signal['side'].upper()} @ {signal['price']:.2f} (confidence: {signal['confidence']}/5)")

                except Exception as e:
                    log.error(f"❌ {symbol} error: {e}")

            # Sleep between scans
            time.sleep(15)

            # Status update every minute
            if scan_count % 24 == 0:  # ~1 minute (6 symbols * 4 scans)
                elapsed = time.time() - start_time
                log.info(f"💚 Test running - Scans: {scan_count}, Signals: {signal_count} - Elapsed: {elapsed:.0f}s")

        except KeyboardInterrupt:
            log.info("🛑 Test stopped by user")
            break

        except Exception as e:
            log.error(f"❌ Loop error: {e}")
            time.sleep(5)

    log.info("=" * 80)
    log.info(f"📊 TEST COMPLETE")
    log.info(f"Total scans: {scan_count}")
    log.info(f"Total signals: {signal_count}")
    log.info(f"Signal rate: {signal_count/scan_count*100:.2f}%")
    log.info("=" * 80)


if __name__ == "__main__":
    print("\n⚠️  WARNING: TEST MODE WITH RELAXED FILTERS ⚠️")
    print("This will generate more signals to verify the bot is working.")
    print("DO NOT use for real trading!\n")

    response = input("Continue with test? (yes/no): ")
    if response.lower() in ['yes', 'y', 'oui']:
        run_test()
    else:
        print("Test cancelled.")
