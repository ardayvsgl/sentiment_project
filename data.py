"""Step 1 - Data preparation: download, normalise labels, balanced sampling -> data/*.csv"""
import pandas as pd
from datasets import load_dataset, concatenate_datasets
from config import *
from profanity import is_profane

FILTER_LOG = []   # rows for results/profanity_filter.csv

def norm(l):
    """Map the raw labels of both datasets to negative / neutral / positive."""
    l = str(l).strip().lower()
    if l in ("0", "negative", "negatif", "neg"): return "negative"
    if l in ("1", "neutral", "notr", "nötr", "tarafsiz", "tarafsız"): return "neutral"
    if l in ("2", "positive", "pozitif", "pos"): return "positive"
    raise ValueError(f"unknown label {l}")

def balanced(df, lang):
    """Clean texts, remove profane texts, then draw PER_CLASS random samples per class
    (fixed seed) and shuffle. The profanity filter is applied to the whole pool before
    sampling, so it is a uniform preprocessing rule and not a selection of samples."""
    df = df.dropna(subset=["text"]).drop_duplicates("text")
    df = df[df.text.str.len() > 3]
    profane = df.text.map(lambda t: is_profane(t, lang))
    for c, g in df.groupby("label"):
        FILTER_LOG.append(dict(lang=lang, label=c, pool_after_cleaning=len(g),
                               removed_profane=int(profane[g.index].sum()),
                               pool_after_filter=int((~profane[g.index]).sum())))
    df = df[~profane]
    parts = [g.sample(PER_CLASS, random_state=SEED) for _, g in df.groupby("label")]
    out = pd.concat(parts).sample(frac=1, random_state=SEED).reset_index(drop=True)
    out.insert(0, "id", out.index)
    return out

def english():
    ds = load_dataset(*EN_DATASET)
    ds = concatenate_datasets([ds[s] for s in EN_SPLITS])
    df = pd.DataFrame({"text": ds["text"], "label": [norm(x) for x in ds["label"]]})
    return balanced(df, "en")

def turkish():
    ds = load_dataset(TR_DATASET)
    ds = concatenate_datasets([ds[s] for s in TR_SPLITS])
    # keep the original sub-corpus (wiki, product reviews, tweets, ...) for the error analysis
    df = pd.DataFrame({"text": ds["text"], "label": [norm(x) for x in ds["label"]], "source": ds["dataset"]})
    return balanced(df, "tr")

if __name__ == "__main__":
    for name, fn in (("en", english), ("tr", turkish)):
        df = fn(); df.to_csv(f"data/{name}.csv", index=False)
        print(name, len(df), df.label.value_counts().to_dict())
    pd.DataFrame(FILTER_LOG).to_csv("results/profanity_filter.csv", index=False)
