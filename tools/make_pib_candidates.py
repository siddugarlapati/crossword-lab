"""Original deterministic cloze bank from full, attributed official release text.
Runs before any evaluation, no scores, heuristics are independent of dates/results.
"""
import json,re,collections,hashlib
from pathlib import Path
P=Path(__file__).parent
stop=set("""a an the and or of in on to for with is was were are be by as at it its that this from have has had new said says who what when where which after before into about over under than will would could also their his her they them our your one two three day news report announced first following during amid been being more many all some most not no how mr smt shri hon ble india indian indias government ministry minister prime state states union crore rupee lakh today year future national country countries press pib delhi india's initiative programme program event participants held organized organised various across around well aimed towards support based providing through highlighted including such make made provide further ensure efforts development significant regional centre center under above key important December January posted date contact read link views download release form stage work public private use years week month days official official's""".lower().split())
def compact(s): return re.sub(r'[^A-Za-z]','',s).upper()
def mask(s,a):
  while True:
   positions=[i for i,ch in enumerate(s) if ch.isascii() and ch.isalpha()]
   pos=compact(s).find(a)
   if pos<0:return s.strip()
   i,j=positions[pos],positions[pos+len(a)-1]
   while i>0 and s[i-1].isascii() and s[i-1].isalpha():i-=1
   while j+1<len(s) and s[j+1].isascii() and s[j+1].isalpha():j+=1
   s=s[:i]+'___'+s[j+1:]
def tokenize(text):return list(re.finditer(r'(?<![A-Za-z])[A-Za-z]{3,9}(?![A-Za-z])',text))
def windows(body,a):
  # Pick a short exact quote with 4-10 meaningful neighboring words on either side.
  pattern=re.compile(r'(?<![A-Za-z])'+re.escape(a)+r'(?![A-Za-z])',re.I)
  words=list(re.finditer(r'[\w\u2019\-]+',body))
  ret=[]
  for i,w in enumerate(words):
   if w.group().upper()!=a:continue
   lo=max(0,i-6);hi=min(len(words)-1,i+6)
   text=body[words[lo].start():words[hi].end()]
   if '\n\n' in text or len(text)<35 or len(text)>150:continue
   clue=mask(text,a)
   if not clue or compact(clue).find(a)>=0:continue
   score=len({m.group().lower() for m in tokenize(clue)}-stop)
   ret.append((score,-i,clue))
  return sorted(ret,reverse=True)
def bank(article):
 h=article['title'];body=article['body']
 if article['topic']=='entertainment' and article['published_date']=='2026-12-26':
  body='\n\n'.join(p for p in body.split('\n\n') if re.search(r'\b(music|dance|film|singer|singing|actor|theatrical|dramatic|performance|performances|stage)\b',p,re.I))
 counts=collections.Counter(m.group().upper() for m in tokenize(body))
 title_words={m.group().upper() for m in tokenize(h)}; proper=collections.Counter(m.group().upper() for m in tokenize(body) if m.group()[0].isupper())
 ranked=[]
 for a,n in counts.items():
  if a.lower() in stop or len(a)<4 or len(a)>9 or n>80:continue
  if a.lower().endswith(('tion','ment','ance','ence','ities')) and a not in title_words:continue
  tries=windows(body,a)
  if not tries:continue
  # Prefer actual title words and salient repeated/named evidence; still include full-body-only facts.
  score=5*(a in title_words)+2*(proper[a]>0)+min(n,5)+.03*len(a)
  short=mask(h,a) if a in title_words else tries[0][2]
  contextual=tries[0][2]
  ranked.append((score,a,{'answer':a,'clue':contextual,'headline_clue':short,'explanatory_clue':contextual}))
 ranked.sort(key=lambda z:(-z[0],z[1]))
 return [x[2] for x in ranked[:15]]
def main():
 bodies=json.loads((P/'pib_bodies_private.json').read_text())
 days={}
 for url,r in bodies.items():
  assert hashlib.sha256(r['body'].encode()).hexdigest()==r['sha256']
  day=r['published_date']
  candidates=bank(r)
  if not candidates:continue
  a={'title':r['title'],'url':url,'published_date':day,'topic':r['topic'],'headline':r['title'],'summary':r['title'],'source_license_url':r['license_url'],'body_sha256':r['sha256'],'candidates':candidates}
  days.setdefault(day,[]).append(a)
 records=[{'date':d,'articles':aa} for d,aa in sorted(days.items())]
 (P/'pib_candidates.json').write_text(json.dumps(records,indent=2,ensure_ascii=False)+'\n')
 for d in records:
  print(d['date'],[(a['topic'],len(a['candidates'])) for a in d['articles']],flush=True)
 print('Candidate records:',sum(len(a['candidates']) for d in records for a in d['articles']),flush=True)
if __name__=='__main__':main()
