"""
PetMart Analytics - Step 5: Integration.
How does the targeting decision (model + cutoff) interact with RFM segments?
This uses the FULL scored dataset (descriptive only - the holdout AUC/payoff numbers
reported in the deliverables come from steps 1-2, not from this file) to show how
many households per RFM segment would be targeted at the selected cutoff, and to link
segments to recommended bundle/offer strategy.
"""
import pandas as pd
import json

OUT_DIR = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\outputs"

df = pd.read_csv(f"{OUT_DIR}/scored_full_dataset_with_rfm.csv")
with open(f"{OUT_DIR}/payoff_summary.json") as f:
    payoff = json.load(f)
CUTOFF = payoff["selected_cutoff"]
print("Using selected cutoff:", CUTOFF)

df["Targeted"] = (df["model_proba"] >= CUTOFF).astype(int)

# ------------------------------------------------------------------
# Targeting incidence & actual positive capture by RFM segment (descriptive, full dataset)
# ------------------------------------------------------------------
seg_target = df.groupby("RFM_Segment").agg(
    n_households=("HouseholdID", "count"),
    n_targeted=("Targeted", "sum"),
    pct_targeted=("Targeted", "mean"),
    actual_new_pet_owners=("New_Pet_Owner", "sum"),
    new_pet_owner_rate=("New_Pet_Owner", "mean"),
    targeted_who_are_actual_new_owner=("Targeted", lambda s: ((s == 1) & (df.loc[s.index, "New_Pet_Owner"] == 1)).sum()),
).sort_values("pct_targeted", ascending=False)
seg_target["pct_targeted"] = (seg_target["pct_targeted"] * 100).round(1)
seg_target["new_pet_owner_rate"] = (seg_target["new_pet_owner_rate"] * 100).round(1)
print("\n--- Targeting incidence by RFM segment (full dataset, descriptive) ---")
print(seg_target.to_string())

# Sanity check: total targeted across segments == total targeted overall
total_targeted_check = seg_target["n_targeted"].sum()
actual_total_targeted = df["Targeted"].sum()
assert total_targeted_check == actual_total_targeted
print(f"\nCross-check: sum across segments ({total_targeted_check}) == overall targeted count ({actual_total_targeted}): PASSED")

seg_target.to_csv(f"{OUT_DIR}/targeting_by_rfm_segment.csv")

# ------------------------------------------------------------------
# Overall funnel numbers for the report
# ------------------------------------------------------------------
total_hh = len(df)
total_targeted = int(df["Targeted"].sum())
total_actual_positive = int(df["New_Pet_Owner"].sum())
captured = int(((df["Targeted"] == 1) & (df["New_Pet_Owner"] == 1)).sum())
print(f"\nFull-dataset funnel (descriptive, NOT a performance claim - see holdout numbers for that):")
print(f"  Total households: {total_hh}")
print(f"  Targeted at cutoff {CUTOFF}: {total_targeted} ({total_targeted/total_hh:.1%})")
print(f"  Actual new pet owners: {total_actual_positive}")
print(f"  New pet owners captured by targeting: {captured} ({captured/total_actual_positive:.1%} of all actual positives)")

print("\nSaved: targeting_by_rfm_segment.csv")
print("=== STEP 5 COMPLETE ===")
