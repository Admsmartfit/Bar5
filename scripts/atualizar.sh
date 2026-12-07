#!/usr/bin/env bash
# Atualiza o sistema com um comando: backup antes, atualização dos módulos e volta automática se falhar.
#
#   ./scripts/atualizar.sh                -> atualiza os módulos boteco_* (código já copiado/git pull)
#   ./scripts/atualizar.sh --git          -> faz git pull antes
#   ./scripts/atualizar.sh --imagem       -> também reconstrói sobre a odoo:18 mais nova (correções do Odoo)
#
# Faça fora do horário de funcionamento: o sistema fica fora do ar por alguns minutos.
set -Eeuo pipefail
# Nunca parar calado: mostra a linha e o comando que falhou
trap 'echo "ERRO: a atualização parou na linha $LINENO ($BASH_COMMAND). Nada foi atualizado." >&2' ERR
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
set -a; # shellcheck disable=SC1091
source .env; set +a
DB="${BOTECO_DB:-boteco}"
MODULOS="boteco_base,boteco_cardapio,boteco_pos,boteco_kds,boteco_autoatendimento,boteco_estoque,boteco_cozinha_central,boteco_b2b,boteco_painel,boteco_fiscal_export,boteco_fidelidade,boteco_reservas,boteco_conciliacao,boteco_cotacoes,boteco_checklists,boteco_escala"

GIT=(git -c "safe.directory=$(pwd)")
# Versão de antes: se a atualização falhar, o código volta junto com o banco
VERSAO_ANTES="$("${GIT[@]}" rev-parse HEAD 2>/dev/null || true)"
PUXAR_BASE=""
for arg in "$@"; do
  case "$arg" in
    --git) "${GIT[@]}" pull --ff-only ;;
    --imagem) PUXAR_BASE="--pull" ;;
  esac
done
echo "    versão: ${VERSAO_ANTES:0:7} -> $("${GIT[@]}" rev-parse --short HEAD 2>/dev/null || echo '?')"
# Imagem própria (docker/odoo/Dockerfile): rápida quando nada mudou (usa o cache)
docker compose build $PUXAR_BASE -q odoo

echo "==> 1/4 Backup antes de atualizar"
docker compose exec -T backup bash /usr/local/bin/backup-loop.sh --uma-vez
# A pasta de verdade é a que está montada no contêiner de backup (pode ser diferente do BACKUP_DIR do .env,
# se o .env mudou depois que o contêiner foi criado)
PASTA_BACKUP="$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/backups"}}{{.Source}}{{end}}{{end}}'   "$(docker compose ps -q backup)" 2>/dev/null || true)"
PASTA_BACKUP="${PASTA_BACKUP:-${BACKUP_DIR:-./backups}}"
DUMP="$(ls -1t "$PASTA_BACKUP"/boteco-*.dump 2>/dev/null | head -1 || true)"
if [[ -z "$DUMP" ]]; then
  echo "ERRO: o backup não apareceu em $PASTA_BACKUP. Por segurança, nada foi atualizado." >&2
  exit 1
fi
echo "    guardado: $DUMP"

echo "==> 2/4 Parando o Odoo"
docker compose stop odoo

echo "==> 3/4 Atualizando módulos (módulo novo é instalado)"
LOG="$(mktemp)"
if docker compose run --rm -T odoo odoo -c /etc/odoo/odoo.conf -d "$DB" --workers=0 -i "$MODULOS" -u "$MODULOS" \
     --stop-after-init --logfile= > "$LOG" 2>&1 && ! grep -qE " (ERROR|CRITICAL) " "$LOG"; then
  echo "==> 4/4 Subindo de novo"
  docker compose up -d odoo
  echo "Atualizado com sucesso."
else
  echo "FALHOU. Trecho do log:"
  grep -E " (ERROR|CRITICAL) " -A15 "$LOG" | tail -40
  if [[ -n "$VERSAO_ANTES" && "$("${GIT[@]}" rev-parse HEAD)" != "$VERSAO_ANTES" ]]; then
    echo "==> Voltando o código para a versão ${VERSAO_ANTES:0:7}"
    "${GIT[@]}" reset --hard "$VERSAO_ANTES"
    docker compose build -q odoo
  fi
  echo "==> Voltando o backup de antes (volta automática)"
  yes RESTAURAR | bash scripts/restaurar.sh "$DUMP"
  echo "Sistema voltou para como estava antes. Log completo: $LOG"
  exit 1
fi
