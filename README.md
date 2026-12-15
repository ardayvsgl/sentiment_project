# Comparative Sentiment Analysis (EN vs TR): VADER vs BERT vs LLM
Run order (in a terminal inside this folder, preferably in a venv):
```
pip install -r requirements.txt
python data.py        # downloads datasets, removes profane texts, builds balanced 500/class samples
python run_vader.py
python run_bert.py
ollama pull qwen2.5:7b && python run_llm.py   # or edit OLLAMA_MODEL in config.py
python evaluate.py    # misclassification counts, confusion matrices -> results/
```

## Overview

This project compares three sentiment analysis approaches on English and Turkish text, using balanced 3-class samples (negative / neutral / positive, 500 per class):

| Method | Type |
|---|---|
| VADER | Lexicon / rule based |
| BERT | Fine-tuned transformer classifier (see `config.py` for model ids) |
| LLM | Zero-shot prompting through a local [Ollama](https://ollama.com) model |

Profane texts are filtered out before sampling (`profanity.py`).

## Outputs

- `data/`: the sampled datasets (`en.csv`, `tr.csv`)
- `predictions/`: per-method predictions
- `results/`: accuracy, macro-F1, per-class metrics, misclassification counts and confusion matrices (`cm_*.png`)
- `report/build_report.py`: builds the written report
- `presentation/`: presentation and video scripts

## License

MIT
