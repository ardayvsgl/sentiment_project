"""Profanity filter applied to the full dataset pools BEFORE balanced sampling (see data.py).

Texts containing swear words, vulgar expressions or slurs are removed. Mild insults
(e.g. "stupid", "aptal", "salak") are deliberately kept: they are a natural part of
negative reviews and removing them would artificially "clean" the negative class.
Turkish patterns are written to avoid common false positives such as
"sıkıcı/sikici" (boring), "şikayet/sikayet" (complaint), "sıkıştırmak/sikistirmak"
(to squeeze), "götürmek" (to take), "Got" (the Goths) and initials such as "S.King".
"""
import re

EN_WORDS = [
    r"\w*f+u+c+k\w*", r"f[\*\.@]+c?k\w*", r"fck\w*", r"fuk\w*", r"\w*m[ou]th(er|a)f\w*", r"wtf", r"stfu",
    r"shit+\w*", r"\w+shit\w*", r"sh[\*\.!1]+t\w*",
    r"b+i+t+c+h\w*", r"b[\*\.!1]+tch\w*", r"cunts?", r"twats?", r"wankers?",
    r"ass", r"asses", r"\w*assholes?", r"dumbass\w*", r"jackass\w*", r"a\$\$\w*",
    r"bastards?", r"dickheads?", r"cocksucker\w*", r"puss(y|ies)", r"piss( off)?",
    r"whores?", r"sluts?", r"nigg(a|er)s?", r"fag(got)?s?", r"retard(ed|s)?",
]

TR_WORDS = [
    r"amk", r"amq", r"aq", r"a\.q", r"amc[ıi][kğg]\w*", r"am[ıi]na",
    r"(has)?siktir\w*", r"sikerim", r"sikeyim", r"sikiyim", r"sikim\w*", r"sikik\w*",
    r"siktiğim\w*", r"siktigim\w*", r"s[\*\.]+k(tir|eyim|erim|iyim|im)\w*",
    r"orospu\w*", r"orosbu\w*", r"o\.?ç\.?", r"pi[çc]", r"pi[çc](ler|leri|lerine|lik|in|i|ini)",
    r"yarr?a[kğg]\w*", r"dalyara[kğg]\w*", r"göt(ü|ün|veren\w*|lek\w*)?", r"got(veren|lek)\w*", r"got(ten|tan|un|u|unu|une)",
    r"ibne\w*", r"pu[şs]t\w*", r"kahpe\w*", r"gavat\w*", r"pezeveng?k?\w*", r"yav[şs]ak\w*",
    r"kaltak\w*", r"sürtük\w*", r"[şs]erefsiz\w*",
    r"bok", r"bok(tan|u|lu|un|uma|unu|lar)\w*",
    r"anan[ıi] (sik|s\*k)\w*", r"anas[ıi]n[ıi] (sat|sik)\w*",
]

def _compile(words):
    # (?<!\w) / (?!\w) are Unicode-aware word boundaries (they also work next to ç, ş, ö, ...)
    return re.compile(r"(?<!\w)(" + "|".join(words) + r")(?!\w)")

PATTERNS = {"en": _compile(EN_WORDS), "tr": _compile(TR_WORDS)}

def tr_lower(text):
    """Lower-case Turkish text correctly (I -> ı, İ -> i)."""
    return text.replace("I", "ı").replace("İ", "i").lower()

def is_profane(text, lang):
    t = tr_lower(str(text)) if lang == "tr" else str(text).lower()
    return PATTERNS[lang].search(t) is not None

def match(text, lang):
    """Return the matched profane expression (used to inspect / document the filter)."""
    t = tr_lower(str(text)) if lang == "tr" else str(text).lower()
    m = PATTERNS[lang].search(t)
    return m.group(0) if m else None
