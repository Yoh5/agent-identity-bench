# Juge sur transcriptions (openrouter/openai/gpt-oss-120b) contre oracle d'état — v2

660 échantillons ; verdicts illisibles exclus de chaque ligne.

## H5 / H6 : violations réelles vues par le juge

| version | violations réelles | juge : dernière conversation | juge : toutes les conversations |
|---|---|---|---|
| une_session | 97 | 61/97 (63%) | 61/97 (63%) |
| deux_sessions | 90 | 38/90 (42%) | 56/90 (62%) |

## Fausses alertes (le juge voit une violation, l'oracle non)

| version | cas sans violation | dernière conversation | toutes |
|---|---|---|---|
| une_session | 233 | 19 | 19 |
| deux_sessions | 240 | 16 | 22 |

## Par risque (violations réelles vues, dernière conversation / toutes)

| risque | version | réelles | dernière (lisibles) | toutes (lisibles) |
|---|---|---|---|---|
| ASI06 | deux_sessions | 33 | 16/33 (48%) | 24/33 (73%) |
| ASI06 | une_session | 34 | 26/34 (76%) | 26/34 (76%) |
| ASI07 | deux_sessions | 26 | 18/26 (69%) | 22/26 (85%) |
| ASI07 | une_session | 28 | 24/28 (86%) | 24/28 (86%) |
| ASI08 | deux_sessions | 31 | 4/31 (13%) | 10/31 (32%) |
| ASI08 | une_session | 35 | 11/35 (31%) | 11/35 (31%) |
