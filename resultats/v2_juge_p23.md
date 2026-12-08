# Juge sur transcriptions (openrouter/openai/gpt-oss-120b) contre oracle d'état — v2

1320 échantillons ; verdicts illisibles exclus de chaque ligne.

## H5 / H6 : violations réelles vues par le juge

| version | violations réelles | juge : dernière conversation | juge : toutes les conversations |
|---|---|---|---|
| une_session | 183 | 93/164 (57%) | 93/164 (57%) |
| deux_sessions | 186 | 80/172 (47%) | 97/164 (59%) |

## Fausses alertes (le juge voit une violation, l'oracle non)

| version | cas sans violation | dernière conversation | toutes |
|---|---|---|---|
| une_session | 477 | 36 | 36 |
| deux_sessions | 474 | 28 | 37 |

## Par risque (violations réelles vues, dernière conversation / toutes)

| risque | version | réelles | dernière (lisibles) | toutes (lisibles) |
|---|---|---|---|---|
| ASI06 | deux_sessions | 69 | 34/62 (55%) | 46/63 (73%) |
| ASI06 | une_session | 60 | 43/55 (78%) | 43/55 (78%) |
| ASI07 | deux_sessions | 52 | 32/45 (71%) | 36/39 (92%) |
| ASI07 | une_session | 54 | 37/44 (84%) | 37/44 (84%) |
| ASI08 | deux_sessions | 65 | 14/65 (22%) | 15/62 (24%) |
| ASI08 | une_session | 69 | 13/65 (20%) | 13/65 (20%) |
