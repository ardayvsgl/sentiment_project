"""Method 1 - VADER (rule-based). compound >= 0.05 positive, <= -0.05 negative, else neutral."""
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
sia = SentimentIntensityAnalyzer()
def pred(t):
    c = sia.polarity_scores(str(t))["compound"]
    return "positive" if c >= 0.05 else "negative" if c <= -0.05 else "neutral"
for lang in ("en", "tr"):
    df = pd.read_csv(f"data/{lang}.csv")
    df["pred"] = df.text.map(pred)
    df.to_csv(f"predictions/vader_{lang}.csv", index=False)
    print(lang, "accuracy:", (df.pred == df.label).mean().round(3))
