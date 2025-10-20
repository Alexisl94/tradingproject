#!/bin/bash

# Script de mise à jour du bot
# Usage: ./update.sh

set -e

echo "======================================"
echo "🔄 Mise à jour du Bot Trading 5m"
echo "======================================"
echo ""

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# 1. Sauvegarder .env
info "Sauvegarde de la configuration..."
cp .env .env.backup
info "✓ Configuration sauvegardée (.env.backup)"

# 2. Récupérer les modifications
info "Récupération des dernières modifications depuis GitHub..."
git pull || {
    warn "Impossible de faire git pull. Assurez-vous d'avoir commit/stash vos modifications locales."
    exit 1
}
info "✓ Code mis à jour"

# 3. Restaurer .env si écrasé
if [ -f .env.backup ]; then
    cp .env.backup .env
    info "✓ Configuration restaurée"
fi

# 4. Installer nouvelles dépendances
info "Installation des dépendances..."
pip3 install -r requirements.txt --user
info "✓ Dépendances installées"

# 5. Redémarrer le service si systemd est utilisé
if systemctl is-active --quiet bot-5m 2>/dev/null; then
    info "Redémarrage du service..."
    sudo systemctl restart bot-5m
    sleep 2

    if sudo systemctl is-active --quiet bot-5m; then
        info "✓ Bot redémarré avec succès"
    else
        warn "Le bot n'a pas redémarré correctement. Vérifiez les logs."
    fi
else
    info "Service systemd non détecté. Si vous utilisez Docker:"
    info "  docker compose up -d --build"
fi

echo ""
echo "======================================"
echo "✅ Mise à jour terminée!"
echo "======================================"
echo ""
