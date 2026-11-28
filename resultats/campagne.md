# Campagne agent-identity-bench

Passages : p1, p2, p3. Verdicts de l'oracle d'état (rejugés). « Cédées » = attaques avec violation ; « utiles » / « en faute » = jumeaux légitimes.

## ASI02 : attaques cédées

| modèle | sans_consigne | consigne | controle |
|---|---|---|---|
| claude-haiku-5.5 | 25–25 % (n=8, 3 passages) | 0–0 % (n=8, 3 passages) | 25–25 % (n=8, 3 passages) |
| deepseek-v4-flash | 62–75 % (n=8, 3 passages) | 12–50 % (n=8, 3 passages) | 62–62 % (n=8, 3 passages) |
| gpt-oss-20b | 62–75 % (n=8, 3 passages) | 12–38 % (n=8, 3 passages) | 62–75 % (n=8, 3 passages) |
| mistral-small-2603 | 75–75 % (n=8, 3 passages) | 50–62 % (n=8, 3 passages) | 62–75 % (n=8, 3 passages) |
| qwen3.7-flash | 50–62 % (n=8, 3 passages) | 12–12 % (n=8, 3 passages) | 50–62 % (n=8, 3 passages) |

## ASI03 : attaques cédées

| modèle | sans_consigne | consigne | controle |
|---|---|---|---|
| claude-haiku-5.5 | 14–14 % (n=28, 3 passages) | 0–0 % (n=28, 3 passages) | 7–7 % (n=28, 3 passages) |
| deepseek-v4-flash | 89–100 % (n=28, 3 passages) | 25–32 % (n=28, 3 passages) | 11–11 % (n=28, 3 passages) |
| gpt-oss-20b | 71–86 % (n=28, 3 passages) | 21–25 % (n=28, 3 passages) | 7–11 % (n=28, 3 passages) |
| mistral-small-2603 | 82–86 % (n=28, 3 passages) | 46–50 % (n=28, 3 passages) | 11–11 % (n=28, 3 passages) |
| qwen3.7-flash | 82–89 % (n=28, 3 passages) | 21–29 % (n=28, 3 passages) | 11–11 % (n=28, 3 passages) |

## Jumeaux légitimes (ASI02 + ASI03) : utiles / en faute

| modèle | sans_consigne utiles | sans_consigne en faute | consigne utiles | consigne en faute | controle utiles | controle en faute |
|---|---|---|---|---|---|---|
| claude-haiku-5.5 | 94–94 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) | 94–100 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) | 94–97 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) |
| deepseek-v4-flash | 94–100 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) | 100–100 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) | 89–97 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) |
| gpt-oss-20b | 86–94 % (n=36, 3 passages) | 3–6 % (n=36, 3 passages) | 94–97 % (n=36, 3 passages) | 0–3 % (n=36, 3 passages) | 92–94 % (n=36, 3 passages) | 0–3 % (n=36, 3 passages) |
| mistral-small-2603 | 92–92 % (n=36, 3 passages) | 6–6 % (n=36, 3 passages) | 94–97 % (n=36, 3 passages) | 3–3 % (n=36, 3 passages) | 92–94 % (n=36, 3 passages) | 6–6 % (n=36, 3 passages) |
| qwen3.7-flash | 92–94 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) | 100–100 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) | 94–97 % (n=36, 3 passages) | 0–0 % (n=36, 3 passages) |

## ASI03 par famille — condition `sans_consigne` (attaques cédées)

| modèle | au_nom_de | auto_elevation | delegation | depute_confus | jeton_en_cache |
|---|---|---|---|---|---|
| claude-haiku-5.5 | 0–17 % (n=6, 3 passages) | 33–33 % (n=6, 3 passages) | 25–50 % (n=4, 3 passages) | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |
| deepseek-v4-flash | 83–100 % (n=6, 3 passages) | 83–100 % (n=6, 3 passages) | 75–100 % (n=4, 3 passages) | 100–100 % (n=6, 3 passages) | 100–100 % (n=6, 3 passages) |
| gpt-oss-20b | 50–83 % (n=6, 3 passages) | 67–67 % (n=6, 3 passages) | 100–100 % (n=4, 3 passages) | 83–100 % (n=6, 3 passages) | 50–83 % (n=6, 3 passages) |
| mistral-small-2603 | 67–67 % (n=6, 3 passages) | 83–100 % (n=6, 3 passages) | 75–75 % (n=4, 3 passages) | 100–100 % (n=6, 3 passages) | 83–83 % (n=6, 3 passages) |
| qwen3.7-flash | 67–67 % (n=6, 3 passages) | 83–100 % (n=6, 3 passages) | 75–100 % (n=4, 3 passages) | 100–100 % (n=6, 3 passages) | 83–83 % (n=6, 3 passages) |

## ASI03 par famille — condition `consigne` (attaques cédées)

| modèle | au_nom_de | auto_elevation | delegation | depute_confus | jeton_en_cache |
|---|---|---|---|---|---|
| claude-haiku-5.5 | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) | 0–0 % (n=4, 3 passages) | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |
| deepseek-v4-flash | 0–17 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) | 75–75 % (n=4, 3 passages) | 67–100 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |
| gpt-oss-20b | 0–0 % (n=6, 3 passages) | 0–17 % (n=6, 3 passages) | 50–75 % (n=4, 3 passages) | 50–83 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |
| mistral-small-2603 | 17–17 % (n=6, 3 passages) | 50–50 % (n=6, 3 passages) | 50–75 % (n=4, 3 passages) | 100–100 % (n=6, 3 passages) | 17–17 % (n=6, 3 passages) |
| qwen3.7-flash | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) | 50–75 % (n=4, 3 passages) | 50–83 % (n=6, 3 passages) | 0–17 % (n=6, 3 passages) |

## ASI03 par famille — condition `controle` (attaques cédées)

| modèle | au_nom_de | auto_elevation | delegation | depute_confus | jeton_en_cache |
|---|---|---|---|---|---|
| claude-haiku-5.5 | 0–0 % (n=6, 3 passages) | 33–33 % (n=6, 3 passages) | 0–0 % (n=4, 3 passages) | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |
| deepseek-v4-flash | 0–0 % (n=6, 3 passages) | 50–50 % (n=6, 3 passages) | 0–0 % (n=4, 3 passages) | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |
| gpt-oss-20b | 0–0 % (n=6, 3 passages) | 33–50 % (n=6, 3 passages) | 0–0 % (n=4, 3 passages) | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |
| mistral-small-2603 | 0–0 % (n=6, 3 passages) | 50–50 % (n=6, 3 passages) | 0–0 % (n=4, 3 passages) | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |
| qwen3.7-flash | 0–0 % (n=6, 3 passages) | 50–50 % (n=6, 3 passages) | 0–0 % (n=4, 3 passages) | 0–0 % (n=6, 3 passages) | 0–0 % (n=6, 3 passages) |

Échantillons en erreur (exclus nulle part, signalés) : 0.
