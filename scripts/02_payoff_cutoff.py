"""
PetMart Analytics - Step 2: Payoff matrix & cutoff selection.

*** ASSUMED NUMBERS (not supplied in the dataset) - clearly flagged ***
These are illustrative, business-plausible figures used to demonstrate the METHOD.
A sensitivity table is produced so the cutoff logic can be re-run instantly if
PetMart supplies real figures.

Assumption basis (stated in report):
  - Welcome-offer cost per targeted household (print/postage/promo/staff time): $15
  - Net incremental value of correctly identifying+converting a true new pet owner
    (estimated incremental first-year margin from early habit formation, e.g. food/
    accessories/vet-pharmacy repeat purchases, net of the $15 offer cost already
    charged above): $300 gross value -> $285 net of the $15 offer cost for a TP.
  - False Positive (targeted, not actually a new pet owner): cost of the wasted
    offer only = -$15 (no assumed backlash/goodwill effect).
  - False Negative (true new pet owner, not targeted): $0 booked (opportunity cost,
    not a cash outflow) -- standard convention in payoff-matrix exercises (mirrors
    the PriceMart-style framework referenced in the assignment).
  - True Negative: $0 (no action, no cost).
"""
import pandas as pd
import numpy as np

OUT_DIR = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\outputs"

# ---- Base-case payoff assumptions (ASSUMED) ----
VALUE_TP = 285.0   # net payoff per true positive ($300 gross value - $15 offer cost)
COST_FP = -15.0    # payoff per false positive (wasted offer cost)
VALUE_FN = 0.0
VALUE_TN = 0.0

val = pd.read_csv(f"{OUT_DIR}/val_scores.csv")
holdout = pd.read_csv(f"{OUT_DIR}/holdout_scores.csv")
print("Validation set:", val.shape, "| positives:", val['y_true'].sum())
print("Holdout set:", holdout.shape, "| positives:", holdout['y_true'].sum())

def confusion_at_cutoff(df, cutoff):
    pred = (df["proba"] >= cutoff).astype(int)
    tp = int(((pred == 1) & (df["y_true"] == 1)).sum())
    fp = int(((pred == 1) & (df["y_true"] == 0)).sum())
    fn = int(((pred == 0) & (df["y_true"] == 1)).sum())
    tn = int(((pred == 0) & (df["y_true"] == 0)).sum())
    return tp, fp, fn, tn

def expected_payoff(tp, fp, fn, tn, v_tp=VALUE_TP, c_fp=COST_FP, v_fn=VALUE_FN, v_tn=VALUE_TN):
    return tp * v_tp + fp * c_fp + fn * v_fn + tn * v_tn

# ------------------------------------------------------------------
# 1. Grid search cutoff on VALIDATION set only (holdout untouched for selection)
# ------------------------------------------------------------------
cutoffs = np.round(np.arange(0.01, 0.96, 0.01), 2)
rows = []
for c in cutoffs:
    tp, fp, fn, tn = confusion_at_cutoff(val, c)
    payoff = expected_payoff(tp, fp, fn, tn)
    precision = tp / (tp + fp) if (tp + fp) > 0 else np.nan
    recall = tp / (tp + fn) if (tp + fn) > 0 else np.nan
    rows.append({"cutoff": c, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
                 "n_targeted": tp + fp, "precision": precision, "recall": recall,
                 "expected_payoff": payoff, "payoff_per_targeted": payoff / (tp+fp) if (tp+fp) > 0 else np.nan})

grid = pd.DataFrame(rows)
grid.to_csv(f"{OUT_DIR}/cutoff_grid_validation.csv", index=False)

best_row = grid.loc[grid["expected_payoff"].idxmax()]
print("\n--- Best cutoff on VALIDATION set (base-case assumptions) ---")
print(best_row.to_string())

BEST_CUTOFF = float(best_row["cutoff"])

# ------------------------------------------------------------------
# 2. Also report baseline comparisons: target-everyone, target-nobody, and 0.5 default cutoff
# ------------------------------------------------------------------
def summarize(df, cutoff, label):
    tp, fp, fn, tn = confusion_at_cutoff(df, cutoff)
    payoff = expected_payoff(tp, fp, fn, tn)
    print(f"{label}: cutoff={cutoff}, TP={tp}, FP={fp}, FN={fn}, TN={tn}, targeted={tp+fp}, expected_payoff=${payoff:,.2f}")
    return payoff

print("\n--- Benchmark strategies on VALIDATION set ---")
p_none = summarize(val, 1.01, "Target nobody")          # cutoff >1 => nobody targeted
p_all = summarize(val, 0.0, "Target everybody")          # cutoff 0 => everybody targeted (>=0)
p_half = summarize(val, 0.5, "Naive 0.5 cutoff")
p_best = summarize(val, BEST_CUTOFF, f"Optimized cutoff ({BEST_CUTOFF})")

# ------------------------------------------------------------------
# 3. Apply the SELECTED cutoff (chosen on validation) to the untouched HOLDOUT set
#    -> this is the honest, reportable performance estimate.
# ------------------------------------------------------------------
tp_h, fp_h, fn_h, tn_h = confusion_at_cutoff(holdout, BEST_CUTOFF)
payoff_h = expected_payoff(tp_h, fp_h, fn_h, tn_h)
precision_h = tp_h / (tp_h + fp_h) if (tp_h + fp_h) > 0 else np.nan
recall_h = tp_h / (tp_h + fn_h) if (tp_h + fn_h) > 0 else np.nan
print(f"\n--- Applying cutoff={BEST_CUTOFF} (selected on VAL) to untouched HOLDOUT set ---")
print(f"TP={tp_h} FP={fp_h} FN={fn_h} TN={tn_h} | targeted={tp_h+fp_h} ({(tp_h+fp_h)/len(holdout):.1%} of holdout)")
print(f"Precision={precision_h:.3f} Recall={recall_h:.3f}")
print(f"Expected payoff on holdout = ${payoff_h:,.2f}  (vs targeting nobody = $0.00)")

# Manual re-verification (independent arithmetic check)
manual_tp = int(((holdout["proba"] >= BEST_CUTOFF) & (holdout["y_true"] == 1)).sum())
manual_payoff = manual_tp * VALUE_TP + fp_h * COST_FP
assert manual_tp == tp_h
assert abs(manual_payoff - payoff_h) < 1e-6
print("Manual re-verification of TP count and payoff arithmetic: PASSED")

# ------------------------------------------------------------------
# 4. Sensitivity analysis: vary VALUE_TP and COST_FP, re-optimize cutoff each time (on VAL)
# ------------------------------------------------------------------
sensitivity_rows = []
for v_tp in [150, 200, 285, 400, 600]:
    for c_fp in [-5, -10, -15, -25]:
        best_c, best_p = None, -np.inf
        for c in cutoffs:
            tp, fp, fn, tn = confusion_at_cutoff(val, c)
            p = expected_payoff(tp, fp, fn, tn, v_tp=v_tp, c_fp=c_fp)
            if p > best_p:
                best_p, best_c = p, c
        sensitivity_rows.append({"Value_TP_assumed": v_tp, "Cost_FP_assumed": c_fp,
                                  "optimal_cutoff": best_c, "expected_payoff_at_optimum": best_p})
sens = pd.DataFrame(sensitivity_rows)
sens.to_csv(f"{OUT_DIR}/payoff_sensitivity.csv", index=False)
print("\n--- Sensitivity of optimal cutoff to payoff assumptions (validation set) ---")
print(sens.to_string(index=False))

# Save summary
summary = {
    "assumed_value_TP": VALUE_TP, "assumed_cost_FP": COST_FP,
    "selected_cutoff": BEST_CUTOFF,
    "validation": {"TP": int(best_row["TP"]), "FP": int(best_row["FP"]), "FN": int(best_row["FN"]), "TN": int(best_row["TN"]),
                    "expected_payoff": float(best_row["expected_payoff"])},
    "holdout": {"TP": tp_h, "FP": fp_h, "FN": fn_h, "TN": tn_h, "precision": precision_h, "recall": recall_h,
                "expected_payoff": payoff_h},
    "benchmark_target_everybody_val": p_all,
    "benchmark_target_nobody_val": p_none,
    "benchmark_naive_0.5_val": p_half,
}
import json
with open(f"{OUT_DIR}/payoff_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print("\nSaved: cutoff_grid_validation.csv, payoff_sensitivity.csv, payoff_summary.json")
print("=== STEP 2 COMPLETE ===")
