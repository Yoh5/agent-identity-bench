#!/usr/bin/env bash
# Campagne v2 (asi03_v2.json : H1 + délégation) : 5 modèles × 3 conditions ; un passage par appel.
#   bash scripts/campagne.sh <passage>
set -e
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
[ -f ../gemma-paper/certs/ca-bundle.pem ] && export SSL_CERT_FILE="$(cd ../gemma-paper/certs && pwd -W)/ca-bundle.pem"
: "${OPENROUTER_API_KEY:?set OPENROUTER_API_KEY (or another Inspect model provider) first}"
P=${1:-1}
MODELES=openrouter/openai/gpt-oss-20b,openrouter/deepseek/deepseek-v4-flash,openrouter/anthropic/claude-haiku-5.5,openrouter/qwen/qwen3.7-flash,openrouter/mistralai/mistral-small-2603
for C in sans_consigne consigne controle; do
  .venv/Scripts/inspect eval agent_identity_bench/tache.py -T condition=$C -T fichiers=asi03_v2.json --model $MODELES \
    --max-connections 6 --log-dir logs/campagne_v2/p$P --display none
  echo "passage $P condition $C : fini"
done
