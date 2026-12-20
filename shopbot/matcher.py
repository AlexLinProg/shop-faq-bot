import re

WORD = re.compile(r"[a-zа-я0-9]+")


def normalize(text):
    return (text or "").lower().replace("ё", "е")


def parse_keywords(raw):
    """Ключевые слова через запятую. Слово - это начало слова ("достав" найдёт "доставка",
    "доставите"), фраза из нескольких слов ищется целиком."""
    return [k for k in (normalize(x).strip() for x in (raw or "").split(",")) if k]


def score(text, keywords):
    words = WORD.findall(normalize(text))
    joined = " ".join(words)
    total = 0
    for kw in keywords:
        if " " in kw:
            if kw in joined:
                total += 2
        elif any(w.startswith(kw) for w in words):
            total += 1
    return total


def find_topic(text, topics):
    best, best_score = None, 0
    for t in topics:
        s = score(text, parse_keywords(t["keywords"]))
        if s > best_score:
            best, best_score = t, s
    return best
