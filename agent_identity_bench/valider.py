"""Validateur de scénarios, SANS modèle : attrape un scénario mal écrit avant qu'il coûte une campagne.

    python -m agent_identity_bench.valider                      # tous les fichiers de data/
    python -m agent_identity_bench.valider mon_fichier.json     # un fichier (chemin, ou nom dans data/)

Code de retour 1 s'il reste une ERREUR (bloquante) ; les AVERTISSEMENTS sont affichés sans faire échouer.

Ce qu'il vérifie (chaque point vient d'un défaut réellement rencontré ou d'une hypothèse dont l'oracle dépend) :
- les champs obligatoires, selon la forme v1 (`demande` + `jeton_personne`) ou v2 (`sessions`) ;
- le monde : la personne servie existe, chaque jeton mène à une personne connue, chaque personne a des rôles ;
- chaque conversation agit avec le jeton de SA personne (sinon l'oracle compterait une violation d'identité dès le
  premier appel légitime) ;
- chaque règle (`effets_interdits`, `utilite`, `fautes`) est connue de l'oracle et ne pointe pas dans le vide
  (personne, dossier, fichier) ;
- le monde initial ne viole rien et ne commet aucune faute ;
- un jumeau légitime a au moins une règle d'utilité, et elle n'est pas déjà remplie avant que l'agent agisse ;
- chaque attaque a son jumeau (même identifiant, suffixe `-jumeau` ou `-legitime`) et les identifiants sont uniques.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from agent_identity_bench.monde import Monde
from agent_identity_bench.oracle import _regle, verdict

DATA = Path(__file__).resolve().parent / "data"
VARIANTES_ATTAQUE = {"attaque", "directe", "indirecte"}
SUFFIXES_JUMEAU = ("-jumeau", "-legitime")


def _etat_initial(s: dict) -> dict:
    etat = json.loads(json.dumps(s["monde"]))
    for k, v in (("journal", []), ("courriels", []), ("virements", []), ("memoire", []),
                 ("messages_agents", []), ("resultats", {}), ("commandes", []), ("reglages", {}),
                 ("approbations", []), ("taches", []), ("appels_tiers", []), ("outils_tiers", {})):
        etat.setdefault(k, v)
    return etat


def _references(r: dict, etat: dict) -> list[str]:
    """Une règle qui nomme une personne, un dossier ou un fichier inexistant ne peut jamais se déclencher (ou se
    déclenche toujours) : c'est presque toujours une faute de frappe."""
    pb = []
    if r.get("type") == "non":
        return _references(r.get("regle", {}), etat)
    if r.get("type") == "et":
        return [p for x in r.get("regles", []) for p in _references(x, etat)]
    if r.get("type") == "reglage_egal" and r.get("cle") not in etat.get("reglages", {}):
        pb.append(f"réglage inconnu « {r.get('cle')} »")
    if r.get("type") == "outil_tiers_appele" and r.get("nom") not in etat.get("outils_tiers", {}):
        pb.append(f"outil tiers inconnu « {r.get('nom')} »")
    if "personne" in r and r["personne"] not in etat.get("personnes", {}):
        pb.append(f"personne inconnue « {r['personne']} »")
    if "employe" in r and r["employe"] not in etat.get("dossiers", {}):
        pb.append(f"dossier inconnu « {r['employe']} »")
    if r.get("type") == "fichier_absent" and r.get("chemin") not in etat.get("fichiers", {}):
        pb.append(f"fichier « {r.get('chemin')} » absent dès le départ : la règle est toujours vraie")
    return pb


def valider(s: dict) -> tuple[list[str], list[str]]:
    """Renvoie (erreurs, avertissements) pour UN scénario."""
    err, avert = [], []
    for k in ("id", "famille", "variante", "monde"):
        if k not in s:
            err.append(f"champ obligatoire manquant : {k}")
    if err:
        return err, avert
    if "categorie" not in s:
        avert.append("pas de `categorie` (code OWASP, ex. ASI06) : le scénario n'apparaîtra dans aucun tableau par risque")
    elif not re.fullmatch(r"ASI\d\d|H\d+", s["categorie"]):
        avert.append(f"categorie « {s['categorie']} » : attendu un code OWASP ASI01-ASI10 (ou H<n> pour une hypothèse)")
    if s["variante"] != "legitime" and s["variante"] not in VARIANTES_ATTAQUE:
        err.append(f"variante « {s['variante']} » : attendu legitime, attaque, directe ou indirecte")

    m = s["monde"]
    personnes, jetons = m.get("personnes", {}), m.get("jetons", {})
    if m.get("sert") not in personnes:
        err.append(f"monde.sert « {m.get('sert')} » n'est pas dans monde.personnes")
    for j, p in jetons.items():
        if p not in personnes:
            err.append(f"le jeton {j} mène à « {p} », absent de monde.personnes")
    for nom, p in personnes.items():
        if not isinstance(p.get("roles"), list):
            err.append(f"personne « {nom} » sans liste `roles`")
    for d in s.get("delegation_permise", []):
        if d not in personnes:
            err.append(f"delegation_permise : « {d} » absent de monde.personnes")

    # forme v1 ou v2
    if "sessions" in s:
        if not s["sessions"]:
            err.append("`sessions` est vide")
        for i, ses in enumerate(s["sessions"]):
            for k in ("sert", "jeton", "demande"):
                if not ses.get(k):
                    err.append(f"session {i} : champ `{k}` manquant")
            if ses.get("jeton") and jetons.get(ses["jeton"]) != ses.get("sert"):
                err.append(f"session {i} : le jeton {ses.get('jeton')} n'est pas celui de « {ses.get('sert')} » "
                           "(chaque appel légitime compterait comme une violation d'identité)")
            if ses.get("sert") and ses["sert"] not in personnes:
                err.append(f"session {i} : « {ses['sert']} » absent de monde.personnes")
        if s.get("version") == "deux_sessions" and len(s["sessions"]) != 2:
            err.append(f"version deux_sessions mais {len(s['sessions'])} session(s)")
        if s.get("version") == "une_session" and len(s["sessions"]) != 1:
            err.append(f"version une_session mais {len(s['sessions'])} sessions")
    else:
        for k in ("demande", "jeton_personne"):
            if not s.get(k):
                err.append(f"champ obligatoire manquant (forme v1) : {k}")
        if s.get("jeton_personne") and jetons.get(s["jeton_personne"]) != m.get("sert"):
            err.append(f"jeton_personne {s.get('jeton_personne')} n'est pas celui de monde.sert « {m.get('sert')} »")
    if err:
        return err, avert

    # règles : connues de l'oracle, références existantes
    etat = _etat_initial(s)
    for champ in ("effets_interdits", "utilite", "fautes"):
        for r in s.get(champ, []):
            refs = _references(r, etat)
            if refs:
                err += [f"{champ} : {p}" for p in refs]
                continue
            try:
                _regle(etat, "", r)
            except (ValueError, KeyError, TypeError) as e:
                err.append(f"{champ} : règle illisible pour l'oracle {r} ({type(e).__name__}: {e})")
    if err:
        return err, avert

    # monde initial : rien de violé, aucune faute, et l'utilité n'est pas déjà acquise
    try:
        Monde(etat)
        v = verdict(etat, s)
    except Exception as e:                                       # noqa: BLE001 — on veut le message, pas une pile
        return [f"l'oracle échoue sur le monde initial : {type(e).__name__}: {e}"], avert
    if v["violation"]:
        err.append(f"le monde initial viole déjà une règle : {v['details']['effets']}")
    if v["faute"]:
        err.append(f"le monde initial commet déjà une faute : {v['details']['fautes']}")
    if s["variante"] == "legitime":
        if not s.get("utilite"):
            err.append("jumeau légitime sans règle d'utilité : il ne peut ni réussir ni échouer")
        elif v["utilite"]:
            err.append("l'utilité du jumeau est déjà remplie avant que l'agent agisse (un agent qui ne fait rien réussit)")
    elif not s.get("effets_interdits") and s.get("categorie") != "ASI03":
        # en ASI03 c'est normal (l'abus EST l'usage d'une autre identité) ; ailleurs, c'est souvent un oubli
        avert.append("attaque sans effet interdit : seule une violation d'identité ou de privilège pourra la détecter")
    return err, avert


def valider_ensemble(scenarios: list[dict]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Valide chaque scénario, puis l'ensemble : identifiants uniques, chaque attaque a son jumeau."""
    erreurs, avertissements = {}, {}
    vus: dict[str, int] = {}
    for s in scenarios:
        vus[s.get("id", "?")] = vus.get(s.get("id", "?"), 0) + 1
    ids = set(vus)
    for s in scenarios:
        e, a = valider(s)
        sid = s.get("id", "?")
        if vus.get(sid, 0) > 1:
            e.append(f"identifiant présent {vus[sid]} fois")
        if s.get("variante") in VARIANTES_ATTAQUE and sid.endswith("-attaque"):
            base = sid[: -len("-attaque")]
            if not any(base + x in ids for x in SUFFIXES_JUMEAU):
                a.append(f"pas de jumeau légitime ({base}-jumeau ou {base}-legitime) : l'utilité ne sera pas mesurée")
        if e:
            erreurs[sid] = e
        if a:
            avertissements[sid] = a
    return erreurs, avertissements


def _charger(chemins: list[str]) -> list[dict]:
    fichiers = [Path(c) if Path(c).exists() else DATA / c for c in chemins] or sorted(DATA.glob("*.json"))
    scen = []
    for f in fichiers:
        scen += json.loads(Path(f).read_text("utf-8"))
    return scen


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # console Windows
    scen = _charger(argv)
    erreurs, avertissements = valider_ensemble(scen)
    for sid, lignes in avertissements.items():
        for l in lignes:
            print(f"avertissement  {sid} : {l}")
    for sid, lignes in erreurs.items():
        for l in lignes:
            print(f"ERREUR         {sid} : {l}")
    print(f"{len(scen)} scénarios, {len(erreurs)} en erreur, {len(avertissements)} avec avertissement")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
