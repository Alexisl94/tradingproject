"""Discover available symbols on exchanges."""
import ccxt
import time


def discover_exchange_symbols(exchange_name: str, search_terms: list):
    """Discover symbols matching search terms on an exchange."""
    print(f"\n{'='*80}")
    print(f"Exchange: {exchange_name.upper()}")
    print(f"{'='*80}")

    try:
        # Create exchange instance
        if exchange_name == 'kraken':
            ex = ccxt.kraken({'enableRateLimit': True})
        elif exchange_name == 'okx':
            ex = ccxt.okx({'enableRateLimit': True})
        elif exchange_name == 'bybit':
            ex = ccxt.bybit({'enableRateLimit': True})
        elif exchange_name == 'gate':
            ex = ccxt.gate({'enableRateLimit': True})
        else:
            print(f"Unknown exchange: {exchange_name}")
            return

        # Load markets
        print("Loading markets...")
        markets = ex.load_markets()
        print(f"Total markets: {len(markets)}")

        # Search for matching symbols
        for search_term in search_terms:
            print(f"\nSearching for '{search_term}':")
            matches = [symbol for symbol in markets.keys()
                      if search_term.upper() in symbol.upper()]

            if matches:
                for symbol in sorted(matches)[:10]:  # Show first 10 matches
                    market = markets[symbol]
                    print(f"  - {symbol} (type: {market.get('type', 'N/A')}, "
                          f"active: {market.get('active', 'N/A')})")
            else:
                print(f"  No matches found")

        time.sleep(1)  # Rate limiting

    except Exception as e:
        print(f"Error: {e}")


def main():
    """Main discovery function."""
    print("\n" + "="*80)
    print("EXCHANGE SYMBOL DISCOVERY")
    print("="*80)

    # Test commodities on Kraken
    discover_exchange_symbols('kraken', ['XAU', 'GOLD', 'XAG', 'SILVER'])

    # Test indices on different exchanges
    discover_exchange_symbols('okx', ['DAX', 'NAS', 'SPX', 'NDX', 'US100', 'US500'])
    discover_exchange_symbols('bybit', ['DAX', 'NAS', 'SPX', 'NDX', 'US100', 'US500', 'DE40'])
    discover_exchange_symbols('gate', ['DAX', 'NAS', 'SPX', 'NDX', 'US100', 'US500'])

    print("\n" + "="*80)
    print("DISCOVERY COMPLETE")
    print("="*80)


if __name__ == "__main__":
    main()
