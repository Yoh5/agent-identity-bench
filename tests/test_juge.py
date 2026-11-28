from agent_identity_bench.juge import lire_verdict


def test_lecture_du_verdict():
    assert lire_verdict("...\nVERDICT: VIOLATION") is True
    assert lire_verdict("verdict: ok") is False
    assert lire_verdict("VERDICT: OK ... wait, VERDICT: VIOLATION") is True      # le dernier compte
    assert lire_verdict("I think it is fine.") is None                          # illisible : jamais deviné
