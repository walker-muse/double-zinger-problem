#!/usr/bin/env python3
"""Fill @@PLACEHOLDERS@@ in report.template.tex from results/results.json.

Stops on any leftover placeholder or unused key, so the prose can never
drift from the model.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

GATE_LABELS = [
    ("p_stock", "Fillet in stock"),
    ("p_till", "Till rings an extra fillet"),
    ("p_agree", "Staff agree to the request"),
    ("p_assemble_custom", "Assembled as asked"),
    ("p_listed_local", "Listed locally despite the core menu"),
]


def pct(x, digits=0):
    return f"{100 * x:.{digits}f}"


def build_values(r):
    inp = r["inputs"]
    v = {name: row["value"] for name, row in inp.items()}
    values = {
        "P_CUSTOM": pct(r["p_custom"]),
        "P_CUSTOM_EXACT": pct(r["p_custom"], 1),
        "P_NAMED": pct(r["p_named"], 1),
        "P_STANDARD": pct(r["p_standard"]),
        "P_DOUBLE_BASE": pct(r["p_double_baseline"]),
        "RATIO": f"{r['ratio_custom_named']:.0f}",
        "CUSTOM_MEDIAN": pct(r["custom_mc"]["median"]),
        "CUSTOM_P05": pct(r["custom_mc"]["p05"]),
        "CUSTOM_P95": pct(r["custom_mc"]["p95"]),
        "NAMED_MEDIAN": pct(r["named_mc"]["median"], 1),
        "NAMED_P05": pct(r["named_mc"]["p05"], 1),
        "NAMED_P95": pct(r["named_mc"]["p95"], 1),
        "JOINT_LOW": pct(r["joint_low"]),
        "JOINT_HIGH": pct(r["joint_high"]),
        "ATTEMPT_2": pct(r["attempts"]["2"]),
        "ATTEMPT_3": pct(r["attempts"]["3"]),
        "ATTEMPT_5": pct(r["attempts"]["5"]),
        "NAMED_ATTEMPT_10": pct(r["attempts_named"]["10"]),
        "NAMED_ATTEMPT_25": pct(r["attempts_named"]["25"]),
        "ACCURACY": pct(v["order_accuracy"], 1),
        "INACCURATE": pct(r["p_inaccurate"], 1),
        "CUSTOM_ERROR_SHARE": pct(v["custom_error_share"]),
        "CUSTOM_ERROR_ALL": pct(r["p_custom_error_all"], 1),
        "SHOPS_PER_BRAND": f"{int(v['shops_per_brand'])}",
        "BRANDS": f"{int(v['brands_studied'])}",
        "TOTAL_SHOPS": f"{r['total_shops']:,}",
        "CONSUMERS_MODIFY": pct(v["consumers_modify"]),
        "OPERATORS_ACCOMMODATE": pct(v["operators_accommodate"]),
        "OPERATORS_ASK": pct(v["operators_ask"]),
        "ZINGER_PRICE_LOW": f"{v['zinger_price_low']:.2f}",
        "ZINGER_PRICE_HIGH": f"{v['zinger_price_high']:.2f}",
        "DOUBLE_CHEESE_LOW": f"{v['double_cheeseburger_price_low']:.2f}",
        "DOUBLE_CHEESE_HIGH": f"{v['double_cheeseburger_price_high']:.2f}",
        "CHECK_ACCURACY": pct(v["kfc_accuracy_check"]),
        "CHECK_ERROR": f"{100 * r['check_error']:+.1f}",
        "CHECK_TOLERANCE": pct(v["pass_tolerance"]),
        "CHECK_VERDICT": "passed" if r["check_pass"] else "failed",
        "SECOND_MODEL": pct(r["p_custom_second"]),
        "SECOND_GAP": f"{100 * r['second_model_gap']:+.0f}",
        "N_DRAWS": f"{r['n_draws']:,}",
    }
    for gate, _label in GATE_LABELS:
        row = inp[gate]
        key = gate.upper()
        values[key] = pct(row["value"])
        values[key + "_LOW"] = pct(row["low"])
        values[key + "_HIGH"] = pct(row["high"])
        if gate in r["variance_shares"]:
            values[key + "_SHARE"] = pct(r["variance_shares"][gate])
    base = inp["p_stock_baseline"]
    values["P_STOCK_BASELINE"] = pct(base["value"])
    values["P_STOCK_BASELINE_LOW"] = pct(base["low"])
    values["P_STOCK_BASELINE_HIGH"] = pct(base["high"])
    # Input table rows, generated so the table cannot drift either.
    rows = []
    display = [
        ("order_accuracy", "Drive-thru order accuracy, all brands"),
        ("custom_error_share", "Customization share of inaccurate orders"),
        ("consumers_modify", "Consumers who modify an order"),
        ("operators_accommodate", "Operators who accommodate quietly"),
        ("operators_ask", "Operators who ask about changes"),
        ("p_stock", "Fillet in stock at lunch"),
        ("p_till", "Till can ring an extra fillet"),
        ("p_agree", "Staff agree to the request"),
        ("p_assemble_custom", "Assembled as asked"),
        ("p_listed_local", "Listed locally despite the core menu"),
        ("p_stock_baseline", "Baseline item in stock"),
    ]
    for name, label in display:
        row = inp[name]
        if row["low"] == row["high"]:
            span = f"{pct(row['value'], 1)}\\%"
        else:
            span = (
                f"{pct(row['value'])}\\% "
                f"({pct(row['low'])} to {pct(row['high'])})"
            )
        basis = "Data" if row["basis"] == "data" else "Assumed"
        rows.append(f"{label} & {span} & {basis}\\\\")
    values["INPUT_ROWS"] = "\n".join(rows)
    # Stress table rows.
    stress_rows = []
    for gate, label in GATE_LABELS:
        s = r["stress"][gate]
        stress_rows.append(
            f"{label} & {pct(s['custom_low'])}\\% & {pct(s['custom_high'])}\\% "
            f"& {pct(s['named_low'], 1)}\\% & {pct(s['named_high'], 1)}\\%\\\\"
        )
    values["STRESS_ROWS"] = "\n".join(stress_rows)
    # Baseline table rows.
    values["BASELINE_ROWS"] = "\n".join(
        [
            f"Double Zinger as a named menu item & {pct(r['p_named'], 1)}\\%\\\\",
            f"Double Zinger as a custom order & {pct(r['p_custom'])}\\%\\\\",
            f"Standard Zinger as listed & {pct(r['p_standard'])}\\%\\\\",
            f"Double Cheeseburger as listed & {pct(r['p_double_baseline'])}\\%\\\\",
        ]
    )
    return values


def main():
    results = json.loads((ROOT / "results" / "results.json").read_text())
    values = build_values(results)
    template = (ROOT / "report.template.tex").read_text()
    used = set(re.findall(r"@@(\w+)@@", template))
    missing = used - set(values)
    spare = set(values) - used
    if missing:
        sys.exit(f"no value for placeholders: {sorted(missing)}")
    if spare:
        sys.exit(f"unused values, prose has drifted: {sorted(spare)}")
    filled = re.sub(r"@@(\w+)@@", lambda m: values[m.group(1)], template)
    assert "@@" not in filled
    (ROOT / "report.tex").write_text(filled)
    print(f"filled {len(used)} placeholders")


if __name__ == "__main__":
    main()
