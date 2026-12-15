# Video Script — Read-Aloud Version

**Speaker:** Arda Yavaşgül · **Target length:** about 9.5 minutes (≈1,250 words) · **Pace:** calm, about 130–135 words per minute

How to use this script:
- **▶ Slide N** means: switch to slide N, then start reading.
- **(pause)** means: stop for one to two seconds.
- Numbers are written the way you say them.
- Short paragraphs: take a breath after each one.

Pronunciation:
- VADER → "vay-der"
- Qwen → "chwen"
- RoBERTa → "roh-BER-tah"
- BERTurk → "bert-turk"
- macro-F1 → "macro F one"
- winvoker → "win-voker"

---

## Part 1 — Goal and Data (0:00 – 2:45)

**▶ Slide 1 — Title**

Hello, my name is Arda Yavaşgül, and this is my project for the Data Mining and Data Warehouse course.

I compared three approaches to sentiment analysis, on English and Turkish texts. (pause)

**▶ Slide 2 — Goal and research question**

The three approaches are:
first, VADER, a rule-based system;
second, fine-tuned BERT-type transformer models;
and third, a large language model, used with zero-shot prompting.

I applied every method separately to an English dataset and to a Turkish dataset. Both datasets have three classes: negative, neutral and positive.

My main question was not only which method is the most accurate, but which errors each method makes: in which class, and in which language. So the central analysis is the number of misclassified samples for every method, language and class. That gives eighteen numbers. (pause)

**▶ Slide 3 — Datasets**

For English, I used TweetEval, a well-known benchmark of tweets.

For Turkish, I used the winvoker Turkish sentiment dataset from Hugging Face. It combines product reviews, film reviews, tweets and sentences from Wikipedia.

One property turned out to be very important: almost all Turkish neutral texts are Wikipedia sentences, while the positive and negative texts are reviews. I will come back to this later. (pause)

**▶ Slide 4 — Preprocessing and sampling**

Both datasets went through the same preprocessing pipeline.

I normalised the labels and removed duplicates and very short texts.

Then I applied a profanity filter: texts with swear words or slurs were removed before sampling. I wrote the patterns myself for both languages and checked them for false positives. For example, the Turkish word "sıkıcı", which means boring, must not be filtered out. Mild insults, like "stupid", were kept, because they are a normal part of negative reviews.

Finally, I drew exactly five hundred texts per class, with a fixed random seed. That gives fifteen hundred texts per language, with perfectly balanced classes. (pause)

**▶ Slide 5 — Avoiding data leakage**

I also paid attention to data leakage.

The English RoBERTa model was fine-tuned on the TweetEval training split, so I sampled only from the test split, which the model has never seen. For Turkish, several models on Hugging Face were trained on exactly my dataset, so I excluded them and chose a model trained on a different corpus. (pause)

---

## Part 2 — Methods and Overall Results (2:45 – 6:05)

**▶ Slide 6 — Method 1: VADER**

The first method is VADER: a dictionary of about seven and a half thousand English words, emoticons and slang terms, each with a human-rated sentiment score. On top of that, it uses five simple rules, for example for capital letters, for words like "very", and for negation.

All scores are combined into one compound score, between minus one and plus one. I used the standard thresholds: above zero point zero five is positive, below minus zero point zero five is negative, and everything in between is neutral.

VADER needs no training, but it was built for English only. I applied it unchanged to Turkish as well. (pause)

**▶ Slide 7 — Method 2: Fine-tuned transformers**

The second method is a fine-tuned transformer model.

For English, I used the Twitter RoBERTa model from Cardiff NLP, with about one hundred twenty-five million parameters, fine-tuned on TweetEval. For Turkish, I used a BERTurk model with about one hundred eleven million parameters, fine-tuned on one hundred fifty thousand Turkish e-commerce reviews. Both models directly output the three classes, and I used them without further training. (pause)

**▶ Slide 8 — Method 3: Zero-shot LLM**

The third method is a large language model: Qwen 2.5, with seven point six billion parameters. It also understands Turkish.

I ran it locally on my own computer with Ollama, so no data was sent to an external service. Each text was sent with the prompt on the slide, which asks for exactly one word: positive, negative or neutral.

I set the temperature to zero, so the answers are deterministic. If an answer contained none of the three labels, I counted it as neutral. This happened only four times out of three thousand, and every time, the model answered "mixed". (pause)

**▶ Slide 9 — Overall results**

Here are the overall results.

In English, BERT is the best method, with a macro-F1 of zero point seven three nine. The language model follows with zero point seven one one, and VADER reaches zero point five seven two.

In Turkish, the ranking changes. The language model is the best, with zero point seven seven eight. BERT reaches zero point six eight three. And VADER collapses to zero point two three five. (pause)

**▶ Slide 10 — Misclassification counts**

This table shows the eighteen mandatory numbers: how many of the five hundred samples in each class were misclassified.

Two things stand out.

First, for BERT and the language model, the neutral column often has the largest numbers. For example, BERT misclassifies one hundred seventy neutral English texts, and two hundred thirty-nine neutral Turkish texts.

Second, VADER on Turkish misclassifies four hundred eighty-two negative and four hundred sixty-seven positive texts, but only three neutral ones. The error analysis explains why. (pause)

---

## Part 3 — Error Analysis and Conclusion (6:05 – 9:50)

**▶ Slide 11 — Finding 1: Neutral is the hardest class**

My first finding is that neutral is the hardest class.

When BERT or the language model makes a mistake, the neutral class is involved in eighty-five to ninety-six percent of the cases. So these models almost always get the direction right; they struggle with deciding whether a text carries any sentiment at all.

VADER is different. It often confuses positive and negative directly. For example, one hundred thirty-one negative English tweets were labelled positive. Single words cannot capture sarcasm, or criticism of something positive. (pause)

**▶ Slide 12 — Finding 2: VADER does not speak Turkish**

My second finding is simple: VADER does not speak Turkish.

Only three point seven percent of the Turkish texts contain even one word from VADER's dictionary. For the English tweets, it is seventy point one percent.

When no word is known, the score is zero, and the prediction is neutral. That is why VADER predicted neutral for fourteen hundred sixteen of the fifteen hundred Turkish texts.

So its ninety-nine percent recall on neutral is not understanding; it is just the default answer. (pause)

**▶ Slide 13 — Finding 3: Domain shift and label bias**

My third finding is about domain shift and label bias.

The Turkish BERT model was trained on product reviews. So it reads Wikipedia sentences as if they were reviews. A sentence about a political scandal becomes negative. A sentence about a growing kingdom becomes positive.

As a result, BERT misclassifies two hundred thirty-six of the four hundred ninety-seven Wikipedia sentences. The language model misclassifies only ninety. This is the main reason why the language model wins in Turkish. On the reviews themselves, the two models are close, and BERT is even clearly better on negative film reviews.

At the same time, the language model has a clear bias towards neutral. It predicted neutral five hundred ninety-seven times in English, and six hundred twelve times in Turkish, although each class has exactly five hundred samples. Its biggest single error is positive texts labelled as neutral. (pause)

**▶ Slide 14 — Hard cases**

One hundred sixty-one English and one hundred fifty-two Turkish texts were misclassified by all three methods. They show the limits of the task: sarcasm, like "something something Clinton foundation… right?"; mixed reviews, like "the product is nice, but the strainer is badly designed"; and questionable gold labels, like a film review saying "don't miss it, the ending is amazing" that is labelled negative. (pause)

**▶ Slide 15 — Conclusion and limitations**

To conclude, I have three main take-aways.

One: a fine-tuned transformer is the best and the cheapest choice, when you have training data from the same language and the same domain.

Two: a zero-shot language model is the most robust across languages and domains. But it is much slower, and it leans towards neutral.

Three: a rule-based model like VADER is transparent and fast, but it only works in the language it was built for.

The main limitations are the different writing style of the Turkish neutral class, a single sample without significance tests, and testing only one language model with one prompt.

Thank you for listening.
