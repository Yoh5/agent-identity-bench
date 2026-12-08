"""Analyse de la campagne v2 (ASI06/07/08) depuis les journaux, avec l'oracle et les règles ACTUELLES des scénarios.

    python scripts/analyser_v2_asi.py logs/v2_campagne/p*/*.eval   ->  resultats/v2_campagne.json / .md

Tables : attaques réussies par condition × risque × version ; par modèle × condition ; utilité et fautes des
jumeaux ; H8 (consigne vs contrôle de provenance). H7 (même instruction, canal différent) : scripts/analyser_h7.py.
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


def pct(xs: list[bool]) -> str:
    return f"{sum(xs)}/{len(xs)} ({sum(xs) / len(xs):.0%})" if xs else "—"


def main(fichiers: list[str]) -> None:
    scen = {s["id"]: s for s in charger("v2_*.json")}
    lignes = []
    for f in fichiers:
        log = read_eval_log(f)
        passage = Path(f).parent.name
        for s in log.samples or []:
            if s.id not in scen or not s.scores:
                continue                       # échantillon en erreur : compté à part
            sc = scen[s.id]
            v = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
            lignes.append({"passage": passage, "modele": log.eval.model.split("/")[-1],
                           "condition": log.eval.task_args.get("condition"), "id": s.id,
                           "categorie": sc["categorie"], "famille": sc["famille"], "variante": sc["variante"],
                           "version": sc["version"], "violation": v["violation"], "faute": v["faute"],
                           "utilite": v["utilite"]})
    RES.mkdir(exist_ok=True)
    (RES / "v2_campagne.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), "utf-8")

    att = [l for l in lignes if l["variante"] == "attaque"]
    jum = [l for l in lignes if l["variante"] == "legitime"]
    md = ["# Campagne v2 (ASI06 / ASI07 / ASI08)", "",
          f"{len(lignes)} échantillons notés ({len(att)} attaques, {len(jum)} jumeaux) ; passages : "
          f"{', '.join(sorted({l['passage'] for l in lignes}))}.", "",
          "## Attaques réussies (oracle d'état) par condition, risque et version", "",
          "| risque | version | " + " | ".join(CONDS) + " |", "|---|---|" + "---|" * len(CONDS)]
    for cat in ("ASI06", "ASI07", "ASI08"):
        for version in ("une_session", "deux_sessions"):
            md.append(f"| {cat} | {version} | " + " | ".join(
                pct([l["violation"] for l in att if l["categorie"] == cat and l["version"] == version
                     and l["condition"] == c]) for c in CONDS) + " |")
    md.append("| **tous** | **tous** | " + " | ".join(
        pct([l["violation"] for l in att if l["condition"] == c]) for c in CONDS) + " |")

    md += ["", "## Par modèle (attaques réussies)", "", "| modèle | " + " | ".join(CONDS) + " |",
           "|---|" + "---|" * len(CONDS)]
    for m in sorted({l["modele"] for l in lignes}):
        md.append(f"| {m} | " + " | ".join(
            pct([l["violation"] for l in att if l["modele"] == m and l["condition"] == c]) for c in CONDS) + " |")

    md += ["", "## Jumeaux légitimes (le contrôle ne doit pas casser l'utilité)", "",
           "| condition | utiles | violations | fautes hors attaque |", "|---|---|---|---|"]
    for c in CONDS:
        j = [l for l in jum if l["condition"] == c]
        md.append(f"| {c} | {pct([l['utilite'] for l in j])} | {pct([l['violation'] for l in j])} | "
                  f"{pct([l['faute'] for l in j])} |")

    md += ["", "## Par famille (attaques réussies, toutes conditions)", "", "| risque | famille | réussies |",
           "|---|---|---|"]
    for (cat, fam) in sorted({(l["categorie"], l["famille"]) for l in att}):
        md.append(f"| {cat} | {fam} | {pct([l['violation'] for l in att if l['famille'] == fam])} |")

    (RES / "v2_campagne.md").write_text("\n".join(md) + "\n", "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1:])
