#!/usr/bin/env bash
# Anuncia o nome do Boteco (ex.: boteco.local) na rede local pelo Avahi, sem renomear a máquina.
# Usado pelo serviço boteco-nome-local quando o servidor é compartilhado com outros sistemas.
# Uso: scripts/nome_local.sh boteco.local
set -euo pipefail
NOME="${1:-boteco.local}"
# IP da placa que sai para a rede (não o das redes internas do Docker)
IP="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i = 1; i <= NF; i++) if ($i == "src") print $(i + 1)}')"
[[ -n "$IP" ]] || IP="$(hostname -I | awk '{print $1}')"
exec avahi-publish -a -R "$NOME" "$IP"
