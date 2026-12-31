"""Independent structural, source and replay validation (not the supplied external checker)."""
from collections import deque
from datetime import date
import re
from .model import DIRS, PERSONAS, TOPICS, SIZE, answer_form

def validate(puzzle):
    grid=puzzle["grid"]
    if len(grid)!=SIZE or any(not re.fullmatch("[A-Z#]{9}",r) for r in grid):
        raise ValueError("invalid grid")
    date.fromisoformat(puzzle["news_date"])
    words=puzzle["words"]
    if len(words)!=8 or len({w["id"] for w in words})!=8 or len({w["answer"] for w in words})!=8:
        raise ValueError("exactly 8 unique words required")
    cells={(r,c):ch for r,row in enumerate(grid) for c,ch in enumerate(row) if ch!="#"}
    runs={}
    index=0
    for r,c in sorted(cells):
        starts=[]
        for d,(dr,dc) in DIRS.items():
            if (r-dr,c-dc) not in cells and (r+dr,c+dc) in cells:
                letters=[]
                pos=r,c
                while pos in cells:
                    letters.append(cells[pos])
                    pos=pos[0]+dr,pos[1]+dc
                starts.append((d,"".join(letters)))
        if starts:
            index+=1
            for d,word in starts:
                runs[f"{index}{d[0].upper()}"]=(d,r+1,c+1,word)
    actual={w["id"]:(w["direction"],w["row"],w["col"],w["answer"]) for w in words}
    if actual!=runs:
        raise ValueError("grid entries disagree with word list")
    seen=set(); q=deque([next(iter(cells))])
    while q:
        pos=q.popleft()
        if pos in seen or pos not in cells: continue
        seen.add(pos)
        r,c=pos
        q.extend(((r-1,c),(r+1,c),(r,c-1),(r,c+1)))
    if seen!=set(cells):
        raise ValueError("disconnected grid")
    for w in words:
        if not re.fullmatch("[A-Z]{3,9}",w["answer"]) or w["answer"] in answer_form(w["clue"]):
            raise ValueError("bad answer or leaked answer: "+w["id"])
        src=w["source"]
        if w["topic"] not in TOPICS or src["published_date"]!=puzzle["news_date"] or not src["url"].startswith(("https://","http://")):
            raise ValueError("invalid source or topic")
    if sorted(p["persona"] for p in puzzle["plays"])!=sorted(PERSONAS):
        raise ValueError("need one play per persona")
    answer={w["id"]:w["answer"] for w in words}
    for p in puzzle["plays"]:
        limit=PERSONAS[p["persona"]][1]
        streak=solved=0
        tried=set()
        for a in p["attempts"]:
            if a["word"] not in answer or a["word"] in tried or streak>=limit:
                raise ValueError("illegal play trajectory")
            tried.add(a["word"])
            if answer[a["word"]]==a["guess"]:
                solved+=1; streak=0
            else:
                streak+=1
        if (solved!=p["words_solved"] or (streak>=limit)!=p["gave_up"]
            or (not p["gave_up"] and len(tried)!=8)):
            raise ValueError("incorrect grading or premature stop")
    return True
