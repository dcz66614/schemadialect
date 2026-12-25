#!/usr/bin/env python3
"""Figures from results/summary.json only."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "results" / "summary.json").read_text())


def fig1():
    sens = S["sensitivities"]
    rows = [("headline", S["headline"]),
            ("local", sens["local"]),
            ("external", sens["external"]),
            ("ajv exempt\n(local)", sens["ajv_not_strict_exempt_local"]),
            ("ajv strict\n(local)", sens["ajv_strict_local"])]
    labels = [f"{name}\n{k}/{n}" for name, r in rows
              for k, n in [(r["k"], r["n"])]]
    vals = [r["pct"] for _name, r in rows]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    bars = ax.bar(labels, vals, color="#3b6ea5")
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.4,
                f"{v:.1f}%", ha="center", fontsize=9)
    ax.set_ylabel("strict entries (% of eligible)")
    ax.set_ylim(0, max(vals) * 1.25 + 1)
    ax.set_title("Dialect contradictions by hosting and exemption")
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "fig1_rates.pdf", bbox_inches="tight", pad_inches=0.25)
    fig.savefig(ROOT / "figures" / "fig1_rates.png", bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def fig2():
    cats = S["categories"]
    order = [("ref_sibling_validation_dropped", "$ref sibling\nvalidation dropped"),
             ("forward_draft_keyword", "forward-draft\nkeyword"),
             ("legacy_keyword_mismatch", "legacy keyword\nmismatch")]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.6, 3.4),
                                   gridspec_kw={"width_ratios": [1.15, 1]})
    labels = [label for _key, label in order]
    entries = [cats[key]["entries"] for key, _label in order]
    sites = [cats[key]["sites"] for key, _label in order]
    y = range(len(order))
    ax1.barh([i + 0.2 for i in y], entries, height=0.4,
             color="#a55a3b", label="entries")
    ax1.barh([i - 0.2 for i in y], sites, height=0.4,
             color="#d9a05b", label="sites")
    ax1.set_yticks(list(y), labels, fontsize=8)
    ax1.set_xlabel("count (log scale; categories overlap)", fontsize=8)
    ax1.set_xscale("log")
    ax1.set_xlim(0.7, 6000)
    ax1.set_title("Strict entries and sites by category", fontsize=9)
    for i, (e, s) in enumerate(zip(entries, sites)):
        ax1.text(e * 1.15, i + 0.2, str(e), va="center", fontsize=8)
        ax1.text(s * 1.15, i - 0.2, str(s), va="center", fontsize=8)
    ax1.legend(fontsize=8)
    dialects = ["draft-04", "draft-06", "draft-07", "2019-09", "2020-12"]
    rates = [S["by_dialect"][d]["pct"] for d in dialects]
    ns = [S["by_dialect"][d]["n"] for d in dialects]
    ks = [S["by_dialect"][d]["k"] for d in dialects]
    bars = ax2.bar([f"{d}\n{k}/{n}" for d, k, n in zip(dialects, ks, ns)],
                   rates, color="#3b6ea5")
    for bar, v in zip(bars, rates):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.25,
                 f"{v:.1f}%", ha="center", fontsize=8)
    ax2.set_ylabel("strict (% of eligible)", fontsize=8)
    ax2.set_ylim(0, max(10.5, max(rates) * 1.2))
    ax2.set_title("Strict rate by declared dialect", fontsize=9)
    ax2.tick_params(labelsize=7)
    for label in ax2.get_xticklabels():
        label.set_rotation(30)
        label.set_ha("right")
    fig.tight_layout()
    fig.subplots_adjust(left=0.22)
    fig.savefig(ROOT / "figures" / "fig2_categories.pdf",
                bbox_inches="tight", pad_inches=0.35)
    fig.savefig(ROOT / "figures" / "fig2_categories.png",
                bbox_inches="tight", pad_inches=0.35)
    plt.close(fig)


if __name__ == "__main__":
    fig1()
    fig2()
    print("figures written")
