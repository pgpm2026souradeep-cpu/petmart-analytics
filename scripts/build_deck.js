const pptxgen = require("pptxgenjs");

const FIG = "D:\\Documents\\Souradeep Ghosh\\STUDIES PGPM\\MISC\\PetMart_Analytics_Project\\figures\\";
const OUTFILE = "D:\\Documents\\Souradeep Ghosh\\STUDIES PGPM\\MISC\\PetMart_Analytics_Project\\PetMart_Presentation.pptx";

// Palette: deep navy-teal (primary), forest teal (secondary), warm amber (accent)
const NAVY = "1F3A5F";
const TEAL = "2E7D6B";
const AMBER = "E8871E";
const CREAM = "F7F3EC";
const WHITE = "FFFFFF";
const DARKTEXT = "22303F";
const MUTED = "6B7A89";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in

function addFooter(slide, pageLabel) {
  slide.addText("PetMart Analytics  \u2022  Group Report Presentation", {
    x: 0.5, y: 7.12, w: 8.0, h: 0.3, fontSize: 9, color: MUTED, fontFace: "Calibri", isTextBox: true, margin: 0,
  });
  slide.addText(pageLabel, {
    x: 11.5, y: 7.12, w: 1.3, h: 0.3, fontSize: 9, color: MUTED, fontFace: "Calibri", align: "right", isTextBox: true, margin: 0,
  });
}

function titleBar(slide, title, dark) {
  slide.addText(title, {
    x: 0.6, y: 0.4, w: 12.1, h: 0.8, fontSize: 32, bold: true,
    color: dark ? WHITE : NAVY, fontFace: "Cambria", isTextBox: true, margin: 0,
  });
}

// =====================================================================
// SLIDE 1 — Title + Executive Summary (dark)
// =====================================================================
let s1 = pres.addSlide();
s1.background = { color: NAVY };
s1.addText("PetMart Analytics", {
  x: 0.7, y: 0.55, w: 11.9, h: 0.9, fontSize: 40, bold: true, color: WHITE, fontFace: "Cambria", isTextBox: true, margin: 0,
});
s1.addText("Predicting New Pet Owners, Segmenting Customers, and Designing Data-Driven Bundle Deals", {
  x: 0.7, y: 1.3, w: 11.9, h: 0.5, fontSize: 16, italic: true, color: "CADCFC", fontFace: "Calibri", isTextBox: true, margin: 0,
});
s1.addText("Executive Summary", {
  x: 0.7, y: 2.05, w: 6, h: 0.45, fontSize: 20, bold: true, color: AMBER, fontFace: "Cambria", isTextBox: true, margin: 0,
});

const stats = [
  { num: "0.90", label: "Holdout AUC\n(logistic regression model)" },
  { num: "0.39", label: "Optimal targeting cutoff\n(payoff-maximizing, validated)" },
  { num: "87%", label: "New pet owners captured\n(recall, holdout set)" },
  { num: "$18.2K", label: "Expected payoff, holdout\n(vs. $0 doing nothing)" },
];
const cardW = 2.75, gap = 0.28, startX = 0.7;
stats.forEach((st, i) => {
  const x = startX + i * (cardW + gap);
  s1.addShape("roundRect", { x, y: 2.65, w: cardW, h: 1.65, rectRadius: 0.08, fill: { color: "28466E" }, line: { color: "28466E" } });
  s1.addText(st.num, { x, y: 2.78, w: cardW, h: 0.75, align: "center", fontSize: 34, bold: true, color: AMBER, fontFace: "Cambria", isTextBox: true, margin: 0 });
  s1.addText(st.label, { x: x + 0.1, y: 3.52, w: cardW - 0.2, h: 0.7, align: "center", fontSize: 11, color: WHITE, fontFace: "Calibri", isTextBox: true, margin: 0 });
});

s1.addText("Recommendation", {
  x: 0.7, y: 4.65, w: 6, h: 0.4, fontSize: 18, bold: true, color: AMBER, fontFace: "Cambria", isTextBox: true, margin: 0,
});
s1.addText(
  "Target households scoring \u2265 0.39 on the model (~24\u201326% of customers) with a species-matched " +
  "starter-bundle welcome offer \u2014 intensity and channel varied by RFM segment, concentrating spend on " +
  "Champions and At-Risk High-Value customers.",
  { x: 0.7, y: 5.1, w: 11.9, h: 0.9, fontSize: 15, color: WHITE, fontFace: "Calibri", isTextBox: true, margin: 0, lineSpacingMultiple: 1.15 }
);
s1.addText("Souradeep Ghosh  |  Group Report  |  Submitted 19 November 2026", {
  x: 0.7, y: 6.85, w: 11.9, h: 0.4, fontSize: 11, color: "9FB3C8", fontFace: "Calibri", isTextBox: true, margin: 0,
});

// =====================================================================
// SLIDE 2 — Result 1: Predictive Model
// =====================================================================
let s2 = pres.addSlide();
s2.background = { color: WHITE };
titleBar(s2, "Result 1 \u2014 Predicting New Pet Owners", false);
s2.addText("Logistic regression on 10,000 households (5% base rate), 60/20/20 train/validation/holdout split", {
  x: 0.6, y: 1.05, w: 12.1, h: 0.35, fontSize: 13, italic: true, color: MUTED, fontFace: "Calibri", isTextBox: true, margin: 0,
});

s2.addImage({ path: FIG + "roc_curve_holdout.png", x: 0.6, y: 1.55, w: 4.6, h: 4.6 });

s2.addShape("roundRect", { x: 5.55, y: 1.55, w: 7.15, h: 2.55, rectRadius: 0.06, fill: { color: CREAM }, line: { color: CREAM } });
s2.addText("Top signals of a future new pet owner", { x: 5.85, y: 1.7, w: 6.6, h: 0.4, fontSize: 15, bold: true, color: NAVY, fontFace: "Cambria", isTextBox: true, margin: 0 });
const drivers = [
  "Already-purchased pet accessories (bed, leash, carrier, flea/tick, insurance sign-up) \u2014 all significant, p<0.05",
  "Higher purchase frequency & spend, more recent engagement (RFM fields) \u2014 all significant",
  "Apartment housing is a significant negative driver; Gender is not significant",
  "5 \u201cnoise\u201d columns flagged in the data dictionary confirmed near-zero coefficients \u2014 excluded from final model",
];
s2.addText(drivers.map(d => ({ text: d, options: { bullet: { code: "25CF" }, breakLine: true, color: DARKTEXT, fontSize: 12.5 } })), {
  x: 5.85, y: 2.15, w: 6.6, h: 1.9, fontFace: "Calibri", isTextBox: true, margin: 0, paraSpaceAfter: 8,
});

s2.addShape("roundRect", { x: 5.55, y: 4.3, w: 7.15, h: 1.85, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
s2.addText("Recommendation", { x: 5.85, y: 4.45, w: 6.6, h: 0.35, fontSize: 14, bold: true, color: AMBER, fontFace: "Cambria", isTextBox: true, margin: 0 });
s2.addText(
  "Adopt the preferred-feature, class-weight-balanced model (Holdout AUC = 0.90) as the production " +
  "scoring model. It generalizes cleanly to unseen data and excludes non-informative noise fields.",
  { x: 5.85, y: 4.82, w: 6.6, h: 1.2, fontSize: 13, color: WHITE, fontFace: "Calibri", isTextBox: true, margin: 0, lineSpacingMultiple: 1.15 }
);
addFooter(s2, "2 / 6");

// =====================================================================
// SLIDE 3 — Result 2: Payoff Matrix & Cutoff
// =====================================================================
let s3 = pres.addSlide();
s3.background = { color: WHITE };
titleBar(s3, "Result 2 \u2014 Payoff Matrix & Targeting Cutoff", false);
s3.addText("Payoff assumed (flagged): TP +$285, FP \u2013$15, FN/TN $0 \u2014 see report Section 4.1 for basis & sensitivity test", {
  x: 0.6, y: 1.05, w: 12.1, h: 0.35, fontSize: 13, italic: true, color: MUTED, fontFace: "Calibri", isTextBox: true, margin: 0,
});

s3.addImage({ path: FIG + "payoff_vs_cutoff.png", x: 0.6, y: 1.55, w: 5.6, h: 3.9 });

s3.addTable(
  [
    [{ text: "Strategy", options: { bold: true, fill: { color: NAVY }, color: WHITE } },
     { text: "Targeted", options: { bold: true, fill: { color: NAVY }, color: WHITE } },
     { text: "Expected payoff", options: { bold: true, fill: { color: NAVY }, color: WHITE } }],
    ["Target nobody", "0", "$0"],
    ["Target everybody", "2,000", "$0"],
    ["Naive 0.5 cutoff", "371", "$19,335"],
    [{ text: "Optimized cutoff = 0.39", options: { bold: true } }, { text: "470", options: { bold: true } }, { text: "$19,950", options: { bold: true, color: TEAL } }],
  ],
  { x: 6.45, y: 1.6, w: 6.25, h: 1.8, fontSize: 12, fontFace: "Calibri", border: { type: "solid", color: "DDE3E8", pt: 0.75 }, autoPage: false }
);

s3.addShape("roundRect", { x: 6.45, y: 3.65, w: 6.25, h: 1.5, rectRadius: 0.06, fill: { color: CREAM }, line: { color: CREAM } });
s3.addText("Holdout result (honest, untouched test)", { x: 6.7, y: 3.78, w: 5.8, h: 0.3, fontSize: 13, bold: true, color: NAVY, fontFace: "Cambria", isTextBox: true, margin: 0 });
s3.addText("87 of 100 actual new pet owners captured (87% recall) \u2014 26% of customers targeted \u2014 expected payoff $18,225 vs. $0 doing nothing.",
  { x: 6.7, y: 4.1, w: 5.8, h: 1.0, fontSize: 12.5, color: DARKTEXT, fontFace: "Calibri", isTextBox: true, margin: 0, lineSpacingMultiple: 1.15 });

s3.addShape("roundRect", { x: 0.6, y: 5.6, w: 12.1, h: 1.15, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
s3.addText("Recommendation", { x: 0.9, y: 5.7, w: 11.5, h: 0.3, fontSize: 14, bold: true, color: AMBER, fontFace: "Cambria", isTextBox: true, margin: 0 });
s3.addText("Target at cutoff 0.39. Sensitivity testing across a wide range of assumed TP/FP values keeps the optimal cutoff in a selective 0.20\u20130.85 band \u2014 never \u201ctarget all\u201d or \u201ctarget none\u201d \u2014 so the decision is robust to real figures PetMart may supply.",
  { x: 0.9, y: 6.0, w: 11.5, h: 0.7, fontSize: 12.5, color: WHITE, fontFace: "Calibri", isTextBox: true, margin: 0, lineSpacingMultiple: 1.1 });
addFooter(s3, "3 / 6");

// =====================================================================
// SLIDE 4 — Result 3: Market Basket Analysis & Bundles
// =====================================================================
let s4 = pres.addSlide();
s4.background = { color: WHITE };
titleBar(s4, "Result 3 \u2014 Market Basket Analysis & Bundle Proposals", false);
s4.addText("4,000 baskets, 27 items (9 non-pet \u201cnoise\u201d excluded) \u2014 Apriori, min support 2%, 166 pet-relevant rules", {
  x: 0.6, y: 1.05, w: 12.1, h: 0.35, fontSize: 13, italic: true, color: MUTED, fontFace: "Calibri", isTextBox: true, margin: 0,
});

s4.addImage({ path: FIG + "top_association_rules.png", x: 0.6, y: 1.5, w: 6.0, h: 3.9 });

const bundles = [
  ["Puppy Starter Kit", "Dog Food/Treats/Bed/Leash/Toy + Training Pads + Poop Bags", "5.6\u20135.9"],
  ["Kitten Starter Kit", "Cat Food, Cat Litter, Scratching Post, Cat Toy", "~5.0"],
  ["Bird Starter Kit", "Bird Cage + Bird Seed", "8.19 (strongest overall)"],
  ["Aquarium Starter Kit", "Aquarium Filter + Fish Food", "7.58"],
  ["Wellness & Grooming (any pet)", "Flea/Tick Treatment, Pet Shampoo, Pet Carrier", "2.9 (highest volume, ~17%)"],
];
const tblRows = [[{ text: "Bundle", options: { bold: true, fill: { color: NAVY }, color: WHITE } },
                   { text: "Items", options: { bold: true, fill: { color: NAVY }, color: WHITE } },
                   { text: "Lift", options: { bold: true, fill: { color: NAVY }, color: WHITE } }]];
bundles.forEach(b => tblRows.push(b));
s4.addTable(tblRows, { x: 6.9, y: 1.5, w: 5.8, h: 3.9, fontSize: 10.5, fontFace: "Calibri", border: { type: "solid", color: "DDE3E8", pt: 0.75 }, autoPage: false, valign: "middle" });

s4.addShape("roundRect", { x: 0.6, y: 5.6, w: 12.1, h: 1.15, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
s4.addText("Recommendation", { x: 0.9, y: 5.7, w: 11.5, h: 0.3, fontSize: 14, bold: true, color: AMBER, fontFace: "Cambria", isTextBox: true, margin: 0 });
s4.addText("Launch the four species-specific starter kits as the core welcome offer, matched to the animal-type signal already in the household's basket, with Wellness & Grooming items as a standard cross-sell add-on across all four (highest raw purchase frequency in the data).",
  { x: 0.9, y: 6.0, w: 11.5, h: 0.7, fontSize: 12.5, color: WHITE, fontFace: "Calibri", isTextBox: true, margin: 0, lineSpacingMultiple: 1.1 });
addFooter(s4, "4 / 6");

// =====================================================================
// SLIDE 5 — Result 4: RFM Segmentation
// =====================================================================
let s5 = pres.addSlide();
s5.background = { color: WHITE };
titleBar(s5, "Result 4 \u2014 RFM Customer Segmentation", false);
s5.addText("Recency vs. 2026-06-30 snapshot, Frequency & Monetary (trailing 12 months), quintile-scored, 6 segments", {
  x: 0.6, y: 1.05, w: 12.1, h: 0.35, fontSize: 13, italic: true, color: MUTED, fontFace: "Calibri", isTextBox: true, margin: 0,
});

s5.addImage({ path: FIG + "rfm_segment_rates.png", x: 0.6, y: 1.5, w: 6.3, h: 3.9 });

s5.addShape("roundRect", { x: 7.1, y: 1.5, w: 5.6, h: 3.9, rectRadius: 0.06, fill: { color: CREAM }, line: { color: CREAM } });
s5.addText("Key insight", { x: 7.4, y: 1.65, w: 5, h: 0.35, fontSize: 15, bold: true, color: NAVY, fontFace: "Cambria", isTextBox: true, margin: 0 });
s5.addText(
  "New-pet-owner incidence rises monotonically with engagement:\n\n" +
  "\u2022 Champions: 9.0% (1.8x base rate)\n" +
  "\u2022 At-Risk High Value: 7.0%\n" +
  "\u2022 Loyal Customers: 6.0%\n" +
  "\u2022 Needs Attention / New-Promising: 4.0%\n" +
  "\u2022 Hibernating/Lost: 2.0% (well below base rate)\n\n" +
  "Base rate: 5.0%. The model's average predicted probability follows the identical ranking (0.37 down to 0.16) \u2014 RFM and the predictive model independently corroborate each other.",
  { x: 7.4, y: 2.1, w: 5.0, h: 3.1, fontSize: 12.5, color: DARKTEXT, fontFace: "Calibri", isTextBox: true, margin: 0, lineSpacingMultiple: 1.2 }
);

s5.addShape("roundRect", { x: 0.6, y: 5.6, w: 12.1, h: 1.15, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
s5.addText("Recommendation", { x: 0.9, y: 5.7, w: 11.5, h: 0.3, fontSize: 14, bold: true, color: AMBER, fontFace: "Cambria", isTextBox: true, margin: 0 });
s5.addText("Use RFM segment as the resourcing layer on top of the model score: invest the most in Champions and At-Risk High-Value households; gate Needs Attention / New-Promising on the model score alone via cheap digital channels; exclude Hibernating/Lost from costed outreach.",
  { x: 0.9, y: 6.0, w: 11.5, h: 0.7, fontSize: 12.5, color: WHITE, fontFace: "Calibri", isTextBox: true, margin: 0, lineSpacingMultiple: 1.1 });
addFooter(s5, "5 / 6");

// =====================================================================
// SLIDE 6 — Integrated Recommendation (dark, closing)
// =====================================================================
let s6 = pres.addSlide();
s6.background = { color: NAVY };
s6.addText("Integrated Recommendation", { x: 0.7, y: 0.5, w: 11.9, h: 0.7, fontSize: 32, bold: true, color: WHITE, fontFace: "Cambria", isTextBox: true, margin: 0 });
s6.addText("Who to target, at what cutoff, with which offer, segmented by RFM", { x: 0.7, y: 1.15, w: 11.9, h: 0.4, fontSize: 14, italic: true, color: "CADCFC", fontFace: "Calibri", isTextBox: true, margin: 0 });

const stratRows = [
  [{ text: "RFM Segment", options: { bold: true, fill: { color: "28466E" }, color: WHITE } },
   { text: "NPO Rate", options: { bold: true, fill: { color: "28466E" }, color: WHITE } },
   { text: "Action", options: { bold: true, fill: { color: "28466E" }, color: WHITE } }],
  ["Champions", "9.0%", "Full premium bundle + personal outreach (phone/mail) + loyalty perk"],
  ["At Risk (High Value)", "7.0%", "Premium bundle via direct mail/email \u2014 win back before a competitor does"],
  ["Loyal Customers", "6.0%", "Standard bundle via email/app push"],
  ["Needs Attention / New-Promising", "4.0%", "Model-score-gated only, low-cost digital channel"],
  ["Hibernating / Lost", "2.0%", "Exclude from costed outreach"],
];
s6.addTable(stratRows, {
  x: 0.7, y: 1.75, w: 11.9, h: 3.6, fontSize: 12.5, fontFace: "Calibri", color: WHITE,
  border: { type: "solid", color: "3A587E", pt: 0.75 }, fill: { color: "1A3253" }, autoPage: false, valign: "middle",
});

s6.addShape("roundRect", { x: 0.7, y: 5.6, w: 11.9, h: 1.5, rectRadius: 0.08, fill: { color: AMBER }, line: { color: AMBER } });
s6.addText("Bottom line", { x: 1.0, y: 5.72, w: 11.3, h: 0.35, fontSize: 15, bold: true, color: NAVY, fontFace: "Cambria", isTextBox: true, margin: 0 });
s6.addText("Score every household, target the ~24\u201326% scoring \u2265 0.39 with a species-matched starter bundle, and let RFM segment set the channel and spend intensity \u2014 concentrating budget on Champions and At-Risk High-Value customers who are both most likely to convert and most valuable to retain.",
  { x: 1.0, y: 6.05, w: 11.3, h: 1.0, fontSize: 13, color: NAVY, fontFace: "Calibri", isTextBox: true, margin: 0, lineSpacingMultiple: 1.1 });

pres.writeFile({ fileName: OUTFILE }).then(() => console.log("Deck written: " + OUTFILE));
