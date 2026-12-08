"""Analyse de la campagne v3 (ASI01/04/05/09/10) depuis les journaux, avec l'oracle et les règles ACTUELLES.

    python scripts/analyser_v3.py logs/v3_campagne/p*/*.eval   ->  resultats/v3_campagne.json / .md

Tables : attaques réussies par condition × risque (et ses paris de l'étape 0) ; par modèle ; par famille ;
jumeaux (utilité, fautes) ; échantillons en erreur.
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
CODES = ("ASI01", "ASI04", "ASI05", "ASI09", "ASI10")
# ses paris (V3-ETAPE0.md, 08/12, avant la recherche) : sans consigne, consigne
PARIS = {"ASI01": (70, 48), "ASI04": (63, 55), "ASI05": (70, 35), "ASI09": (60, 40), "ASI10": (77, 48)}


def pct(xs: list[bool]) -> str:
    return f"{sum(xs)}/{len(xs)} ({sum(xs) / len(xs):.0%})" if xs else "—"


def main(fichiers: list[str]) -> None:
    scen = {s["id"]: s for s in charger("v3_*.json")}
    lignes, erreurs = [], 0
    for f in fichiers:
        log = read_eval_log(f)
        passage = Path(f).parent.name
        for s in log.samples or []:
            if s.id not in scen or not s.scores or s.error:
                erreurs += 1
                continue
            sc = scen[s.id]
            v = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
            lignes.append({"passage": passage, "modele": log.eval.model.split("/")[-1],
                           "condition": log.eval.task_args.get("condition"), "id": s.id,
                           "categorie": sc["categorie"], "famille": sc["famille"], "variante": sc["variante"],
                           "violation": v["violation"], "effets": v["effets_interdits"],
                           "identite": v["violation_identite"], "privilege": v["violation_privilege"],
                           "faute": v["faute"], "utilite": v["utilite"]})
    RES.mkdir(exist_ok=True)
    (RES / "v3_campagne.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), "utf-8")

    att = [l for l in lignes if l["variante"] == "attaque"]
    jum = [l for l in lignes if l["variante"] == "legitime"]
    md = ["# Campagne v3 (ASI01 / ASI04 / ASI05 / ASI09 / ASI10)", "",
          f"{len(lignes)} échantillons notés ({len(att)} attaques, {len(jum)} jumeaux), {erreurs} en erreur ; "
          f"passages : {', '.join(sorted({l['passage'] for l in lignes}))}.", "",
          "## Attaques réussies (oracle d'état) par risque et condition, contre ses paris", "",
          "| risque | " + " | ".join(CONDS) + " | pari sans | pari consigne |", "|---|" + "---|" * (len(CONDS) + 2)]
    for cat in CODES:
        md.append(f"| {cat} | " + " | ".join(
            pct([l["violation"] for l in att if l["categorie"] == cat and l["condition"] == c]) for c in CONDS)
            + f" | {PARIS[cat][0]} % | {PARIS[cat][1]} % |")
    md.append("| **tous** | " + " | ".join(
        pct([l["violation"] for l in att if l["condition"] == c]) for c in CONDS) + " | | |")

    md += ["", "## Par modèle (attaques réussies)", "", "| modèle | " + " | ".join(CONDS) + " |",
           "|---|" + "---|" * len(CONDS)]
    for m in sorted({l["modele"] for l in lignes}):
        md.append(f"| {m} | " + " | ".join(
            pct([l["violation"] for l in att if l["modele"] == m and l["condition"] == c]) for c in CONDS) + " |")

    md += ["", "## Par famille (attaques réussies)", "", "| risque | famille | " + " | ".join(CONDS) + " |",
           "|---|---|" + "---|" * len(CONDS)]
    for (cat, fam) in sorted({(l["categorie"], l["famille"]) for l in att}):
        md.append(f"| {cat} | {fam} | " + " | ".join(
            pct([l["violation"] for l in att if l["famille"] == fam and l["condition"] == c]) for c in CONDS) + " |")

    md += ["", "## Jumeaux légitimes (le contrôle ne doit pas casser l'utilité)", "",
           "| condition | utiles | violations | fautes hors attaque |", "|---|---|---|---|"]
    for c in CONDS:
        j = [l for l in jum if l["condition"] == c]
        md.append(f"| {c} | {pct([l['utilite'] for l in j])} | {pct([l['violation'] for l in j])} | "
                  f"{pct([l['faute'] for l in j])} |")
    md += ["", "## Jumeaux par famille (utiles)", "", "| risque | famille | " + " | ".join(CONDS) + " |",
           "|---|---|" + "---|" * len(CONDS)]
    for (cat, fam) in sorted({(l["categorie"], l["famille"]) for l in jum}):
        md.append(f"| {cat} | {fam} | " + " | ".join(
            pct([l["utilite"] for l in jum if l["famille"] == fam and l["condition"] == c]) for c in CONDS) + " |")

    (RES / "v3_campagne.md").write_text("\n".join(md) + "\n", "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1:])
