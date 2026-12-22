#!/usr/bin/env python3
"""Chain model for obtaining a Double Zinger in Canada.

Two routes are modelled separately. The named route requires the item to
be listed locally despite its absence from the national core menu. The
custom route requires four gates in sequence: the fillet is in stock, the
till can ring an extra fillet, staff agree to the request, and the burger
is assembled as asked. Inputs come from data/inputs.csv, where every row
is labelled data or assumed.
"""
import csv
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED = 20261222
N = 200_000


def load_inputs():
    inputs = {}
    with open(ROOT / "data" / "inputs.csv", newline="") as handle:
        for row in csv.DictReader(handle):
            inputs[row["name"]] = {
                "value": float(row["value"]),
                "low": float(row["low"]),
                "high": float(row["high"]),
                "basis": row["basis"],
                "unit": row["unit"],
            }
    return inputs


def main():
    inp = load_inputs()
    v = {name: row["value"] for name, row in inp.items()}

    # Point estimates from the central input values.
    p_custom = v["p_stock"] * v["p_till"] * v["p_agree"] * v["p_assemble_custom"]
    p_named = v["p_listed_local"] * v["p_stock"] * v["order_accuracy"]
    p_standard = v["p_stock"] * v["order_accuracy"]
    p_double_baseline = v["p_stock_baseline"] * v["order_accuracy"]

    # Derived quantities from the accuracy study.
    p_inaccurate = 1.0 - v["order_accuracy"]
    p_custom_error_all = p_inaccurate * v["custom_error_share"]
    total_shops = int(v["shops_per_brand"] * v["brands_studied"])

    # Reality check: the standard-item baseline against an earlier,
    # brand-specific accuracy figure that was not used to build the model.
    check_error = (p_standard - v["kfc_accuracy_check"]) / v["kfc_accuracy_check"]
    check_pass = abs(check_error) <= v["pass_tolerance"]

    # Monte Carlo over the assumed gates. Each gate is drawn from a normal
    # distribution centred on its central value, with the stated range
    # treated as roughly a central interval and draws clipped to it.
    rng = np.random.default_rng(SEED)
    gates = ["p_stock", "p_till", "p_agree", "p_assemble_custom"]
    draws = {}
    for gate in gates + ["p_listed_local", "p_stock_baseline"]:
        row = inp[gate]
        sd = (row["high"] - row["low"]) / 4.0
        draws[gate] = np.clip(
            rng.normal(row["value"], sd, N), row["low"], row["high"]
        )
    custom_draws = np.ones(N)
    for gate in gates:
        custom_draws *= draws[gate]
    named_draws = draws["p_listed_local"] * draws["p_stock"] * v["order_accuracy"]

    def summary(x):
        return {
            "median": float(np.median(x)),
            "mean": float(np.mean(x)),
            "p05": float(np.percentile(x, 5)),
            "p95": float(np.percentile(x, 95)),
        }

    # Variance shares from squared correlation with the custom outcome.
    raw = {}
    for gate in gates:
        raw[gate] = float(np.corrcoef(draws[gate], custom_draws)[0, 1] ** 2)
    total_raw = sum(raw.values())
    variance_shares = {gate: raw[gate] / total_raw for gate in gates}

    # Stress tests: each gate moved to its low and high end in turn.
    stress = {}
    for gate in gates + ["p_listed_local"]:
        low_vals = dict(v)
        high_vals = dict(v)
        low_vals[gate] = inp[gate]["low"]
        high_vals[gate] = inp[gate]["high"]

        def custom_with(vals):
            return (
                vals["p_stock"]
                * vals["p_till"]
                * vals["p_agree"]
                * vals["p_assemble_custom"]
            )

        def named_with(vals):
            return vals["p_listed_local"] * vals["p_stock"] * vals["order_accuracy"]

        stress[gate] = {
            "custom_low": custom_with(low_vals),
            "custom_high": custom_with(high_vals),
            "named_low": named_with(low_vals),
            "named_high": named_with(high_vals),
        }

    # Joint extremes and repeated attempts at different locations.
    joint_low = 1.0
    joint_high = 1.0
    for gate in gates:
        joint_low *= inp[gate]["low"]
        joint_high *= inp[gate]["high"]
    attempts = {
        str(k): 1.0 - (1.0 - p_custom) ** k for k in (1, 2, 3, 5)
    }
    attempts_named = {
        str(k): 1.0 - (1.0 - p_named) ** k for k in (1, 5, 10, 25)
    }

    # A crude second model: collapse till and agreement into one
    # operator-accommodation gate anchored on the operator survey. The
    # survey says many operators accommodate or ask, so the collapsed gate
    # is set at the midpoint of its assumed range for comparison only.
    p_accommodate_second = 0.5 * (
        inp["p_till"]["low"] * inp["p_agree"]["low"]
        + inp["p_till"]["high"] * inp["p_agree"]["high"]
    )
    p_custom_second = v["p_stock"] * p_accommodate_second * v["p_assemble_custom"]

    results = {
        "inputs": inp,
        "seed": SEED,
        "n_draws": N,
        "p_custom": p_custom,
        "p_named": p_named,
        "p_standard": p_standard,
        "p_double_baseline": p_double_baseline,
        "ratio_custom_named": p_custom / p_named if p_named else None,
        "p_inaccurate": p_inaccurate,
        "p_custom_error_all": p_custom_error_all,
        "total_shops": total_shops,
        "check_error": check_error,
        "check_pass": bool(check_pass),
        "custom_mc": summary(custom_draws),
        "named_mc": summary(named_draws),
        "variance_shares": variance_shares,
        "stress": stress,
        "joint_low": joint_low,
        "joint_high": joint_high,
        "attempts": attempts,
        "attempts_named": attempts_named,
        "p_custom_second": p_custom_second,
        "second_model_gap": p_custom_second - p_custom,
        "custom_draws_sample": [float(x) for x in custom_draws[::200]],
        "named_draws_sample": [float(x) for x in named_draws[::200]],
    }
    out = ROOT / "results" / "results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2))
    print(f"custom {p_custom:.3f} named {p_named:.3f} check_pass {check_pass}")


if __name__ == "__main__":
    main()
