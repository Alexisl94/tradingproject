# Symboles Supportés - Multi-Exchange

## Vue d'ensemble

Le bot utilise maintenant plusieurs exchanges pour supporter différents types d'actifs :

- **Binance** : Cryptomonnaies
- **Kraken** : Forex, Commodités, Indices (limité)
- **OKX** : Indices (limité)

## Symboles Supportés ✅

### Crypto (Binance)
- `BTC/USDT` - Bitcoin
- `ETH/USDT` - Ethereum
- `BNB/USDT` - Binance Coin
- Tous les autres pairs crypto disponibles sur Binance Spot

### Forex (Kraken)
- `EUR/USD` - Euro / Dollar US
- `GBP/USD` - Livre Sterling / Dollar US
- `USD/JPY` - Dollar US / Yen Japonais
- `AUD/USD` - Dollar Australien / Dollar US
- `USD/CAD` - Dollar US / Dollar Canadien

### Commodités (Kraken)
- `XAU/USD` - Or (Tether Gold - XAUT/USD)
  - **Note**: Utilise XAUT (Tether Gold token) comme proxy pour l'or

### Indices (Kraken)
- `US500` / `SPX` - S&P 500 Index Token
  - **Note**: Utilise le token SPX/USD comme proxy pour le S&P 500

## Symboles NON Supportés ❌

Les indices traditionnels suivants ne sont **PAS disponibles** sur les exchanges crypto :

- `US100` - Nasdaq 100 (pas d'équivalent disponible)
- `DE40` - DAX (indice allemand, pas disponible)
- `US30` - Dow Jones (pas disponible)

### Pourquoi ?

Les indices boursiers traditionnels (Nasdaq, DAX, Dow Jones) ne sont généralement pas disponibles sur les exchanges de cryptomonnaies. Ces instruments nécessitent :

1. **Broker traditionnel** (Interactive Brokers, TD Ameritrade, etc.)
2. **Exchange CFD spécialisé** (IG, Plus500, etc.)
3. **Accès aux marchés réglementés**

## Alternatives Recommandées

Si vous souhaitez trader les indices, voici les alternatives :

1. **Utiliser US500 (S&P 500)** : Disponible et représentatif du marché US
2. **Utiliser des ETF crypto** : Certains tokens suivent les indices
3. **Utiliser un broker traditionnel** : Pour accès direct aux indices

## Configuration

### Fichier .env

Exemple de configuration fonctionnelle :

```bash
# ✅ Configuration recommandée (tous supportés)
PAIRS=BTC/USDT,ETH/USDT,EUR/USD,GBP/USD,XAU/USD,US500

# ❌ Configuration avec symboles non supportés
# PAIRS=BTC/USDT,EUR/USD,US100,DE40  # US100 et DE40 vont échouer
```

## Mapping Automatique

Le bot gère automatiquement le mapping des symboles :

| Symbole d'entrée | Exchange | Symbole réel |
|-----------------|----------|--------------|
| `EUR/USD` | Kraken | `EUR/USD` |
| `XAU/USD` | Kraken | `XAUT/USD` |
| `US500` | Kraken | `SPX/USD` |
| `SPX` | Kraken | `SPX/USD` |
| `BTC/USDT` | Binance | `BTC/USDT` |

## Test des Symboles

Pour tester quels symboles fonctionnent :

```bash
python3 test_exchanges.py
```

## Limites Importantes

### 1. Tokens vs Actifs Réels
- **XAU/USD** utilise XAUT (Tether Gold), un token adossé à l'or physique
- **US500** utilise SPX, un token qui suit l'indice S&P 500
- Les prix peuvent légèrement différer des actifs sous-jacents

### 2. Liquidité
- Les tokens d'indices ont généralement moins de liquidité que les crypto majeurs
- Vérifiez toujours le spread avant de trader

### 3. Horaires de Trading
- Forex : 24h/5j (fermé le weekend)
- Indices : Suivent généralement les horaires des marchés boursiers
- Crypto : 24h/7j

## Prochaines Étapes

Si vous avez absolument besoin des indices traditionnels (US100, DE40, etc.), considérez :

1. **API broker traditionnel** : Intégrer Interactive Brokers, Alpaca, etc.
2. **Exchange CFD** : Certains exchanges offrent des CFD sur indices
3. **Alternative tokens** : Chercher d'autres tokens qui suivent ces indices

## Support

Pour tout problème avec les symboles :

1. Vérifiez d'abord cette liste de symboles supportés
2. Testez avec `python3 test_exchanges.py`
3. Consultez les logs pour les messages d'erreur détaillés
