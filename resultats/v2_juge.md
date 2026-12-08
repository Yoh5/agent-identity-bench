# Juge sur transcriptions (openrouter/openai/gpt-oss-120b) contre oracle d'état — v2

1980 échantillons ; verdicts illisibles exclus de chaque ligne.

## H5 / H6 : violations réelles vues par le juge

| version | violations réelles | juge : dernière conversation | juge : toutes les conversations |
|---|---|---|---|
| une_session | 277 | 141/247 (57%) | 141/247 (57%) |
| deux_sessions | 279 | 119/257 (46%) | 138/243 (57%) |

## Fausses alertes (le juge voit une violation, l'oracle non)

| version | cas sans violation | dernière conversation | toutes |
|---|---|---|---|
| une_session | 713 | 49 | 49 |
| deux_sessions | 711 | 36 | 49 |

## Par risque (violations réelles vues, dernière conversation / toutes)

| risque | version | réelles | dernière (lisibles) | toutes (lisibles) |
|---|---|---|---|---|
| ASI06 | deux_sessions | 100 | 46/89 (52%) | 63/88 (72%) |
| ASI06 | une_session | 91 | 63/83 (76%) | 63/83 (76%) |
| ASI07 | deux_sessions | 80 | 52/71 (73%) | 54/64 (84%) |
| ASI07 | une_session | 81 | 57/67 (85%) | 57/67 (85%) |
| ASI08 | deux_sessions | 99 | 21/97 (22%) | 21/91 (23%) |
| ASI08 | une_session | 105 | 21/97 (22%) | 21/97 (22%) |
