from dataclasses import dataclass
from collections import Counter
import hashlib
from .model import SIZE, DIRS, TOPICS

@dataclass(frozen=True)
class Placement:
    index: int
    row: int
    col: int
    direction: str

@dataclass
class State:
    cells: dict
    masks: dict
    placements: tuple
    used: frozenset
    crosses: int = 0

    def identity(self):
        r0=min(r for r,c in self.cells); c0=min(c for r,c in self.cells)
        return tuple(sorted((p.index,p.row-r0,p.col-c0,p.direction) for p in self.placements))


def footprint(word, row, col, direction):
    dr, dc = DIRS[direction]
    return [(row + i*dr, col + i*dc) for i in range(len(word))]


def add(state, candidates, index, row, col, direction, require_cross=True):
    if index in state.used:
        return None
    answer = candidates[index].answer
    # Avoid using near-duplicate singular/plural inflections as distinct answers.
    def variant(value):
        return value[:-1] if len(value)>4 and value.endswith("S") and not value.endswith("SS") else value
    if any(variant(answer)==variant(candidates[i].answer) for i in state.used):
        return None
    coords = footprint(answer, row, col, direction)
    extent=set(coords)|state.cells.keys()
    if max(r for r,c in extent)-min(r for r,c in extent)>=SIZE or max(c for r,c in extent)-min(c for r,c in extent)>=SIZE:
        return None
    dr, dc = DIRS[direction]
    if (row-dr,col-dc) in state.cells or (coords[-1][0]+dr,coords[-1][1]+dc) in state.cells:
        return None
    bit = 1 if direction == "across" else 2
    overlap = 0
    for pos,ch in zip(coords,answer):
        if pos in state.cells:
            if state.cells[pos] != ch or state.masks[pos] & bit:
                return None
            overlap += 1
        else:
            # New cells may not run alongside existing cells perpendicular to the word.
            r,c = pos
            if (r-dc,c-dr) in state.cells or (r+dc,c+dr) in state.cells:
                return None
    if require_cross and not overlap:
        return None
    cells = dict(state.cells)
    masks = dict(state.masks)
    for pos,ch in zip(coords,answer):
        cells[pos] = ch
        masks[pos] = masks.get(pos,0) | bit
    return State(cells,masks,state.placements+(Placement(index,row,col,direction),),state.used|{index},state.crosses+overlap)


def score(state, candidates, policy):
    cts = Counter(candidates[p.index].topic for p in state.placements)
    n = len(state.placements)
    target = policy.topic_weights
    total = sum(target.values())
    # Reward topic balance, intersections, compact layouts and multiple source stories.
    balance = -sum(abs(cts[t] - n*target[t]/total) for t in TOPICS)
    stories = len({candidates[p.index].url for p in state.placements})
    rows = [r for r,c in state.cells]
    cols = [c for r,c in state.cells]
    area = (max(rows)-min(rows)+1)*(max(cols)-min(cols)+1)
    total_len=sum(len(candidates[p.index].answer) for p in state.placements)
    # Prefer short fill and available crossing surfaces while keeping topical diversity.
    free=sum(1 for (r,c),mask in state.masks.items() if mask!=3)
    accessible=sum(candidates[p.index].headline_accessible for p in state.placements)
    accessible_balance=-abs(accessible-n*policy.headline_target/8)
    # Repeated title-clozes make a puzzle mechanical; strongly discourage
    # selecting more than two publicly visible answers from the same story.
    headline_counts=Counter(candidates[p.index].url for p in state.placements if candidates[p.index].headline_accessible)
    repetition=sum(max(0,count-2) for count in headline_counts.values())
    return 2.0*balance + 2.6*accessible_balance - 2.8*repetition + 1.5*state.crosses + 1.1*stories - .035*area - .5*total_len + .08*free


def search(candidates, policy, beam_width=48):
    """Bounded beam of connected partial layouts; never silently relax validity constraints."""
    empty = State({}, {}, (), frozenset())
    seeds = []
    for i,c in enumerate(candidates):
        for direction in DIRS:
            st=add(empty,candidates,i,0,0,direction,False)
            if st: seeds.append(st)
    # deterministic tie-break by placement tuple
    seeds.sort(key=lambda s:(score(s,candidates,policy),tuple(repr(x) for x in s.identity())),reverse=True)
    beam=seeds[:beam_width]
    explored = len(seeds)
    for level in range(2,9):
        next_states={}
        for st in beam:
            positions = [(r,c,ch) for (r,c),ch in st.cells.items()]
            for i,candidate in enumerate(candidates):
                if i in st.used: continue
                starts=set()
                for r,c,ch in positions:
                    for j,letter in enumerate(candidate.answer):
                        if ch != letter: continue
                        if not (st.masks[(r,c)]&1):
                            starts.add((r,c-j,"across"))
                        if not (st.masks[(r,c)]&2):
                            starts.add((r-j,c,"down"))
                for r,c,d in starts:
                    new=add(st,candidates,i,r,c,d)
                    if new:
                        ident=new.identity()
                        if ident not in next_states:
                            next_states[ident]=new
        explored += len(next_states)
        if not next_states:
            return None, {"explored":explored,"max_depth":level-1,"beam_width":beam_width}
        # Tie-break consistently across hosts/Python hash seeds.
        beam=sorted(next_states.values(),key=lambda s:(score(s,candidates,policy),s.identity()),reverse=True)[:beam_width]
    return beam[0], {"explored":explored,"max_depth":8,"beam_width":beam_width}


def create_puzzle(day, candidates, policy, puzzle_id, seed=2026, beam_width=48):
    state, meta = search(candidates,policy,beam_width)
    for fallback in (160,600,2000):
        if state is None and beam_width<fallback:
            state,meta=search(candidates,policy,fallback)
    if state is None:
        raise RuntimeError(f"{day}: no valid connected 8-entry layout; search depth {meta['max_depth']}")
    minr=min(r for r,c in state.cells); minc=min(c for r,c in state.cells)
    h=max(r for r,c in state.cells)-minr+1; w=max(c for r,c in state.cells)-minc+1
    dr=(SIZE-h)//2-minr; dc=(SIZE-w)//2-minc
    starts = sorted({(p.row,p.col) for p in state.placements})
    numbering = {pos:i+1 for i,pos in enumerate(starts)}
    words=[]
    for p in state.placements:
        c=candidates[p.index]
        number=numbering[(p.row,p.col)]
        # deterministic draw permits continuous policy adjustment without fixed round recipes
        digest=hashlib.sha256(f"{seed}|{day}|{c.answer}|style".encode()).digest()
        draw=int.from_bytes(digest[:4],"big")/2**32
        clue=policy.choose_clue(c,draw)
        words.append({"id":f"{number}{'A' if p.direction=='across' else 'D'}",
                      "direction":p.direction,"row":p.row+dr+1,"col":p.col+dc+1,
                      "answer":c.answer,"clue":clue,"topic":c.topic,"source":c.source})
    words.sort(key=lambda w:(int(w["id"][:-1]),w["id"][-1]))
    return {"puzzle_id":puzzle_id,"news_date":day,
            "grid":["".join(state.cells.get((r-dr,c-dc),"#") for c in range(SIZE)) for r in range(SIZE)],
            "words":words,"plays":[]},meta
