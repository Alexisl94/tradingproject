"""Test price precision formatting for different asset types."""
from strategy.entry_rules_simple import get_precision_for_symbol


def test_precision():
    """Test precision for various symbols."""
    test_cases = [
        # (symbol, price, expected_precision, description)
        ('EUR/USD', 1.17234, 5, 'Forex major pair'),
        ('GBP/USD', 1.34567, 5, 'Forex major pair'),
        ('USD/JPY', 149.123, 3, 'Forex JPY pair'),
        ('BTC/USDT', 110500.50, 2, 'Crypto high price'),
        ('ETH/USDT', 4050.25, 2, 'Crypto medium price'),
        ('XAU/USD', 4248.60, 2, 'Gold commodity'),
        ('US500', 1.05678, 5, 'Index (detected as forex)'),
    ]

    print("\n" + "="*80)
    print("PRICE PRECISION TEST")
    print("="*80)

    for symbol, price, expected, description in test_cases:
        precision = get_precision_for_symbol(symbol, price)
        formatted = f"{price:.{precision}f}"

        status = "✅" if precision == expected else "❌"
        print(f"\n{status} {symbol:12} | {description}")
        print(f"   Price: {price:.10f}")
        print(f"   Formatted: {formatted}")
        print(f"   Precision: {precision} decimals (expected: {expected})")

    print("\n" + "="*80)
    print("\nEXAMPLE SIGNAL MESSAGES:\n")

    # Forex example
    print("FOREX (EUR/USD):")
    print(f"💰 ENTRÉE: {1.17234:.5f}")
    print(f"🎯 TP1: {1.17834:.5f} (+0.5%)")
    print(f"🛑 SL: {1.16634:.5f} (-0.5%)")

    print("\nCRYPTO (BTC/USDT):")
    print(f"💰 ENTRÉE: {110500.50:.2f}")
    print(f"🎯 TP1: {111605.50:.2f} (+1.0%)")
    print(f"🛑 SL: {109395.50:.2f} (-1.0%)")

    print("\nGOLD (XAU/USD):")
    print(f"💰 ENTRÉE: {4248.60:.2f}")
    print(f"🎯 TP1: {4290.80:.2f} (+1.0%)")
    print(f"🛑 SL: {4206.40:.2f} (-1.0%)")

    print("\n" + "="*80)


if __name__ == "__main__":
    test_precision()
