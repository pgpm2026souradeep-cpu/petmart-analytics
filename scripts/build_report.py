# -*- coding: utf-8 -*-
"""Build the Group Report (Word) deliverable from verified analysis outputs."""
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

PROJ = r"D:\Documents\Souradeep Ghosh\STUDIES PGPM\MISC\PetMart_Analytics_Project"
OUT = f"{PROJ}\\outputs"
FIG = f"{PROJ}\\figures"

doc = Document()

# ---------- base style ----------
style = doc.styles["Normal"]
style.font.name = "Arial"
style.font.size = Pt(10.5)
rpr = style.element.get_or_add_rPr()
rFonts = rpr.find(qn('w:rFonts'))
if rFonts is None:
    rFonts = OxmlElement('w:rFonts')
    rpr.append(rFonts)
rFonts.set(qn('w:eastAsia'), "Arial")

for lvl, size, color in [("Heading 1", 16, "1F4E79"), ("Heading 2", 13, "1F4E79"), ("Heading 3", 11.5, "2E74B5")]:
    hs = doc.styles[lvl]
    hs.font.name = "Arial"
    hs.font.size = Pt(size)
    hs.font.bold = True
    hs.font.color.rgb = RGBColor.from_string(color)

sections = doc.sections
for s in sections:
    s.left_margin = Cm(2.2); s.right_margin = Cm(2.2)
    s.top_margin = Cm(1.8); s.bottom_margin = Cm(1.8)

def h1(text): doc.add_heading(text, level=1)
def h2(text): doc.add_heading(text, level=2)
def h3(text): doc.add_heading(text, level=3)
def p(text, italic=False, bold=False, size=None):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.italic = italic; run.bold = bold
    if size: run.font.size = Pt(size)
    return para
def bullet(text):
    doc.add_paragraph(text, style="List Bullet")
def caption(text):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.italic = True; run.font.size = Pt(9); run.font.color.rgb = RGBColor(0x59,0x59,0x59)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER

def add_table(df, max_rows=None, bold_header=True, col_widths=None, pct_cols=None):
    data = df.copy()
    if max_rows:
        data = data.head(max_rows)
    n_cols = len(data.columns)
    t = doc.add_table(rows=1, cols=n_cols)
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, col in enumerate(data.columns):
        hdr[i].text = str(col)
        for run in hdr[i].paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(9)
    for _, row in data.iterrows():
        cells = t.add_row().cells
        for i, val in enumerate(row):
            if isinstance(val, float):
                if val == int(val):
                    txt = f"{int(val):,}"
                else:
                    raw = f"{val:,.3f}" if abs(val) < 10 else f"{val:,.2f}"
                    txt = raw.rstrip("0").rstrip(".") if "." in raw else raw
            else:
                txt = str(val)
            cells[i].text = txt
            for run in cells[i].paragraphs[0].runs:
                run.font.size = Pt(9)
    return t

def add_image(path, width=Inches(6.0)):
    doc.add_picture(path, width=width)
    last_paragraph = doc.paragraphs[-1]
    last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

# =====================================================================
# TITLE PAGE
# =====================================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("PetMart Analytics")
r.bold = True; r.font.size = Pt(28); r.font.color.rgb = RGBColor.from_string("1F4E79")

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Predicting New Pet Owners, Segmenting Customers, and\nDesigning Data-Driven Bundle Deals")
r.font.size = Pt(14); r.italic = True

doc.add_paragraph()
meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
meta.add_run("Group Report\n").bold = True
meta.add_run("Prepared by: Souradeep Ghosh\n")
meta.add_run("Submission date: 19 November 2026\n")
meta.add_run("Dataset: PetMart_DataSet.xlsx (Prediction_Data, Transactions, Data_Dictionary)\n")
meta.add_run("Analysis tool: Python (pandas, scikit-learn, statsmodels, mlxtend) — see accompanying Analysis File (Jupyter notebook)")

doc.add_page_break()

# =====================================================================
# 1. BUSINESS CONTEXT
# =====================================================================
h1("1. Business Context")
p("PetMart is a national retailer with a growing e-commerce Pet & Home unit. New pet ownership "
  "creates a valuable but short-lived marketing opportunity: households that have recently adopted "
  "a puppy, kitten, or other first pet quickly establish purchasing habits for food, healthcare "
  "products, accessories, and preferred brands, and these early choices influence repeat purchases "
  "for years.")
p("PetMart wants to (1) identify, among its existing customer base, households that are likely to "
  "become new pet owners and reach them with a relevant welcome offer before competitors do, and "
  "(2) use transaction data to identify products that can be combined into attractive starter bundles. "
  "This report answers the assignment's central business question:")
q = doc.add_paragraph()
r = q.add_run('"Who should PetMart target, at what probability cutoff, with which offer, and how '
              'should the strategy vary across RFM customer segments?"')
r.italic = True; r.bold = True
p("We address this in four analytical stages: (i) a logistic regression model that scores each "
  "household's probability of becoming a new pet owner; (ii) a payoff matrix that converts those "
  "probabilities into a commercially optimal targeting cutoff; (iii) a market basket analysis on "
  "4,000 shopping baskets that identifies which products belong in starter bundles; and (iv) an RFM "
  "(Recency-Frequency-Monetary) segmentation of the customer base. Stage (v) integrates all four "
  "into a single targeting-and-offer strategy.")

# =====================================================================
# 2. DATA & METHODS
# =====================================================================
h1("2. Data and Methods")
h2("2.1 Data")
p("Prediction_Data contains 10,000 household records: raw demographic fields (Gender, Housing_Type), "
  "18 purchase-quantity/indicator fields, 3 RFM-related fields (Last_Order_Date, Frequency_Orders, "
  "Monetary_Total), and the binary target New_Pet_Owner (500 positive / 9,500 negative — a 5% base "
  "rate, an imbalanced target as flagged in the Data Dictionary). No missing values or duplicate "
  "HouseholdIDs were found. Transactions contains 14,499 line items across 4,000 baskets (27 distinct "
  "items, average basket size 3.6 items).")
p("Five columns are explicitly flagged in the Data Dictionary as noise (Paper_Towels_Qty, "
  "Greeting_Card, Gift_Wrap, Batteries_Qty, Umbrella). Nine of the 27 Transaction items are similarly "
  "non-pet \"noise\" items (e.g. Coffee, Light Bulbs, Batteries). We fit the model and association "
  "rules with these included once to confirm they carry no signal, then exclude them from the final, "
  "reported model and bundle recommendations (Sections 3.2 and 5.1).")

h2("2.2 Predictive Modelling Method")
bullet("Categorical coding: Gender (M/F/Unknown) and Housing_Type (Home/Apartment/PO Box) are "
       "one-hot encoded with the most frequent level as reference (Gender_F, Housing_Home dropped).")
bullet("Feature engineering: Last_Order_Date is converted to Recency_Days (days since last order vs. "
       "the 2026-06-30 snapshot date specified in the Data Dictionary).")
bullet("Train/Validation/Holdout split: 60% / 20% / 20%, stratified on the target so every split "
       "retains the 5% positive rate. Train fits the model; Validation selects the probability "
       "cutoff (Section 4); Holdout is touched exactly once, at the end, for honest performance "
       "reporting.")
bullet("Model: logistic regression (scikit-learn), numeric predictors standardized on the training "
       "set only. Three variants were compared on the Validation AUC: full feature set including "
       "noise (unweighted), preferred feature set (unweighted), and preferred feature set with "
       "class_weight='balanced' to counter the 5% imbalance. Statistical significance (p-values) was "
       "additionally checked with a statsmodels Logit fit on the training set.")

h2("2.3 Payoff Matrix and Cutoff Method")
p("Expected payoff is computed over a grid of cutoffs (0.01 to 0.95) on the Validation set only, "
  "using assumed per-outcome dollar payoffs (flagged and detailed in Section 4). The cutoff that "
  "maximizes total expected payoff on Validation is then applied once to the untouched Holdout set "
  "to report an honest, out-of-sample estimate of business value.")

h2("2.4 Market Basket Analysis Method")
p("Transactions are pivoted into a basket x item one-hot matrix (4,000 x 27). Frequent itemsets are "
  "mined with the Apriori algorithm (mlxtend) at a minimum support of 2% of baskets, and association "
  "rules are generated with lift as the ranking metric (threshold \u2265 1.0). Rules touching any of the "
  "9 non-pet \"noise\" items are excluded from the bundle recommendations.")

h2("2.5 RFM Method")
p("Recency = days between each household's Last_Order_Date and the snapshot date 2026-06-30. "
  "Frequency = Frequency_Orders (trailing 12 months). Monetary = Monetary_Total (trailing 12 months). "
  "Each dimension is scored into quintiles 1\u20135 (Recency scored inversely, so a more recent order "
  "yields a higher score). The three scores are combined via a rule-based heuristic into six named "
  "segments (Section 6).")


# =====================================================================
# 3. PREDICTIVE MODEL RESULTS
# =====================================================================
h1("3. Predictive Modelling Results")
h2("3.1 Model Comparison and Final Choice")
p("All three model variants achieve a Validation AUC of approximately 0.91, meaning noise-feature "
  "removal and class-balancing do not meaningfully change discriminative power:")

comp = pd.DataFrame({
    "Model": ["Full features (incl. noise), unweighted", "Preferred features, unweighted",
              "Preferred features, class_weight='balanced' (FINAL)"],
    "Validation AUC": [0.9131, 0.9122, 0.9132],
})
add_table(comp)
p("We select preferred features + class_weight='balanced' as the final model: it removes the "
  "noise columns (a cleaner, more defensible feature set — confirmed below) and explicitly "
  "compensates for the 5% base-rate imbalance, improving recall at any chosen cutoff without "
  "sacrificing AUC.", italic=True)

h2("3.2 Noise Features Confirmed Uninformative")
noise_df = pd.read_csv(f"{OUT}\\noise_feature_coefficients.csv")
p("Fitting the full model (including the five Data-Dictionary-flagged \"noise\" columns) produces "
  "coefficients indistinguishable from zero for all five, confirming they carry no predictive signal "
  "and justifying their exclusion from the final model:")
add_table(noise_df)

h2("3.3 Final Model Coefficients and Interpretation")
coef_df = pd.read_csv(f"{OUT}\\model_coefficients_preferred_balanced.csv")
p("Coefficients below are on standardized predictors (for quantities/RFM fields) and raw 0/1 scale "
  "for binary indicators and dummies, so magnitudes are roughly comparable within each type. Full "
  "statistical significance (p-values from an unweighted statsmodels fit on the training set) is in "
  "Appendix A.")
add_table(coef_df)
p("All ten binary pet-accessory purchase indicators (Pet_Bed, Leash_Collar, Flea_Tick_Treatment, "
  "Pet_Insurance_Signup, Pet_Carrier, Aquarium_Supplies, Pet_Toy, Bird_Cage, Pet_Shampoo, "
  "Vet_Pharmacy_Item) are strong positive drivers and statistically significant (p<0.05, Appendix A) "
  "— households already buying pet-adjacent accessories (even before owning a pet, e.g. a carrier or "
  "leash likely bought in anticipation) are far more likely to become new pet owners. Pet_Treats_Qty "
  "and Poop_Bags_Qty (quantities) are similarly strong and significant. Among demographics, "
  "Housing_Apartment is significantly negative (apartment households are less likely to become new "
  "pet owners than Home households, holding other factors constant); Gender is not statistically "
  "significant in either level. Higher Frequency_Orders and Monetary_Total, and lower Recency_Days "
  "(more recent engagement), are each significant positive predictors — engaged existing customers "
  "are more likely to become new pet owners, a finding corroborated independently by the RFM analysis "
  "in Section 6.")

h2("3.4 Holdout Performance (Final, Honest Estimate)")
p("Applying the final model to the untouched Holdout set (n=2,000, 100 actual positives) gives:")
add_image(f"{FIG}\\roc_curve_holdout.png", width=Inches(3.6))
caption("Figure 1. ROC curve, Holdout set. AUC = 0.9035.")
p("An AUC of 0.90 on data the model never influenced (neither fitting nor cutoff selection) indicates "
  "strong, generalizable discriminative power — the model ranks actual new pet owners far above "
  "non-owners roughly 90% of the time when a random pair is compared.")


# =====================================================================
# 4. PAYOFF MATRIX & CUTOFF
# =====================================================================
h1("4. Payoff Matrix and Cutoff Decision")

h2("4.1 Assumed Payoffs (Flagged — Not Supplied in the Dataset)")
p("The dataset does not include dollar payoff figures. The figures below are illustrative, "
  "business-plausible ASSUMPTIONS used to demonstrate the method; Section 4.4 stress-tests the "
  "decision against a wide range of alternative assumptions.", bold=True)

payoff_tbl = pd.DataFrame({
    "Outcome": ["True Positive (targeted, becomes a pet owner)",
                "False Positive (targeted, does not become a pet owner)",
                "False Negative (not targeted, becomes a pet owner)",
                "True Negative (not targeted, does not become a pet owner)"],
    "Assumed payoff": ["+$285", "-$15", "$0", "$0"],
    "Basis (assumed)": ["$300 est. incremental first-year value from early habit capture, net of $15 offer cost",
                         "Wasted welcome-offer cost (print/postage/promo/staff time)",
                         "Opportunity cost, not a booked cash outflow (standard convention)",
                         "No action taken, no cost"],
})
add_table(payoff_tbl)

h2("4.2 Cutoff Selection (Validation Set)")
p("Expected payoff is calculated at every cutoff from 0.01 to 0.95 on the Validation set. The chart "
  "below shows expected payoff peaking at a cutoff of 0.39:")
add_image(f"{FIG}\\payoff_vs_cutoff.png", width=Inches(4.8))
caption("Figure 2. Expected payoff vs. probability cutoff, Validation set.")

val_summary = pd.DataFrame({
    "Strategy": ["Target nobody", "Target everybody", "Naive 0.5 cutoff", "Optimized cutoff (0.39) \u2013 SELECTED"],
    "Households targeted": [0, 2000, 371, 470],
    "Expected payoff ($)": [0, 0, 19335, 19950],
})
add_table(val_summary)
p("At this dataset's exact 5% base rate and assumed payoffs, targeting everybody nets exactly $0 "
  "(100 TP x $285 = 1,900 FP x $15) \u2014 a reminder that blanket targeting is a break-even strategy at "
  "best under these assumptions, and selective targeting via the model is what creates value.", italic=True)

h2("4.3 Holdout Performance at the Selected Cutoff (Honest Estimate)")
hold_tbl = pd.DataFrame({
    "Metric": ["True Positives", "False Positives", "False Negatives", "True Negatives",
               "Households targeted", "% of holdout targeted", "Precision", "Recall", "Expected payoff"],
    "Value": ["87", "438", "13", "1,462", "525", "26.2%", "16.6%", "87.0%", "$18,225"],
})
add_table(hold_tbl)
p("Applying the cutoff chosen on Validation (0.39) to the untouched Holdout set captures 87 of 100 "
  "actual new pet owners (87% recall) while targeting just over a quarter of the customer base, for "
  "an expected payoff of $18,225 versus $0 from doing nothing \u2014 confirming the strategy generalizes "
  "to unseen data.")

h2("4.4 Sensitivity Analysis")
p("Because the payoff figures are assumed, we re-optimize the cutoff across a grid of alternative "
  "True-Positive values ($150\u2013$600) and False-Positive costs ($5\u2013$25):")
sens = pd.read_csv(f"{OUT}\\payoff_sensitivity.csv")
sens_pivot = sens.pivot(index="Value_TP_assumed", columns="Cost_FP_assumed", values="optimal_cutoff")
sens_pivot_display = sens_pivot.reset_index()
sens_pivot_display.columns = ["Value of TP ($)"] + [f"Cost of FP = -${abs(c)}" for c in sens_pivot.columns]
add_table(sens_pivot_display)
p("Across every combination tested, the optimal cutoff stays in a moderate, selective-targeting range "
  "(0.20\u20130.85) \u2014 never collapsing to \"target everyone\" (cutoff \u2248 0) or \"target no one\" "
  "(cutoff \u2248 1). This confirms the qualitative recommendation (selectively target the highest-scoring "
  "20\u201330% of customers) is robust to reasonable disagreement about the exact dollar figures; PetMart "
  "should re-run this grid with its own real cost/value figures before go-live.", italic=True)


# =====================================================================
# 5. MARKET BASKET ANALYSIS
# =====================================================================
h1("5. Market Basket Analysis and Bundle Proposals")
h2("5.1 Association Rules")
p("Of 27 items across 4,000 baskets, 9 are non-pet \"noise\" items (Light Bulbs, Coffee, Bottled "
  "Water, Snack Chips, Laundry Detergent, Batteries, Greeting Card, Gift Wrap, Paper Towels). At a "
  "minimum support of 2%, Apriori found 106 frequent itemsets and 218 association rules with lift "
  "\u2265 1.0; after excluding any rule touching a noise item, 166 pet-relevant rules remain. The ten "
  "strongest (by lift) are:")
add_image(f"{FIG}\\top_association_rules.png", width=Inches(6.0))
caption("Figure 3. Top 10 pet-relevant association rules by lift.")
p("All reported support/confidence/lift figures were independently re-verified by manually counting "
  "the top rule's antecedent/consequent co-occurrence directly from the raw transaction rows "
  "(exact match to the mlxtend output \u2014 see Appendix B).", italic=True, size=9)

h2("5.2 Recommended Starter Bundles")
p("Four natural, animal-specific \"starter kit\" clusters emerge, each at high lift (5\u20138x) and "
  "confidence (50\u201378%), plus one lower-lift but very-high-volume cross-species cluster:")

bundles = pd.DataFrame({
    "Bundle": ["Puppy Starter Kit", "Kitten Starter Kit", "Bird Starter Kit",
               "Aquarium Starter Kit", "Pet Wellness & Grooming Kit (any pet)"],
    "Items": ["Dog Food, Dog Treats, Poop Bags, Dog Bed, Dog Leash, Dog Toy, Puppy Training Pads",
              "Cat Food, Cat Litter, Cat Scratching Post, Cat Toy",
              "Bird Cage, Bird Seed",
              "Aquarium Filter, Fish Food",
              "Flea & Tick Treatment, Pet Shampoo, Pet Carrier"],
    "Lift range": ["5.6 \u2013 5.9", "~5.0", "8.19 (strongest pair overall)", "7.58", "2.85 \u2013 2.96"],
    "Basket support": ["5.1% \u2013 6.8%", "5.7% \u2013 7.8%", "4.7%", "5.35%", "12.7% \u2013 18.0% (highest volume)"],
})
add_table(bundles)
p("Recommendation: launch the four animal-specific kits as the core \"new pet owner\" welcome offer "
  "(matched to the species signal already visible in a household's existing or starter basket), with "
  "the Wellness & Grooming items offered as a cross-sell add-on regardless of which animal-specific "
  "kit is chosen, since it is the single highest-frequency combination in the data (used in "
  "roughly 1 in 6 baskets) even though its lift is more modest.")


# =====================================================================
# 6. RFM SEGMENTATION
# =====================================================================
h1("6. RFM Segmentation")
h2("6.1 Segment Definitions and Profiles")
p("Recency, Frequency and Monetary scores (1\u20135 quintiles each) are combined via the following "
  "rule-based heuristic:")
bullet("Champions: R\u22654, F\u22654, M\u22654 (most recent, most frequent, highest spend)")
bullet("Loyal Customers: R\u22653, F\u22653, M\u22653")
bullet("At Risk (High Value): R\u22642 but F\u22654 and M\u22654 (valuable customers who have gone quiet)")
bullet("New / Promising: R\u22654 but F\u22642 (recent but not yet frequent)")
bullet("Hibernating / Lost: R\u22642, F\u22642, M\u22642")
bullet("Needs Attention: everyone else")

rfm_prof = pd.read_csv(f"{OUT}\\rfm_segment_profiles.csv")
rfm_prof["new_pet_owner_rate"] = (rfm_prof["new_pet_owner_rate"] * 100).round(1)
rfm_prof = rfm_prof.rename(columns={"new_pet_owner_rate": "new_pet_owner_rate_%"})
add_table(rfm_prof)
add_image(f"{FIG}\\rfm_segment_rates.png", width=Inches(5.3))
caption("Figure 4. New-Pet-Owner incidence by RFM segment vs. the 5.0% base rate.")

h2("6.2 Key Insight: RFM and the Predictive Model Corroborate Each Other")
p("New-pet-owner incidence is not uniform across RFM segments \u2014 it rises monotonically with "
  "customer engagement. Champions (9.0%) and At-Risk High Value (7.0%) households run at roughly "
  "1.4\u20131.8x the 5.0% base rate, while Hibernating/Lost households run well below it (2.0%). The "
  "average model-predicted probability follows the identical ranking (0.37 for Champions down to "
  "0.16 for Hibernating/Lost), confirming the logistic regression model and the independent RFM lens "
  "identify the same underlying pattern: PetMart's most engaged existing customers are "
  "disproportionately the ones about to adopt a pet.")


# =====================================================================
# 7. INTEGRATED RECOMMENDATION
# =====================================================================
h1("7. Integrated Managerial Recommendation")
p("Answering the business question directly:")
q = doc.add_paragraph()
r = q.add_run("Target households scoring \u2265 0.39 on the logistic regression model (~24\u201326% of the "
              "customer base) with a species-matched starter-bundle welcome offer, varying channel "
              "cost/intensity by RFM segment.")
r.bold = True

h2("7.1 Targeting Incidence by Segment")
p("Applying the 0.39 cutoff across the full customer base (descriptive; the Holdout numbers in "
  "Section 4.3 remain the honest performance estimate) shows targeting concentrates naturally in the "
  "more valuable segments:")
targeting = pd.read_csv(f"{OUT}\\targeting_by_rfm_segment.csv")
targeting_display = targeting[["RFM_Segment", "n_households", "n_targeted", "pct_targeted", "new_pet_owner_rate"]]
targeting_display.columns = ["RFM Segment", "Households", "Targeted", "% Targeted", "New Pet Owner Rate %"]
add_table(targeting_display)
add_image(f"{FIG}\\targeting_by_segment.png", width=Inches(5.3))
caption("Figure 5. Welcome-offer targeting incidence by RFM segment at the selected cutoff.")

h2("7.2 Recommended Strategy by Segment")
strategy = pd.DataFrame({
    "RFM Segment": ["Champions", "At Risk (High Value)", "Loyal Customers", "Needs Attention",
                     "New / Promising", "Hibernating / Lost"],
    "New-Pet-Owner Rate": ["9.0%", "7.0%", "6.0%", "4.0%", "4.0%", "2.0%"],
    "Recommended Action": [
        "Highest-priority: full premium starter bundle + personal outreach (phone/direct mail) + loyalty perk",
        "Win-back-and-welcome: premium bundle via direct mail/email to re-engage before a competitor does",
        "Standard bundle offer via email/app push",
        "Model-score-gated only: offer only to the subset above cutoff, via low-cost digital channel",
        "Model-score-gated only: offer only to the subset above cutoff, via low-cost digital channel",
        "Exclude from paid/print outreach entirely; at most include in a blanket low-cost digital send",
    ],
})
add_table(strategy)
p("The rationale: Champions and At-Risk High Value households are both the most likely to actually "
  "become new pet owners (Section 6) and the most valuable to retain, so they justify the highest-cost "
  "channels even at the base-case $15 offer cost. Needs Attention and New/Promising households sit "
  "close to the base rate — the model score, not blanket segment membership, should gate whether they "
  "receive an offer, and only through a cheap channel. Hibernating/Lost households are both the least "
  "likely to convert and the least valuable, so spending the $15 print/mail cost on them is expected "
  "to be payoff-negative even before considering reactivation cost; this segment should be excluded "
  "from the costed welcome campaign.")

h2("7.3 Bundle-to-Segment Matching")
p("Within any targeted household, the specific bundle offered (Section 5.2) should be matched to the "
  "animal-type signal already present in that household's purchase history (e.g. a household with "
  "Dog_Food_Qty > 0 and Leash_Collar = 1 receives the Puppy Starter Kit offer; one with "
  "Aquarium_Supplies = 1 receives the Aquarium Starter Kit). The Pet Wellness & Grooming items should "
  "be included as a standard add-on across all bundles, reflecting their high cross-species frequency "
  "in the basket data.")


# =====================================================================
# 8. LIMITATIONS
# =====================================================================
h1("8. Limitations and Caveats")
bullet("Payoff figures (Section 4.1) are assumed, not observed; the sensitivity analysis (Section 4.4) "
       "shows the direction of the recommendation is robust, but the exact cutoff should be re-run once "
       "PetMart supplies real cost/value figures.")
bullet("The predictive model and the RFM/targeting integration (Section 7.1) use the full 10,000-"
       "household dataset descriptively; the only claims treated as an honest out-of-sample performance "
       "estimate are those computed on the untouched Holdout set (Section 4.3).")
bullet("Market basket analysis is based on 4,000 historical baskets; it describes what customers already "
       "buy together, not a causal guarantee that bundling will create the same co-purchase behavior "
       "among newly acquired pet owners.")
bullet("RFM segment boundaries use a standard quintile heuristic; PetMart may prefer different "
       "boundaries informed by its own margin structure.")


# =====================================================================
# 9. CONTRIBUTION STATEMENT
# =====================================================================
h1("9. Contribution Statement")
contrib = pd.DataFrame({
    "Name": ["Souradeep Ghosh"],
    "Contribution": ["Sole contributor. Completed all stages of the analysis: data preparation and "
                      "validation, logistic regression modelling and evaluation, payoff-matrix design "
                      "and cutoff optimization, market basket analysis and bundle design, RFM "
                      "segmentation, integration of all four analyses into a managerial recommendation, "
                      "and preparation of the Group Report, Analysis File (Jupyter notebook) and "
                      "Presentation."],
})
add_table(contrib)
p("Note: this submission was completed individually. If this project is reassigned to a group, this "
  "statement should be updated to reflect each member's specific contribution.", italic=True, size=9)

doc.add_page_break()

# =====================================================================
# APPENDIX A
# =====================================================================
h1("Appendix A. Statsmodels Logistic Regression Summary (Significance Testing)")
with open(f"{OUT}\\statsmodels_summary.txt") as f:
    sm_text = f.read()
pre = doc.add_paragraph()
run = pre.add_run(sm_text)
run.font.name = "Consolas"
run.font.size = Pt(7.5)

doc.add_page_break()
h1("Appendix B. Manual Re-Verification Log (Independent Arithmetic Checks)")
p("Every key statistic reported in this document was independently re-derived from raw data (not "
  "merely re-printed from library output) as part of the verification process. A summary of checks "
  "performed, all of which PASSED:")
bullet("Recency_Days recomputed independently in the RFM script and compared to the model script's "
       "version \u2014 exact match for all 10,000 households.")
bullet("Top association rule (Bird Cage -> Bird Seed) support/confidence/lift manually recomputed by "
       "counting raw transaction co-occurrence and compared to the mlxtend library output \u2014 exact "
       "match to 9+ decimal places.")
bullet("Holdout confusion-matrix True-Positive count and expected-payoff dollar figure manually "
       "recomputed from raw probability/label arrays and compared to the vectorized calculation \u2014 "
       "exact match.")
bullet("RFM quintile scoring spot-checked: the household with the single lowest Recency_Days (1 day) "
       "confirmed to receive R_score=5; the household with the highest (365 days) confirmed to receive "
       "R_score=1.")
bullet("Champions segment New_Pet_Owner rate manually recomputed (positives / segment size) and "
       "compared to the groupby aggregation \u2014 exact match.")
bullet("Sum of households targeted across all six RFM segments cross-checked against the overall "
       "targeted count (2,427) \u2014 exact match.")
bullet("Item support derived from the one-hot basket matrix cross-checked against raw value_counts() "
       "on the Transactions sheet \u2014 maximum absolute difference 0.0.")
p("The full reproducible code for every check above is in the accompanying Analysis File "
  "(PetMart_Analysis.ipynb).")

doc.save(f"{PROJ}\\PetMart_Group_Report.docx")
print("Report saved.")
