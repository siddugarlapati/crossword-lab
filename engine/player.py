"""Stateless persona solver: inputs contain only masked clues and permitted article text."""
from dataclasses import dataclass
from collections import Counter
from math import log
import re
from .model import DIRS, PERSONAS, STOP, key_terms, tokens, public_puzzle, persona_evidence

def stem(s):
    for suffix in ("ing","ed","es","s"):
        if s.endswith(suffix) and len(s)>len(suffix)+3:
            return s[:-len(suffix)]
    return s

def termset(text):
    return {stem(w) for w in key_terms(text)}

def coords(word):
    dr,dc=DIRS[word["direction"]]
    return [(word["row"]-1+i*dr,word["col"]-1+i*dc) for i in range(word["length"])]

@dataclass(frozen=True)
class Proposal:
    guess: str
    confidence: float

class PersonaSolver:
    def __init__(self,public_view,visible_articles):
        # Never accept the answer-bearing schema.
        if any("answer" in w or "source" in w or "topic" in w for w in public_view["words"]):
            raise ValueError("Player received private word fields")
        if any(set(x)-{"headline","body"} for x in visible_articles):
            raise ValueError("Player received private article metadata")
        self.view=public_view
        # Keep independent passages; no artificial match across an article boundary.
        self.passages=[str(a[k]) for a in visible_articles for k in ("headline","body") if str(a[k]).strip()]
        self.passage_tokens=[tokens(p) for p in self.passages]
        self.articles=[str(a["headline"])+" "+str(a["body"]) for a in visible_articles]
        self.documents=[]
        for doc in self.articles:
            raw=re.findall(r"[A-Za-z]+",doc)
            ls=[s.lower() for s in raw]
            self.documents.append((raw,ls,[stem(s) for s in ls],Counter(ls)))
        self.doc_terms=[termset(t) for t in self.articles]
        self.df=Counter(term for ts in self.doc_terms for term in ts)
        self.board={}
        self.attempted=set()

    def propose(self,word):
        constraints={i:self.board[p] for i,p in enumerate(coords(word)) if p in self.board}
        length=word["length"]
        if len(constraints)==length:
            return Proposal("".join(constraints[i] for i in range(length)),100.0)
        clue=word["clue"]
        terms=termset(clue)
        primary_terms=termset(re.sub(r"\s*\([^()]+\)\s*$","",clue)) or terms
        raw_clue_tokens=tokens(clue)
        # Match a clearly presented fill-in-the-blank phrase against permitted text.
        # No lookup against candidate metadata or answer key; all nonblank anchors must match.
        # A single exact completion in the text is more reliable than bag-of-words similarity.
        matches=set()
        phrases=[clue]+re.findall(r"\(([^()]*)\)",clue)
        for phrase in phrases:
            pattern=re.findall(r"[A-Za-z]+|___",phrase.lower())
            if pattern.count("___")!=1 or len(pattern)<3:
                continue
            gap=pattern.index("___")
            for words in self.passage_tokens:
                for start in range(len(words)-len(pattern)+1):
                    part=words[start:start+len(pattern)]
                    if any(w!=part[i] for i,w in enumerate(pattern) if i!=gap):
                        continue
                    guess=part[gap].upper()
                    if len(guess)==length and not any(guess[i]!=v for i,v in constraints.items()):
                        matches.add(guess)
        if len(matches)==1:
            return Proposal(next(iter(matches)),90.0)
        # Clue specificity, not target solve count, determines the ranking.
        rankings={}
        for j,doc in enumerate(self.articles):
            doc_terms=self.doc_terms[j]
            weighted_overlap=sum(1+log((1+len(self.articles))/(1+self.df[t])) for t in terms & doc_terms)
            if not weighted_overlap and not constraints:
                continue
            raw,ls,stems,freq=self.documents[j]
            key_pos=[k for k,s in enumerate(stems) if s in primary_terms]
            context_pos=[k for k,s in enumerate(stems) if s in terms-primary_terms]
            for pos,t in enumerate(raw):
                low=t.lower(); guess=t.upper()
                if len(t)!=length or low in STOP or low in raw_clue_tokens:
                    continue
                if any(guess[k]!=v for k,v in constraints.items()):
                    continue
                # Named entities, neighboring shared terms, and repetition are independent lexical cues.
                near=3.0*sum(1/(1+abs(pos-k)) for k in key_pos if abs(pos-k)<=8)
                near+=0.20*sum(1/(1+abs(pos-k)) for k in context_pos if abs(pos-k)<=8)
                salience=0.55 if t[:1].isupper() else 0
                repeat=min(freq[low],3)*0.15
                # Exact neighboring term for simple fill-in-blank clues.
                context_bonus=0.0
                if "___" in clue:
                    left,right=clue.split("___",1)
                    lt=tokens(left); rt=tokens(right)
                    if lt and pos and ls[pos-1]==lt[-1]:
                        context_bonus+=2.2
                    if rt and pos+1<len(ls) and ls[pos+1]==rt[0]:
                        context_bonus+=2.2
                if "surname" in raw_clue_tokens and pos and raw[pos-1][:1].isupper() and ls[pos-1] in raw_clue_tokens:
                    context_bonus+=1.5
                s=weighted_overlap+near+salience+repeat+context_bonus+2.5*len(constraints)
                rankings[guess]=max(rankings.get(guess,0),s)
        if not rankings:
            return Proposal("",0)
        ranked=sorted(rankings.items(),key=lambda kv:(-kv[1],kv[0]))
        guess,best=ranked[0]
        margin=best-ranked[1][1] if len(ranked)>1 else best
        conf=best+0.4*margin
        # Empty guess on unsupported retrieval; no answer key access or injected randomness.
        if best < 1.6 or (margin<.01 and not constraints):
            return Proposal("",conf*.35)
        return Proposal(guess,conf)

    def next_word(self):
        options=[]
        for w in self.view["words"]:
            if w["id"] in self.attempted:
                continue
            proposal=self.propose(w)
            options.append((proposal.confidence,w["id"],proposal,w))
        if not options:
            return None
        _,_,proposal,w=max(options,key=lambda x:(x[0],-int(x[1][:-1]),x[1][-1]))
        self.attempted.add(w["id"])
        return w,proposal

    def feedback(self,word,guess,correct):
        # Correctness boolean is the only feedback. A wrong answer reveals no letters.
        if correct:
            for pos,ch in zip(coords(word),guess):
                self.board[pos]=ch


def play_persona(puzzle,articles,persona):
    """Separate environment has the key; the solver sees an isolated, freshly constructed view."""
    solver=PersonaSolver(public_puzzle(puzzle),persona_evidence(articles,persona))
    _,limit=PERSONAS[persona]
    key={w["id"]:w["answer"] for w in puzzle["words"]}
    streak=0; solved=0; attempts=[]
    while streak<limit:
        decision=solver.next_word()
        if decision is None:
            break
        word,proposal=decision
        guess=proposal.guess
        correct=guess==key[word["id"]]
        attempts.append({"word":word["id"],"guess":guess})
        solver.feedback(word,guess,correct)
        if correct:
            streak=0; solved+=1
        else:
            streak+=1
    return {"persona":persona,"attempts":attempts,"gave_up":streak>=limit,"words_solved":solved}


def play_puzzle(puzzle,articles):
    puzzle["plays"]=[play_persona(puzzle,articles,p) for p in PERSONAS]
    return puzzle
