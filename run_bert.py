"""Method 2 - Transformer-based sentiment (RoBERTa for EN, XLM-R / BERTurk for TR)."""
import sys, pandas as pd, torch
from transformers import pipeline
from config import *

def to_label(x):
    x = x.lower()
    return {"label_0": "negative", "label_1": "neutral", "label_2": "positive"}.get(x, x)

MODELS = {"en": EN_BERT, "tr": TR_BERT}
for lang in (sys.argv[1:] or ["en", "tr"]):
    model = MODELS[lang]
    df = pd.read_csv(f"data/{lang}.csv")
    dev = 0 if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else -1)
    clf = pipeline("text-classification", model=model, device=dev, truncation=True, max_length=128)
    out = clf(df.text.astype(str).tolist(), batch_size=32)
    df["pred"] = [to_label(o["label"]) for o in out]
    df.to_csv(f"predictions/bert_{lang}.csv", index=False)
    print(lang, model, "accuracy:", (df.pred == df.label).mean().round(3))
