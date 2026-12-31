"""Development harness: read exactly five training dates; no heldout evaluation."""
import argparse,json
from pathlib import Path
from engine.run import execute, measure
from engine.policy import CreatorPolicy

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--data',type=Path,default=Path('data/train.json'))
 p.add_argument('--seed',type=int,default=2026)
 a=p.parse_args()
 dates=json.loads(a.data.read_text())
 assert len(dates)==5 and sorted({d["date"] for d in dates})==[d["date"] for d in dates] and dates[-1]["date"]<="2026-12-27", "Exactly five distinct ascending training dates only"
 policy=CreatorPolicy()
 rows=[]
 for i,day in enumerate(dates,1):
  puzzle,row=execute(day,policy,f'train-{i}',a.seed,48)
  before,after,changes=policy.learn(puzzle)
  row.update(before=before,after=after,changes=changes)
  rows.append(row)
  print(day['date'],row['scores'],row['loss'],after.get('headline_target'),flush=True)
  print([(w['answer'],w['clue']) for w in puzzle['words']],flush=True)
 print(json.dumps(measure(rows),indent=2))
if __name__=='__main__':main()
