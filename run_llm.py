"""Method 3 - LLM zero-shot prompting via a local Ollama model (temperature 0)."""
import sys, os, json, time, requests, pandas as pd
from tqdm import tqdm
from config import *

PROMPT = ("Classify the sentiment of the following text as exactly one word: "
          "positive, negative, or neutral. The text may be in English or Turkish. "
          "Answer with only that one word.\n\nText: {t}\nSentiment:")

def ask(t, retries=3):
    """Send one zero-shot request to Ollama and return the raw answer (lower-cased)."""
    for attempt in range(retries):
        try:
            r = requests.post(OLLAMA_URL, json={"model": OLLAMA_MODEL, "stream": False,
                "options": {"temperature": 0, "seed": SEED},
                "messages": [{"role": "user", "content": PROMPT.format(t=t)}]}, timeout=120)
            r.raise_for_status()
            return r.json()["message"]["content"].strip().lower()
        except requests.RequestException:
            if attempt == retries - 1: raise
            time.sleep(5)

def parse(a):
    """Return the first label word found in the answer; unparseable answers count as neutral."""
    for l in LABELS:
        if l in a: return l
    return "neutral"   # documented in the report

if __name__ == "__main__":
    for lang in (sys.argv[1:] or ["en", "tr"]):
        df = pd.read_csv(f"data/{lang}.csv")
        # Every answer is appended to a cache file immediately, so an interrupted run
        # (shutdown, crash, Ctrl+C) resumes where it stopped when the script is started again.
        cache_path = f"predictions/llm_{lang}.cache.jsonl"
        texts = dict(zip(df.id, df.text.astype(str)))
        cache = {}
        if os.path.exists(cache_path):
            with open(cache_path, encoding="utf-8") as fh:
                for line in fh:
                    rec = json.loads(line)
                    if rec["text"] == texts.get(rec["id"]): cache[rec["id"]] = rec["raw"]   # ignore stale entries
        with open(cache_path, "a", encoding="utf-8") as fh:
            for i, t in tqdm(texts.items(), total=len(df), desc=lang):
                if i in cache: continue
                cache[i] = ask(t)
                fh.write(json.dumps({"id": int(i), "text": t, "raw": cache[i]}, ensure_ascii=False) + "\n"); fh.flush()
        df["raw"] = df.id.map(cache)
        df["pred"] = df.raw.map(parse)
        df["parsed"] = df.raw.map(lambda a: any(l in a for l in LABELS))
        df.to_csv(f"predictions/llm_{lang}.csv", index=False)
        print(lang, "accuracy:", (df.pred == df.label).mean().round(3),
              "| unparseable answers:", int((~df.parsed).sum()))
