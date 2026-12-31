"""One-command training and frozen, held-out evaluation."""
import argparse
from datetime import date,timedelta
from pathlib import Path
import json
import hashlib
from .model import load_day, target_loss
from .grid import create_puzzle
from .player import play_puzzle
from .policy import CreatorPolicy
from .validation import validate
from .evidence import merge_bodies, load_body_map, evidence_report, require_full_evidence


def grade(p):
    return {x["persona"]:x["words_solved"] for x in p["plays"]}


def measure(rows):
    all_scores=[s for row in rows for s in row["scores"].values()]
    return {"mean_distance_to_target_band":round(sum(max(5-s,0,s-6) for s in all_scores)/len(all_scores),4),
            "mean_absolute_distance_to_midpoint":round(sum(abs(5.5-s) for s in all_scores)/len(all_scores),4),
            "within_5_6":sum(5<=s<=6 for s in all_scores),"total_persona_plays":len(all_scores),
            "mean_words_solved":round(sum(all_scores)/len(all_scores),4)}


def choose_dates(data,submission):
    """Exactly five earlier days and three nonoverlapping later days, including day-before."""
    parsed={}
    for day in data:
        key=date.fromisoformat(day["date"])
        if key in parsed:
            raise ValueError("duplicate day "+str(key))
        parsed[key]=day
    cutoff=submission-timedelta(days=1)
    days=sorted(d for d in parsed if d<=cutoff)
    if len(days)<8 or cutoff not in parsed:
        raise ValueError(f"Need eight distinct dates on/before {cutoff}, including {cutoff}.")
    selected=[parsed[d] for d in days[-8:]]
    return selected[:5],selected[5:]


def execute(day,policy,label,seed,beam_width):
    candidates,articles=load_day(day)
    puzzle,meta=create_puzzle(day["date"],candidates,policy,label,seed,beam_width)
    play_puzzle(puzzle,articles)
    validate(puzzle)
    scores=grade(puzzle)
    return puzzle,{"puzzle_id":label,"news_date":day["date"],"scores":scores,
                   "loss":round(target_loss(scores),4),"layout":meta,
                   "candidate_count":len(candidates)}


def experiment(data,submission,seed=2026,beam_width=48,require_full=False):
    train,held=choose_dates(data,submission)
    evidence=evidence_report(train+held)
    if require_full:
        require_full_evidence(evidence)
    policy=CreatorPolicy()
    initial=policy.snapshot()
    artifacts={}; rounds=[]; holdout=[]
    for n,day in enumerate(train,1):
        p,row=execute(day,policy,f"train-{n}",seed,beam_width)
        before,after,changes=policy.learn(p)
        row.update(round=n,before=before,after=after,changes=changes)
        rounds.append(row); artifacts[f"train-{n}.json"]=p
    frozen=policy.snapshot()
    for n,day in enumerate(held,1):
        p,row=execute(day,policy,f"final-{n}",seed,beam_width)
        # No learner update here. Each persona is instantiated anew.
        holdout.append(row); artifacts[f"final-{n}.json"]=p
    assert frozen==policy.snapshot(),"holdout mutated trained policy"
    # Only after all final puzzles are fixed, replay a separate untuned baseline.
    # Neither baseline outcomes nor holdout outcomes feed any policy.
    baseline=CreatorPolicy(); baseline_rows=[]
    for n,day in enumerate(held,1):
        _,row=execute(day,baseline,f"baseline-{n}",seed,beam_width)
        baseline_rows.append(row)
    assert initial==baseline.snapshot()
    result={"schema_version":2,"evidence":evidence,"dataset_sha256":hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode("utf-8")).hexdigest(),"submission_date":submission.isoformat(),
            "seed":seed,"initial_policy":initial,"frozen_policy":frozen,
            "training_dates":[d["date"] for d in train],
            "heldout_dates":[d["date"] for d in held],"rounds":rounds,
            "holdout":holdout,"paired_baseline":baseline_rows,
            "summary":{"training":measure(rounds),"final":measure(holdout),"baseline":measure(baseline_rows)}}
    artifacts["improvement_log.json"]=result
    return artifacts


def write_json(path,data):
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    temp.replace(path)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=Path("data/news.json"))
    parser.add_argument("--body-map",type=Path,default=None,help="JSON map of verified full article bodies keyed by original URL")
    evidence_mode=parser.add_mutually_exclusive_group()
    evidence_mode.add_argument("--require-full-bodies",dest="require_full_bodies",action="store_true",help="Require full bodies for every selected own-topic article (default)")
    evidence_mode.add_argument("--allow-summary-only",dest="require_full_bodies",action="store_false",help="Exploratory summary-only run (not compliant with full-evidence requirement)")
    parser.set_defaults(require_full_bodies=True)
    parser.add_argument("--out",type=Path,default=Path("outputs"))
    parser.add_argument("--submission-date",type=date.fromisoformat,default=date(2026,12,31),
                        help="Final split must contain the prior calendar day (default 2026-12-31).")
    parser.add_argument("--seed",type=int,default=2026)
    parser.add_argument("--beam-width",type=int,default=48)
    args=parser.parse_args(argv)
    if not 8<=args.beam_width<=160:
        parser.error("--beam-width must be between 8 and 160")
    data=json.loads(args.data.read_text(encoding="utf-8"))
    if not isinstance(data,list):
        parser.error("data must be an array of day records")
    body_map=args.body_map
    if body_map is None and args.data==Path("data/news.json") and Path("data/pib_bodies.json").exists():
        body_map=Path("data/pib_bodies.json")
    if body_map:
        data=merge_bodies(data,load_body_map(body_map))
    artifacts=experiment(data,args.submission_date,args.seed,args.beam_width,require_full=args.require_full_bodies)
    args.out.mkdir(parents=True,exist_ok=True)
    for name,content in artifacts.items():
        write_json(args.out/name,content)
    result=artifacts["improvement_log.json"]
    for row in result["rounds"]+result["holdout"]:
        print(f"{row['puzzle_id']} {row['news_date']}: {row['scores']} loss={row['loss']:.2f}")
    print(json.dumps(result["summary"],indent=2))
    print(f"Wrote {len(artifacts)} validated files to {args.out}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
