import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT_DIR = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\outputs"
FIG_DIR = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\figures"

# --- RFM segment chart ---
profile = pd.read_csv(f"{OUT_DIR}/rfm_segment_profiles.csv", index_col=0)
profile = profile.sort_values("new_pet_owner_rate", ascending=False)
profile["new_pet_owner_rate_pct"] = profile["new_pet_owner_rate"] * 100  # was stored as a fraction (0.09), convert for display
overall_rate = 5.0  # base rate in % (verified = 0.0500 in step 4 log)

fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.bar(profile.index, profile["new_pet_owner_rate_pct"], color="#4C72B0")
ax.axhline(overall_rate, color="red", linestyle="--", label=f"Base rate ({overall_rate}%)")
ax.set_ylabel("New Pet Owner rate (%)")
ax.set_title("New-Pet-Owner Incidence by RFM Segment")
ax.set_xticklabels(profile.index, rotation=30, ha="right")
for b, n in zip(bars, profile["n_households"]):
    ax.text(b.get_x()+b.get_width()/2, b.get_height()+0.1, f"n={int(n)}", ha="center", fontsize=8)
ax.legend()
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/rfm_segment_rates.png", dpi=150)
plt.close()
print("Saved rfm_segment_rates.png")

# --- Top bundle/rule lift chart ---
pet_rules = pd.read_csv(f"{OUT_DIR}/association_rules_pet_only.csv")
# Dedup symmetric pairs (A->B and B->A have same lift) - keep first occurrence by sorted item pair
pet_rules["pair_key"] = pet_rules.apply(lambda r: tuple(sorted([r["antecedents"], r["consequents"]])), axis=1)
top_unique = pet_rules.drop_duplicates("pair_key").sort_values("lift", ascending=False).head(10)
top_unique["label"] = top_unique["antecedents"] + " -> " + top_unique["consequents"]

fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(top_unique["label"][::-1], top_unique["lift"][::-1], color="#55A868")
ax.set_xlabel("Lift")
ax.set_title("Top 10 Product Association Rules (pet-relevant items only)")
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/top_association_rules.png", dpi=150)
plt.close()
print("Saved top_association_rules.png")

# --- Targeting by segment chart ---
targeting = pd.read_csv(f"{OUT_DIR}/targeting_by_rfm_segment.csv", index_col=0)
targeting = targeting.sort_values("pct_targeted", ascending=False)
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.bar(targeting.index, targeting["pct_targeted"], color="#C44E52")
ax.set_ylabel("% of segment targeted at cutoff=0.39")
ax.set_title("Welcome-Offer Targeting Incidence by RFM Segment")
ax.set_xticklabels(targeting.index, rotation=30, ha="right")
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/targeting_by_segment.png", dpi=150)
plt.close()
print("Saved targeting_by_segment.png")
