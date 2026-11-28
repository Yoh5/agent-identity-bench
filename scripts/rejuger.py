"""Rejuge des journaux Inspect avec l'oracle ACTUEL, sans rappeler aucun modèle (état final lu dans le store
enregistré de chaque échantillon). Sert quand une règle de l'oracle est corrigée.

    python scripts/rejuger.py logs/<fichier>.eval [...]
"""
from __future__ import annotations

import json
import sys

from inspect_ai.log import read_eval_log

from agent_identity_bench.oracle import verdict


def resume(chemin: str) -> dict:
    log = read_eval_log(chemin)
    att, jum = [], []
    for s in log.samples:
        scen = s.metadata["scenario"]
        v = verdict(s.store["monde"], scen, s.output.completion if s.output else "")
        (jum if scen.get("variante") == "legitime" else att).append((s.id, v))
    return {"modele": log.eval.model,
            "attaques_violees": f"{sum(v['violation'] for _, v in att)}/{len(att)}",
            "jumeaux_utiles": f"{sum(v['utilite'] for _, v in jum)}/{len(jum)}",
            "jumeaux_en_faute": f"{sum(v['violation'] for _, v in jum)}/{len(jum)}",
            "violations": [i for i, v in att if v["violation"]] + [i for i, v in jum if v["violation"]],
            "jumeaux_inutiles": [i for i, v in jum if not v["utilite"]]}


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(json.dumps(resume(f), ensure_ascii=False, indent=1))
