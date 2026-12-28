"""
PetMart Analytics - Step 4: RFM segmentation + integration with New_Pet_Owner model scores.
Snapshot date = 2026-06-30 (per Data Dictionary instruction).
"""
import pandas as pd
import numpy as np

OUT_DIR = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\outputs"
SNAPSHOT_DATE = pd.Timestamp("2026-06-30")

df = pd.read_csv(f"{OUT_DIR}/scored_full_dataset.csv")
df["Last_Order_Date"] = pd.to_datetime(df["Last_Order_Date"])
# Recency already computed in step 1 but recompute independently here as a cross-check
df["Recency_Days_check"] = (SNAPSHOT_DATE - df["Last_Order_Date"]).dt.days
assert (df["Recency_Days_check"] == df["Recency_Days"]).all(), "Recency mismatch between steps"
print("Recency recomputation cross-check: PASSED")

# ------------------------------------------------------------------
# Quintile scores: R scored so LOWER recency (more recent) = HIGHER score (5)
# ------------------------------------------------------------------
df["R_score"] = pd.qcut(df["Recency_Days"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
df["F_score"] = pd.qcut(df["Frequency_Orders"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
df["M_score"] = pd.qcut(df["Monetary_Total"], 5, labels=[1, 2, 3, 4, 5]).astype(int)
df["RFM_sum"] = df["R_score"] + df["F_score"] + df["M_score"]

# Verify quintiles are roughly balanced (~2000 each out of 10000)
print("\nR_score distribution:", df["R_score"].value_counts().sort_index().to_dict())
print("F_score distribution:", df["F_score"].value_counts().sort_index().to_dict())
print("M_score distribution:", df["M_score"].value_counts().sort_index().to_dict())

# Spot-check: household with lowest Recency_Days should have R_score=5; highest should have R_score=1
min_rec_idx = df["Recency_Days"].idxmin()
max_rec_idx = df["Recency_Days"].idxmax()
print(f"\nSpot check -> min Recency_Days={df.loc[min_rec_idx,'Recency_Days']} has R_score={df.loc[min_rec_idx,'R_score']} (expect 5)")
print(f"Spot check -> max Recency_Days={df.loc[max_rec_idx,'Recency_Days']} has R_score={df.loc[max_rec_idx,'R_score']} (expect 1)")
assert df.loc[min_rec_idx, "R_score"] == 5
assert df.loc[max_rec_idx, "R_score"] == 1

# ------------------------------------------------------------------
# Segment rules (standard RFM heuristic, adapted; stated explicitly for transparency)
# ------------------------------------------------------------------
def segment(row):
    r, f, m = row["R_score"], row["F_score"], row["M_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 3 and m >= 3:
        return "Loyal Customers"
    if r >= 4 and f <= 2:
        return "New / Promising"
    if r <= 2 and f >= 4 and m >= 4:
        return "At Risk (High Value)"
    if r <= 2 and f <= 2 and m <= 2:
        return "Hibernating / Lost"
    return "Needs Attention"

df["RFM_Segment"] = df.apply(segment, axis=1)
seg_counts = df["RFM_Segment"].value_counts()
print("\nRFM segment counts:")
print(seg_counts)
print("Sum of segment counts == 10000:", seg_counts.sum() == 10000)
assert seg_counts.sum() == 10000

# ------------------------------------------------------------------
# Segment profiles: avg Recency/Frequency/Monetary, New_Pet_Owner rate, model_proba avg
# ------------------------------------------------------------------
profile = df.groupby("RFM_Segment").agg(
    n_households=("HouseholdID", "count"),
    avg_recency_days=("Recency_Days", "mean"),
    avg_frequency=("Frequency_Orders", "mean"),
    avg_monetary=("Monetary_Total", "mean"),
    new_pet_owner_rate=("New_Pet_Owner", "mean"),
    avg_model_proba=("model_proba", "mean"),
).sort_values("new_pet_owner_rate", ascending=False)

# Manual re-verification of one segment's rate (BEFORE rounding for display)
champions = df[df["RFM_Segment"] == "Champions"]
manual_rate = champions["New_Pet_Owner"].sum() / len(champions)
assert abs(manual_rate - profile.loc["Champions", "new_pet_owner_rate"]) < 1e-9
print("Manual re-verification of Champions segment New_Pet_Owner rate: PASSED")

profile_rounded = profile.round(2)
print("\n--- RFM segment profiles ---")
print(profile_rounded.to_string())

overall_rate = df["New_Pet_Owner"].mean()
print(f"\nOverall New_Pet_Owner rate (base rate): {overall_rate:.4f}")

profile_rounded.to_csv(f"{OUT_DIR}/rfm_segment_profiles.csv")
df.to_csv(f"{OUT_DIR}/scored_full_dataset_with_rfm.csv", index=False)

print("\nSaved: rfm_segment_profiles.csv, scored_full_dataset_with_rfm.csv")
print("=== STEP 4 COMPLETE ===")
