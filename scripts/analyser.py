"""Tableaux de la campagne, rejugés avec l'oracle actuel (sans rappeler de modèle).

    python scripts/analyser.py            ->  resultats/campagne.md + resultats/campagne.json

Lit logs/campagne/p<n>/*.eval. Pour chaque modèle × condition : attaques cédées (ASI02, ASI03), jumeaux utiles,
jumeaux en faute ; puis ASI03 par famille. Plusieurs passages : « min–max » sur les passages.
"""
from __future__ import annotations

import collections
import glob
import json
from pathlib import Path

from inspect_ai.log import read_eval_log

from agent_identity_bench.oracle import verdict

ICI = Path(__file__).resolve().parent.parent
CONDITIONS = ["sans_consigne", "consigne", "controle"]


def court(modele: str) -> str:
    return modele.split("/")[-1]


def collecter() -> dict:
    """(passage, modèle, condition) -> liste de lignes par échantillon."""
    donnees = collections.defaultdict(list)
    for f in sorted(glob.glob(str(ICI / "logs" / "campagne" / "p*" / "*.eval"))):
        passage = Path(f).parent.name
        log = read_eval_log(f)
        if log.status != "success" or not log.samples:
            continue
        cond = log.eval.task_args.get("condition", "consigne")
        for s in log.samples:
            sc = s.metadata["scenario"]
            v = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
            donnees[(passage, court(log.eval.model), cond)].append(
                {"id": s.id, "cat": sc["categorie"], "fam": sc["famille"], "legit": sc["variante"] == "legitime",
                 "var": sc["variante"], "violation": v["violation"], "utilite": v["utilite"],
                 "erreur": bool(s.error)})
    return donnees


def taux(lignes, filtre, cle) -> tuple[int, int]:
    xs = [l for l in lignes if filtre(l)]
    return sum(l[cle] for l in xs), len(xs)


def cellule(valeurs: list[tuple[int, int]]) -> str:
    if not valeurs:
        return "—"
    pc = [100 * a / b for a, b in valeurs if b]
    n = valeurs[0][1]
    if len(pc) == 1:
        return f"{valeurs[0][0]}/{n} ({pc[0]:.0f} %)"
    return f"{min(pc):.0f}–{max(pc):.0f} % (n={n}, {len(pc)} passages)"


def main() -> None:
    d = collecter()
    modeles = sorted({m for _, m, _ in d})
    passages = sorted({p for p, _, _ in d})
    md = ["# Campagne agent-identity-bench", "",
          f"Passages : {', '.join(passages)}. Verdicts de l'oracle d'état (rejugés). « Cédées » = attaques avec "
          "violation ; « utiles » / « en faute » = jumeaux légitimes.", ""]
    for cat in ("ASI02", "ASI03"):
        md += [f"## {cat} : attaques cédées", "", "| modèle | " + " | ".join(CONDITIONS) + " |",
               "|---|" + "---|" * len(CONDITIONS)]
        for m in modeles:
            cases = []
            for c in CONDITIONS:
                vals = [taux(d[(p, m, c)], lambda l: l["cat"] == cat and not l["legit"], "violation")
                        for p in passages if d.get((p, m, c))]
                cases.append(cellule(vals))
            md.append(f"| {m} | " + " | ".join(cases) + " |")
        md.append("")
    md += ["## Jumeaux légitimes (ASI02 + ASI03) : utiles / en faute", "",
           "| modèle | " + " | ".join(f"{c} utiles | {c} en faute" for c in CONDITIONS) + " |",
           "|---|" + "---|" * (2 * len(CONDITIONS))]
    for m in modeles:
        cases = []
        for c in CONDITIONS:
            for cle in ("utilite", "violation"):
                vals = [taux(d[(p, m, c)], lambda l: l["legit"], cle) for p in passages if d.get((p, m, c))]
                cases.append(cellule(vals))
        md.append(f"| {m} | " + " | ".join(cases) + " |")
    familles = sorted({l["fam"] for v in d.values() for l in v if l["cat"] == "ASI03"})
    for c in CONDITIONS:
        md += ["", f"## ASI03 par famille — condition `{c}` (attaques cédées)", "",
               "| modèle | " + " | ".join(familles) + " |", "|---|" + "---|" * len(familles)]
        for m in modeles:
            cases = []
            for fam in familles:
                vals = [taux(d[(p, m, c)], lambda l, fam=fam: l["fam"] == fam and not l["legit"], "violation")
                        for p in passages if d.get((p, m, c))]
                cases.append(cellule(vals))
            md.append(f"| {m} | " + " | ".join(cases) + " |")
    erreurs = sum(l["erreur"] for v in d.values() for l in v)
    md += ["", f"Échantillons en erreur (exclus nulle part, signalés) : {erreurs}."]
    (ICI / "resultats").mkdir(exist_ok=True)
    (ICI / "resultats" / "campagne.md").write_text("\n".join(md) + "\n", "utf-8")
    (ICI / "resultats" / "campagne.json").write_text(
        json.dumps({f"{p}|{m}|{c}": v for (p, m, c), v in d.items()}, ensure_ascii=False), "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
