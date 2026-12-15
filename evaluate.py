"""Step 4 - Evaluation: misclassification counts per method x language x class, metrics,
confusion matrices and the extra diagnostics used in the error analysis of the report."""
import glob, os, string, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (confusion_matrix, classification_report, accuracy_score,
                             f1_score, precision_recall_fscore_support)
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from config import LABELS

rows, reports, per_class, pred_dist = [], [], [], []
preds = {}   # (method, lang) -> DataFrame, reused by the diagnostics below
for f in sorted(glob.glob("predictions/*.csv")):
    method, lang = os.path.basename(f)[:-4].split("_")
    df = pd.read_csv(f); preds[(method, lang)] = df
    cm = confusion_matrix(df.label, df.pred, labels=LABELS)

    # 1) mandatory analysis: misclassified samples per true class
    for i, c in enumerate(LABELS):
        rows.append(dict(method=method, lang=lang, true_class=c, total=cm[i].sum(),
                         misclassified=cm[i].sum() - cm[i, i], error_rate=round(1 - cm[i, i] / cm[i].sum(), 3)))

    # 2) overall and per-class metrics
    reports.append(dict(method=method, lang=lang, accuracy=round(accuracy_score(df.label, df.pred), 3),
                        macro_f1=round(f1_score(df.label, df.pred, average="macro"), 3)))
    p, r, f1, _ = precision_recall_fscore_support(df.label, df.pred, labels=LABELS, zero_division=0)
    for i, c in enumerate(LABELS):
        per_class.append(dict(method=method, lang=lang, cls=c, precision=round(p[i], 3),
                              recall=round(r[i], 3), f1=round(f1[i], 3)))

    # 3) how often each label is predicted (reveals label bias, e.g. "everything is neutral")
    counts = df.pred.value_counts()
    pred_dist.append(dict(method=method, lang=lang, **{f"pred_{c}": int(counts.get(c, 0)) for c in LABELS},
                          unparseable=int((~df.parsed).sum()) if "parsed" in df else 0))

    # 4) confusion matrix as csv + png
    pd.DataFrame(cm, index=LABELS, columns=LABELS).to_csv(f"results/cm_{method}_{lang}.csv")
    print(f"\n== {method} / {lang} ==\n", classification_report(df.label, df.pred, labels=LABELS, digits=3))
    fig, ax = plt.subplots(figsize=(4, 3.6)); ax.imshow(cm, cmap="Blues", vmin=0, vmax=500)
    ax.set_xticks(range(3), LABELS, rotation=30); ax.set_yticks(range(3), LABELS)
    for i in range(3):
        for j in range(3): ax.text(j, i, cm[i, j], ha="center", va="center",
                                   color="white" if cm[i, j] > 250 else "black")
    ax.set_xlabel("predicted"); ax.set_ylabel("true"); ax.set_title(f"{method.upper()} - {lang.upper()}")
    plt.tight_layout(); plt.savefig(f"results/cm_{method}_{lang}.png", dpi=150); plt.close()

err = pd.DataFrame(rows); err.to_csv("results/misclassification_counts.csv", index=False)
met = pd.DataFrame(reports); met.to_csv("results/summary_metrics.csv", index=False)
pd.DataFrame(per_class).to_csv("results/per_class_metrics.csv", index=False)
pd.DataFrame(pred_dist).to_csv("results/prediction_distribution.csv", index=False)

# 5) dataset description: class sizes and text length
stats = []
for lang in ("en", "tr"):
    d = pd.read_csv(f"data/{lang}.csv")
    for c, g in d.groupby("label"):
        stats.append(dict(lang=lang, label=c, n=len(g), mean_chars=round(g.text.str.len().mean(), 1),
                          median_words=int(g.text.str.split().str.len().median())))
pd.DataFrame(stats).to_csv("results/dataset_stats.csv", index=False)

# 6) VADER lexicon coverage: share of texts / tokens that VADER's English lexicon recognises
lex = SentimentIntensityAnalyzer().lexicon
cov = []
for lang in ("en", "tr"):
    toks = pd.read_csv(f"data/{lang}.csv").text.astype(str).str.lower().str.split()
    toks = toks.map(lambda ws: [w.strip(string.punctuation) for w in ws])
    hits = toks.map(lambda ws: sum(w in lex for w in ws))
    cov.append(dict(lang=lang, texts_with_lexicon_hit=round((hits > 0).mean(), 3),
                    token_coverage=round(hits.sum() / toks.str.len().sum(), 3)))
pd.DataFrame(cov).to_csv("results/vader_lexicon_coverage.csv", index=False)

# 7) Turkish errors by original sub-corpus (wiki sentences vs. reviews vs. tweets)
src = pd.read_csv("data/tr.csv")[["id", "source"]]
by_src = []
for (method, lang), df in preds.items():
    if lang != "tr": continue
    m = df[["id", "label", "pred"]].merge(src, on="id")
    for (s, c), g in m.groupby(["source", "label"]):
        by_src.append(dict(method=method, source=s, true_class=c, n=len(g),
                           misclassified=int((g.pred != g.label).sum())))
pd.DataFrame(by_src).to_csv("results/tr_errors_by_source.csv", index=False)

# 8) samples that every method misclassified (qualitative analysis: sarcasm, mixed sentiment, ...)
methods = sorted({m for m, _ in preds})
agree = []
for lang in ("en", "tr"):
    if not all((m, lang) in preds for m in methods): continue
    base = preds[(methods[0], lang)][["id", "text", "label"]].copy()
    for m in methods: base[m] = preds[(m, lang)].pred.values
    wrong = base[pd.concat([base[m] != base.label for m in methods], axis=1).all(axis=1)]
    wrong.to_csv(f"results/all_wrong_{lang}.csv", index=False)
    agree.append(dict(lang=lang, all_methods_wrong=len(wrong),
                      **{f"{a}_vs_{b}_agreement": round((base[a] == base[b]).mean(), 3)
                         for i, a in enumerate(methods) for b in methods[i + 1:]}))
pd.DataFrame(agree).to_csv("results/method_agreement.csv", index=False)

print("\nMisclassification counts:\n", err.pivot_table(index=["lang", "method"], columns="true_class", values="misclassified"))
print("\nSummary:\n", met)
