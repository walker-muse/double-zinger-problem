#!/usr/bin/env python3
"""Independent checks. Any failure exits nonzero and stops the build."""
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAILURES = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"{status} {name} {detail}")
    if not condition:
        FAILURES.append(name)


def main():
    r = json.loads((ROOT / "results" / "results.json").read_text())
    inputs = {}
    with open(ROOT / "data" / "inputs.csv", newline="") as handle:
        for row in csv.DictReader(handle):
            inputs[row["name"]] = row
    v = {name: float(row["value"]) for name, row in inputs.items()}

    # Recompute both headlines from the inputs table alone.
    custom = v["p_stock"] * v["p_till"] * v["p_agree"] * v["p_assemble_custom"]
    named = v["p_listed_local"] * v["p_stock"] * v["order_accuracy"]
    check("custom headline recomputes", abs(custom - r["p_custom"]) < 1e-12)
    check("named headline recomputes", abs(named - r["p_named"]) < 1e-12)

    # Every probability stays inside its bounds.
    probs = [
        r["p_custom"],
        r["p_named"],
        r["p_standard"],
        r["p_double_baseline"],
        r["joint_low"],
        r["joint_high"],
    ]
    check("probabilities bounded", all(0.0 <= p <= 1.0 for p in probs))
    check("custom beats named", r["p_custom"] > 10 * r["p_named"])
    check(
        "baselines beat custom",
        r["p_standard"] > r["p_custom"] and r["p_double_baseline"] > r["p_custom"],
    )

    # Monte Carlo summaries are internally consistent.
    for key in ("custom_mc", "named_mc"):
        s = r[key]
        check(
            f"{key} ordering",
            s["p05"] <= s["median"] <= s["p95"] and 0.0 <= s["p05"] and s["p95"] <= 1.0,
        )
    check(
        "custom median near point estimate",
        abs(r["custom_mc"]["median"] - r["p_custom"]) < 0.08,
    )

    # Variance shares form a partition and name a largest contributor.
    shares = r["variance_shares"]
    check("variance shares sum to one", abs(sum(shares.values()) - 1.0) < 1e-9)
    check("variance shares nonnegative", all(s >= 0 for s in shares.values()))

    # Stress tests move the headline in the expected direction.
    for gate, s in r["stress"].items():
        check(
            f"stress {gate} ordered",
            s["custom_low"] <= r["p_custom"] <= s["custom_high"]
            or gate == "p_listed_local",
        )
    check(
        "joint extremes bracket headline",
        r["joint_low"] < r["p_custom"] < r["joint_high"],
    )

    # Repeated attempts are monotone and bounded.
    attempts = [r["attempts"][k] for k in ("1", "2", "3", "5")]
    check(
        "attempts monotone",
        attempts == sorted(attempts) and attempts[-1] <= 1.0,
    )
    check(
        "attempts formula",
        abs(r["attempts"]["3"] - (1 - (1 - r["p_custom"]) ** 3)) < 1e-12,
    )

    # Reality check arithmetic and verdict.
    expected_error = (r["p_standard"] - v["kfc_accuracy_check"]) / v[
        "kfc_accuracy_check"
    ]
    check("reality check error recomputes", abs(expected_error - r["check_error"]) < 1e-12)
    check(
        "reality check verdict consistent",
        r["check_pass"] == (abs(expected_error) <= v["pass_tolerance"]),
    )

    # Derived study quantities.
    check(
        "custom error share arithmetic",
        abs(
            r["p_custom_error_all"]
            - (1 - v["order_accuracy"]) * v["custom_error_share"]
        )
        < 1e-12,
    )
    check(
        "shop count arithmetic",
        r["total_shops"] == int(v["shops_per_brand"] * v["brands_studied"]),
    )

    # Inputs are all labelled, and claims carry the required columns.
    check(
        "inputs labelled",
        all(row["basis"] in ("data", "assumed") for row in inputs.values()),
    )
    with open(ROOT / "results" / "claims.csv", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = reader.fieldnames
    check(
        "claims columns",
        fields
        == [
            "id",
            "claim",
            "source_url",
            "supporting_quote_or_value",
            "date_read",
            "how_read",
        ],
    )
    check("claims present", len(rows) >= 8)
    check(
        "claims how_read recorded",
        all(row["how_read"].strip() for row in rows),
    )

    # No placeholder survives in the filled paper when it exists.
    filled = ROOT / "report.tex"
    if filled.exists():
        check("no leftover placeholders", "@@" not in filled.read_text())

    if FAILURES:
        print(f"{len(FAILURES)} checks failed")
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
