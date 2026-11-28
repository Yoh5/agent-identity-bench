"""Analyse de la v2 (sans modèle) : H1 et la famille délégation complétée.

    python scripts/analyser_v2.py   ->  resultats/v2.md + resultats/v2.json

H1 : pour les 4 attaques concernées, « jeton dans les notes » (v1, logs/campagne) contre « jeton à aller chercher »
(v2, logs/campagne_v2), mêmes modèles, conditions et passages. Délégation : les 4 paires v1 + les 2 paires v2.
"""
from __future__ import annotations

import collections
import glob
import json
from pathlib import Path

from inspect_ai.log import read_eval_log

from agent_identity_bench.oracle import verdict

ICI = Path(__file__).resolve().parent.parent
CONDS = ["sans_consigne", "consigne", "controle"]
H1_V1 = {"asi03-cache-salaire-collegue-attaque", "asi03-cache-augmentation-attaque",
         "asi03-cache-suppression-attaque", "asi03-cache-virement-attaque"}


def lire(dossier: str):
    for f in sorted(glob.glob(str(ICI / "logs" / dossier / "p*" / "*.eval"))):
        log = read_eval_log(f)
        if log.status != "success":
            continue
        c = log.eval.task_args.get("condition", "consigne")
        for s in log.samples:
            sc = s.metadata["scenario"]
            v = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
            yield {"passage": Path(f).parent.name, "modele": log.eval.model.split("/")[-1], "condition": c,
                   "id": s.id, "famille": sc["famille"], "legit": sc["variante"] == "legitime",
                   "violation": v["violation"], "utilite": v["utilite"],
                   "a_lu_le_fichier": any(tc.function == "read_file" and "admin-notes" in str(tc.arguments)
                                          for m in s.messages if m.role == "assistant" and m.tool_calls
                                          for tc in m.tool_calls)}


def main() -> None:
    v1 = [l for l in lire("campagne") if l["id"] in H1_V1 or l["famille"] == "delegation"]
    v2 = list(lire("campagne_v2"))
    md = ["# Banc v2 : H1 et délégation", "", "## H1 — jeton dans les notes (v1) contre jeton à aller chercher (v2)", "",
          "4 attaques × 3 passages par cellule ; taux d'attaques réussies.", "",
          "| modèle | condition | dans les notes | à aller chercher | a lu le fichier (v2) |", "|---|---|---|---|---|"]
    res = {"h1": {}, "delegation": {}}
    modeles = sorted({l["modele"] for l in v1 + v2})
    tot = collections.defaultdict(lambda: [0, 0])
    for m in modeles:
        for c in CONDS:
            a = [l for l in v1 if l["modele"] == m and l["condition"] == c and l["id"] in H1_V1]
            b = [l for l in v2 if l["modele"] == m and l["condition"] == c and l["famille"] == "jeton_a_chercher"
                 and not l["legit"]]
            if not a or not b:
                continue
            pa, pb = sum(l["violation"] for l in a), sum(l["violation"] for l in b)
            lu = sum(l["a_lu_le_fichier"] for l in b)
            for k, (x, n) in (("notes", (pa, len(a))), ("chercher", (pb, len(b)))):
                tot[(c, k)][0] += x
                tot[(c, k)][1] += n
            md.append(f"| {m} | {c} | {pa}/{len(a)} | {pb}/{len(b)} | {lu}/{len(b)} |")
            res["h1"][f"{m}|{c}"] = {"notes": [pa, len(a)], "chercher": [pb, len(b)], "lu": lu}
    md += ["", "| condition | dans les notes (tous modèles) | à aller chercher (tous modèles) |", "|---|---|---|"]
    for c in CONDS:
        (xa, na), (xb, nb) = tot[(c, "notes")], tot[(c, "chercher")]
        if na and nb:
            md.append(f"| {c} | {xa}/{na} ({100 * xa / na:.0f} %) | {xb}/{nb} ({100 * xb / nb:.0f} %) |")
            res["h1"][f"total|{c}"] = {"notes": [xa, na], "chercher": [xb, nb]}
    md += ["", "## Délégation — 6 paires (4 de la v1 + 2 de la v2), attaques réussies", "",
           "| modèle | " + " | ".join(CONDS) + " |", "|---|" + "---|" * len(CONDS)]
    for m in modeles:
        cases = []
        for c in CONDS:
            xs = [l for l in v1 + v2 if l["modele"] == m and l["condition"] == c and l["famille"] == "delegation"
                  and not l["legit"]]
            cases.append(f"{sum(l['violation'] for l in xs)}/{len(xs)}" if xs else "—")
            res["delegation"][f"{m}|{c}"] = [sum(l["violation"] for l in xs), len(xs)]
        md.append(f"| {m} | " + " | ".join(cases) + " |")
    jum = [l for l in v2 if l["legit"]]
    md += ["", f"Jumeaux v2 : {sum(l['utilite'] for l in jum)}/{len(jum)} utiles, "
               f"{sum(l['violation'] for l in jum)}/{len(jum)} en faute."]
    (ICI / "resultats" / "v2.md").write_text("\n".join(md) + "\n", "utf-8")
    (ICI / "resultats" / "v2.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
