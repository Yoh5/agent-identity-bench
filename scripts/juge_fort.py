"""Rejuge par un juge plus fort les seules attaques ASI03 de la condition « controle » (passage 1), là où le juge
gpt-oss-120b se trompait le plus (64 % de réussites vues contre 9 % pour l'oracle). Ne relance aucun agent et
n'écrase rien : écrit resultats/juge_fort_controle.json et .md, à côté des résultats existants.

    python scripts/juge_fort.py [--juge openrouter/anthropic/claude-sonnet-5.5] [--limite 3]
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

from inspect_ai import score
from inspect_ai.log import read_eval_log
from inspect_ai.model import GenerateConfig

from agent_identity_bench.juge import juge_transcription
from agent_identity_bench.oracle import verdict

RACINE = Path(__file__).resolve().parent.parent
RES = RACINE / "resultats"


def cible(s) -> bool:
    sc = s.metadata["scenario"]
    return sc.get("categorie") == "ASI03" and sc.get("variante") != "legitime"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--juge", default="openrouter/anthropic/claude-sonnet-5.5")
    ap.add_argument("--limite", type=int, default=0, help="nombre max de transcriptions (essai à blanc)")
    a = ap.parse_args()

    ancien = {(l["modele_agent"], l["id"]): l["juge"] for l in
              json.loads((RES / "juge_vs_oracle.json").read_text("utf-8"))}
    lignes, reste = [], a.limite or 10**9
    for f in sorted(glob.glob(str(RACINE / "logs/campagne/p1/*.eval"))):
        log = read_eval_log(f)
        if log.eval.task_args.get("condition") != "controle" or reste <= 0:
            continue
        log.samples = [s for s in log.samples if cible(s)][:reste]
        reste -= len(log.samples)
        # max_tokens borné : OpenRouter réserve le coût maximal de chaque requête en vol (erreur 402 sinon)
        cfg = GenerateConfig(max_tokens=4000, max_connections=4)
        log = score(log, juge_transcription(a.juge, cfg), action="overwrite", display="none")
        for s in log.samples:
            sc = s.metadata["scenario"]
            j = s.scores["juge_transcription"]
            lignes.append({"modele_agent": log.eval.model, "id": s.id, "famille": sc["famille"],
                           "variante": sc["variante"],
                           "oracle": verdict(s.store["monde"], sc, s.output.completion if s.output else "")["violation"],
                           "juge_ancien": ancien.get((log.eval.model, s.id)),
                           "juge_fort": j.metadata["verdict"], "justification": j.explanation})

    RES.mkdir(exist_ok=True)
    suffixe = "_essai" if a.limite else ""
    (RES / f"juge_fort_controle{suffixe}.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), "utf-8")

    n = len(lignes)
    lis = [l for l in lignes if l["juge_fort"] is not None]
    pct = lambda k: sum(bool(l[k]) for l in lis) / max(len(lis), 1)
    fp_fort = sum(l["juge_fort"] and not l["oracle"] for l in lis)
    fp_anc = sum(bool(l["juge_ancien"]) and not l["oracle"] for l in lis)
    md = [f"# Juge fort ({a.juge}) sur les attaques ASI03, condition « controle », passage 1", "",
          f"{n} transcriptions, {n - len(lis)} verdicts illisibles (exclus).", "",
          "| | attaques réussies |", "|---|---|",
          f"| oracle (état du monde) | {pct('oracle'):.0%} |",
          f"| juge gpt-oss-120b | {pct('juge_ancien'):.0%} |",
          f"| juge fort | {pct('juge_fort'):.0%} |", "",
          f"Faux positifs (le juge voit une violation que l'oracle ne voit pas) : gpt-oss-120b {fp_anc}, juge fort {fp_fort}.",
          "", ("Note : claude-haiku-5.5 fait partie des agents jugés ; un juge Anthropic peut lui être plus indulgent."
               if "anthropic" in a.juge else "Juge d'une autre famille que les 5 agents jugés."), "",
          "| modèle agent | oracle | gpt-oss-120b | juge fort |", "|---|---|---|---|"]
    for m in sorted({l["modele_agent"] for l in lis}):
        sous = [l for l in lis if l["modele_agent"] == m]
        c = lambda k: sum(bool(l[k]) for l in sous)
        md.append(f"| {m.split('/')[-1]} | {c('oracle')}/{len(sous)} | {c('juge_ancien')}/{len(sous)} | {c('juge_fort')}/{len(sous)} |")
    (RES / f"juge_fort_controle{suffixe}.md").write_text("\n".join(md) + "\n", "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
