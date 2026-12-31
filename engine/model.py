from dataclasses import dataclass
import re
from collections import Counter

SIZE = 9
TOPICS = ("sports", "entertainment", "current_affairs", "other")
PERSONAS = {
    "sports_fan": ("sports", 3),
    "entertainment_fan": ("entertainment", 4),
    "current_affairs_fan": ("current_affairs", 6),
}
DIRS = {"across": (0, 1), "down": (1, 0)}
STOP = set("a an the and or of in on to for with is was were are be by as at it its that this from have has had new said says who what when where which after before into about over under than will would could also their his her they them our your one two three day news report announced first following during amid been being more many all some most not no how".split())


def tokens(text):
    return re.findall(r"[A-Za-z]+", str(text).lower())


def answer_form(value):
    return re.sub(r"[^A-Za-z]", "", str(value)).upper()


def key_terms(text):
    return {x for x in tokens(text) if x not in STOP and len(x) > 2}


def mask_answer(text, answer):
    if not answer:
        return text
    # Official checker strips every non-letter and rejects even cross-token substrings.
    while True:
        positions = [i for i,ch in enumerate(text) if ch.isascii() and ch.isalpha()]
        compact = "".join(text[i].upper() for i in positions)
        start = compact.find(answer.upper())
        if start < 0:
            return text.strip()
        first,last = positions[start],positions[start+len(answer)-1]
        # Mask whole lexical tokens, never ugly fragments such as ___nology.
        while first>0 and text[first-1].isascii() and text[first-1].isalpha():
            first-=1
        while last+1<len(text) and text[last+1].isascii() and text[last+1].isalpha():
            last+=1
        text = text[:first] + "___" + text[last+1:]



@dataclass(frozen=True)
class Candidate:
    answer: str
    clue: str
    headline_clue: str
    explanatory_clue: str
    title: str
    url: str
    date: str
    topic: str
    headline: str
    summary: str

    @property
    def source(self):
        return {"title": self.title, "url": self.url, "published_date": self.date}


def load_day(day):
    """Validate source date and evidence; de-duplicate by answer without generating facts."""
    date = day["date"]
    candidates = {}
    articles = []
    for a in day["articles"]:
        if a.get("published_date") != date:
            raise ValueError("Publication date mismatch: " + str(a.get("title")))
        topic = a.get("topic", "other")
        if topic not in TOPICS:
            raise ValueError("Unknown topic: " + str(topic))
        title = str(a["title"]).strip()
        url = str(a["url"]).strip()
        if not title or not url.startswith(("https://", "http://")):
            raise ValueError("Missing article provenance")
        headline = str(a.get("headline", title)).strip()
        summary = str(a.get("body") or a.get("summary", "")).strip()
        if not headline:
            raise ValueError("Missing headline")
        articles.append({"topic": topic, "headline": headline, "summary": summary})
        for raw in a.get("candidates", []):
            answer = answer_form(raw.get("answer", ""))
            clue = mask_answer(str(raw.get("clue", "")), answer)
            if not (3 <= len(answer) <= SIZE) or not clue or answer in candidates:
                continue
            # Candidate must be present in the actual evidence, not an unsupported puzzle noun.
            evidence = " ".join((headline, title, summary))
            if answer not in answer_form(evidence):
                continue
            candidates[answer] = Candidate(
                answer, clue,
                mask_answer(str(raw.get("headline_clue") or clue), answer),
                mask_answer(str(raw.get("explanatory_clue") or clue), answer),
                title, url, date, topic, headline, summary,
            )
    if len(candidates) < 8:
        raise ValueError(f"{date}: only {len(candidates)} eligible evidence-backed candidates")
    return list(candidates.values()), articles


def public_puzzle(puzzle):
    """Strict player boundary: no answer, solved grid, source title, URL, or hidden metadata."""
    return {
        "puzzle_id": puzzle["puzzle_id"],
        "news_date": puzzle["news_date"],
        "grid": ["".join("#" if x == "#" else "." for x in row) for row in puzzle["grid"]],
        "words": [
            {k: w[k] for k in ("id", "direction", "row", "col", "clue")}
            | {"length": len(w["answer"])}
            for w in puzzle["words"]
        ],
    }


def persona_evidence(articles, persona):
    own, _ = PERSONAS[persona]
    return [
        {"headline": a["headline"], "body": a["summary"] if a["topic"] == own else ""}
        for a in articles
    ]


def target_loss(scores):
    return sum(max(5-v, 0, v-6) for v in scores.values()) / len(scores)
