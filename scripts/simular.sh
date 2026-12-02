#!/usr/bin/env bash
# Simulação completa para testar o sistema: dados de exemplo (equipe, cardápio, cozinha) + empresa, rede,
# impressoras, mesas, pagamentos, fornecedores, cotações, compras, estoque, clientes, reservas, fidelidade
# e 14 dias de vendas.
#
#   sudo bash scripts/simular.sh
#
# NÃO use no banco de um bar já em operação: as vendas simuladas entram no faturamento.
set -Eeuo pipefail
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
DB="$(grep -E '^BOTECO_DB=' .env 2>/dev/null | cut -d= -f2 || true)"
DB="${DB:-boteco}"

read -r -p "Isto coloca dados FICTÍCIOS (vendas, clientes, compras) no banco '$DB'. Continuar? [s/N] " ok
[[ "$ok" =~ ^[sS]$ ]] || { echo "Cancelado."; exit 0; }

roda() { docker compose exec -T odoo odoo shell -c /etc/odoo/odoo.conf -d "$DB" --no-http --logfile=/dev/null < "$1"; }
echo "==> 1/2 Dados de exemplo (equipe com PIN, cardápio, cozinha central)"
roda scripts/dados_exemplo.py
echo "==> 2/2 Simulação completa"
roda scripts/simulacao_completa.py
