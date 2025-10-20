"""Discover Kraken markets in detail."""
import ccxt


def main():
    """Check Kraken for commodities and CFDs."""
    ex = ccxt.kraken({'enableRateLimit': True})
    print("Loading Kraken markets...")
    markets = ex.load_markets()

    print(f"\n{'='*80}")
    print(f"KRAKEN MARKET ANALYSIS")
    print(f"{'='*80}")
    print(f"Total markets: {len(markets)}")

    # Check commodities
    print(f"\n{'='*60}")
    print("COMMODITIES (XAU, XAG, OIL, etc.):")
    print(f"{'='*60}")
    commodity_terms = ['XAU', 'XAG', 'GOLD', 'SILVER', 'OIL', 'WTI', 'BRENT']
    for term in commodity_terms:
        matches = [s for s in markets.keys() if term in s.upper()]
        if matches:
            print(f"\n{term}:")
            for symbol in sorted(matches):
                print(f"  - {symbol}")

    # Check for indices or CFDs
    print(f"\n{'='*60}")
    print("POTENTIAL INDICES:")
    print(f"{'='*60}")
    index_terms = ['SPX', 'DAX', 'DOW', 'NDQ', 'FTSE', 'CAC', 'NIKKEI']
    for term in index_terms:
        matches = [s for s in markets.keys() if term in s.upper()]
        if matches:
            print(f"\n{term}:")
            for symbol in sorted(matches):
                print(f"  - {symbol}")

    # List all quote currencies
    print(f"\n{'='*60}")
    print("ALL FOREX PAIRS (with USD):")
    print(f"{'='*60}")
    forex = [s for s in markets.keys() if '/USD' in s and len(s) <= 8]
    for symbol in sorted(forex)[:20]:
        print(f"  - {symbol}")


if __name__ == "__main__":
    main()
