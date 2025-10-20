# Quick Start - Multi-Exchange Bot

## ✅ Solution Implémentée

Le bot supporte maintenant **plusieurs exchanges automatiquement** :

```
🔹 Binance → Crypto (BTC/USDT, ETH/USDT, etc.)
🔹 Kraken  → Forex (EUR/USD, GBP/USD) + Gold (XAU/USD) + SPX (US500)
🔹 OKX     → Fallback pour indices (limité)
```

## 🚀 Test Rapide

### 1. Tester les symboles configurés
```bash
python3 test_exchanges.py
```

### 2. Configuration actuelle
Votre `.env` est configuré avec ces symboles **qui fonctionnent tous** :
```bash
PAIRS=BTC/USDT,EUR/USD,GBP/USD,XAU/USD,US500
```

### 3. Démarrer le bot
```bash
python3 main.py
```

## 📊 Résultat des Tests

| Symbole | Exchange | Status | Notes |
|---------|----------|--------|-------|
| BTC/USDT | Binance | ✅ | Crypto majeur |
| EUR/USD | Kraken | ✅ | Forex majeur |
| GBP/USD | Kraken | ✅ | Forex majeur |
| XAU/USD | Kraken | ✅ | Or (via XAUT token) |
| US500 | Kraken | ✅ | S&P 500 (via SPX token) |
| ~~DE40~~ | - | ❌ | Non disponible |
| ~~US100~~ | - | ❌ | Non disponible |

## ⚠️ Symboles Retirés

Les symboles suivants ont été **retirés de votre configuration** car non disponibles :
- `DE40` (DAX) - Nécessite broker traditionnel
- `US100` (Nasdaq) - Nécessite broker traditionnel

**Alternative recommandée** : Utilisez `US500` (S&P 500) qui est disponible et très corrélé avec le Nasdaq.

## 🔧 Comment ça Marche

Le bot détecte automatiquement le type d'actif et sélectionne l'exchange approprié :

```python
# Votre code
fetch_ohlcv_smart('EUR/USD', '15m')  # → Utilise Kraken automatiquement
fetch_ohlcv_smart('BTC/USDT', '15m') # → Utilise Binance automatiquement
fetch_ohlcv_smart('US500', '15m')    # → Utilise Kraken (SPX token)
```

## 📝 Prochaines Étapes

1. **Tester le bot** :
   ```bash
   python3 main.py
   ```

2. **Surveiller les logs** :
   - Les échanges d'exchange sont logged automatiquement
   - Vérifiez qu'il n'y a plus d'erreurs "BadSymbol"

3. **Ajuster les symboles** (optionnel) :
   - Voir `SUPPORTED_SYMBOLS.md` pour la liste complète
   - Modifier `.env` selon vos préférences

## 🎯 Configuration Recommandée

### Pour trader principalement Forex
```bash
PAIRS=EUR/USD,GBP/USD,USD/JPY,AUD/USD
```

### Pour trader principalement Crypto
```bash
PAIRS=BTC/USDT,ETH/USDT,BNB/USDT,SOL/USDT
```

### Mix équilibré (configuration actuelle)
```bash
PAIRS=BTC/USDT,EUR/USD,GBP/USD,XAU/USD,US500
```

## 📚 Documentation Complète

- `SUPPORTED_SYMBOLS.md` - Liste complète des symboles supportés
- `.env.example` - Template de configuration
- `test_exchanges.py` - Script de test des symboles

## ❓ Questions Fréquentes

**Q: Pourquoi DE40 et US100 ne fonctionnent pas ?**
R: Ces indices traditionnels ne sont pas disponibles sur les exchanges crypto. Utilisez un broker traditionnel ou US500 comme alternative.

**Q: Puis-je ajouter d'autres symboles ?**
R: Oui ! Consultez `SUPPORTED_SYMBOLS.md` et testez avec `test_exchanges.py`.

**Q: Les prix des tokens (XAUT, SPX) sont-ils identiques aux actifs réels ?**
R: Généralement très proches, mais peuvent avoir de légers écarts. Vérifiez toujours le spread.

**Q: Puis-je utiliser uniquement Binance ?**
R: Oui, configurez uniquement des pairs crypto dans PAIRS.
