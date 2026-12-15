"""Builds report/report.docx. Every number in the report is read from the files in results/
(and data/ for example texts), so the document can be regenerated after any re-run:
    python report/build_report.py
"""
import os, pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, "results", f)
import sys; sys.path.insert(0, ROOT)
from config import EN_BERT, TR_BERT, OLLAMA_MODEL, PER_CLASS, SEED, LABELS
from run_llm import PROMPT

STUDENT = "Arda Yavaşgül"
STUDENT_ID = os.environ.get("STUDENT_ID", "<student-id>")  # set STUDENT_ID before building
METHOD_NAME = {"vader": "VADER", "bert": "BERT", "llm": "LLM"}
LANG_NAME = {"en": "English", "tr": "Turkish"}
ORDER = [("vader", "en"), ("bert", "en"), ("llm", "en"), ("vader", "tr"), ("bert", "tr"), ("llm", "tr")]

# ----------------------------------------------------------------------------- data
err = pd.read_csv(R("misclassification_counts.csv"))
met = pd.read_csv(R("summary_metrics.csv"))
pcm = pd.read_csv(R("per_class_metrics.csv"))
pdist = pd.read_csv(R("prediction_distribution.csv"))
dstats = pd.read_csv(R("dataset_stats.csv"))
cov = pd.read_csv(R("vader_lexicon_coverage.csv")).set_index("lang")
src = pd.read_csv(R("tr_errors_by_source.csv"))
agree = pd.read_csv(R("method_agreement.csv")).set_index("lang")
prof = pd.read_csv(R("profanity_filter.csv"))
cms = {(m, l): pd.read_csv(R(f"cm_{m}_{l}.csv"), index_col=0) for m, l in ORDER}

def mis(m, l, c):  return int(err.query("method==@m and lang==@l and true_class==@c").misclassified.iloc[0])
def metric(m, l, k): return float(met.query("method==@m and lang==@l")[k].iloc[0])
def pc(m, l, c, k): return float(pcm.query("method==@m and lang==@l and cls==@c")[k].iloc[0])
def cm(m, l, t, p): return int(cms[(m, l)].loc[t, p])
def pd_(m, l, c):  return int(pdist.query("method==@m and lang==@l")[f"pred_{c}"].iloc[0])
def tot_mis(m, l): return sum(mis(m, l, c) for c in LABELS)
pct = lambda x: f"{100 * x:.1f}%"

# ----------------------------------------------------------------------------- docx helpers
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for s in doc.sections:
    s.left_margin = s.right_margin = Cm(2.5); s.top_margin = s.bottom_margin = Cm(2.2)

st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
for name, size, before in (("Heading 1", 15, 18), ("Heading 2", 12.5, 12), ("Heading 3", 11.5, 10)):
    h = doc.styles[name]; h.font.name = "Calibri"; h.font.size = Pt(size); h.font.bold = True
    h.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    rf = h.element.rPr.find(qn("w:rFonts"))
    if rf is None: rf = OxmlElement("w:rFonts"); h.element.rPr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rf.set(qn(a), "Calibri")
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    h.paragraph_format.space_before = Pt(before); h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True

def para(text="", bold_prefix=None, italic=False, align=None, size=None, after=None):
    p = doc.add_paragraph()
    if bold_prefix: p.add_run(bold_prefix).bold = True
    r = p.add_run(text); r.italic = italic
    if size: r.font.size = Pt(size)
    if align is not None: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p

def bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(it, tuple): p.add_run(it[0]).bold = True; p.add_run(it[1])
        else: p.add_run(it)

def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hex_color); tcPr.append(sh)

caption_no = {"Table": 0, "Figure": 0}
def caption(kind, text):
    caption_no[kind] += 1
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"{kind} {caption_no[kind]}. "); r.bold = True; r.font.size = Pt(9.5)
    r = p.add_run(text); r.italic = True; r.font.size = Pt(9.5)
    p.paragraph_format.space_after = Pt(10)
    return caption_no[kind]

def table(header, rows, widths, cap, bold_first_col=False, align_num=True):
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.text = ""; r = c.paragraphs[0].add_run(str(h)); r.bold = True; r.font.size = Pt(9.5)
        shade(c, "D9E2F3"); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""; r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(9.5)
            if bold_first_col and i == 0: r.bold = True
            if align_num and i > 0: cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in t.rows:
        for i, w in enumerate(widths): row.cells[i].width = Cm(w)
        for c in row.cells: c.paragraphs[0].paragraph_format.space_after = Pt(0)
    return caption("Table", cap)

def code_block(text):
    p = doc.add_paragraph(); r = p.add_run(text); r.font.name = "Consolas"; r.font.size = Pt(9)
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    pPr = p._p.get_or_add_pPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), "F2F2F2"); pPr.append(sh)
    p.paragraph_format.left_indent = Cm(0.5); p.paragraph_format.right_indent = Cm(0.5)

def page_break(): doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

def add_page_numbers():
    p = doc.sections[0].footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        r = p.add_run()
        if kind: f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), kind); r._r.append(f)
        else: it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)

# ============================================================================= COVER
for _ in range(4): doc.add_paragraph()
para("Doğuş University", align=WD_ALIGN_PARAGRAPH.CENTER, size=13)
para("Data Mining and Data Warehouse — Course Project", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
doc.add_paragraph()
p = para("", align=WD_ALIGN_PARAGRAPH.CENTER)
r = p.add_run("Comparative Sentiment Analysis of English and Turkish Texts:\nRule-Based, Transformer-Based and LLM-Based Approaches")
r.bold = True; r.font.size = Pt(18); r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
doc.add_paragraph(); doc.add_paragraph()
para("Prepared by", align=WD_ALIGN_PARAGRAPH.CENTER, size=11).runs[0].bold = True
para(STUDENT, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para(f"Student ID: {STUDENT_ID}", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
doc.add_paragraph()
para("Instructor: [Instructor name]", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Submission date: 26 November 2026", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
for _ in range(3): doc.add_paragraph()
para("Signature: ______________________", align=WD_ALIGN_PARAGRAPH.CENTER, size=10)
page_break()
add_page_numbers()

# ============================================================================= ABSTRACT
best_en = max(("vader", "bert", "llm"), key=lambda m: metric(m, "en", "macro_f1"))
best_tr = max(("vader", "bert", "llm"), key=lambda m: metric(m, "tr", "macro_f1"))
doc.add_heading("Abstract", level=1)
para("This report compares three families of sentiment analysis methods — a lexicon/rule-based model (VADER), "
     "fine-tuned transformer encoders (RoBERTa for English, BERTurk for Turkish) and a zero-shot large language model "
     f"({OLLAMA_MODEL}, run locally via Ollama) — on two balanced three-class datasets of {3 * PER_CLASS} texts each "
     f"({PER_CLASS} negative, {PER_CLASS} neutral, {PER_CLASS} positive): English tweets from TweetEval and Turkish texts from the "
     "winvoker Turkish sentiment corpus. "
     f"On English, the best macro-F1 is obtained by {METHOD_NAME[best_en]} ({metric(best_en, 'en', 'macro_f1'):.3f}); on Turkish, "
     f"by {METHOD_NAME[best_tr]} ({metric(best_tr, 'tr', 'macro_f1'):.3f}). VADER, whose lexicon is English-only, collapses on Turkish "
     f"(macro-F1 {metric('vader', 'tr', 'macro_f1'):.3f}) and labels {pd_('vader', 'tr', 'neutral')} of 1500 Turkish texts as neutral. "
     "A class-based error analysis of all 18 method × language × class combinations shows that the neutral class is the main "
     "source of errors for the learned models, and that error patterns are strongly shaped by lexicon coverage, domain shift "
     "between training and test data, and the label bias of each method.")

# ============================================================================= 1 INTRODUCTION
doc.add_heading("1. Introduction and Goal", level=1)
para("Sentiment analysis assigns a polarity (here: negative, neutral or positive) to a piece of text. Three generations of "
     "methods are in common use today: (i) rule-based systems that score text with a hand-built sentiment lexicon and "
     "heuristic rules; (ii) pre-trained transformer encoders such as BERT and RoBERTa that are fine-tuned on labelled "
     "sentiment data; and (iii) general-purpose large language models (LLMs) that are prompted to perform the task without "
     "any task-specific training (zero-shot prompting).")
para("The goal of this project is to apply all three methods separately to an English and a Turkish dataset and to compare "
     "them methodologically. The central question is not only which method is most accurate, but which kinds of errors each "
     "method makes, for which class and in which language. Following the assignment, the primary analysis is therefore the "
     "number of misclassified samples per method, per language and per true class (3 × 2 × 3 = 18 values), complemented by "
     "accuracy, macro-F1, per-class precision/recall/F1 and confusion matrices.")

# ============================================================================= 2 DATASETS
doc.add_heading("2. Datasets", level=1)
doc.add_heading("2.1 English: TweetEval – Sentiment", level=2)
para("The English data is the sentiment subset of TweetEval (Barbieri et al., 2020; Hugging Face id cardiffnlp/tweet_eval, "
     "configuration sentiment), which reuses the SemEval-2017 Task 4A tweets. Each tweet is labelled 0 = negative, "
     "1 = neutral, 2 = positive. User mentions are already anonymised as @user. "
     "Only the official test split (12,284 tweets) was used as the sampling pool. This is a deliberate methodological choice: "
     f"the English transformer model used in this study ({EN_BERT}) was fine-tuned on the TweetEval training split, so sampling "
     "from the training split would leak training data into the evaluation and inflate its scores.")
doc.add_heading("2.2 Turkish: winvoker Turkish Sentiment Analysis Dataset", level=2)
para("The Turkish data is the winvoker/turkish-sentiment-analysis-dataset on Hugging Face (train + test splits, 489,644 texts "
     "in total), labelled Positive / Negative / Notr (neutral). It is a compilation of several Turkish corpora: product reviews, "
     "store reviews, film reviews (HUMIR), tweets and Wikipedia sentences. The sub-corpus of every sampled text was kept in a "
     "source column so that errors can be analysed per domain (Section 5.3). An important property of this dataset is that "
     "almost all neutral texts come from Wikipedia, while positive and negative texts are user-generated reviews and tweets; "
     "the consequences of this are discussed in Sections 5 and 7.")
doc.add_heading("2.3 Preprocessing and Sampling", level=2)
para("Both datasets were prepared by the same pipeline (data.py and profanity.py):")
bullets([
    ("Label normalisation: ", "all raw labels were mapped to negative / neutral / positive."),
    ("Cleaning: ", "missing texts, exact duplicate texts and texts of three characters or fewer were removed."),
    ("Profanity filter: ", "texts containing swear words, vulgar expressions or slurs were removed from the whole pool before "
     "sampling, using a hand-written list of regular expressions for each language. Mild insults such as \"stupid\" or "
     "\"aptal\" were deliberately kept, because they are a natural part of negative reviews. The Turkish patterns were "
     "checked against frequent false positives (e.g. \"sıkıcı\" written as \"sikici\", \"şikayet\" written as \"sikayet\", "
     "\"götürmek\", the Goths \"Got\"). Because the filter is applied uniformly to every text before sampling, it is a "
     "preprocessing rule and not a selection of samples."),
    ("Balanced sampling: ", f"from the filtered pool, exactly {PER_CLASS} texts per class were drawn at random with a fixed seed "
     f"({SEED}), then shuffled. This gives {3 * PER_CLASS} texts per language and makes every class equally weighted in the "
     "error counts."),
])
rows = []
for _, r in prof.iterrows():
    rows.append([LANG_NAME[r.lang], r.label, f"{r.pool_after_cleaning:,}", f"{r.removed_profane:,}", f"{r.pool_after_filter:,}", PER_CLASS])
table(["Language", "Class", "Pool after cleaning", "Removed (profanity)", "Pool after filter", "Sampled"],
      rows, [2.4, 2.2, 3.2, 3.2, 3, 2], "Sampling pools, profanity filter and final sample size per class.")
rows = [[LANG_NAME[r.lang], r.label, r.n, r.mean_chars, r.median_words] for _, r in dstats.iterrows()]
table(["Language", "Class", "Samples", "Mean length (chars)", "Median length (words)"], rows, [2.6, 2.4, 2.2, 3.6, 3.8],
      "Final datasets used in all experiments.")
trlen = dstats.set_index(["lang", "label"])
en_len = dstats.query("lang=='en'").mean_chars
para(f"The English tweets are short and homogeneous in length (mean {en_len.min()}–{en_len.max()} characters per class). The Turkish texts differ strongly between classes: "
     f"neutral Wikipedia sentences are short (mean {trlen.loc[('tr', 'neutral'), 'mean_chars']} characters) whereas negative "
     f"reviews are long (mean {trlen.loc[('tr', 'negative'), 'mean_chars']} characters).")

# ============================================================================= 3 METHODS
doc.add_heading("3. Methods", level=1)
doc.add_heading("3.1 Rule-Based: VADER", level=2)
para("VADER (Valence Aware Dictionary and sEntiment Reasoner; Hutto & Gilbert, 2014; package vaderSentiment 3.3.2) is a "
     "lexicon- and rule-based model designed for social-media English. Its lexicon contains about 7,500 English words, "
     "emoticons, emoji and slang terms, each with a human-rated valence between −4 and +4. Five heuristic rules adjust the "
     "valence: punctuation (\"!\"), capitalisation, degree modifiers (\"very\", \"slightly\"), the contrastive conjunction "
     "\"but\" and negation in a three-word window. The sum of valences is normalised to a compound score in [−1, 1]. "
     "No training is involved. The standard thresholds recommended by the authors were used:")
code_block("compound >= 0.05            -> positive\ncompound <= -0.05           -> negative\n-0.05 < compound < 0.05     -> neutral")
para("VADER was applied unchanged to the Turkish texts as well (no translation), as the assignment requires all methods to "
     "be run on both datasets. This deliberately tests how a language-specific lexicon behaves outside its language.")

doc.add_heading("3.2 Transformer-Based: Fine-Tuned RoBERTa (English) and BERTurk (Turkish)", level=2)
para("Both models are encoder-only transformers with a classification head on top of the sentence representation; they were "
     "used as published, without further training, through the Hugging Face transformers text-classification pipeline "
     "(inputs truncated to 128 tokens, batch size 32, Apple MPS GPU).")
table(["", "English", "Turkish"], [
    ["Model id", EN_BERT, TR_BERT],
    ["Architecture", "RoBERTa-base", "BERT-base (BERTurk, cased)"],
    ["Layers / hidden size / heads", "12 / 768 / 12", "12 / 768 / 12"],
    ["Parameters", "124.6 M", "110.6 M"],
    ["Vocabulary", "50,265 (byte-level BPE)", "32,000 (WordPiece)"],
    ["Pre-training", "~124 M tweets (2018–2021)", "35 GB Turkish corpus (dbmdz)"],
    ["Fine-tuning data", "TweetEval sentiment (train)", "TRSAv1: 150k Turkish e-commerce reviews"],
    ["Output classes", "negative / neutral / positive", "Negative / Neutral / Positive"],
], [4.2, 5.6, 6.2], "Transformer models used.", bold_first_col=True, align_num=False)
para("Model choice for Turkish. The Hugging Face Hub was searched for BERTurk-based three-class sentiment models. Binary "
     "models (e.g. savasy/bert-base-turkish-sentiment-cased) were excluded because they cannot predict neutral. Several "
     "three-class BERTurk models were also excluded because they were fine-tuned on the same winvoker dataset used here as "
     "test data, which would constitute data leakage. The selected model, incidelen/bert-base-turkish-sentiment-analysis-cased, "
     "is BERTurk fine-tuned on the independent TRSAv1 corpus (Aydoğan & Kocaman, 2022; balanced, 50k per class). The English "
     "model was fine-tuned on TweetEval train, which is why only TweetEval test was sampled (Section 2.1).")

doc.add_heading("3.3 LLM-Based: Zero-Shot Prompting of Qwen2.5-7B-Instruct", level=2)
para(f"The LLM used is {OLLAMA_MODEL} (Qwen2.5-7B-Instruct, Alibaba Cloud), a decoder-only transformer with 7.6 B parameters "
     "and a 32k-token context window, pre-trained on multilingual data including Turkish. It was run locally with Ollama "
     "(4-bit Q4_K_M quantisation, Apple M1 GPU), so no data was sent to an external API. Each text was sent in a separate chat "
     "request with the following zero-shot prompt (no examples, no system prompt other than the model default):")
code_block(PROMPT.replace("{t}", "<text>"))
bullets([
    ("Decoding: ", f"temperature 0 (greedy decoding) and fixed seed {SEED}, so the answers are deterministic and reproducible."),
    ("Answer parsing: ", "the answer is lower-cased and the first of the words negative / neutral / positive (checked in that "
     "order) that occurs in it is taken as the prediction."),
    ("Unparseable answers: ", "if none of the three words occurs, the prediction is set to neutral. The number of such cases is "
     "reported in Section 4."),
    ("Robustness: ", "every raw answer is cached immediately, failed requests are retried three times, and the raw answers are "
     "stored next to the predictions (predictions/llm_<lang>.csv)."),
])

doc.add_heading("3.4 Evaluation Protocol", level=2)
para("All methods were run on exactly the same samples. For each method and language, the confusion matrix against the gold "
     "labels was computed with scikit-learn. From it the following are reported: the number and rate of misclassified samples per true class "
     f"(out of {PER_CLASS}), accuracy, macro-averaged F1 (the unweighted mean of the per-class F1 scores, appropriate for "
     "balanced classes) and per-class precision, recall and F1. Additional diagnostics (prediction distributions, VADER lexicon "
     "coverage, Turkish errors per sub-corpus, agreement between methods and samples misclassified by all methods) are computed "
     "by evaluate.py and stored in results/.")

# ============================================================================= 4 RESULTS
doc.add_heading("4. Results", level=1)
doc.add_heading("4.1 Overall Performance", level=2)
rows = [[METHOD_NAME[m], LANG_NAME[l], f"{metric(m, l, 'accuracy'):.3f}", f"{metric(m, l, 'macro_f1'):.3f}", tot_mis(m, l)]
        for m, l in ORDER]
t_overall = table(["Method", "Language", "Accuracy", "Macro-F1", "Misclassified (of 1500)"], rows, [2.6, 2.6, 2.6, 2.6, 4],
                  "Overall accuracy and macro-F1.")

doc.add_heading("4.2 Misclassification Counts per Method, Language and Class", level=2)
para("Table {} gives the mandatory 18 values: the number of samples of each true class (out of {}) that each method "
     "assigned to a wrong class.".format(caption_no["Table"] + 1, PER_CLASS))
rows = []
for l in ("en", "tr"):
    for m in ("vader", "bert", "llm"):
        rows.append([LANG_NAME[l], METHOD_NAME[m]] + [f"{mis(m, l, c)} ({pct(mis(m, l, c) / PER_CLASS)})" for c in LABELS]
                    + [tot_mis(m, l)])
table(["Language", "Method", "Negative", "Neutral", "Positive", "Total"], rows, [2.6, 2.2, 2.9, 2.9, 2.9, 2],
      "Misclassified samples per true class (error rate in brackets).", bold_first_col=True)

doc.add_heading("4.3 Per-Class Precision, Recall and F1", level=2)
rows = []
for m, l in ORDER:
    rows.append([METHOD_NAME[m], LANG_NAME[l]] + [f"{pc(m, l, c, 'precision'):.2f} / {pc(m, l, c, 'recall'):.2f} / {pc(m, l, c, 'f1'):.2f}" for c in LABELS])
table(["Method", "Language", "Negative P / R / F1", "Neutral P / R / F1", "Positive P / R / F1"], rows,
      [2, 2.2, 3.9, 3.9, 3.9], "Per-class precision (P), recall (R) and F1.")

doc.add_heading("4.4 Prediction Distributions", level=2)
para("Since each class contains exactly 500 samples, an unbiased classifier should predict each label about 500 times. "
     "Deviations reveal a method's label bias.")
rows = [[METHOD_NAME[r.method], LANG_NAME[r.lang], r.pred_negative, r.pred_neutral, r.pred_positive, r.unparseable]
        for _, r in pdist.set_index(["method", "lang"]).loc[ORDER].reset_index().iterrows()]
t_pred = table(["Method", "Language", "Predicted negative", "Predicted neutral", "Predicted positive", "Unparseable (LLM)"],
      rows, [2, 2.2, 3, 3, 3, 3], "Number of times each label was predicted (true distribution: 500 / 500 / 500).")

doc.add_heading("4.5 Confusion Matrices", level=2)
para("Rows are true classes, columns are predicted classes; the diagonal holds the correct predictions.")
g = doc.add_table(rows=3, cols=2); g.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, m in enumerate(("vader", "bert", "llm")):
    for j, l in enumerate(("en", "tr")):
        c = g.rows[i].cells[j]; c.width = Cm(8)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraphs[0].add_run().add_picture(R(f"cm_{m}_{l}.png"), width=Cm(6.6))
caption("Figure", "Confusion matrices (left: English, right: Turkish; top to bottom: VADER, BERT, LLM).")

# ============================================================================= 5 ERROR ANALYSIS
def neutral_share(m, l):
    """Share of all errors in which neutral is either the true or the predicted class."""
    c = cms[(m, l)]; wrong = c.values.sum() - c.values.trace()
    polar = c.loc["negative", "positive"] + c.loc["positive", "negative"]
    return (wrong - polar) / wrong, int(polar)

def example(lang, i):
    w = pd.read_csv(R(f"all_wrong_{lang}.csv")).set_index("id").loc[i]
    return w.text.strip(), w.label, w.vader, w.bert, w.llm

srcq = lambda m, s, c, k: int(src.query("method==@m and source==@s and true_class==@c")[k].iloc[0])

doc.add_heading("5. Class-Based Error Analysis and Interpretation", level=1)

doc.add_heading("5.1 The Neutral Class Is the Main Source of Errors", level=2)
sh = {k: neutral_share(*k) for k in ORDER}
para(f"For the learned models, the neutral class is involved in almost every error. In English, BERT misclassifies "
     f"{mis('bert', 'en', 'neutral')} neutral tweets — more than either polar class ({mis('bert', 'en', 'negative')} negative, "
     f"{mis('bert', 'en', 'positive')} positive) — and its neutral F1 ({pc('bert', 'en', 'neutral', 'f1'):.2f}) is clearly below its "
     f"negative and positive F1 ({pc('bert', 'en', 'negative', 'f1'):.2f} and {pc('bert', 'en', 'positive', 'f1'):.2f}). "
     f"The same holds for the LLM in English (neutral F1 {pc('llm', 'en', 'neutral', 'f1'):.2f}) and for BERT in Turkish "
     f"(neutral F1 {pc('bert', 'tr', 'neutral', 'f1'):.2f}, {mis('bert', 'tr', 'neutral')} neutral texts misclassified).")
para(f"The confusion matrices show the structure of these errors. Confusions between the two polar classes are rare: for "
     f"BERT, neutral is the true or predicted class in {pct(sh[('bert', 'en')][0])} (English) and {pct(sh[('bert', 'tr')][0])} "
     f"(Turkish) of all errors; for the LLM in {pct(sh[('llm', 'en')][0])} and {pct(sh[('llm', 'tr')][0])}. In other words, the "
     f"learned models almost always get the direction of the sentiment right and fail at deciding whether a text is "
     f"sentiment-bearing at all. This is expected: the boundary between \"weakly positive\" and \"neutral\" is fuzzy even for "
     f"human annotators, and in tweets neutral often means factual news or announcements that nevertheless contain "
     f"evaluative words. VADER is the exception: in English only {pct(sh[('vader', 'en')][0])} of its errors involve neutral, "
     f"and it confuses the two polar classes {sh[('vader', 'en')][1]} times (for example, {cm('vader', 'en', 'negative', 'positive')} "
     f"negative tweets are labelled positive), because a word-level lexicon cannot recognise sarcasm, negated context beyond "
     f"three words, or the fact that a positive word is the target of criticism.")

doc.add_heading("5.2 VADER on Turkish: A Lexicon Outside Its Language", level=2)
para(f"VADER's results on Turkish (accuracy {metric('vader', 'tr', 'accuracy'):.3f}, macro-F1 {metric('vader', 'tr', 'macro_f1'):.3f}) "
     f"are not a sentiment analysis result but a measure of lexicon coverage. Only {pct(cov.loc['tr', 'texts_with_lexicon_hit'])} "
     f"of the Turkish texts contain at least one word of VADER's lexicon, compared with {pct(cov.loc['en', 'texts_with_lexicon_hit'])} "
     f"of the English tweets (token coverage {pct(cov.loc['tr', 'token_coverage'])} vs. {pct(cov.loc['en', 'token_coverage'])}). "
     f"With no recognised word the compound score is 0, so VADER predicts neutral for {pd_('vader', 'tr', 'neutral')} of the 1500 "
     f"Turkish texts. This produces a misleading per-class picture: neutral recall is {pc('vader', 'tr', 'neutral', 'recall'):.3f} "
     f"(only {mis('vader', 'tr', 'neutral')} errors), while {mis('vader', 'tr', 'negative')} negative and "
     f"{mis('vader', 'tr', 'positive')} positive texts are misclassified. The neutral \"success\" is an artefact of the default "
     f"output, not of understanding. Inspection of the few correct polar predictions shows that they are triggered by "
     f"language-independent cues — emoticons such as \":)\" and \";)\", which are in VADER's lexicon — and by English words "
     f"inside Turkish film reviews (e.g. film titles containing \"doom\" or \"die\"). This confirms that a rule-based model "
     f"cannot be transferred across languages without translating either the text or the lexicon.")

doc.add_heading("5.3 Domain Shift: The Turkish Neutral Class", level=2)
para(f"In Turkish, nearly all neutral texts are Wikipedia sentences. The Turkish BERT model was fine-tuned on e-commerce "
     f"reviews (TRSAv1), where \"neutral\" means a lukewarm review, not encyclopedic prose. As a result BERT misclassifies "
     f"{srcq('bert', 'wiki', 'neutral', 'misclassified')} of the {srcq('bert', 'wiki', 'neutral', 'n')} Wikipedia sentences; over all "
     f"neutral texts, {cm('bert', 'tr', 'neutral', 'negative')} are predicted negative and {cm('bert', 'tr', 'neutral', 'positive')} positive. "
     "The errors are interpretable: sentences that describe negative events in a neutral register (soldiers being "
     "recruited, a political scandal, the poor being left behind) are read as complaints, while sentences about growth or "
     "success (a kingdom that prospered, a stadium that also hosts athletics) are read as praise. BERT therefore over-predicts "
     f"negative ({pd_('bert', 'tr', 'negative')} predictions for 500 negative texts).")
para(f"The LLM, which has no task-specific training and a general notion of what \"neutral\" means, misclassifies only "
     f"{srcq('llm', 'wiki', 'neutral', 'misclassified')} Wikipedia sentences; its Turkish neutral F1 is "
     f"{pc('llm', 'tr', 'neutral', 'f1'):.2f} compared with {pc('bert', 'tr', 'neutral', 'f1'):.2f} for BERT. This is the main "
     f"reason why the LLM is more accurate on Turkish ({metric('llm', 'tr', 'accuracy'):.3f}) than on English "
     f"({metric('llm', 'en', 'accuracy'):.3f}): Turkish neutral texts differ from polar texts not only in sentiment but also in "
     "genre, which makes them easier to separate. The comparison of the two languages must be read with this dataset artefact "
     "in mind (see Section 7).")
para(f"On the user-generated Turkish texts the picture is different. On positive product reviews the two learned models "
     f"make almost the same number of errors (BERT {srcq('bert', 'urun_yorumlari', 'positive', 'misclassified')}, LLM "
     f"{srcq('llm', 'urun_yorumlari', 'positive', 'misclassified')} of {srcq('llm', 'urun_yorumlari', 'positive', 'n')}), and on "
     f"negative film reviews (HUMIR) BERT is clearly better (BERT {srcq('bert', 'HUMIR', 'negative', 'misclassified')}, LLM "
     f"{srcq('llm', 'HUMIR', 'negative', 'misclassified')} of {srcq('llm', 'HUMIR', 'negative', 'n')}). The LLM's overall Turkish "
     "advantage therefore comes from the neutral class, not from the reviews. Many of the remaining review errors are texts "
     "with mixed sentiment (\"the product is nice but…\"), whose single gold label depends on which part the annotator "
     "weighted more.")

doc.add_heading("5.4 Label Bias of the LLM", level=2)
para(f"The prediction distributions (Table {t_pred}) reveal that the LLM is conservative: it predicts neutral "
     f"{pd_('llm', 'en', 'neutral')} times in English and {pd_('llm', 'tr', 'neutral')} times in Turkish (500 expected) and "
     f"positive only {pd_('llm', 'en', 'positive')} and {pd_('llm', 'tr', 'positive')} times. Its single largest error cell in both "
     f"languages is positive → neutral ({cm('llm', 'en', 'positive', 'neutral')} in English, {cm('llm', 'tr', 'positive', 'neutral')} "
     f"in Turkish). Consequently its positive precision is high ({pc('llm', 'en', 'positive', 'precision'):.2f} / "
     f"{pc('llm', 'tr', 'positive', 'precision'):.2f}) but its positive recall is low ({pc('llm', 'en', 'positive', 'recall'):.2f} / "
     f"{pc('llm', 'tr', 'positive', 'recall'):.2f}). Instruction-tuned LLMs tend to require explicit evidence before committing to "
     "a polar label, so mildly positive texts such as news of a good deed or a short \"fast delivery\" comment are labelled "
     f"neutral. The model followed the one-word output format almost perfectly: only {int(pdist.unparseable.sum())} of 3000 "
     "answers were unparseable, and all of them were the word \"mixed\" — produced for texts that indeed combine praise and "
     "criticism. Following the protocol these were mapped to neutral, which slightly reinforces the neutral bias.")
para("VADER shows the opposite bias in English: it predicts positive "
     f"{pd_('vader', 'en', 'positive')} times, because many tweets contain positive words used in negative or neutral contexts "
     "(sarcasm, negated hopes, polite formulas). BERT's distribution is the closest to uniform in English.")

doc.add_heading("5.5 Hard Cases: Sarcasm, Implicit Sentiment and Label Noise", level=2)
para(f"{int(agree.loc['en', 'all_methods_wrong'])} English and {int(agree.loc['tr', 'all_methods_wrong'])} Turkish texts were "
     "misclassified by all three methods (results/all_wrong_*.csv). Reading them reveals three recurring reasons, illustrated "
     "below (gold label | VADER / BERT / LLM prediction):")
for lang, i, why in (("en", 114, "Sarcasm: the negative attitude is expressed only through mocking repetition; no word is negative."),
                     ("en", 931, "Implicit sentiment: the gold label is positive (sympathy), but the text describes a disaster."),
                     ("en", 1372, "Questionable gold label: the text is clearly critical but is annotated neutral."),
                     ("tr", 1433, "Mixed sentiment: \"the product is nice but the strainer is badly designed\"; the gold label is negative."),
                     ("tr", 1013, "Rhetorical question: \"if so many people hate this app, who uses it?\" is annotated positive."),
                     ("tr", 1389, "Probable label error: \"don't miss it… the ending is amazing… acting is good\" is annotated negative.")):
    t, gold, v, b, l = example(lang, i)
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(f"\"{t}\"").italic = True
    p.add_run(f"  ({gold} | {v} / {b} / {l}). ").bold = True
    p.add_run(why)
para(f"Sarcasm and irony are particularly frequent in the English political tweets, where the literal meaning is often the "
     f"opposite of the intended one. No method handles them reliably, and the LLM's general language knowledge does "
     f"not compensate for this: its English accuracy ({metric('llm', 'en', 'accuracy'):.3f}) is still below the tweet-specific BERT model ({metric('bert', 'en', 'accuracy'):.3f}). "
     f"Part of the irreducible error is also annotation noise: some all-wrong texts are arguably mislabelled, which places an "
     f"upper bound on any method's score on these datasets.")
para(f"Finally, BERT and the LLM agree on {pct(agree.loc['en', 'bert_vs_llm_agreement'])} of the English and "
     f"{pct(agree.loc['tr', 'bert_vs_llm_agreement'])} of the Turkish texts, whereas VADER agrees with BERT on only "
     f"{pct(agree.loc['en', 'bert_vs_vader_agreement'])} (English) and {pct(agree.loc['tr', 'bert_vs_vader_agreement'])} (Turkish). "
     "The two neural approaches therefore capture largely the same signal, and their disagreements are concentrated on the "
     "neutral boundary.")

# ============================================================================= 6 COMPARISON AND CONCLUSION
doc.add_heading("6. Methodological Comparison and Conclusion", level=1)
table(["Criterion", "VADER (rule-based)", "BERT (fine-tuned encoder)", "LLM (zero-shot)"], [
    ["Training data needed", "None (hand-built lexicon)", "Large labelled corpus", "None (prompt only)"],
    ["Language dependence", "English only", "One model per language", "Multilingual"],
    ["Domain dependence", "Social-media English", "Strong (training domain)", "Weak"],
    ["Model size", "~7,500 lexicon entries", "110–125 M parameters", "7.6 B parameters"],
    ["Hardware / run time", "CPU, near-instant", "GPU helpful, seconds–minutes", "GPU needed, slowest"],
    ["Interpretability", "High (word scores)", "Low", "Low (can be asked to explain)"],
    ["Main weakness here", "Lexicon coverage, sarcasm", "Domain shift, neutral", "Neutral bias"],
    ["English macro-F1", f"{metric('vader', 'en', 'macro_f1'):.3f}", f"{metric('bert', 'en', 'macro_f1'):.3f}", f"{metric('llm', 'en', 'macro_f1'):.3f}"],
    ["Turkish macro-F1", f"{metric('vader', 'tr', 'macro_f1'):.3f}", f"{metric('bert', 'tr', 'macro_f1'):.3f}", f"{metric('llm', 'tr', 'macro_f1'):.3f}"],
], [3.4, 4.1, 4.3, 4.2], "Methodological comparison of the three approaches.", bold_first_col=True, align_num=False)
para(f"English. The fine-tuned RoBERTa model is the best English method (macro-F1 {metric('bert', 'en', 'macro_f1'):.3f}), "
     f"ahead of the zero-shot LLM ({metric('llm', 'en', 'macro_f1'):.3f}) and VADER ({metric('vader', 'en', 'macro_f1'):.3f}). "
     "Its advantage comes from being trained on in-domain data — tweets annotated with the same guidelines — so it has learned "
     "the annotators' notion of neutral. The LLM, without any training example, comes within a few points, which shows how "
     "much general sentiment knowledge a 7B model already contains.")
para(f"Turkish. The zero-shot LLM is the best Turkish method (macro-F1 {metric('llm', 'tr', 'macro_f1'):.3f}), ahead of the "
     f"BERTurk model ({metric('bert', 'tr', 'macro_f1'):.3f}) and far ahead of VADER ({metric('vader', 'tr', 'macro_f1'):.3f}). "
     "The ranking is reversed compared with English because the Turkish BERT model is applied outside its training domain: "
     "it was fine-tuned on product reviews but is tested on a mixture of reviews, tweets and encyclopedic sentences. The LLM "
     "is not tied to any domain and benefits most from the genre difference of the Turkish neutral class.")
para("Overall, the experiment shows that (1) a fine-tuned encoder is the most accurate and by far the cheapest neural option "
     "when training data from the same domain and language exists; (2) a zero-shot LLM is the most robust choice across "
     "languages and domains, at a much higher computational cost and with a measurable bias towards neutral; and (3) a "
     "lexicon-based model is transparent and fast but only usable in the language and genre it was built for. For all methods "
     "the neutral class and non-literal language (sarcasm, mixed sentiment) remain the hardest problems.")

# ============================================================================= 7 LIMITATIONS
doc.add_heading("7. Limitations", level=1)
bullets([
    ("Dataset confound (Turkish): ", "neutral texts are almost exclusively Wikipedia sentences, so the Turkish neutral class "
     "differs in genre and length as well as sentiment. Turkish results, and the English–Turkish comparison, partly reflect "
     "this artefact."),
    ("Unequal in-domain conditions: ", "the English BERT model was fine-tuned on the same dataset family (different split) "
     "while the Turkish BERT model was not; this is realistic but favours the English model."),
    ("Single sample and run: ", f"results come from one balanced sample of {PER_CLASS} texts per class and one run per method; "
     "no confidence intervals or significance tests were computed, so small differences should not be over-interpreted."),
    ("One LLM, one prompt: ", f"only {OLLAMA_MODEL} in 4-bit quantisation and a single zero-shot prompt were evaluated. Larger "
     "models (e.g. GPT-4, Claude), few-shot examples or a definition of neutral in the prompt may change the results and the "
     "neutral bias. Unparseable answers were mapped to neutral."),
    ("No adaptation of VADER to Turkish: ", "VADER was applied without translation, as required for a direct comparison; "
     "machine translation or a Turkish lexicon would give a fairer picture of the rule-based approach."),
    ("Truncation: ", "transformer inputs were truncated to 128 tokens; some long Turkish reviews were therefore only partly seen."),
    ("Profanity filter and label noise: ", "removing profane texts mainly affected the negative class and may make it slightly "
     "less extreme than the original distribution; some gold labels in both datasets are questionable (Section 5.5)."),
])

# ============================================================================= REFERENCES
doc.add_heading("References", level=1)
for ref in [
    "Aydoğan, M. & Kocaman, V. (2022). TRSAv1: A new benchmark dataset for classifying user reviews on Turkish e-commerce websites. Journal of Information Science. doi:10.1177/01655515221074328",
    "Barbieri, F., Camacho-Collados, J., Espinosa Anke, L. & Neves, L. (2020). TweetEval: Unified benchmark and comparative evaluation for tweet classification. Findings of EMNLP 2020.",
    "Devlin, J., Chang, M.-W., Lee, K. & Toutanova, K. (2019). BERT: Pre-training of deep bidirectional transformers for language understanding. NAACL-HLT 2019.",
    "Hutto, C. J. & Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment analysis of social media text. ICWSM 2014.",
    "İncidelen, M. & Aydoğan, M. (2025). Sentiment analysis in Turkish using language models: A comparative study. European Journal of Technique, 15(1), 68–74.",
    "Liu, Y. et al. (2019). RoBERTa: A robustly optimized BERT pretraining approach. arXiv:1907.11692.",
    "Loureiro, D., Barbieri, F., Neves, L., Espinosa Anke, L. & Camacho-Collados, J. (2022). TimeLMs: Diachronic language models from Twitter. ACL 2022 (System Demonstrations).",
    "Qwen Team (2024). Qwen2.5 technical report. arXiv:2412.15115.",
    "Rosenthal, S., Farra, N. & Nakov, P. (2017). SemEval-2017 Task 4: Sentiment analysis in Twitter. SemEval 2017.",
    "Schweter, S. (2020). BERTurk – BERT models for Turkish. Zenodo. doi:10.5281/zenodo.3770924",
    "winvoker (2022). Turkish sentiment analysis dataset. Hugging Face: winvoker/turkish-sentiment-analysis-dataset.",
]:
    p = doc.add_paragraph(ref); p.paragraph_format.left_indent = Cm(0.8); p.paragraph_format.first_line_indent = Cm(-0.8)
    for r in p.runs: r.font.size = Pt(10)

doc.add_heading("Appendix: Source Code and Reproduction", level=1)
para("The source code is delivered together with this report. Run order (inside a Python virtual environment with the pinned "
     "requirements.txt and a local Ollama installation):")
code_block("pip install -r requirements.txt\npython data.py        # download, clean, profanity filter, balanced sampling\n"
           "python run_vader.py\npython run_bert.py\nollama pull qwen2.5:7b && python run_llm.py\n"
           "python evaluate.py    # all tables and figures -> results/\npython report/build_report.py")

out = os.path.join(ROOT, "report", "report.docx"); doc.save(out); print("saved", out)
