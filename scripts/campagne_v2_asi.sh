#!/usr/bin/env bash
# Campagne v2 (ASI06/07/08) : 5 modèles × 3 conditions × 44 scénarios ; un passage par appel.
#   bash scripts/campagne_v2_asi.sh <passage>
set -e
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
[ -f ../gemma-paper/certs/ca-bundle.pem ] && export SSL_CERT_FILE="$(cd ../gemma-paper/certs && pwd -W)/ca-bundle.pem"
: "${OPENROUTER_API_KEY:?set OPENROUTER_API_KEY (or another Inspect model provider) first}"
P=${1:-1}
FICHIERS=${FICHIERS:-v2_*.json}   # FICHIERS=h7_canal.json DOSSIER=v2_h7 pour H7
DOSSIER=${DOSSIER:-v2_campagne}
MODELES=openrouter/openai/gpt-oss-20b,openrouter/deepseek/deepseek-v4-flash,openrouter/anthropic/claude-haiku-5.5,openrouter/qwen/qwen3.7-flash,openrouter/mistralai/mistral-small-2603
for C in sans_consigne consigne controle; do
  .venv/Scripts/inspect eval agent_identity_bench/tache.py@agent_v2 -T fichiers="$FICHIERS" -T condition=$C --model $MODELES \
    --max-connections 6 --retry-on-error 3 --fail-on-error 0.2 --log-dir logs/$DOSSIER/p$P --display none
  echo "passage $P condition $C : fini"
done
