"""Central configuration for the comparative sentiment analysis project."""
SEED = 42
PER_CLASS = 500            # samples per class per language (assignment minimum = 500)
LABELS = ["negative", "neutral", "positive"]

# ---- Datasets (Hugging Face) ----
EN_DATASET = ("cardiffnlp/tweet_eval", "sentiment")   # 0=neg, 1=neu, 2=pos
# Only the held-out test split is sampled: the English RoBERTa model was fine-tuned on the
# TweetEval train split, so sampling from it would leak training data into the evaluation.
EN_SPLITS = ["test"]
TR_DATASET = "winvoker/turkish-sentiment-analysis-dataset"     # text, label (Positive/Negative/Notr)
TR_SPLITS = ["train", "test"]   # the Turkish BERT model below never saw this dataset

# ---- BERT-based models ----
EN_BERT = "cardiffnlp/twitter-roberta-base-sentiment-latest"
# BERTurk (dbmdz/bert-base-turkish-cased) fine-tuned on TRSAv1 (150k Turkish e-commerce reviews,
# balanced Negative/Neutral/Positive). Chosen because it is 3-class and was NOT trained on the
# winvoker dataset (several other BERTurk models on the Hub were, which would leak test data).
TR_BERT = "incidelen/bert-base-turkish-sentiment-analysis-cased"

# ---- LLM (local Ollama; change model to whatever you have pulled: `ollama list`) ----
OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:7b"
