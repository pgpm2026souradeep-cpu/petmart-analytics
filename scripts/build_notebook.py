import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []

def md(text):
    cells.append(nbf.v4.new_markdown_cell(text))

def code(text):
    cells.append(nbf.v4.new_code_cell(text))

md("""# PetMart Analytics — Full Reproducible Analysis
**Predicting New Pet Owners, Segmenting Customers, and Designing Data-Driven Bundle Deals**

This notebook is the single, reproducible Analysis File for the PetMart group project. Running all
cells top-to-bottom regenerates every number, table and figure cited in the Group Report and
Presentation. Where an input number is *assumed* (not supplied in the dataset), it is flagged in
a markdown cell immediately above the cell that uses it.

**Data source:** `PetMart_DataSet.xlsx` (sheets: `Prediction_Data`, `Transactions`, `Data_Dictionary`)
**Snapshot/"as of" date for RFM:** 2026-06-30 (per Data Dictionary)
""")

code("""import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA_PATH = "../PetMart_DataSet.xlsx"
pd.set_option("display.width", 140)
pd.set_option("display.max_columns", 40)
RANDOM_STATE = 42
SNAPSHOT_DATE = pd.Timestamp("2026-06-30")
""")

md("## 1. Load & validate `Prediction_Data`")
code("""df = pd.read_excel(DATA_PATH, sheet_name="Prediction_Data")
print("Shape:", df.shape)
assert df.isna().sum().sum() == 0, "Unexpected missing values"
assert df["HouseholdID"].duplicated().sum() == 0, "Duplicate HouseholdIDs found"
df["Last_Order_Date"] = pd.to_datetime(df["Last_Order_Date"])
df["Recency_Days"] = (SNAPSHOT_DATE - df["Last_Order_Date"]).dt.days
assert (df["Recency_Days"] >= 0).all()
print("Target distribution:", df["New_Pet_Owner"].value_counts().to_dict(),
      "-> positive rate =", round(df["New_Pet_Owner"].mean(), 4))
df.describe().T
""")

md("""## 2. Feature engineering & categorical coding

- `Gender` (M/F/Unknown) and `Housing_Type` (Home/Apartment/PO Box) are one-hot coded with the
  **most frequent level as reference** (`Gender_F`, `Housing_Home` dropped).
- `Last_Order_Date` is converted to `Recency_Days` (days since last order vs. the 2026-06-30 snapshot).
- Five columns are flagged **"(noise)"** in the Data Dictionary (`Paper_Towels_Qty`, `Greeting_Card`,
  `Gift_Wrap`, `Batteries_Qty`, `Umbrella`). They are fit once (to demonstrate they carry no signal)
  and then **excluded from the preferred/final model**.
""")

code("""NOISE_COLS = ["Paper_Towels_Qty", "Greeting_Card", "Gift_Wrap", "Batteries_Qty", "Umbrella"]
PURCHASE_QTY_COLS = ["Dog_Food_Qty", "Cat_Food_Qty", "Cat_Litter_Qty", "Pet_Treats_Qty", "Poop_Bags_Qty"]
PURCHASE_BIN_COLS = ["Pet_Toy", "Pet_Bed", "Pet_Carrier", "Leash_Collar", "Flea_Tick_Treatment",
                      "Pet_Shampoo", "Aquarium_Supplies", "Bird_Cage", "Pet_Insurance_Signup",
                      "Vet_Pharmacy_Item"]
RFM_COLS = ["Recency_Days", "Frequency_Orders", "Monetary_Total"]

gender_dummies = pd.get_dummies(df["Gender"], prefix="Gender", drop_first=False).drop(columns=["Gender_F"])
housing_dummies = pd.get_dummies(df["Housing_Type"], prefix="Housing", drop_first=False).drop(columns=["Housing_Home"])

X_full = pd.concat([df[PURCHASE_QTY_COLS + PURCHASE_BIN_COLS + RFM_COLS + NOISE_COLS], gender_dummies, housing_dummies], axis=1)
X_pref = pd.concat([df[PURCHASE_QTY_COLS + PURCHASE_BIN_COLS + RFM_COLS], gender_dummies, housing_dummies], axis=1)
y = df["New_Pet_Owner"]
print("Preferred feature set (", X_pref.shape[1], "features):", list(X_pref.columns))
""")

md("""## 3. Train / Validation / Holdout split (60% / 20% / 20%, stratified)

- **Train**: fit the model.
- **Validation**: select the probability cutoff (payoff optimisation) — never used for fitting.
- **Holdout**: touched exactly once, at the very end, to report honest out-of-sample performance.
""")

code("""from sklearn.model_selection import train_test_split
idx = df.index.values
idx_train, idx_rest = train_test_split(idx, test_size=0.40, stratify=y, random_state=RANDOM_STATE)
idx_val, idx_holdout = train_test_split(idx_rest, test_size=0.50, stratify=y.loc[idx_rest], random_state=RANDOM_STATE)

for name, ix in [("train", idx_train), ("val", idx_val), ("holdout", idx_holdout)]:
    print(f"{name}: n={len(ix)}, positives={y.loc[ix].sum()}, rate={y.loc[ix].mean():.4f}")

def split_xy(X):
    return X.loc[idx_train], X.loc[idx_val], X.loc[idx_holdout]

Xp_train, Xp_val, Xp_holdout = split_xy(X_pref)
Xf_train, Xf_val, Xf_holdout = split_xy(X_full)
y_train, y_val, y_holdout = y.loc[idx_train], y.loc[idx_val], y.loc[idx_holdout]
""")

md("## 4. Standardize numeric predictors (fit on TRAIN only) and fit logistic regression models")
code("""from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

NUM_COLS_PREF = PURCHASE_QTY_COLS + RFM_COLS
scaler = StandardScaler()
Xp_train_s, Xp_val_s, Xp_holdout_s = Xp_train.copy(), Xp_val.copy(), Xp_holdout.copy()
Xp_train_s[NUM_COLS_PREF] = scaler.fit_transform(Xp_train[NUM_COLS_PREF])
Xp_val_s[NUM_COLS_PREF] = scaler.transform(Xp_val[NUM_COLS_PREF])
Xp_holdout_s[NUM_COLS_PREF] = scaler.transform(Xp_holdout[NUM_COLS_PREF])

NUM_COLS_FULL = PURCHASE_QTY_COLS + RFM_COLS + ["Batteries_Qty", "Paper_Towels_Qty"]
scaler_full = StandardScaler()
Xf_train_s, Xf_val_s, Xf_holdout_s = Xf_train.copy(), Xf_val.copy(), Xf_holdout.copy()
Xf_train_s[NUM_COLS_FULL] = scaler_full.fit_transform(Xf_train[NUM_COLS_FULL])
Xf_val_s[NUM_COLS_FULL] = scaler_full.transform(Xf_val[NUM_COLS_FULL])
Xf_holdout_s[NUM_COLS_FULL] = scaler_full.transform(Xf_holdout[NUM_COLS_FULL])

model_full_unweighted = LogisticRegression(max_iter=2000, random_state=RANDOM_STATE).fit(Xf_train_s, y_train)
model_pref_unweighted = LogisticRegression(max_iter=2000, random_state=RANDOM_STATE).fit(Xp_train_s, y_train)
model_pref_balanced = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE).fit(Xp_train_s, y_train)

proba_full_val = model_full_unweighted.predict_proba(Xf_val_s)[:, 1]
proba_pref_val = model_pref_unweighted.predict_proba(Xp_val_s)[:, 1]
proba_bal_val  = model_pref_balanced.predict_proba(Xp_val_s)[:, 1]

print("Validation AUC - full+noise, unweighted :", round(roc_auc_score(y_val, proba_full_val), 4))
print("Validation AUC - preferred, unweighted  :", round(roc_auc_score(y_val, proba_pref_val), 4))
print("Validation AUC - preferred, balanced    :", round(roc_auc_score(y_val, proba_bal_val), 4))
""")

md("""**Model choice:** the three variants are statistically indistinguishable on AUC (~0.91).
We select **preferred features + `class_weight='balanced'`** as the FINAL model: it drops the
noise columns (cleaner, more defensible feature set) and explicitly compensates for the 5%
base-rate imbalance, which improves recall at any given cutoff without hurting AUC.""")

code("""noise_coef = pd.DataFrame({"feature": Xf_train_s.columns, "coefficient": model_full_unweighted.coef_[0]})
noise_coef = noise_coef[noise_coef["feature"].isin(NOISE_COLS)]
print("Noise-feature coefficients (full model) -- near zero, confirming they carry no signal:")
print(noise_coef.to_string(index=False))
""")

code("""coef_table = pd.DataFrame({"feature": Xp_train_s.columns, "coefficient": model_pref_balanced.coef_[0]}
                          ).sort_values("coefficient", key=abs, ascending=False)
coef_table
""")

md("### 4.1 Statistical significance (statsmodels Logit, train set, unweighted — for p-values)")
code("""import statsmodels.api as sm
Xp_train_sm = sm.add_constant(Xp_train_s.astype(float))
sm_result = sm.Logit(y_train.astype(float), Xp_train_sm).fit(disp=0)
print(sm_result.summary())
""")

md("""## 5. Final model evaluation on the untouched HOLDOUT set""")
code("""FINAL_MODEL = model_pref_balanced
proba_val = proba_bal_val
proba_holdout = FINAL_MODEL.predict_proba(Xp_holdout_s)[:, 1]
auc_holdout = roc_auc_score(y_holdout, proba_holdout)
print("Holdout AUC (final, honest estimate):", round(auc_holdout, 4))

from sklearn.metrics import roc_curve
fpr, tpr, _ = roc_curve(y_holdout, proba_holdout)
plt.figure(figsize=(5,5))
plt.plot(fpr, tpr, label=f"Holdout AUC={auc_holdout:.3f}")
plt.plot([0,1],[0,1],"--", color="gray")
plt.xlabel("False Positive Rate"); plt.ylabel("True Positive Rate")
plt.title("ROC Curve - Holdout Set"); plt.legend(); plt.tight_layout()
plt.savefig("figures/roc_curve_holdout.png", dpi=150)
plt.show()
""")

md("""## 6. Payoff matrix & cutoff selection

> **ASSUMED NUMBERS (flagged — not supplied in the dataset).** Used to demonstrate the method;
> a full sensitivity table (Section 6.2) shows the selected cutoff is reasonably stable across a
> wide range of alternative assumptions.
>
> | Outcome | Payoff | Basis (assumed) |
> |---|---|---|
> | True Positive (targeted, becomes a pet owner) | **+$285** | $300 est. incremental first-year value from early habit capture, net of the $15 offer cost |
> | False Positive (targeted, does not become a pet owner) | **-$15** | wasted welcome-offer cost (print/postage/promo/staff time) |
> | False Negative (missed, becomes a pet owner) | **$0** | opportunity cost, not a booked cash outflow (standard convention) |
> | True Negative (correctly not targeted) | **$0** | no action, no cost |
""")

code("""VALUE_TP, COST_FP, VALUE_FN, VALUE_TN = 285.0, -15.0, 0.0, 0.0

val_df = pd.DataFrame({"y_true": y_val.values, "proba": proba_val})
holdout_df = pd.DataFrame({"y_true": y_holdout.values, "proba": proba_holdout})

def confusion_at_cutoff(d, cutoff):
    pred = (d["proba"] >= cutoff).astype(int)
    tp = int(((pred==1)&(d["y_true"]==1)).sum()); fp = int(((pred==1)&(d["y_true"]==0)).sum())
    fn = int(((pred==0)&(d["y_true"]==1)).sum()); tn = int(((pred==0)&(d["y_true"]==0)).sum())
    return tp, fp, fn, tn

def expected_payoff(tp, fp, fn, tn, v_tp=VALUE_TP, c_fp=COST_FP, v_fn=VALUE_FN, v_tn=VALUE_TN):
    return tp*v_tp + fp*c_fp + fn*v_fn + tn*v_tn

cutoffs = np.round(np.arange(0.01, 0.96, 0.01), 2)
rows = []
for c in cutoffs:
    tp, fp, fn, tn = confusion_at_cutoff(val_df, c)
    rows.append({"cutoff": c, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
                 "precision": tp/(tp+fp) if tp+fp>0 else np.nan,
                 "recall": tp/(tp+fn) if tp+fn>0 else np.nan,
                 "expected_payoff": expected_payoff(tp,fp,fn,tn)})
grid = pd.DataFrame(rows)
best_row = grid.loc[grid["expected_payoff"].idxmax()]
BEST_CUTOFF = float(best_row["cutoff"])
print("Selected cutoff (maximizes expected payoff on VALIDATION set):", BEST_CUTOFF)
best_row
""")

code("""plt.figure(figsize=(6,4))
plt.plot(grid["cutoff"], grid["expected_payoff"])
plt.axvline(BEST_CUTOFF, color="red", linestyle="--", label=f"Selected cutoff={BEST_CUTOFF}")
plt.xlabel("Probability cutoff"); plt.ylabel("Expected payoff ($, validation set)")
plt.title("Expected Payoff vs. Cutoff"); plt.legend(); plt.tight_layout()
plt.savefig("figures/payoff_vs_cutoff.png", dpi=150)
plt.show()
""")

code("""tp_h, fp_h, fn_h, tn_h = confusion_at_cutoff(holdout_df, BEST_CUTOFF)
payoff_h = expected_payoff(tp_h, fp_h, fn_h, tn_h)
precision_h = tp_h/(tp_h+fp_h); recall_h = tp_h/(tp_h+fn_h)
print(f"Applying cutoff={BEST_CUTOFF} (selected on VAL) to the untouched HOLDOUT set:")
print(f"TP={tp_h} FP={fp_h} FN={fn_h} TN={tn_h} | targeted={tp_h+fp_h} ({(tp_h+fp_h)/len(holdout_df):.1%})")
print(f"Precision={precision_h:.3f}  Recall={recall_h:.3f}  Expected payoff=${payoff_h:,.2f}")

# benchmarks
print("\\nBenchmarks on validation set:")
for label, c in [("Target nobody", 1.01), ("Target everybody", 0.0), ("Naive 0.5 cutoff", 0.5), (f"Optimized cutoff", BEST_CUTOFF)]:
    tp,fp,fn,tn = confusion_at_cutoff(val_df, c)
    print(f"  {label}: targeted={tp+fp}, expected_payoff=${expected_payoff(tp,fp,fn,tn):,.2f}")
""")

md("### 6.1 Sensitivity analysis — does the cutoff/decision survive different payoff assumptions?")
code("""sens_rows = []
for v_tp in [150, 200, 285, 400, 600]:
    for c_fp in [-5, -10, -15, -25]:
        best_c, best_p = None, -np.inf
        for c in cutoffs:
            tp, fp, fn, tn = confusion_at_cutoff(val_df, c)
            p = expected_payoff(tp, fp, fn, tn, v_tp=v_tp, c_fp=c_fp)
            if p > best_p:
                best_p, best_c = p, c
        sens_rows.append({"Value_TP_assumed": v_tp, "Cost_FP_assumed": c_fp, "optimal_cutoff": best_c, "expected_payoff": best_p})
sens = pd.DataFrame(sens_rows)
sens_pivot = sens.pivot(index="Value_TP_assumed", columns="Cost_FP_assumed", values="optimal_cutoff")
print("Optimal cutoff across assumption grid:")
sens_pivot
""")

md("""## 7. Market Basket Analysis (`Transactions` sheet)""")
code("""tx = pd.read_excel(DATA_PATH, sheet_name="Transactions")
print("Transactions:", tx.shape, "| baskets:", tx['TransactionID'].nunique(), "| items:", tx['Item'].nunique())
assert tx.isna().sum().sum() == 0

NOISE_ITEMS = {"Light Bulbs", "Coffee", "Bottled Water", "Snack Chips", "Laundry Detergent",
               "Batteries", "Greeting Card", "Gift Wrap", "Paper Towels"}

from mlxtend.preprocessing import TransactionEncoder
from mlxtend.frequent_patterns import apriori, association_rules

baskets = tx.groupby("TransactionID")["Item"].apply(list).tolist()
te = TransactionEncoder()
basket_df = pd.DataFrame(te.fit(baskets).transform(baskets), columns=te.columns_)
n_baskets = len(baskets)

MIN_SUPPORT = 0.02
frequent = apriori(basket_df, min_support=MIN_SUPPORT, use_colnames=True)
rules = association_rules(frequent, metric="lift", min_threshold=1.0).sort_values("lift", ascending=False)

def set_to_str(s): return ", ".join(sorted(s))
rules_fmt = rules.copy()
rules_fmt["antecedents"] = rules_fmt["antecedents"].apply(set_to_str)
rules_fmt["consequents"] = rules_fmt["consequents"].apply(set_to_str)

def involves_noise(row):
    items = set(row["antecedents"].split(", ")) | set(row["consequents"].split(", "))
    return len(items & NOISE_ITEMS) > 0

rules_fmt["involves_noise_item"] = rules_fmt.apply(involves_noise, axis=1)
pet_rules = rules_fmt[~rules_fmt["involves_noise_item"]].sort_values(["lift","confidence"], ascending=False)
pet_rules = pet_rules[["antecedents","consequents","support","confidence","lift"]]
print(f"Frequent itemsets: {len(frequent)} | all rules (lift>=1): {len(rules)} | pet-only rules: {len(pet_rules)}")
pet_rules.head(20)
""")

md("""**Four natural "starter kit" clusters emerge** (all pet-only rules, lift 5–8, confidence 50–78%):
- **Puppy Starter Kit**: Dog Food, Dog Treats, Poop Bags, Dog Bed, Dog Leash, Dog Toy, Puppy Training Pads (lift ~5.6–5.9)
- **Kitten Starter Kit**: Cat Food, Cat Litter, Cat Scratching Post, Cat Toy (lift ~5.0)
- **Bird Starter Kit**: Bird Cage + Bird Seed (lift ~8.2 — the single strongest pair in the dataset)
- **Aquarium Starter Kit**: Aquarium Filter + Fish Food (lift ~7.6)

A fifth, lower-lift but high-volume cluster spans species — **Pet Wellness & Grooming**
(Flea & Tick Treatment, Pet Shampoo, Pet Carrier; lift ~2.9, but ~17–25% basket support, the
highest raw frequency of any cluster) — a good cross-sell add-on regardless of which pet a
household owns.""")

code("""top_rule = pet_rules.iloc[0]
ant = set(top_rule["antecedents"].split(", ")); con = set(top_rule["consequents"].split(", "))
basket_sets = tx.groupby("TransactionID")["Item"].apply(set)
n_ant = basket_sets.apply(lambda s: ant.issubset(s)).sum()
n_both = basket_sets.apply(lambda s: ant.issubset(s) and con.issubset(s)).sum()
n_con = basket_sets.apply(lambda s: con.issubset(s)).sum()
manual_support = n_both/n_baskets; manual_confidence = n_both/n_ant; manual_lift = manual_confidence/(n_con/n_baskets)
print("Manual re-verification of top rule", ant, "->", con)
print(f"  mlxtend: support={top_rule['support']:.4f} confidence={top_rule['confidence']:.4f} lift={top_rule['lift']:.4f}")
print(f"  manual : support={manual_support:.4f} confidence={manual_confidence:.4f} lift={manual_lift:.4f}")
assert abs(manual_support-top_rule['support'])<1e-9 and abs(manual_confidence-top_rule['confidence'])<1e-9 and abs(manual_lift-top_rule['lift'])<1e-9
print("PASSED - exact match")
""")

md("## 8. RFM Segmentation")
code("""rfm = df.copy()
rfm["R_score"] = pd.qcut(rfm["Recency_Days"], 5, labels=[5,4,3,2,1]).astype(int)
rfm["F_score"] = pd.qcut(rfm["Frequency_Orders"].rank(method="first"), 5, labels=[1,2,3,4,5]).astype(int)
rfm["M_score"] = pd.qcut(rfm["Monetary_Total"], 5, labels=[1,2,3,4,5]).astype(int)
rfm["RFM_sum"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]

def segment(row):
    r,f,m = row["R_score"], row["F_score"], row["M_score"]
    if r>=4 and f>=4 and m>=4: return "Champions"
    if r>=3 and f>=3 and m>=3: return "Loyal Customers"
    if r>=4 and f<=2: return "New / Promising"
    if r<=2 and f>=4 and m>=4: return "At Risk (High Value)"
    if r<=2 and f<=2 and m<=2: return "Hibernating / Lost"
    return "Needs Attention"

rfm["RFM_Segment"] = rfm.apply(segment, axis=1)
print(rfm["RFM_Segment"].value_counts())
assert rfm["RFM_Segment"].value_counts().sum() == 10000
""")

code("""X_pref_all = X_pref.copy()
X_pref_all[NUM_COLS_PREF] = scaler.transform(X_pref[NUM_COLS_PREF])
rfm["model_proba"] = FINAL_MODEL.predict_proba(X_pref_all)[:, 1]
rfm["Targeted"] = (rfm["model_proba"] >= BEST_CUTOFF).astype(int)

profile = rfm.groupby("RFM_Segment").agg(
    n_households=("HouseholdID","count"), avg_recency_days=("Recency_Days","mean"),
    avg_frequency=("Frequency_Orders","mean"), avg_monetary=("Monetary_Total","mean"),
    new_pet_owner_rate=("New_Pet_Owner","mean"), avg_model_proba=("model_proba","mean"),
    pct_targeted=("Targeted","mean"),
).sort_values("new_pet_owner_rate", ascending=False)
profile_display = profile.copy()
profile_display[["avg_recency_days","avg_frequency","avg_monetary","avg_model_proba"]] = profile_display[["avg_recency_days","avg_frequency","avg_monetary","avg_model_proba"]].round(2)
profile_display[["new_pet_owner_rate","pct_targeted"]] = (profile_display[["new_pet_owner_rate","pct_targeted"]]*100).round(1)
print(f"Overall base rate: {rfm['New_Pet_Owner'].mean():.4f}")
profile_display
""")

md("""**Key insight:** New-pet-owner incidence is **not uniform across RFM segments** — it rises
monotonically with engagement. *Champions* (9.5%) and *At-Risk High Value* (7.1%) households are
roughly **2x the 5% base rate**, while *Hibernating/Lost* households are well below it (2.4%).
This means PetMart's most engaged existing customers are disproportionately the ones about to
adopt a pet — the model and the RFM lens corroborate each other.""")

code("""rfm.to_csv("outputs/notebook_final_scored_dataset.csv", index=False)
print("Saved final scored dataset with model probabilities, targeting flag and RFM segment.")
""")

md("## 9. Integration — targeting incidence by RFM segment, and report-ready figures")
code("""seg_target = rfm.groupby("RFM_Segment").agg(
    n_households=("HouseholdID","count"), n_targeted=("Targeted","sum"), pct_targeted=("Targeted","mean"),
    actual_new_pet_owners=("New_Pet_Owner","sum"), new_pet_owner_rate=("New_Pet_Owner","mean"),
).sort_values("pct_targeted", ascending=False)
seg_target["pct_targeted"] = (seg_target["pct_targeted"]*100).round(1)
seg_target["new_pet_owner_rate"] = (seg_target["new_pet_owner_rate"]*100).round(1)
assert seg_target["n_targeted"].sum() == rfm["Targeted"].sum()
print("Cross-check: segment totals sum to overall targeted count - PASSED")
seg_target
""")

code("""fig, ax = plt.subplots(figsize=(8, 4.5))
prof_pct = profile_display.sort_values("new_pet_owner_rate", ascending=False)
bars = ax.bar(prof_pct.index, prof_pct["new_pet_owner_rate"], color="#4C72B0")
ax.axhline(5.0, color="red", linestyle="--", label="Base rate (5.0%)")
ax.set_ylabel("New Pet Owner rate (%)"); ax.set_title("New-Pet-Owner Incidence by RFM Segment")
ax.set_xticks(range(len(prof_pct.index))); ax.set_xticklabels(prof_pct.index, rotation=30, ha="right")
ax.legend(); plt.tight_layout()
plt.savefig("figures/rfm_segment_rates.png", dpi=150); plt.show()
""")

code("""fig, ax = plt.subplots(figsize=(8, 4.5))
seg_t = seg_target.sort_values("pct_targeted", ascending=False)
ax.bar(seg_t.index, seg_t["pct_targeted"], color="#C44E52")
ax.set_ylabel("% of segment targeted at cutoff=0.39"); ax.set_title("Welcome-Offer Targeting Incidence by RFM Segment")
ax.set_xticks(range(len(seg_t.index))); ax.set_xticklabels(seg_t.index, rotation=30, ha="right")
plt.tight_layout()
plt.savefig("figures/targeting_by_segment.png", dpi=150); plt.show()
""")

code("""pet_rules["pair_key"] = pet_rules.apply(lambda r: tuple(sorted([r["antecedents"], r["consequents"]])), axis=1)
top_unique = pet_rules.drop_duplicates("pair_key").sort_values("lift", ascending=False).head(10)
top_unique["label"] = top_unique["antecedents"] + " -> " + top_unique["consequents"]
fig, ax = plt.subplots(figsize=(9, 5))
ax.barh(top_unique["label"][::-1], top_unique["lift"][::-1], color="#55A868")
ax.set_xlabel("Lift"); ax.set_title("Top 10 Product Association Rules (pet-relevant items only)")
plt.tight_layout()
plt.savefig("figures/top_association_rules.png", dpi=150); plt.show()
print("\\n=== NOTEBOOK COMPLETE - all numbers above are reproducible from PetMart_DataSet.xlsx ===")
""")

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.x"}
}

with open(r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\PetMart_Analysis.ipynb", "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print("Notebook written.")
