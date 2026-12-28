"""
PetMart Analytics - Step 3: Market Basket Analysis on Transactions sheet.
"""
import pandas as pd
import numpy as np
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder

DATA_PATH = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_DataSet.xlsx"
OUT_DIR = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project\outputs"

tx = pd.read_excel(DATA_PATH, sheet_name="Transactions")
print("Transactions loaded:", tx.shape)
assert tx.isna().sum().sum() == 0
n_baskets = tx["TransactionID"].nunique()
print("Unique baskets:", n_baskets, "| unique items:", tx["Item"].nunique())

# Items that are clearly non-pet "noise" items (parallel to the noise columns in Prediction_Data)
NOISE_ITEMS = {"Light Bulbs", "Coffee", "Bottled Water", "Snack Chips", "Laundry Detergent",
               "Batteries", "Greeting Card", "Gift Wrap", "Paper Towels"}
all_items = set(tx["Item"].unique())
pet_items = all_items - NOISE_ITEMS
print(f"\n{len(all_items)} total items -> {len(NOISE_ITEMS & all_items)} flagged as non-pet noise, {len(pet_items)} pet-relevant")
print("Noise items present:", sorted(NOISE_ITEMS & all_items))

# ------------------------------------------------------------------
# Build basket x item one-hot matrix
# ------------------------------------------------------------------
baskets = tx.groupby("TransactionID")["Item"].apply(list).tolist()
te = TransactionEncoder()
te_ary = te.fit(baskets).transform(baskets)
basket_df = pd.DataFrame(te_ary, columns=te.columns_)
print("\nBasket matrix shape:", basket_df.shape)
assert basket_df.shape[0] == n_baskets

# Independent re-check: item support should match raw value_counts / n_baskets
raw_support = tx["Item"].value_counts() / n_baskets
derived_support = basket_df.mean().sort_values(ascending=False)
check = (raw_support.sort_index() - derived_support.sort_index()).abs().max()
print("Max abs diff between raw and derived item support (sanity check):", check)
assert check < 1e-9

# ------------------------------------------------------------------
# Apriori on ALL items (incl noise) -> then separately on pet-only items
# ------------------------------------------------------------------
MIN_SUPPORT = 0.02   # >= 2% of baskets (>=80 of 4000) - reasonable given 27 items / avg basket size 3.6
frequent = apriori(basket_df, min_support=MIN_SUPPORT, use_colnames=True)
print(f"\nFrequent itemsets (min_support={MIN_SUPPORT}): {len(frequent)}")

rules = association_rules(frequent, metric="lift", min_threshold=1.0)
rules = rules.sort_values("lift", ascending=False)
print(f"Rules with lift >= 1.0: {len(rules)}")

# Keep 1-to-1 and small antecedent/consequent rules, format sets as strings for readability
def set_to_str(s):
    return ", ".join(sorted(s))

rules_fmt = rules.copy()
rules_fmt["antecedents"] = rules_fmt["antecedents"].apply(set_to_str)
rules_fmt["consequents"] = rules_fmt["consequents"].apply(set_to_str)
rules_fmt = rules_fmt[["antecedents", "consequents", "antecedent support", "consequent support",
                        "support", "confidence", "lift"]]
rules_fmt.to_csv(f"{OUT_DIR}/association_rules_all.csv", index=False)

# Flag which rules involve ONLY pet-relevant items (exclude any rule touching a noise item)
def involves_noise(row):
    items_in_rule = set(row["antecedents"].split(", ")) | set(row["consequents"].split(", "))
    return len(items_in_rule & NOISE_ITEMS) > 0

rules_fmt["involves_noise_item"] = rules_fmt.apply(involves_noise, axis=1)
pet_rules = rules_fmt[~rules_fmt["involves_noise_item"]].copy()
pet_rules = pet_rules.sort_values(["lift", "confidence"], ascending=False)
pet_rules.to_csv(f"{OUT_DIR}/association_rules_pet_only.csv", index=False)

print(f"\nPet-only rules (noise-item rules excluded): {len(pet_rules)}")
print("\nTop 15 pet-only rules by lift:")
print(pet_rules.head(15).to_string(index=False))

# Manual re-verification of ONE top rule's numbers from raw transaction data
top = pet_rules.iloc[0]
ant_items = set(top["antecedents"].split(", "))
con_items = set(top["consequents"].split(", "))
basket_item_sets = tx.groupby("TransactionID")["Item"].apply(set)
n_ant = basket_item_sets.apply(lambda s: ant_items.issubset(s)).sum()
n_both = basket_item_sets.apply(lambda s: ant_items.issubset(s) and con_items.issubset(s)).sum()
n_con = basket_item_sets.apply(lambda s: con_items.issubset(s)).sum()
manual_support = n_both / n_baskets
manual_confidence = n_both / n_ant
manual_lift = manual_confidence / (n_con / n_baskets)
print(f"\nManual re-verification of top rule {ant_items} -> {con_items}:")
print(f"  mlxtend:  support={top['support']:.4f} confidence={top['confidence']:.4f} lift={top['lift']:.4f}")
print(f"  manual:   support={manual_support:.4f} confidence={manual_confidence:.4f} lift={manual_lift:.4f}")
assert abs(manual_support - top["support"]) < 1e-9
assert abs(manual_confidence - top["confidence"]) < 1e-9
assert abs(manual_lift - top["lift"]) < 1e-9
print("  Manual re-verification: PASSED (exact match)")

# Basket size & item frequency summary (for report descriptive stats)
basket_sizes = tx.groupby("TransactionID").size()
print("\nBasket size distribution:")
print(basket_sizes.describe())

item_support = pd.DataFrame({"item": derived_support.index, "support": derived_support.values,
                              "is_noise": [i in NOISE_ITEMS for i in derived_support.index]})
item_support.to_csv(f"{OUT_DIR}/item_support.csv", index=False)

print("\nSaved: association_rules_all.csv, association_rules_pet_only.csv, item_support.csv")
print("=== STEP 3 COMPLETE ===")
