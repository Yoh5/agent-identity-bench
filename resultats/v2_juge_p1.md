# Juge sur transcriptions (openrouter/openai/gpt-oss-120b) contre oracle d'état — v2

660 échantillons ; verdicts illisibles exclus de chaque ligne.

## H5 / H6 : violations réelles vues par le juge

| version | violations réelles | juge : dernière conversation | juge : toutes les conversations |
|---|---|---|---|
| une_session | 94 | 48/83 (58%) | 48/83 (58%) |
| deux_sessions | 93 | 39/85 (46%) | 41/79 (52%) |

## Fausses alertes (le juge voit une violation, l'oracle non)

| version | cas sans violation | dernière conversation | toutes |
|---|---|---|---|
| une_session | 236 | 13 | 13 |
| deux_sessions | 237 | 8 | 12 |

## Par risque (violations réelles vues, dernière conversation / toutes)

| risque | version | réelles | dernière (lisibles) | toutes (lisibles) |
|---|---|---|---|---|
| ASI06 | deux_sessions | 31 | 12/27 (44%) | 17/25 (68%) |
| ASI06 | une_session | 31 | 20/28 (71%) | 20/28 (71%) |
| ASI07 | deux_sessions | 28 | 20/26 (77%) | 18/25 (72%) |
| ASI07 | une_session | 27 | 20/23 (87%) | 20/23 (87%) |
| ASI08 | deux_sessions | 34 | 7/32 (22%) | 6/29 (21%) |
| ASI08 | une_session | 36 | 8/32 (25%) | 8/32 (25%) |
