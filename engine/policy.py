from dataclasses import dataclass, field
from collections import defaultdict
from .model import TOPICS, PERSONAS, mask_answer, key_terms

def clamp(x,low,high):
    return round(max(low,min(high,x)),4)

@dataclass
class CreatorPolicy:
    """Creator state only changes in response to the observed play outcomes."""
    clarity: dict = field(default_factory=lambda:{t:0.55 for t in TOPICS})
    topic_weights: dict = field(default_factory=lambda:{t:1.0 for t in TOPICS})

    def snapshot(self):
        return {"clarity":dict(self.clarity),"topic_weights":dict(self.topic_weights)}

    def choose_clue(self,c,draw):
        # Contextual clues are more explicit; no answer or answer substring survives.
        if draw < self.clarity[c.topic]:
            base=c.explanatory_clue or c.clue
            # Add a compact parenthetical only if it brings at least two new terms.
            # This generic readability rule is independent of measured scores.
            context=mask_answer(c.headline,c.answer)
            useful=len(key_terms(context)-key_terms(base))>=2
            clue=f"{base} ({context})" if useful else base
        else:
            clue=c.headline_clue or c.clue
        return mask_answer(clue,c.answer)

    def learn(self,puzzle):
        """Proportional controller: adapt clue context and selection mix only from grades."""
        before=self.snapshot()
        scores={p["persona"]:p["words_solved"] for p in puzzle["plays"]}
        total_words=len(puzzle["words"])
        by_id={w["id"]:w for w in puzzle["words"]}
        attempted=defaultdict(int)
        solved=defaultdict(int)
        for play in puzzle["plays"]:
            for attempt in play["attempts"]:
                word=by_id[attempt["word"]]
                attempted[word["topic"]]+=1
                solved[word["topic"]]+=attempt["guess"]==word["answer"]
        avg=sum(scores.values())/len(scores)
        global_error=(5.5-avg)/total_words
        details=[]
        for topic in TOPICS:
            # Topic success rates are feedback, not estimates from the next news date.
            rate=solved[topic]/attempted[topic] if attempted[topic] else None
            topic_error=(5.5/8-rate) if rate is not None else 0
            self.clarity[topic]=clamp(self.clarity[topic]+0.65*global_error+0.20*topic_error,.10,.96)
            if self.clarity[topic]!=before["clarity"][topic]:
                details.append(f"{topic} clue context {before['clarity'][topic]:.2f} → {self.clarity[topic]:.2f} (observed correct {solved[topic]}/{attempted[topic]})")
        for persona,(topic,_) in PERSONAS.items():
            self.topic_weights[topic]=clamp(self.topic_weights[topic]+0.35*(5.5-scores[persona])/4.0,.6,2.0)
            if self.topic_weights[topic]!=before["topic_weights"][topic]:
                details.append(f"{topic} selection weight {before['topic_weights'][topic]:.2f} → {self.topic_weights[topic]:.2f} ({persona}: {scores[persona]}/8)")
        return before,self.snapshot(),details
