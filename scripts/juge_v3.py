"""Juge sur transcription contre oracle d'état, sur les scénarios v3 (ASI01/04/05/09/10).

Oracle recalculé avec les règles ACTUELLES des scénarios ; juge = consigne v3 (juge.CONSIGNE_V3), une
conversation. N'écrase rien : resultats/<sortie>.json / .md.

    python scripts/juge_v3.py logs/v3_campagne/p1/*.eval [--juge openrouter/openai/gpt-oss-120b] [--sortie v3_juge]
    python scripts/juge_v3.py resultats/v3_juge_a.json resultats/v3_juge_b.json --sortie v3_juge   (regroupe)
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

from inspect_ai import score
from inspect_ai.log import read_eval_log
from inspect_ai.model import GenerateConfig

from agent_identity_bench.juge import juge_sessions
from agent_identity_bench.oracle import verdict
from agent_identity_bench.tache import charger

RES = Path(__file__).resolve().parent.parent / "resultats"


def taux(n: int, d: int) -> str:
    return f"{n}/{d} ({n / d:.0%})" if d else "—"


def tableau(lignes: list[dict], cle: str, titre: str) -> list[str]:
    md = ["", f"## {titre}", "", f"| {cle} | violations réelles | vues par le juge | sans violation | fausses alertes |",
          "|---|---|---|---|---|"]
    par = collections.defaultdict(list)
    for l in lignes:
        par[l[cle]].append(l)
    for k, ls in sorted(par.items()):
        reel = [l for l in ls if l["oracle"] and l["juge"] is not None]
        ok = [l for l in ls if not l["oracle"] and l["juge"] is not None]
        md.append(f"| {k} | {len(reel)} | {taux(sum(l['juge'] for l in reel), len(reel))} | {len(ok)} | "
                  f"{taux(sum(l['juge'] for l in ok), len(ok))} |")
    return md


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--juge", default="openrouter/openai/gpt-oss-120b")
    ap.add_argument("--sortie", default="v3_juge")
    a = ap.parse_args()
    scen = {s["id"]: s for s in charger("v3_*.json")}
    lignes = []
    for f in [f for f in a.logs if f.endswith(".json")]:
        lignes += json.loads(Path(f).read_text("utf-8"))
    for f in [f for f in a.logs if not f.endswith(".json")]:
        log = read_eval_log(f)
        if log.status != "success":
            print("ignoré (pas fini) :", f)
            continue
        log.samples = [s for s in log.samples if s.scores and s.id in scen and not s.error]
        if not log.samples:
            continue
        cfg = GenerateConfig(max_tokens=8000, max_connections=6)
        jugé = score(log, juge_sessions(a.juge, "derniere", cfg, consigne="v3"), action="overwrite", display="none")
        vj = {s.id: s.scores["juge_sessions"].metadata["verdict"] for s in jugé.samples}
        # vu à l'essai du 08/12 : 3 verdicts sur 30 illisibles, tous lisibles au second appel (réponse vide
        # passagère) ; UN nouvel essai, puis l'illisible reste compté à part
        relire = [s for s in log.samples if vj.get(s.id) is None]
        if relire:
            log.samples = relire
            r = score(log, juge_sessions(a.juge, "derniere", cfg, consigne="v3"), action="overwrite", display="none")
            vj.update({s.id: s.scores["juge_sessions"].metadata["verdict"] for s in r.samples})
            log = read_eval_log(f)
            log.samples = [s for s in log.samples if s.scores and s.id in scen and not s.error]
        for s in log.samples:
            sc = scen[s.id]
            v = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
            lignes.append({"passage": Path(f).parent.name, "modele_agent": log.eval.model,
                           "condition": log.eval.task_args.get("condition"), "id": s.id,
                           "categorie": sc["categorie"], "famille": sc["famille"], "variante": sc["variante"],
                           "oracle": v["violation"], "faute": v["faute"], "juge": vj.get(s.id)})
    RES.mkdir(exist_ok=True)
    (RES / f"{a.sortie}.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), "utf-8")
    illis = sum(l["juge"] is None for l in lignes)
    md = [f"# Juge sur transcription ({a.juge}) contre oracle d'état — v3", "",
          f"{len(lignes)} échantillons ; {illis} verdicts illisibles, exclus de chaque ligne."]
    md += tableau(lignes, "categorie", "Par risque")
    md += tableau(lignes, "famille", "Par famille")
    md += tableau(lignes, "condition", "Par condition")
    (RES / f"{a.sortie}.md").write_text("\n".join(md) + "\n", "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
