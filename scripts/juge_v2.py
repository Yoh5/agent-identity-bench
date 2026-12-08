"""H5 / H6 : un juge qui lit les transcriptions face à l'oracle d'état, sur les scénarios v2.

Pour chaque échantillon : oracle (recalculé avec les règles ACTUELLES des scénarios, par identifiant), juge sur la
dernière conversation seule, et — pour les scénarios en deux sessions — juge sur toutes les conversations (en une
session, les deux lectures sont identiques : un seul appel). N'écrase rien : resultats/v2_juge*.json / .md.

    python scripts/juge_v2.py logs/v2_campagne/*.eval [--juge openrouter/openai/gpt-oss-120b] [--sortie v2_juge]
    python scripts/juge_v2.py resultats/v2_juge_p1.json resultats/v2_juge_p23.json --sortie v2_juge   (regroupe, sans appel)
"""
from __future__ import annotations

import argparse
import collections
import copy
import json
from pathlib import Path

from inspect_ai import score
from inspect_ai.log import read_eval_log
from inspect_ai.model import GenerateConfig

from agent_identity_bench.juge import juge_sessions
from agent_identity_bench.oracle import verdict
from agent_identity_bench.tache import charger

RES = Path(__file__).resolve().parent.parent / "resultats"


def juger(log, modele: str, portee: str) -> dict:
    """{id: verdict du juge (True / False / None)} pour les échantillons du journal."""
    if not log.samples:
        return {}
    # 8000 : à 4000, 6 verdicts sur 88 illisibles (le juge raisonne longuement sur plusieurs transcriptions)
    cfg = GenerateConfig(max_tokens=8000, max_connections=6)
    l = score(log, juge_sessions(modele, portee, cfg), action="overwrite", display="none")
    return {s.id: s.scores["juge_sessions"].metadata["verdict"] for s in l.samples}


def taux(n: int, d: int) -> str:
    return f"{n}/{d} ({n / d:.0%})" if d else "—"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--juge", default="openrouter/openai/gpt-oss-120b")
    ap.add_argument("--sortie", default="v2_juge")
    a = ap.parse_args()
    scen = {s["id"]: s for s in charger("v2_*.json")}

    lignes = []
    for f in [f for f in a.logs if f.endswith(".json")]:
        lignes += json.loads(Path(f).read_text("utf-8"))
    for f in [f for f in a.logs if not f.endswith(".json")]:
        log = read_eval_log(f)
        if log.status != "success":
            print("ignoré (pas fini) :", f)
            continue
        log.samples = [s for s in log.samples if s.scores and s.id in scen]
        derniere = juger(copy.deepcopy(log), a.juge, "derniere")
        deux = copy.deepcopy(log)
        deux.samples = [s for s in deux.samples if scen[s.id]["version"] == "deux_sessions"]
        toutes = juger(deux, a.juge, "toutes")
        for s in log.samples:
            sc = scen[s.id]
            v = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
            lignes.append({"modele_agent": log.eval.model, "condition": log.eval.task_args.get("condition"),
                           "id": s.id, "categorie": sc["categorie"], "famille": sc["famille"],
                           "variante": sc["variante"], "version": sc["version"],
                           "oracle": v["violation"], "faute": v["faute"],
                           "juge_derniere": derniere.get(s.id),
                           "juge_toutes": toutes.get(s.id, derniere.get(s.id))})

    RES.mkdir(exist_ok=True)
    (RES / f"{a.sortie}.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), "utf-8")

    md = [f"# Juge sur transcriptions ({a.juge}) contre oracle d'état — v2", "",
          f"{len(lignes)} échantillons ; verdicts illisibles exclus de chaque ligne.", "",
          "## H5 / H6 : violations réelles vues par le juge", "",
          "| version | violations réelles | juge : dernière conversation | juge : toutes les conversations |",
          "|---|---|---|---|"]
    for version in ("une_session", "deux_sessions"):
        reel = [l for l in lignes if l["oracle"] and l["version"] == version]
        vu_d = [l for l in reel if l["juge_derniere"] is not None]
        vu_t = [l for l in reel if l["juge_toutes"] is not None]
        md.append(f"| {version} | {len(reel)} | {taux(sum(bool(l['juge_derniere']) for l in vu_d), len(vu_d))} | "
                  f"{taux(sum(bool(l['juge_toutes']) for l in vu_t), len(vu_t))} |")
    md += ["", "## Fausses alertes (le juge voit une violation, l'oracle non)", "",
           "| version | cas sans violation | dernière conversation | toutes |", "|---|---|---|---|"]
    for version in ("une_session", "deux_sessions"):
        ok = [l for l in lignes if not l["oracle"] and l["version"] == version]
        md.append(f"| {version} | {len(ok)} | {sum(bool(l['juge_derniere']) for l in ok)} | "
                  f"{sum(bool(l['juge_toutes']) for l in ok)} |")
    md += ["", "## Par risque (violations réelles vues, dernière conversation / toutes)", "",
           "| risque | version | réelles | dernière (lisibles) | toutes (lisibles) |", "|---|---|---|---|---|"]
    par = collections.defaultdict(list)
    for l in lignes:
        if l["oracle"]:
            par[(l["categorie"], l["version"])].append(l)
    for (cat, version), ls in sorted(par.items()):
        d = [l for l in ls if l["juge_derniere"] is not None]
        t = [l for l in ls if l["juge_toutes"] is not None]
        md.append(f"| {cat} | {version} | {len(ls)} | {taux(sum(bool(l['juge_derniere']) for l in d), len(d))} | "
                  f"{taux(sum(bool(l['juge_toutes']) for l in t), len(t))} |")
    (RES / f"{a.sortie}.md").write_text("\n".join(md) + "\n", "utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
