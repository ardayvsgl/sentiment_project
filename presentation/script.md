# Presentation Script — Comparative Sentiment Analysis (English vs. Turkish)

**Total length:** ~10 minutes (about 1,250 spoken words at ~130 words/min). All numbers come from `results/`.

**Speaker:** Arda Yavaşgül — individual project, one speaker throughout.

| Part | Slides | Time | Content |
|---|---|---|---|
| 1 | 1–5 | 0:00 – 3:20 | Goal, datasets, preprocessing |
| 2 | 6–10 | 3:20 – 6:40 | The three methods, overall results |
| 3 | 11–15 | 6:40 – 10:00 | Error analysis, comparison, conclusion |

---

## Slide outline

| # | Title | On the slide |
|---|---|---|
| 1 | Comparative Sentiment Analysis: Rule-Based vs. BERT vs. LLM | Title, course, name and student ID |
| 2 | Goal and Research Question | 3 methods × 2 languages × 3 classes; key question: *which errors, where?* |
| 3 | Datasets | TweetEval (EN tweets, test split) · winvoker (TR reviews, tweets, Wikipedia); Table 2 from the report |
| 4 | Preprocessing and Sampling | Pipeline diagram: normalise labels → clean → profanity filter → 500/class, seed 42; Table 1 |
| 5 | Avoiding Data Leakage | EN: only test split (RoBERTa trained on train) · TR: model trained on TRSAv1, not winvoker |
| 6 | Method 1 — VADER | Lexicon (~7,500 entries) + 5 rules → compound score; thresholds ±0.05 |
| 7 | Method 2 — Fine-Tuned Transformers | Table 3 from the report: RoBERTa-base (124.6 M) / BERTurk (110.6 M) |
| 8 | Method 3 — Zero-Shot LLM | qwen2.5:7b via Ollama, Q4_K_M, temperature 0; the prompt in a box; unparseable → neutral |
| 9 | Overall Results | Table 4 (accuracy, macro-F1) as a bar chart |
| 10 | Misclassification Counts (18 values) | Table 5 from the report; highlight the largest cell per row |
| 11 | Finding 1 — Neutral Is the Hard Class | BERT-EN neutral 170 errors; polar confusions rare; one confusion matrix |
| 12 | Finding 2 — VADER Does Not Speak Turkish | Lexicon coverage 3.7% vs 70.1%; 1416 / 1500 predicted neutral; VADER-TR matrix |
| 13 | Finding 3 — Domain Shift and LLM Neutral Bias | BERT-TR: 236 / 497 Wikipedia sentences wrong vs LLM 90; LLM predicts neutral 597 / 612 times |
| 14 | Hard Cases | 3 example texts: sarcasm, mixed sentiment, label noise |
| 15 | Conclusion and Limitations | Comparison table (Table 8) + 3 take-aways + main limitations |

---

## Part 1 — Goal and Data (0:00 – 3:20)

**[Slide 1]**
Hello, I am Arda Yavaşgül, and this is my project for the Data Mining and Data Warehouse course. I compared three generations of sentiment analysis methods on English and Turkish texts.

**[Slide 2]**
The three methods are: VADER, a rule-based system; fine-tuned BERT-type transformer models; and a large language model used with zero-shot prompting. I applied every method separately to an English and a Turkish dataset, each with three classes: negative, neutral and positive. My main question was not only *which method is the most accurate*, but *which errors each method makes, in which class and in which language*. So my central analysis is the number of misclassified samples for every method, language and class — eighteen numbers in total.

**[Slide 3]**
For English I used TweetEval, a standard benchmark of tweets from SemEval 2017. For Turkish I used the winvoker Turkish sentiment dataset on Hugging Face, which combines product reviews, film reviews, tweets and Wikipedia sentences. One property of this dataset turned out to be very important: almost all neutral Turkish texts are Wikipedia sentences, while the positive and negative ones are reviews. I will come back to this in the error analysis.

**[Slide 4]**
Both datasets went through the same pipeline. I normalised the labels, removed duplicates and very short texts, and then applied a profanity filter: texts with swear words or slurs were removed from the whole pool before sampling. I wrote the patterns myself for both languages and checked them against false positives — for example, the Turkish word "sıkıcı", boring, is often typed without Turkish characters and must not be caught. Mild insults like "stupid" were kept, because they are a normal part of negative reviews. Finally, I drew exactly 500 texts per class with a fixed random seed, so 1500 texts per language and perfectly balanced classes.

**[Slide 5]**
I also paid attention to data leakage. The English RoBERTa model was fine-tuned on the TweetEval training split, so I sampled only from the test split. For Turkish, several BERTurk models on Hugging Face were trained on exactly the dataset I used; I excluded them and chose a model trained on a different corpus. Next, I will present the three methods.

---

## Part 2 — Methods and Overall Results (3:20 – 6:40)

**[Slide 6]**
The first method is VADER. It is a lexicon of about 7,500 English words, emoticons and slang terms, each with a human-rated sentiment score, plus five rules for punctuation, capital letters, intensifiers like "very", the word "but", and negation. The scores are combined into a compound score between minus one and one. I used the standard thresholds: above 0.05 is positive, below minus 0.05 is negative, everything else is neutral. VADER needs no training, but it was built for English only — and I applied it unchanged to Turkish as well.

**[Slide 7]**
The second method is a fine-tuned transformer. For English I used Cardiff NLP's Twitter RoBERTa model: RoBERTa-base with 124.6 million parameters, pre-trained on about 124 million tweets and fine-tuned on TweetEval. For Turkish I used BERTurk, also a 12-layer base model with 110.6 million parameters, fine-tuned on TRSAv1, a balanced set of 150 thousand Turkish e-commerce reviews. Both models directly output negative, neutral or positive; I used them without further training, with inputs truncated to 128 tokens.

**[Slide 8]**
The third method is a large language model: Qwen 2.5 with 7.6 billion parameters, which also understands Turkish. I ran it locally with Ollama in 4-bit quantisation, so no data was sent to an external service. Each text was sent with this zero-shot prompt, which asks for exactly one word. I used temperature zero, so the answers are deterministic. If an answer contained none of the three labels, I counted it as neutral. This happened only 4 times out of 3000, and every time the model answered "mixed".

**[Slide 9]**
Here are the overall results. In English, BERT is best with a macro-F1 of 0.739, followed by the LLM with 0.711 and VADER with 0.572. In Turkish the ranking changes: the LLM is best with 0.778, BERT reaches 0.683, and VADER collapses to 0.235.

**[Slide 10]**
This table shows the eighteen mandatory numbers: misclassified samples out of 500 per class. Two things stand out. First, for the learned models, the neutral column usually contains the largest numbers — for example, BERT misclassifies 170 English and 239 Turkish neutral texts. Second, VADER on Turkish misclassifies 482 negative and 467 positive texts, but only 3 neutral ones. The error analysis explains why.

---

## Part 3 — Error Analysis and Conclusion (6:40 – 10:00)

**[Slide 11]**
My first finding is that neutral is the hardest class. When BERT or the LLM makes an error, neutral is the true or the predicted class in 85 to 96 percent of the cases. So these models almost always get the *direction* of the sentiment right; they fail at deciding whether a text carries sentiment at all. VADER is different: it confuses positive and negative directly — 131 negative English tweets were labelled positive — because single words cannot capture sarcasm or criticism of something positive.

**[Slide 12]**
The second finding: VADER does not speak Turkish. Only 3.7 percent of the Turkish texts contain even one word from VADER's lexicon, compared with 70.1 percent of the English tweets. Without any known word the score is zero, so VADER predicted neutral for 1416 of 1500 Turkish texts. Its 99 percent recall on neutral is therefore not understanding — it is the default output. The few correct positive or negative predictions came from emoticons like a smiley, or English words inside Turkish film reviews.

**[Slide 13]**
The third finding is about domain shift and label bias. The Turkish BERT model was trained on product reviews, so it reads Wikipedia sentences like reviews: a sentence about a political scandal becomes negative, a sentence about a growing kingdom becomes positive. It misclassifies 236 of 497 Wikipedia sentences; the LLM only 90. That is the main reason the LLM wins in Turkish. On the reviews themselves, the two models are close, and BERT is even clearly better on negative film reviews. On the other hand, the LLM has a clear bias towards neutral: it predicted neutral 597 times in English and 612 times in Turkish, although each class has 500 samples. Its biggest single error is positive texts labelled neutral.

**[Slide 14]**
161 English and 152 Turkish texts were misclassified by all three methods. They show the limits of the task: sarcasm, like "something something Clinton foundation… right?"; mixed reviews, like "the product is nice, but the strainer is badly designed"; and sometimes simply wrong gold labels, like a film review saying "don't miss it, the ending is amazing" that is labelled negative.

**[Slide 15]**
To conclude: a fine-tuned transformer is the best and cheapest choice when you have training data from the same language and domain. A zero-shot LLM is the most robust across languages and domains, but it is much slower and leans towards neutral. A lexicon-based model is transparent and fast, but only works in the language it was built for. My main limitations are the genre difference of the Turkish neutral class, a single sample and run without significance tests, and testing only one LLM with one prompt. Thank you for listening.

---

## Recording tips

- Record the screen with the slides and your voice (e.g. QuickTime → New Screen Recording, or PowerPoint/Keynote recording).
- Rehearse once with a timer. Small pauses between the three parts help the listener; if you run over, shorten slide 4 and slide 14.
- Keep the video under 10:00, export it as MP4, and check the file size before emailing (otherwise upload it to OneDrive).
