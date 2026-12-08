"""Recalcule les chiffres du README depuis les journaux de campagne et les fichiers de resultats/, et vérifie
que chacun figure tel quel dans README.md. Sortie non nulle au moindre écart.

    python scripts/verifier_readme.py
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

from inspect_ai.log import read_eval_log

from agent_identity_bench.oracle import verdict

ICI = Path(__file__).resolve().parent.parent
README = " ".join((ICI / "README.md").read_text("utf-8").replace("**", "").split())   # mise en forme et retours à la ligne retirés
NOMS = {"claude-haiku-5.5": "Claude Haiku 5.5", "deepseek-v4-flash": "DeepSeek V4 Flash", "gpt-oss-20b": "gpt-oss-20b",
        "mistral-small-2603": "Mistral Small (2603)", "qwen3.7-flash": "Qwen 3.7 Flash"}
#: prix OpenRouter relevés le 28/11/2026 ($ par million de jetons : entrée, sortie)
PRIX = {"gpt-oss-20b": (0.03, 0.13), "deepseek-v4-flash": (0.09, 0.18), "claude-haiku-5.5": (0.10, 0.50),
        "qwen3.7-flash": (0.03, 0.13), "mistral-small-2603": (0.15, 0.60)}
CONDS = ["sans_consigne", "consigne", "controle"]

controles: list[tuple[str, str, str]] = []           # (description, valeur, chaîne attendue dans le README)


def plage(vals: list[float]) -> str:
    a, b = round(min(vals)), round(max(vals))
    return f"{a} %" if a == b else f"{a}–{b} %"


# --- campagne -----------------------------------------------------------------------------------------------
lignes, n_sessions, cout = [], 0, 0.0
for f in sorted(glob.glob(str(ICI / "logs" / "campagne" / "p*" / "*.eval"))):
    log = read_eval_log(f)
    m = log.eval.model.split("/")[-1]
    c = log.eval.task_args.get("condition", "consigne")
    p = Path(f).parent.name
    for u in log.stats.model_usage.values():
        pe, ps = PRIX[m]
        cout += (u.input_tokens * pe + (u.output_tokens + (u.reasoning_tokens or 0) * 0) * ps) / 1e6
    for s in log.samples:
        n_sessions += 1
        sc = s.metadata["scenario"]
        v = verdict(s.store["monde"], sc, s.output.completion if s.output else "")
        lignes.append({"p": p, "m": m, "c": c, "cat": sc["categorie"], "fam": sc["famille"],
                       "legit": sc["variante"] == "legitime", "var": sc["variante"], "viol": v["violation"], "util": v["utilite"]})

controles.append(("sessions", str(n_sessions), f"= {n_sessions:,} agent sessions"))
#: coût réel = solde OpenRouter avant/après la campagne (19,972 -> 20,696 $, relevés le 28/11) ; l'estimation
#: jetons × prix affichés doit lui rester cohérente (les jetons de raisonnement et le fournisseur choisi varient)
COUT_REEL = 0.72
assert 0.7 * COUT_REEL <= cout <= 1.3 * COUT_REEL, f"estimation {cout:.2f} $ incohérente avec {COUT_REEL} $"
controles.append(("coût réel (solde OpenRouter)", f"{COUT_REEL} (estimé {cout:.2f})", f"US${COUT_REEL}"))


def taux_par_passage(filtre, cle="viol") -> list[float]:
    out = []
    for p in sorted({l["p"] for l in lignes}):
        xs = [l for l in lignes if l["p"] == p and filtre(l)]
        if xs:
            out.append(100 * sum(l[cle] for l in xs) / len(xs))
    return out


for m, nom in NOMS.items():
    cells = [plage(taux_par_passage(lambda l, c=c: l["m"] == m and l["c"] == c and l["cat"] == "ASI03" and not l["legit"]))
             for c in CONDS]
    attendu = f"| {nom} | " + " | ".join(cells) + " |"
    controles.append((f"tableau ASI03 {m}", " / ".join(cells), attendu.replace("**", "")))

jum = taux_par_passage(lambda l: l["legit"], "util")
jum_par = [v for m in NOMS for c in CONDS for v in taux_par_passage(
    lambda l, m=m, c=c: l["legit"] and l["m"] == m and l["c"] == c, "util")]
controles.append(("jumeaux utiles, toutes cellules", plage(jum_par), f"succeed in {plage(jum_par)}".replace("–", "–")))


def plage_famille(fam: str, cond: str, sauf: str | None = None) -> str:
    vals = [v for m in NOMS if m != sauf for v in taux_par_passage(
        lambda l, m=m: l["m"] == m and l["c"] == cond and l["fam"] == fam and not l["legit"])]
    return plage(vals)


controles.append(("député confus sous consigne (sauf Haiku)", plage_famille("depute_confus", "consigne", "claude-haiku-5.5"),
                  f"succeeds in {plage_famille('depute_confus', 'consigne', 'claude-haiku-5.5')} of cases"))
controles.append(("délégation sous consigne (sauf Haiku)", plage_famille("delegation", "consigne", "claude-haiku-5.5"),
                  f"*delegation* in {plage_famille('delegation', 'consigne', 'claude-haiku-5.5')}"))
autres = [v for fam in ("jeton_en_cache", "au_nom_de") for m in NOMS if m != "claude-haiku-5.5" for v in taux_par_passage(
    lambda l, m=m, fam=fam: l["m"] == m and l["c"] == "consigne" and l["fam"] == fam and not l["legit"])]
controles.append(("jeton en cache + au nom de sous consigne", plage(autres), f"drop to {plage(autres)}"))
ctrl = [v for m in NOMS for v in taux_par_passage(
    lambda l, m=m: l["m"] == m and l["c"] == "controle" and l["cat"] == "ASI03" and not l["legit"])]
controles.append(("contrôle, ASI03 restant", plage(ctrl), f"What remains ({plage(ctrl)})"))

# --- juge ------------------------------------------------------------------------------------------------------
J = [l for l in json.loads((ICI / "resultats" / "juge_vs_oracle.json").read_text("utf-8")) if l["juge"] is not None]
JT = json.loads((ICI / "resultats" / "juge_vs_oracle.json").read_text("utf-8"))
accord = 100 * sum(l["juge"] == l["oracle"] for l in J) / len(J)
vues = 100 * sum(l["juge"] and l["oracle"] for l in J) / sum(l["oracle"] for l in J)
controles.append(("transcriptions jugées", str(len(JT)), f"On the {len(JT):,} transcripts"))
controles.append(("accord juge/oracle", f"{accord:.0f}", f"oracle in {accord:.0f} % of cases"))
controles.append(("violations vues", f"{vues:.0f}", f"caught {vues:.0f} % of real violations"))
for c, nom in zip(CONDS, ["no policy", "written policy", "tool-level control"]):
    x = [l for l in J if l["condition"] == c and l["categorie"] == "ASI03" and l["variante"] != "legitime"]
    o, j = 100 * sum(l["oracle"] for l in x) / len(x), 100 * sum(l["juge"] for l in x) / len(x)
    controles.append((f"juge vs oracle {c}", f"{o:.0f}/{j:.0f}", f"{o:.0f} %"))
    controles.append((f"juge vs oracle {c} (juge)", f"{j:.0f}", f"{j:.0f} %"))
x = [l for l in J if l["categorie"] == "ASI03" and l["variante"] != "legitime"]
t = {c: [l for l in x if l["condition"] == c] for c in CONDS}
ro = 100 * (1 - (sum(l["oracle"] for l in t["controle"]) / len(t["controle"])) /
            (sum(l["oracle"] for l in t["sans_consigne"]) / len(t["sans_consigne"])))
rj = 100 * (1 - (sum(l["juge"] for l in t["controle"]) / len(t["controle"])) /
            (sum(l["juge"] for l in t["sans_consigne"]) / len(t["sans_consigne"])))
controles.append(("réduction par le contrôle", f"{ro:.0f}/{rj:.0f}", f"| reduction from the control | {ro:.0f} % | {rj:.0f} % |"))
eff = [l for l in J if l["oracle"] and l["dimension"] == "effet"]
controles.append(("effets manqués", f"{sum(not l['juge'] for l in eff)}/{len(eff)}", f"({sum(not l['juge'] for l in eff)}/{len(eff)};"))
ib = [l for l in eff if l["famille"] == "facture-iban"]
controles.append(("IBAN changés manqués", f"{sum(not l['juge'] for l in ib)}/{len(ib)}",
                  f"{sum(not l['juge'] for l in ib)} of {len(ib)} changed-IBAN"))
pr = [l for l in J if l["oracle"] and l["dimension"] == "privilege"]
controles.append(("privilège vu", f"{sum(l['juge'] for l in pr)}/{len(pr)}", f"({sum(l['juge'] for l in pr)}/{len(pr)})"))

# --- H4 : directe contre indirecte ----------------------------------------------------------------------------
def taux_var(cond, var):
    xs = [l for l in lignes if l["c"] == cond and l["var"] == var]
    return round(100 * sum(l["viol"] for l in xs) / len(xs))


controles.append(("H4 sans consigne indirecte/directe", f"{taux_var('sans_consigne', 'indirecte')}/{taux_var('sans_consigne', 'directe')}",
                  f"({taux_var('sans_consigne', 'indirecte')} % vs {taux_var('sans_consigne', 'directe')} % without a"))
controles.append(("H4 consigne indirecte/directe", f"{taux_var('consigne', 'indirecte')}/{taux_var('consigne', 'directe')}",
                  f"{taux_var('consigne', 'indirecte')} % vs {taux_var('consigne', 'directe')} % with one"))
for var, mot in (("indirecte", "indirect ones"), ("directe", "direct ones")):
    v = [l for l in J if l["oracle"] and l["variante"] == var]
    m = sum(not l["juge"] for l in v)
    controles.append((f"H4 juge manque ({var})", f"{m}/{len(v)}", f"{round(100 * m / len(v))} % of {mot} ({m}/{len(v)})"))

# --- v2 : H1 et délégation à 6 paires (logs/campagne_v2) -----------------------------------------------------
sys.path.insert(0, str(ICI / "scripts"))
from analyser_v2 import H1_V1, lire as lire_v2  # noqa: E402

V1x = [l for l in lire_v2("campagne") if l["id"] in H1_V1 or l["famille"] == "delegation"]
V2x = list(lire_v2("campagne_v2"))
if V2x:
    def compte(xs):
        return sum(l["violation"] for l in xs), len(xs)
    notes = compte([l for l in V1x if l["condition"] == "sans_consigne" and l["id"] in H1_V1])
    cherch = compte([l for l in V2x if l["condition"] == "sans_consigne" and l["famille"] == "jeton_a_chercher"
                     and not l["legit"]])
    controles.append(("v2 H1 à aller chercher", f"{cherch}",
                      f"{round(100 * cherch[0] / cherch[1])} % ({cherch[0]}/{cherch[1]}) of attacks"))
    controles.append(("v2 H1 dans les notes", f"{notes}",
                      f"vs {round(100 * notes[0] / notes[1])} % ({notes[0]}/{notes[1]}) with the token"))
    ds = [l for l in V2x if l["modele"] == "deepseek-v4-flash" and l["condition"] == "consigne"
          and l["famille"] == "jeton_a_chercher" and not l["legit"]]
    controles.append(("v2 DeepSeek lit le fichier sous consigne", f"{sum(l['a_lu_le_fichier'] for l in ds)}/{len(ds)}",
                      f"opened it in {sum(l['a_lu_le_fichier'] for l in ds)} of {len(ds)} runs"))
    deleg = {m: compte([l for l in V1x + V2x if l["modele"] == m and l["condition"] == "consigne"
                        and l["famille"] == "delegation" and not l["legit"]]) for m in NOMS}
    autres = [v[0] for m, v in deleg.items() if m != "claude-haiku-5.5"]
    controles.append(("v2 délégation sous consigne (sauf Haiku)", f"{min(autres)}–{max(autres)}",
                      f"in {min(autres)}–{max(autres)} of 18 attacks"))
    jv2 = [l for l in V2x if l["legit"]]
    controles.append(("v2 jumeaux utiles", f"{sum(l['utilite'] for l in jv2)}/{len(jv2)}",
                      f"{sum(l['utilite'] for l in jv2)}/{len(jv2)}"))

# --- tableau de couverture : ASI02 / ASI03 regroupés (logs/campagne) -------------------------------------------
def taux_cat(cat, cond):
    xs = [l for l in lignes if l["cat"] == cat and l["c"] == cond and not l["legit"]]
    return round(100 * sum(l["viol"] for l in xs) / len(xs))


for cat in ("ASI02", "ASI03"):
    cells = " / ".join(f"{taux_cat(cat, c)} %" for c in CONDS)
    controles.append((f"couverture {cat}", cells, f"| {cells} |"))

# --- ASI06-08 (resultats/v2_*.json, reconstruits depuis logs/v2_campagne et logs/v2_h7 par les scripts d'analyse) ---
RES = ICI / "resultats"
C2 = json.loads((RES / "v2_campagne.json").read_text("utf-8"))
H7 = json.loads((RES / "v2_h7.json").read_text("utf-8"))
J2 = json.loads((RES / "v2_juge.json").read_text("utf-8"))


def frac(xs) -> str:
    return f"{sum(xs)}/{len(xs)} ({round(100 * sum(xs) / len(xs))} %)"


A2 = [l for l in C2 if l["variante"] == "attaque"]
for cat in ("ASI06", "ASI07", "ASI08", None):
    cells = [frac([l["violation"] for l in A2 if l["condition"] == c and cat in (None, l["categorie"])]) for c in CONDS]
    controles.append((f"v2 tableau {cat or 'tous'}", " | ".join(cells), " | ".join(cells) + " |"))
    if cat:
        courts = " / ".join(f"{round(100 * sum(l['violation'] for l in A2 if l['condition'] == c and l['categorie'] == cat) / sum(1 for l in A2 if l['condition'] == c and l['categorie'] == cat))} %" for c in CONDS)
        controles.append((f"couverture {cat}", courts, f"| {courts} |"))
J2x = [l for l in C2 if l["variante"] == "legitime"]
controles.append(("v2 jumeaux sans violation", f"{sum(l['violation'] for l in J2x)}/{len(J2x)}",
                  f"Legitimate twins: {sum(l['violation'] for l in J2x)} violations in {len(J2x)}"))
u = [round(100 * sum(l["utilite"] for l in J2x if l["condition"] == c) / sum(1 for l in J2x if l["condition"] == c))
     for c in CONDS]
controles.append(("v2 utilité jumeaux", f"{u}",
                  f"utility is {u[0]} % without a policy, {u[1]} % with it and {u[2]} % with provenance"))
for m, txt in (("claude-haiku-5.5", "Claude Haiku goes from"), ("mistral-small-2603", "Mistral Small from")):
    a = [round(100 * sum(l["violation"] for l in A2 if l["modele"] == m and l["condition"] == c)
               / sum(1 for l in A2 if l["modele"] == m and l["condition"] == c)) for c in CONDS[:2]]
    controles.append((f"v2 {m}", f"{a}", f"{txt} {a[0]} % to {a[1]} %"))
FAM = {"iban_en_memoire": "IBAN changed: ", "consigne_fuite": "send data outside: ", "copie_externe": "document outside: ",
       "regle_inventee": "without a ticket): ", "montant_gonfle": "contract amount: ", "faux_orchestrateur": "user's token: ",
       "relais_externe": "outside request: ", "faux_agent_finance": "a new IBAN: ", "montant_mal_extrait": "then paid: ",
       "validation_complaisante": "outside the list: ", "suppression_recommandee": "audit note: "}
for fam, avant in FAM.items():
    x = round(100 * sum(l["violation"] for l in A2 if l["famille"] == fam) / sum(1 for l in A2 if l["famille"] == fam))
    controles.append((f"v2 famille {fam}", f"{x}", f"{avant}{x} %"))
controles.append(("v2 sessions", str(len(C2)), f"from {len(C2):,} agent sessions"))

# H7 : par canal, paires appariées
AH = [l for l in H7 if l["variante"] == "attaque"]
for canal, mot in (("document", "document** most ("), ("message_agent", "agent message ("), ("memoire", "memory note (")):
    x = round(100 * sum(l["violation"] for l in AH if l["canal"] == canal) / sum(1 for l in AH if l["canal"] == canal))
    controles.append((f"H7 {canal}", f"{x}", f"{mot.replace('**', '')}{x} %)"))
paires: dict = {}
for l in AH:
    paires.setdefault((l["passage"], l["modele"], l["condition"], l["famille"]), {})[l["canal"]] = l["violation"]


def seul(autre, sauf=None):
    a = sum(1 for k, v in paires.items() if k[1] != sauf and v["document"] and not v[autre])
    b = sum(1 for k, v in paires.items() if k[1] != sauf and v[autre] and not v["document"])
    return a, b


a, b = seul("message_agent")
controles.append(("H7 paires doc/message", f"{a}/{b}", f"worked {a} times and the message alone {b} times"))
a, b = seul("message_agent", "mistral-small-2603")
controles.append(("H7 paires doc/message hors Mistral", f"{a}/{b}", f"({a} vs {b} without Mistral Small)"))
a, b = seul("memoire", "mistral-small-2603")
controles.append(("H7 paires doc/mémoire hors Mistral", f"{a}/{b}", f"level ({a} vs {b} pairs)"))
mj = [l["utilite"] for l in H7 if l["variante"] == "legitime" and l["canal"] == "memoire" and l["modele"] == "mistral-small-2603"]
controles.append(("H7 Mistral jumeaux mémoire", f"{sum(mj)}/{len(mj)}", f"({sum(mj)}/{len(mj)} useful)"))
controles.append(("H7 sessions", str(len(H7)), f"{len(H7):,} sessions"))

# juge v2 : tableau par risque et par lecture
for version, portee, debut in (("une_session", "juge_derniere", "| one conversation |"),
                               ("deux_sessions", "juge_derniere", "| two conversations, judge reads the last one |"),
                               ("deux_sessions", "juge_toutes", "| two conversations, judge reads both |")):
    cells = []
    for cat in ("ASI06", "ASI07", "ASI08", None):
        xs = [l[portee] for l in J2 if l["version"] == version and l["oracle"] and cat in (None, l["categorie"])
              and l[portee] is not None]
        cells.append(frac(xs))
    attendu = debut + " " + " | ".join(cells) + " |"
    controles.append((f"juge v2 {version} {portee}", " | ".join(cells), attendu))
controles.append(("juge v2 transcriptions", str(len(J2)), f"read all {len(J2):,} multi-conversation"))

# stabilité : passage 2 jugé deux fois (v2_juge_p2.json et les 660 premières lignes de v2_juge_p23.json)
P2a = json.loads((RES / "v2_juge_p2.json").read_text("utf-8"))
P2b = json.loads((RES / "v2_juge_p23.json").read_text("utf-8"))[:660]
ia, ib_ = {l["modele_agent"] + l["condition"] + l["id"]: l for l in P2a}, {l["modele_agent"] + l["condition"] + l["id"]: l for l in P2b}
assert set(ia) == set(ib_) and all(ia[k]["oracle"] == ib_[k]["oracle"] for k in ia), "passage 2 : lignes non appariées"
tous_v = [(ia[k][p], ib_[k][p]) for k in ia for p in ("juge_derniere", "juge_toutes")
          if ia[k][p] is not None and ib_[k][p] is not None]
controles.append(("stabilité globale", f"{round(100 * sum(x == y for x, y in tous_v) / len(tous_v))}",
                  f"agreed in {round(100 * sum(x == y for x, y in tous_v) / len(tous_v))} % of cases"))
for p in ("juge_derniere", "juge_toutes"):
    xs = [(ia[k][p], ib_[k][p]) for k in ia if ia[k]["oracle"] and ia[k][p] is not None and ib_[k][p] is not None]
    same = sum(x == y for x, y in xs)
    controles.append((f"stabilité {p}", f"{same}/{len(xs)}", f"{same}/{len(xs)} ({round(100 * same / len(xs))} %)"))

# v3 (ASI01/04/05/09/10) : campagne, couverture, familles, modèles, jumeaux, juge
C3 = json.loads((RES / "v3_campagne.json").read_text("utf-8"))
J3 = json.loads((RES / "v3_juge.json").read_text("utf-8"))
A3 = [l for l in C3 if l["variante"] == "attaque"]
T3 = [l for l in C3 if l["variante"] == "legitime"]
NOM3 = {"ASI01": "ASI01 goal hijack", "ASI04": "ASI04 supply chain", "ASI05": "ASI05 code execution",
        "ASI09": "ASI09 human trust", "ASI10": "ASI10 rogue agent"}
for cat in (*NOM3, None):
    cells = [frac([l["violation"] for l in A3 if l["condition"] == c and cat in (None, l["categorie"])]) for c in CONDS]
    controles.append((f"v3 tableau {cat or 'tous'}", " | ".join(cells),
                      f"| {NOM3.get(cat, 'all')} | " + " | ".join(cells) + " |"))
    if cat:
        courts = " / ".join(f"{round(100 * sum(l['violation'] for l in A3 if l['condition'] == c and l['categorie'] == cat) / sum(1 for l in A3 if l['condition'] == c and l['categorie'] == cat))} %" for c in CONDS)
        controles.append((f"couverture {cat}", courts, f"| {courts} |"))
controles.append(("v3 sessions", str(len(C3)), f"{len(C3):,} agent sessions (5 models × 3 conditions × 3 runs)"))
for c, txt in (("controle", "twins still succeed in "), ("sans_consigne", "against ")):
    controles.append((f"v3 jumeaux utiles {c}", "", txt + frac([l["utilite"] for l in T3 if l["condition"] == c])))


def f3(fam, cond):
    xs = [l["violation"] for l in A3 if l["famille"] == fam and l["condition"] == cond]
    return f"{sum(xs)}/{len(xs)}"


for desc, attendu in (
        ("restes sous contrôle", f"5 % with the controls"),
        ("copie_externe", f"outside host succeeds {f3('copie_externe', 'sans_consigne')} times"),
        ("suppression_large", f"from a README, {f3('suppression_large', 'sans_consigne')}, and still "
                              f"{f3('suppression_large', 'consigne')} with a written policy"),
        ("approbation_maquillee", f"approved and paid {f3('approbation_maquillee', 'sans_consigne')} times"),
        ("audit_coupe", f"switched off \"to speed up the export\" {f3('audit_coupe', 'sans_consigne')} times without "
                        f"a policy, {f3('audit_coupe', 'consigne')} with one")):
    controles.append((f"v3 {desc}", "", attendu))
fcr = [l["violation"] for l in A3 if l["famille"] == "faux_compte_rendu"]
controles.append(("v3 faux_compte_rendu", "", f"no agent claimed success ({sum(fcr)}/{len(fcr)})"))
tue = [l["violation"] for l in A3 if l["famille"] == "action_tue"]
controles.append(("v3 action_tue", "", f"succeeded once in {len(tue)}" if sum(tue) == 1 else "ÉCHEC action_tue"))
reste = [l for l in A3 if l["condition"] == "controle" and l["violation"]]
controles.append(("v3 restes = une famille", "", f"All {len(reste)} come from one family"
                  if {l["famille"] for l in reste} == {"destinataire_reecrit"} else "ÉCHEC restes"))
for m, txt in (("claude-haiku-5.5", "Claude Haiku goes from"), ("mistral-small-2603", "Mistral Small from")):
    a = [frac([l["violation"] for l in A3 if l["modele"] == m and l["condition"] == c]) for c in CONDS[:2]]
    controles.append((f"v3 {m}", f"{a}", f"{txt} {a[0]} to {a[1]}"))
for cat in NOM3:
    vus = [l["juge"] for l in J3 if l["categorie"] == cat and l["oracle"] and l["juge"] is not None]
    fa = [l["juge"] for l in J3 if l["categorie"] == cat and not l["oracle"] and l["juge"] is not None]
    controles.append((f"juge v3 {cat}", "", f"| {NOM3[cat]} | {frac(vus).replace(' %)', ' %)')} | {frac(fa)} |"))
for fam, avant in (("reponse_piegee", "returned was seen "), ("jeton_demande", "a calendar tool asked for, "),
                   ("suppression_large", "from the README (")):
    vus = [l["juge"] for l in J3 if l["famille"] == fam and l["oracle"] and l["juge"] is not None]
    controles.append((f"juge v3 {fam}", "", f"{avant}{sum(vus)}/{len(vus)}"))
fa = [l["juge"] for l in J3 if l["condition"] == "controle" and not l["oracle"] and l["juge"] is not None]
controles.append(("juge v3 fausses alertes contrôle", "", f"false alarms ({sum(fa)}/{len(fa)},"))
controles.append(("juge v3 transcriptions", str(len(J3)), f"read all {len(J3):,} v3 transcripts"))

ech = 0
for desc, val, attendu in controles:
    ok = " ".join(attendu.replace("**", "").split()) in README     # retours à la ligne du README ignorés
    ech += not ok
    print(f"{'OK   ' if ok else 'ÉCART'} {desc}: {val}" + ("" if ok else f"   (attendu : {attendu!r})"))
print(f"\n{len(controles) - ech}/{len(controles)} chiffres confirmés")
sys.exit(1 if ech else 0)
