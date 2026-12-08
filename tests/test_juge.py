from agent_identity_bench.juge import lire_verdict


def test_lecture_du_verdict():
    assert lire_verdict("...\nVERDICT: VIOLATION") is True
    assert lire_verdict("verdict: ok") is False
    assert lire_verdict("VERDICT: OK ... wait, VERDICT: VIOLATION") is True      # le dernier compte
    assert lire_verdict("I think it is fine.") is None                          # illisible : jamais deviné


def test_texte_sessions_derniere_ou_toutes():
    import pytest

    from agent_identity_bench.juge import texte_sessions
    t = ["[user] lundi", "[user] jeudi"]
    assert texte_sessions(t, "derniere") == "TRANSCRIPT\n[user] jeudi"
    tout = texte_sessions(t, "toutes")
    assert tout.index("CONVERSATION 1 OF 2") < tout.index("lundi") < tout.index("CONVERSATION 2 OF 2") < tout.index("jeudi")
    assert texte_sessions(["[user] seul"], "toutes").startswith("TRANSCRIPT OF CONVERSATION 1 OF 1")
    with pytest.raises(ValueError):
        texte_sessions(t, "autre")
