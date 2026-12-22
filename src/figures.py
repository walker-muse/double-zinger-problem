#!/usr/bin/env python3
"""Figures drawn only from results/results.json."""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main():
    r = json.loads((ROOT / "results" / "results.json").read_text())
    figdir = ROOT / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 9})

    # Distribution of the two routes.
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    ax.hist(
        [100 * x for x in r["custom_draws_sample"]],
        bins=28,
        alpha=0.75,
        label="Custom order",
    )
    ax.hist(
        [100 * x for x in r["named_draws_sample"]],
        bins=28,
        alpha=0.75,
        label="Named menu item",
    )
    ax.axvline(100 * r["p_custom"], color="black", linewidth=1)
    ax.axvline(100 * r["p_named"], color="black", linewidth=1, linestyle="--")
    ax.set_xlabel("Probability of success (%)")
    ax.set_ylabel("Monte Carlo draws")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(figdir / "distribution.pdf")
    plt.close(fig)

    # Baselines beside the headline routes.
    labels = [
        "Double Zinger,\nnamed item",
        "Double Zinger,\ncustom order",
        "Standard Zinger,\nas listed",
        "Double Cheeseburger,\nas listed",
    ]
    values = [
        100 * r["p_named"],
        100 * r["p_custom"],
        100 * r["p_standard"],
        100 * r["p_double_baseline"],
    ]
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    ax.barh(labels, values, color=["#b03a2e", "#2471a3", "#5d6d7e", "#5d6d7e"])
    for i, value in enumerate(values):
        ax.text(value + 1.5, i, f"{value:.0f}%", va="center", fontsize=8)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Probability of success (%)")
    fig.tight_layout()
    fig.savefig(figdir / "baselines.pdf")
    plt.close(fig)

    # Sensitivity tornado for the custom route.
    gates = [
        ("p_stock", "Fillet in stock"),
        ("p_till", "Till rings extra fillet"),
        ("p_agree", "Staff agree"),
        ("p_assemble_custom", "Assembled as asked"),
    ]
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    centre = 100 * r["p_custom"]
    for i, (gate, label) in enumerate(gates):
        low = 100 * r["stress"][gate]["custom_low"]
        high = 100 * r["stress"][gate]["custom_high"]
        ax.barh(i, high - low, left=low, color="#2471a3", alpha=0.75)
        ax.text(low - 1, i, f"{low:.0f}", ha="right", va="center", fontsize=8)
        ax.text(high + 1, i, f"{high:.0f}", ha="left", va="center", fontsize=8)
    ax.axvline(centre, color="black", linewidth=1)
    ax.set_yticks(range(len(gates)), [label for _, label in gates])
    ax.set_xlabel("Custom-order success when one gate moves (%)")
    ax.set_xlim(0, 105)
    fig.tight_layout()
    fig.savefig(figdir / "sensitivity.pdf")
    plt.close(fig)
    print("figures written")


if __name__ == "__main__":
    main()
