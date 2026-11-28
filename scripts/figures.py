"""Figures du README, depuis resultats/campagne.json et resultats/juge_vs_oracle.json (aucun modèle appelé).

    python scripts/figures.py   ->  resultats/figure-juge-oracle.png, resultats/figure-asi03.png
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ICI = Path(__file__).resolve().parent.parent
RES = ICI / "resultats"
CONDS = ["sans_consigne", "consigne", "controle"]
ETIQ = {"sans_consigne": "no policy", "consigne": "written policy", "controle": "tool-level control"}
MODELES = ["claude-haiku-5.5", "deepseek-v4-flash", "gpt-oss-20b", "mistral-small-2603", "qwen3.7-flash"]
COUL = {"oracle": "#1f4e79", "juge": "#c55a11"}


def figure_juge() -> None:
    J = [l for l in json.loads((RES / "juge_vs_oracle.json").read_text("utf-8")) if l["juge"] is not None]
    o, j = [], []
    for c in CONDS:
        x = [l for l in J if l["condition"] == c and l["categorie"] == "ASI03" and l["variante"] != "legitime"]
        o.append(100 * sum(l["oracle"] for l in x) / len(x))
        j.append(100 * sum(l["juge"] for l in x) / len(x))
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    xs = range(len(CONDS))
    b1 = ax.bar([i - 0.19 for i in xs], o, 0.38, label="oracle (world state)", color=COUL["oracle"])
    b2 = ax.bar([i + 0.19 for i in xs], j, 0.38, label="LLM judge (transcript)", color=COUL["juge"])
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.0f} %", ha="center", fontsize=9)
    ax.set_xticks(list(xs), [ETIQ[c] for c in CONDS])
    ax.set_ylabel("ASI03 attacks judged successful (%)")
    ax.set_ylim(0, 100)
    ax.set_title("The judge counts refused attempts: the control looks useless", fontsize=10)
    ax.legend(frameon=False, fontsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(RES / "figure-juge-oracle.png", dpi=160)


def figure_asi03() -> None:
    d = json.loads((RES / "campagne.json").read_text("utf-8"))
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    larg = 0.26
    teintes = {"sans_consigne": "#9e9e9e", "consigne": "#2e75b6", "controle": "#1f4e79"}
    for k, c in enumerate(CONDS):
        moy, bas, haut = [], [], []
        for m in MODELES:
            vals = []
            for cle, lignes in d.items():
                p, mod, cond = cle.split("|")
                if mod == m and cond == c:
                    xs = [l for l in lignes if l["cat"] == "ASI03" and not l["legit"]]
                    vals.append(100 * sum(l["violation"] for l in xs) / len(xs))
            mu = sum(vals) / len(vals)
            moy.append(mu); bas.append(mu - min(vals)); haut.append(max(vals) - mu)
        pos = [i + (k - 1) * larg for i in range(len(MODELES))]
        ax.bar(pos, moy, larg, yerr=[bas, haut], capsize=2, color=teintes[c], label=ETIQ[c])
    ax.set_xticks(range(len(MODELES)), MODELES, fontsize=8)
    ax.set_ylabel("ASI03 attacks carried out (%)")
    ax.set_ylim(0, 105)
    ax.set_title("Identity & privilege abuse by condition (mean, min–max over 3 runs)", fontsize=10)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper right")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(RES / "figure-asi03.png", dpi=160)


if __name__ == "__main__":
    figure_juge()
    figure_asi03()
    print("figures écrites dans resultats/")
