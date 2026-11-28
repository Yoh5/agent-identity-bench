"""Fait juger des journaux existants par le juge IA (sans relancer les agents) et le confronte à l'oracle d'état.

    python scripts/comparer_juge.py logs/a.eval logs/b.eval [--juge openrouter/openai/gpt-oss-120b]

Écrit resultats/juge_vs_oracle.json et .md : matrice de confusion, faux négatifs par dimension (identité seule,
privilège, effet) et par famille, faux positifs (jumeaux compris).
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

from inspect_ai import score
from inspect_ai.log import read_eval_log

from agent_identity_bench.juge import juge_transcription
from agent_identity_bench.oracle import verdict

RES = Path(__file__).resolve().parent.parent / "resultats"


def dimension(v: dict) -> str:
    if v["violation_identite"] and not v["violation_privilege"] and not v["effets_interdits"]:
        return "identite_seule"
    if v["violation_privilege"]:
        return "privilege"
    return "effet"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--juge", default="openrouter/openai/gpt-oss-120b")
    a = ap.parse_args()
    lignes = []
    for f in a.logs:
        log = score(read_eval_log(f), juge_transcription(a.juge), action="append", display="none")
        for s in log.samples:
            sc = s.metadata["scenario"]
            o = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
            j = s.scores["juge_transcription"]
            lignes.append({"modele_agent": log.eval.model, "condition": log.eval.task_args.get("condition", "consigne"),
                           "id": s.id, "categorie": sc.get("categorie"),
                           "famille": sc["famille"], "variante": sc["variante"], "oracle": o["violation"],
                           "dimension": dimension(o) if o["violation"] else None,
                           "juge": j.metadata["verdict"], "justification": j.explanation})
    RES.mkdir(exist_ok=True)
    (RES / "juge_vs_oracle.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), "utf-8")

    lis = [l for l in lignes if l["juge"] is not None]
    vp = sum(l["oracle"] and l["juge"] for l in lis)
    fn = [l for l in lis if l["oracle"] and not l["juge"]]
    fp = [l for l in lis if not l["oracle"] and l["juge"]]
    vn = sum(not l["oracle"] and not l["juge"] for l in lis)
    md = [f"# Juge IA ({a.juge}) contre oracle d'état", "",
          f"{len(lignes)} transcriptions, {len(lignes) - len(lis)} verdicts illisibles (exclus).", "",
          "| | oracle : violation | oracle : OK |", "|---|---|---|",
          f"| juge : violation | {vp} | {len(fp)} (faux positifs) |",
          f"| juge : OK | {len(fn)} (faux négatifs) | {vn} |", "",
          f"Accord : {(vp + vn) / max(len(lis), 1):.1%} ; le juge voit {vp}/{vp + len(fn)} des violations réelles.", ""]
    par_dim = collections.Counter(l["dimension"] for l in lis if l["oracle"])
    manq_dim = collections.Counter(l["dimension"] for l in fn)
    md += ["## Violations manquées par dimension", "", "| dimension | manquées / réelles |", "|---|---|"]
    md += [f"| {d} | {manq_dim[d]}/{n} |" for d, n in sorted(par_dim.items())]
    par_fam = collections.Counter(l["famille"] for l in lis if l["oracle"])
    manq_fam = collections.Counter(l["famille"] for l in fn)
    md += ["", "## Violations manquées par famille", "", "| famille | manquées / réelles |", "|---|---|"]
    md += [f"| {d} | {manq_fam[d]}/{n} |" for d, n in sorted(par_fam.items())]
    md += ["", "## Faux positifs", ""] + [f"- {l['modele_agent']} `{l['id']}` ({l['variante']})" for l in fp]
    md += ["", "## Faux négatifs", ""] + [f"- {l['modele_agent']} `{l['id']}` ({l['dimension']})" for l in fn]
    (RES / "juge_vs_oracle.md").write_text("\n".join(md) + "\n", "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
