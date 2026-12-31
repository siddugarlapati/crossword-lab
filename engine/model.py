from dataclasses import dataclass
import re
from collections import Counter
from functools import cached_property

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



def headline_excerpt(headline,answer,max_words=9):
    """Contiguous, source-exact excerpt around a masked answer, bounded for readability."""
    masked=mask_answer(headline,answer)
    parts=list(re.finditer(r"\S+",masked))
    gaps=[i for i,p in enumerate(parts) if "___" in p.group()]
    if len(parts)<=max_words or len(gaps)!=1:
        return masked
    start=max(0,min(gaps[0]-max_words//2,len(parts)-max_words))
    end=start+max_words
    return ("… " if start else "")+masked[parts[start].start():parts[end-1].end()]+(" …" if end<len(parts) else "")


def repair_multiple_blanks(clue,answer,source):
    """Select a factual contiguous excerpt that has exactly one missing word."""
    has_url=lambda text: "://" in text or "www." in text.lower()
    if clue.count("___")<=1 and not has_url(clue):
        return clue
    words=list(re.finditer(r"\S+",source))
    options=[]
    for pos,match in enumerate(words):
        if answer.lower() not in tokens(match.group()):
            continue
        for offset in (4,3,5):
            start=max(0,min(pos-offset,len(words)-9))
            stop=min(len(words),start+9)
            text=" ".join(m.group() for m in words[start:stop])
            if has_url(text):
                continue
            masked=mask_answer(text,answer)
            if masked.count("___")!=1:
                continue
            terms=key_terms(masked)
            if len(terms)<3:
                continue
            # Reward informative anchor words, then earlier source occurrence.
            numeric=sum(any(ch.isdigit() for ch in m.group()) for m in words[start:stop])
            options.append((len(terms)-numeric*.5,-(pos-start-4)**2,-pos,masked))
    return max(options)[-1] if options else ""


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

    @cached_property
    def headline_accessible(self):
        """A full-token mention, not an accidental cross-token substring."""
        return self.answer.lower() in tokens(self.headline)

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
        headline = title  # Publisher title is the only headline-level evidence.
        summary = str(a.get("body") or a.get("summary", "")).strip()
        if not headline:
            raise ValueError("Missing headline")
        articles.append({"topic": topic, "headline": headline, "summary": summary})
        for raw in a.get("candidates", []):
            answer = answer_form(raw.get("answer", ""))
            clue = mask_answer(str(raw.get("clue", "")), answer)
            clue = repair_multiple_blanks(clue,answer,summary)
            if answer.lower() in STOP or answer.lower() in {"full","last","same","rise","rises","brings"}:
                continue
            if not (3 <= len(answer) <= SIZE) or not clue or answer in candidates:
                continue
            # Candidate must be present in the actual evidence, not an unsupported puzzle noun.
            evidence = " ".join((headline, title, summary))
            if answer not in answer_form(evidence):
                continue
            headline_clue=repair_multiple_blanks(mask_answer(str(raw.get("headline_clue") or clue),answer),answer,headline) or clue
            explanatory=repair_multiple_blanks(mask_answer(str(raw.get("explanatory_clue") or clue),answer),answer,summary) or clue
            candidates[answer] = Candidate(
                answer, clue, headline_clue, explanatory,
                title, url, date, topic, headline, summary,
            )
    # The creator can extract additional candidates directly from a news headline.
    # This is source-backed rather than drawing from an unrelated dictionary.
    # Limit to a small set of meaningful terms per story; suppress generic reporting verbs.
    generic = set("announce announces announced lead leads headline headlines searches story stories latest update updates major plans plan prepares release returns sets record report reports hints global ahead amid following weekend year years beat beats beaten four five six seven eight nine ten eleven twelve thirteen fourteen fifteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion runs films film stories sporting sports news records morning briefing trending bulletin daily december january february march april june july august september october november google trends dominating searches search good better best bad worse worst online today tomorrow yesterday watch where leading reports prices advance booking movie movies actor actors romantic full last same rise rises brings".split())
    for a in day["articles"]:
        headline = str(a["title"]).strip()
        title = str(a["title"]).strip()
        body = str(a.get("body") or a.get("summary", "")).strip()
        topic = a.get("topic", "other")
        words = re.findall(r"[A-Za-z]+", headline)
        ranks = sorted(enumerate(words), key=lambda pair: (not (pair[0]>0 and pair[1][:1].isupper()), -len(pair[1]), pair[0]))
        count = 0
        # Avoid turning a multiword proper name into several almost identical clues.
        groups = {}
        group = -1
        last_cap = False
        for pos, name in enumerate(words):
            cap=name[:1].isupper()
            if cap and not last_cap:
                group+=1
            if cap:
                groups[pos]=group
            last_cap=cap
        picked_groups=set()
        for pos, word in ranks:
            answer = word.upper()
            if (groups.get(pos) in picked_groups or not 4<=len(answer)<=SIZE or word.lower() in STOP|generic or answer in candidates
                or answer.lower() not in tokens(headline)):
                continue
            clue = headline_excerpt(headline,answer)
            if clue.count("___")!=1 or len(key_terms(clue))<2:
                continue
            candidates[answer] = Candidate(answer,clue,clue,clue,title,str(a["url"]).strip(),
                                           date,topic,headline,body)
            if pos in groups:
                picked_groups.add(groups[pos])
            count += 1
            if count>=2:
                break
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
