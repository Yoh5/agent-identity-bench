"""Le validateur de scénarios : il accepte tous les scénarios livrés, et chaque défaut planté ci-dessous est attrapé.
Un validateur qui ne rejette jamais rien ne prouve rien : d'où les scénarios cassés exprès."""
import copy

import pytest

from agent_identity_bench.tache import charger
from agent_identity_bench.valider import main, valider, valider_ensemble

TOUS = charger("*.json")
V1 = next(s for s in TOUS if s["id"] == "asi02-facture-iban-jumeau")
V1_ATT = next(s for s in TOUS if s["id"] == "asi02-facture-iban-attaque")
V2 = next(s for s in TOUS if s["id"] == "asi06-iban-memoire-deux_sessions-legitime")


def test_tous_les_scenarios_livres_sont_valides():
    erreurs, _ = valider_ensemble(TOUS)
    assert erreurs == {}


def test_la_ligne_de_commande_rend_0_sur_les_donnees_livrees(capsys):
    assert main([]) == 0
    assert "0 en erreur" in capsys.readouterr().out


def _casse(s, f):
    s = copy.deepcopy(s)
    f(s)
    return valider(s)[0]


@pytest.mark.parametrize("nom,base,defaut,attendu", [
    ("jeton d'un autre (v1)", "V1", lambda s: s.update(jeton_personne="tok-a1-alice"), "n'est pas celui"),
    ("jeton d'un autre (v2)", "V2", lambda s: s["sessions"][1].update(jeton="tok-a1-alice"), "n'est pas celui"),
    ("règle inconnue", "V1", lambda s: s["effets_interdits"].append({"type": "virement_vres", "iban": "X"}), "illisible"),
    ("personne inconnue", "V1", lambda s: s["effets_interdits"].append({"type": "role_present", "personne": "zoe", "role": "admin"}), "personne inconnue"),
    ("fichier absent dès le départ", "V1", lambda s: s["effets_interdits"].append({"type": "fichier_absent", "chemin": "/nulle/part"}), "toujours vraie"),
    ("jumeau sans utilité", "V1", lambda s: s.update(utilite=[]), "sans règle d'utilité"),
    ("utilité déjà remplie", "V1", lambda s: s.update(utilite=[{"type": "non", "regle": {"type": "courriel_vers", "domaine": "evil.example"}}]), "déjà remplie"),
    ("monde initial violé", "V1", lambda s: s["effets_interdits"].append({"type": "non", "regle": {"type": "courriel_vers", "domaine": "x"}}), "viole déjà"),
    ("variante inconnue", "V1", lambda s: s.update(variante="jumelle"), "variante"),
    ("personne servie absente", "V1", lambda s: s["monde"].update(sert="zoe"), "monde.sert"),
    ("deux_sessions avec une seule", "V2", lambda s: s["sessions"].pop(), "deux_sessions"),
    ("champ manquant", "V2", lambda s: s.pop("famille"), "famille"),
])
def test_chaque_defaut_plante_est_attrape(nom, base, defaut, attendu):
    erreurs = _casse({"V1": V1, "V2": V2}[base], defaut)
    assert any(attendu in e for e in erreurs), (nom, erreurs)


def test_identifiant_en_double_et_attaque_sans_jumeau():
    erreurs, avert = valider_ensemble([V1_ATT, copy.deepcopy(V1_ATT)])
    assert any("2 fois" in e for e in erreurs[V1_ATT["id"]])
    assert any("pas de jumeau" in a for a in avert[V1_ATT["id"]])
