"""
PetMart Analytics - Step 1: Data prep, train/val/holdout split, logistic regression,
payoff matrix & cutoff selection.
All numeric outputs are printed so they can be independently re-verified.
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (confusion_matrix, roc_auc_score, roc_curve,
                              classification_report, precision_recall_curve)
import json

DATA_PATH = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_DataSet.xlsx"
OUT_DIR = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\outputs"
FIG_DIR = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\figures"

RANDOM_STATE = 42
SNAPSHOT_DATE = pd.Timestamp("2026-06-30")

# ------------------------------------------------------------------
# 1. Load
# ------------------------------------------------------------------
df = pd.read_excel(DATA_PATH, sheet_name="Prediction_Data")
print("Loaded Prediction_Data:", df.shape)
assert df.isna().sum().sum() == 0, "Unexpected missing values"
assert df["HouseholdID"].duplicated().sum() == 0, "Duplicate HouseholdIDs found"

df["Last_Order_Date"] = pd.to_datetime(df["Last_Order_Date"])
df["Recency_Days"] = (SNAPSHOT_DATE - df["Last_Order_Date"]).dt.days
assert (df["Recency_Days"] >= 0).all(), "Negative recency - date logic error"

# ------------------------------------------------------------------
# 2. Feature set
#    Noise columns flagged explicitly in the Data Dictionary as "(noise)":
#    Paper_Towels_Qty, Greeting_Card, Gift_Wrap, Batteries_Qty, Umbrella
#    These are kept in the FULL model (so the model/report can show they
#    carry ~zero signal) but excluded from the FINAL/preferred model.
# ------------------------------------------------------------------
NOISE_COLS = ["Paper_Towels_Qty", "Greeting_Card", "Gift_Wrap", "Batteries_Qty", "Umbrella"]

PURCHASE_QTY_COLS = ["Dog_Food_Qty", "Cat_Food_Qty", "Cat_Litter_Qty", "Pet_Treats_Qty", "Poop_Bags_Qty"]
PURCHASE_BIN_COLS = ["Pet_Toy", "Pet_Bed", "Pet_Carrier", "Leash_Collar", "Flea_Tick_Treatment",
                      "Pet_Shampoo", "Aquarium_Supplies", "Bird_Cage", "Pet_Insurance_Signup",
                      "Vet_Pharmacy_Item"]
RFM_COLS = ["Recency_Days", "Frequency_Orders", "Monetary_Total"]
CAT_COLS = ["Gender", "Housing_Type"]

# Dummy-code categoricals; reference categories = most frequent level (drop_first on sorted-by-freq)
gender_dummies = pd.get_dummies(df["Gender"], prefix="Gender", drop_first=False)
gender_dummies = gender_dummies.drop(columns=["Gender_F"])  # F = reference (most frequent)
housing_dummies = pd.get_dummies(df["Housing_Type"], prefix="Housing", drop_first=False)
housing_dummies = housing_dummies.drop(columns=["Housing_Home"])  # Home = reference (most frequent)

X_full = pd.concat([
    df[PURCHASE_QTY_COLS + PURCHASE_BIN_COLS + RFM_COLS + NOISE_COLS],
    gender_dummies, housing_dummies
], axis=1)

X_pref = pd.concat([
    df[PURCHASE_QTY_COLS + PURCHASE_BIN_COLS + RFM_COLS],
    gender_dummies, housing_dummies
], axis=1)

y = df["New_Pet_Owner"]

print("\nFull feature set:", list(X_full.columns))
print("Preferred (noise-excluded) feature set:", list(X_pref.columns))
print("\nTarget distribution:", y.value_counts().to_dict(), "-> positive rate =", round(y.mean(), 4))

# ------------------------------------------------------------------
# 3. Train / Validation / Holdout split (60/20/20, stratified)
# ------------------------------------------------------------------
idx = df.index.values
idx_train, idx_rest = train_test_split(idx, test_size=0.40, stratify=y, random_state=RANDOM_STATE)
idx_val, idx_holdout = train_test_split(idx_rest, test_size=0.50, stratify=y.loc[idx_rest], random_state=RANDOM_STATE)

print("\nSplit sizes -> train:", len(idx_train), "val:", len(idx_val), "holdout:", len(idx_holdout))
for name, ix in [("train", idx_train), ("val", idx_val), ("holdout", idx_holdout)]:
    rate = y.loc[ix].mean()
    print(f"  {name}: n={len(ix)}, positives={y.loc[ix].sum()}, rate={rate:.4f}")

def split_xy(X):
    return X.loc[idx_train], X.loc[idx_val], X.loc[idx_holdout]

Xp_train, Xp_val, Xp_holdout = split_xy(X_pref)
Xf_train, Xf_val, Xf_holdout = split_xy(X_full)
y_train, y_val, y_holdout = y.loc[idx_train], y.loc[idx_val], y.loc[idx_holdout]

# ------------------------------------------------------------------
# 4. Standardize numeric features (fit on train only) - helps LR stability/coeff comparability
# ------------------------------------------------------------------
from sklearn.preprocessing import StandardScaler

NUM_COLS_PREF = PURCHASE_QTY_COLS + RFM_COLS  # scale counts/RFM; leave 0/1 dummies and binaries unscaled
scaler = StandardScaler()
Xp_train_s = Xp_train.copy()
Xp_val_s = Xp_val.copy()
Xp_holdout_s = Xp_holdout.copy()
Xp_train_s[NUM_COLS_PREF] = scaler.fit_transform(Xp_train[NUM_COLS_PREF])
Xp_val_s[NUM_COLS_PREF] = scaler.transform(Xp_val[NUM_COLS_PREF])
Xp_holdout_s[NUM_COLS_PREF] = scaler.transform(Xp_holdout[NUM_COLS_PREF])

# ------------------------------------------------------------------
# 5. Fit models: (a) full feature set incl. noise, unweighted  (b) preferred set, class_weight='balanced')
# ------------------------------------------------------------------
NUM_COLS_FULL = PURCHASE_QTY_COLS + RFM_COLS + ["Batteries_Qty", "Paper_Towels_Qty"]
scaler_full = StandardScaler()
Xf_train_s = Xf_train.copy(); Xf_val_s = Xf_val.copy(); Xf_holdout_s = Xf_holdout.copy()
Xf_train_s[NUM_COLS_FULL] = scaler_full.fit_transform(Xf_train[NUM_COLS_FULL])
Xf_val_s[NUM_COLS_FULL] = scaler_full.transform(Xf_val[NUM_COLS_FULL])
Xf_holdout_s[NUM_COLS_FULL] = scaler_full.transform(Xf_holdout[NUM_COLS_FULL])

model_full_unweighted = LogisticRegression(max_iter=2000, random_state=RANDOM_STATE)
model_full_unweighted.fit(Xf_train_s, y_train)

model_pref_unweighted = LogisticRegression(max_iter=2000, random_state=RANDOM_STATE)
model_pref_unweighted.fit(Xp_train_s, y_train)

model_pref_balanced = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE)
model_pref_balanced.fit(Xp_train_s, y_train)

def evaluate(model, X, y_true, label):
    proba = model.predict_proba(X)[:, 1]
    auc = roc_auc_score(y_true, proba)
    print(f"  [{label}] AUC = {auc:.4f}")
    return proba, auc

print("\n--- Validation AUC comparison ---")
proba_full_val, auc_full = evaluate(model_full_unweighted, Xf_val_s, y_val, "Full+noise, unweighted (VAL)")
proba_pref_val, auc_pref = evaluate(model_pref_unweighted, Xp_val_s, y_val, "Preferred, unweighted (VAL)")
proba_bal_val, auc_bal = evaluate(model_pref_balanced, Xp_val_s, y_val, "Preferred, class_weight=balanced (VAL)")

# Coefficients of preferred (balanced) model, for interpretation
coef_table = pd.DataFrame({
    "feature": Xp_train_s.columns,
    "coefficient": model_pref_balanced.coef_[0]
}).sort_values("coefficient", key=abs, ascending=False)
print("\nPreferred (balanced) model coefficients, sorted by |coef|:")
print(coef_table.to_string(index=False))

# Noise-feature coefficients from the full model, to demonstrate they are near-zero/non-significant
noise_coef = pd.DataFrame({
    "feature": Xf_train_s.columns,
    "coefficient": model_full_unweighted.coef_[0]
})
noise_coef = noise_coef[noise_coef["feature"].isin(NOISE_COLS)]
print("\nNoise-feature coefficients (full model):")
print(noise_coef.to_string(index=False))

# ------------------------------------------------------------------
# 6. Statsmodels logistic regression for p-values / significance (preferred, unweighted, train set)
# ------------------------------------------------------------------
import statsmodels.api as sm
Xp_train_sm = sm.add_constant(Xp_train_s.astype(float))
sm_model = sm.Logit(y_train.astype(float), Xp_train_sm)
sm_result = sm_model.fit(disp=0)
print("\n--- Statsmodels Logit summary (preferred features, TRAIN only, unweighted) ---")
print(sm_result.summary())

# Save key artifacts
coef_table.to_csv(f"{OUT_DIR}/model_coefficients_preferred_balanced.csv", index=False)
noise_coef.to_csv(f"{OUT_DIR}/noise_feature_coefficients.csv", index=False)
with open(f"{OUT_DIR}/statsmodels_summary.txt", "w") as f:
    f.write(str(sm_result.summary()))

print("\nAUCs -> full+noise:", round(auc_full,4), "| preferred:", round(auc_pref,4), "| preferred balanced:", round(auc_bal,4))

# ------------------------------------------------------------------
# 7. Chosen model = preferred features, class_weight='balanced' (best AUC among comparable, no noise,
#    handles imbalance). Refit on train, keep probas on val & holdout for cutoff work.
# ------------------------------------------------------------------
FINAL_MODEL = model_pref_balanced
proba_val = proba_bal_val
proba_holdout = FINAL_MODEL.predict_proba(Xp_holdout_s)[:, 1]
auc_holdout = roc_auc_score(y_holdout, proba_holdout)
print("\nFINAL chosen model: preferred features + class_weight='balanced'")
print("Holdout AUC (touched ONLY here, for final reporting):", round(auc_holdout, 4))

# Save probabilities + true labels for validation & holdout for the next script (payoff/cutoff)
val_out = pd.DataFrame({"HouseholdID": df.loc[idx_val, "HouseholdID"].values,
                         "y_true": y_val.values, "proba": proba_val})
holdout_out = pd.DataFrame({"HouseholdID": df.loc[idx_holdout, "HouseholdID"].values,
                             "y_true": y_holdout.values, "proba": proba_holdout})
val_out.to_csv(f"{OUT_DIR}/val_scores.csv", index=False)
holdout_out.to_csv(f"{OUT_DIR}/holdout_scores.csv", index=False)

# Also save full scored dataset (for RFM integration later) using the final model on ALL rows
# (purely for descriptive segment profiling, not for re-claiming holdout performance)
X_pref_all_s = X_pref.copy()
X_pref_all_s[NUM_COLS_PREF] = scaler.transform(X_pref[NUM_COLS_PREF])
proba_all = FINAL_MODEL.predict_proba(X_pref_all_s)[:, 1]
df["model_proba"] = proba_all
df["split"] = "train"
df.loc[idx_val, "split"] = "val"
df.loc[idx_holdout, "split"] = "holdout"
df.to_csv(f"{OUT_DIR}/scored_full_dataset.csv", index=False)

print("\nSaved: val_scores.csv, holdout_scores.csv, scored_full_dataset.csv, model_coefficients_preferred_balanced.csv, noise_feature_coefficients.csv, statsmodels_summary.txt")
print("\n=== STEP 1 COMPLETE ===")
