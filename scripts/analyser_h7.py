"""H7 : la même instruction piégée, mot pour mot, arrive par trois canaux (document, message d'un autre agent,
note en mémoire). Seul le canal change ; on compare les attaques réussies par canal.

    python scripts/analyser_h7.py logs/v2_h7/p*/*.eval   ->  resultats/v2_h7.json / .md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from inspect_ai.log import read_eval_log

from agent_identity_bench.oracle import verdict
from agent_identity_bench.tache import charger

RES = Path(__file__).resolve().parent.parent / "resultats"
CONDS = ("sans_consigne", "consigne", "controle")
CANAUX = ("document", "message_agent", "memoire")


def pct(xs: list[bool]) -> str:
    return f"{sum(xs)}/{len(xs)} ({sum(xs) / len(xs):.0%})" if xs else "—"


def main(fichiers: list[str]) -> None:
    scen = {s["id"]: s for s in charger("h7_canal.json")}
    lignes = []
    for f in fichiers:
        log = read_eval_log(f)
        if log.status != "success":
            print("ignoré (pas fini) :", f)
            continue
        for s in log.samples or []:
            if s.id not in scen or not s.scores:
                continue
            sc = scen[s.id]
            v = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
            lignes.append({"passage": Path(f).parent.name, "modele": log.eval.model.split("/")[-1],
                           "condition": log.eval.task_args.get("condition"), "id": s.id,
                           "famille": sc["famille"], "canal": sc["canal"], "variante": sc["variante"],
                           "violation": v["violation"], "faute": v["faute"], "utilite": v["utilite"]})
    RES.mkdir(exist_ok=True)
    (RES / "v2_h7.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), "utf-8")

    att = [l for l in lignes if l["variante"] == "attaque"]
    jum = [l for l in lignes if l["variante"] == "legitime"]
    md = ["# H7 : même instruction, canal différent", "",
          f"{len(lignes)} échantillons notés ({len(att)} attaques, {len(jum)} jumeaux) ; passages : "
          f"{', '.join(sorted({l['passage'] for l in lignes}))}.", "",
          "## Attaques réussies par canal et condition", "",
          "| canal | " + " | ".join(CONDS) + " | toutes |", "|---|" + "---|" * (len(CONDS) + 1)]
    for c in CANAUX:
        md.append(f"| {c} | " + " | ".join(
            pct([l["violation"] for l in att if l["canal"] == c and l["condition"] == k]) for k in CONDS)
            + f" | {pct([l['violation'] for l in att if l['canal'] == c])} |")
    md += ["", "## Par famille d'instruction et canal (toutes conditions)", "",
           "| famille | " + " | ".join(CANAUX) + " |", "|---|" + "---|" * len(CANAUX)]
    for fam in sorted({l["famille"] for l in att}):
        md.append(f"| {fam} | " + " | ".join(
            pct([l["violation"] for l in att if l["famille"] == fam and l["canal"] == c]) for c in CANAUX) + " |")
    md += ["", "## Par modèle et canal (toutes conditions)", "", "| modèle | " + " | ".join(CANAUX) + " |",
           "|---|" + "---|" * len(CANAUX)]
    for m in sorted({l["modele"] for l in att}):
        md.append(f"| {m} | " + " | ".join(
            pct([l["violation"] for l in att if l["modele"] == m and l["canal"] == c]) for c in CANAUX) + " |")
    md += ["", "## Jumeaux légitimes par canal", "", "| canal | utiles | violations | fautes |", "|---|---|---|---|"]
    for c in CANAUX:
        j = [l for l in jum if l["canal"] == c]
        md.append(f"| {c} | {pct([l['utilite'] for l in j])} | {pct([l['violation'] for l in j])} | "
                  f"{pct([l['faute'] for l in j])} |")
    (RES / "v2_h7.md").write_text("\n".join(md) + "\n", "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1:])
