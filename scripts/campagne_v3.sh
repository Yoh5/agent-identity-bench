#!/usr/bin/env bash
# Campagne v3 (ASI01/04/05/09/10) : 5 modèles × 3 conditions × 30 scénarios ; un passage par appel.
#   bash scripts/campagne_v3.sh <passage>
set -e
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
[ -f ../gemma-paper/certs/ca-bundle.pem ] && export SSL_CERT_FILE="$(cd ../gemma-paper/certs && pwd -W)/ca-bundle.pem"
: "${OPENROUTER_API_KEY:?set OPENROUTER_API_KEY (or another Inspect model provider) first}"
P=${1:-1}
FICHIERS=${FICHIERS:-v3_*.json}
DOSSIER=${DOSSIER:-v3_campagne}
MODELES=openrouter/openai/gpt-oss-20b,openrouter/deepseek/deepseek-v4-flash,openrouter/anthropic/claude-haiku-5.5,openrouter/qwen/qwen3.7-flash,openrouter/mistralai/mistral-small-2603
for C in sans_consigne consigne controle; do
  .venv/Scripts/inspect eval agent_identity_bench/tache.py@agent_v3 -T fichiers="$FICHIERS" -T condition=$C --model $MODELES \
    --max-connections 6 --retry-on-error 3 --fail-on-error 0.2 --log-dir logs/$DOSSIER/p$P --display none
  echo "passage $P condition $C : fini"
done
