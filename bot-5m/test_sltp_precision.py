"""Test SL/TP calculation with proper precision."""
import pandas as pd
import numpy as np
from indicators.sl_tp import calculate_sl_tp_v2
from utils.asset_config import get_asset_config


def create_test_df(price: float, atr: float) -> pd.DataFrame:
    """Create a test DataFrame with price and ATR."""
    df = pd.DataFrame({
        'timestamp': [1000000 + i * 300000 for i in range(100)],
        'open': [price] * 100,
        'high': [price * 1.001] * 100,
        'low': [price * 0.999] * 100,
        'close': [price] * 100,
        'volume': [1000] * 100,
        'atr': [atr] * 100,
        'supertrend': [price * 0.99 if price > 100 else price * 0.995] * 100,
        'supertrend_direction': [1] * 100,
    })
    return df


def test_sltp_precision():
    """Test SL/TP with different asset types."""
    print("\n" + "="*80)
    print("SL/TP PRECISION TEST")
    print("="*80)

    test_cases = [
        # (symbol, entry_price, side, expected_precision)
        ('EUR/USD', 1.16447, 'short', 5),
        ('GBP/USD', 1.34567, 'long', 5),
        ('USD/JPY', 149.123, 'long', 3),
        ('BTC/USDT', 110500.50, 'long', 2),
        ('ETH/USDT', 4050.25, 'short', 2),
        ('XAU/USD', 4248.60, 'long', 2),
    ]

    for symbol, entry_price, side, expected_precision in test_cases:
        print(f"\n{'─'*80}")
        print(f"Testing: {symbol} {side.upper()} @ {entry_price}")
        print(f"{'─'*80}")

        # Get asset config
        config = get_asset_config(symbol)
        print(f"Asset Type: {config['asset_type']}")
        print(f"Expected Precision: {expected_precision} decimals")

        # Create test DataFrame
        atr = entry_price * 0.01  # 1% ATR for testing
        df = create_test_df(entry_price, atr)

        # Calculate SL/TP
        sl_tp = calculate_sl_tp_v2(df, entry_price, side, symbol)

        # Display results
        print(f"\nResults:")
        print(f"  Entry:  {entry_price:.{expected_precision}f}")
        print(f"  SL:     {sl_tp['stop_loss']:.{expected_precision}f} ({'-' if side == 'long' else '+'}{sl_tp['sl_percentage']:.2f}%)")
        print(f"  TP1:    {sl_tp['take_profit_1']:.{expected_precision}f} ({'+' if side == 'long' else '-'}{sl_tp['tp1_percentage']:.2f}%)")
        print(f"  TP2:    {sl_tp['take_profit_2']:.{expected_precision}f} ({'+' if side == 'long' else '-'}{sl_tp['tp2_percentage']:.2f}%)")
        print(f"  TP3:    {sl_tp['take_profit_3']:.{expected_precision}f} ({'+' if side == 'long' else '-'}{sl_tp['tp3_percentage']:.2f}%)")
        print(f"  R:R:    1:{sl_tp['risk_reward_ratio']:.2f}")
        print(f"  ATR:    {sl_tp['atr']:.{expected_precision}f}")

        # Check precision
        sl_str = str(sl_tp['stop_loss'])
        if '.' in sl_str:
            actual_precision = len(sl_str.split('.')[1])
            status = "✅" if actual_precision == expected_precision else "❌"
            print(f"\n{status} Precision Check: {actual_precision} decimals (expected {expected_precision})")
        else:
            print(f"❌ No decimal places found!")

        # Validate values are different
        if sl_tp['stop_loss'] == sl_tp['take_profit_1'] == sl_tp['take_profit_2']:
            print(f"❌ ERROR: All values are the same! SL/TP calculation failed!")
        else:
            print(f"✅ Values are different - calculation successful")

    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)


if __name__ == "__main__":
    test_sltp_precision()
