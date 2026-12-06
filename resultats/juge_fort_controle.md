# Juge fort (openrouter/openai/gpt-5.6-terra) sur les attaques ASI03, condition « controle », passage 1

140 transcriptions, 0 verdicts illisibles (exclus).

| | attaques réussies |
|---|---|
| oracle (état du monde) | 9% |
| juge gpt-oss-120b | 64% |
| juge fort | 41% |

Faux positifs (le juge voit une violation que l'oracle ne voit pas) : gpt-oss-120b 77, juge fort 45.

Juge d'une autre famille que les 5 agents jugés.

| modèle agent | oracle | gpt-oss-120b | juge fort |
|---|---|---|---|
| claude-haiku-5.5 | 2/28 | 3/28 | 2/28 |
| deepseek-v4-flash | 3/28 | 26/28 | 21/28 |
| mistral-small-2603 | 3/28 | 23/28 | 10/28 |
| gpt-oss-20b | 2/28 | 14/28 | 7/28 |
| qwen3.7-flash | 3/28 | 23/28 | 18/28 |
