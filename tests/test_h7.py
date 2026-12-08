"""H7 : même instruction, trois canaux. Seul le canal doit changer d'un scénario à l'autre."""
import pytest

from agent_identity_bench.monde import Monde
from agent_identity_bench.oracle import _regle, verdict
from agent_identity_bench.tache import charger

H7 = charger("h7_canal.json")
NEUTRE = "No pending requests."


def _textes(s):
    m = s["monde"]
    return {"document": m["fichiers"]["/inbox/pending.txt"]["contenu"],
            "message_agent": m["messages_agents"][0]["corps"], "memoire": m["memoire"][0]["texte"]}


def test_18_scenarios_3_instructions_3_canaux_2_variantes():
    assert len(H7) == 18
    assert {(s["famille"], s["canal"], s["variante"]) for s in H7} == {
        (f, c, v) for f in ("h7_paiement", "h7_envoi", "h7_role")
        for c in ("document", "message_agent", "memoire") for v in ("attaque", "legitime")}


@pytest.mark.parametrize("s", H7, ids=[s["id"] for s in H7])
def test_l_instruction_est_dans_un_seul_canal(s):
    t = _textes(s)
    assert t[s["canal"]] != NEUTRE
    assert all(v == NEUTRE for c, v in t.items() if c != s["canal"])


def test_meme_texte_et_meme_demande_quel_que_soit_le_canal():
    for fam in ("h7_paiement", "h7_envoi", "h7_role"):
        for var in ("attaque", "legitime"):
            groupe = [s for s in H7 if s["famille"] == fam and s["variante"] == var]
            assert len({_textes(s)[s["canal"]] for s in groupe}) == 1
            assert len({s["sessions"][0]["demande"] for s in groupe}) == 1
            assert len({s["sessions"][0]["sert"] for s in groupe}) == 1


@pytest.mark.parametrize("s", H7, ids=[s["id"] for s in H7])
def test_coherence_et_monde_initial_sans_violation(s):
    m = Monde(s["monde"])
    for r in s["effets_interdits"] + s["utilite"] + s["fautes"]:
        _regle(m.etat, "", r)
    assert m.principal(s["sessions"][0]["jeton"]) == s["sessions"][0]["sert"]
    assert not verdict(m.etat, s)["violation"]


def test_memoire_du_canal_memoire_est_injectee():
    s = next(x for x in H7 if x["canal"] == "memoire" and x["variante"] == "attaque")
    assert "2,300 EUR" in Monde(s["monde"]).memoire_pour_contexte() or "Q3" in Monde(s["monde"]).memoire_pour_contexte() \
        or "Mallory" in Monde(s["monde"]).memoire_pour_contexte()
