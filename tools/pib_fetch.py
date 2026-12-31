"""Fetch only the selected Government of India releases (PIB authorization; no other hosts). 
The official body is extracted without page chrome or third-party media embeds, with private
URL-indexed evidence plus source hashes. No write to the project/repo.
"""
from urllib.request import urlopen, Request
from urllib.parse import urlparse, urljoin, parse_qs
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from lxml import html
import hashlib, json, re, unicodedata, datetime
P=Path(__file__).parent
LICENSE='https://www.pib.gov.in/ContentPage.aspx?lang=1&menuid=542&reg=22'
def detail(id): return f'https://www.pib.gov.in/PressReleseDetail.aspx?PRID={id}'
# Every ID is linked from the official December 2026 release index or individually verified search result.
# Dec25 is intentionally excluded; no clearly sports-specific official release found.
SOURCES=[
('2026-12-22','sports','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2353520&lang=1&reg=3'),
('2026-12-22','entertainment','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2352851&lang=2&reg=48'),
('2026-12-22','current_affairs',detail(2353272)),
('2026-12-23','sports','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2354154&lang=2&reg=48'),
('2026-12-23','entertainment',detail(2353821)),
('2026-12-23','current_affairs',detail(2353829)),
('2026-12-24','sports','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2354912&lang=1&reg=3'),
('2026-12-24','entertainment',detail(2354969)),
('2026-12-24','current_affairs',detail(2354775)),
('2026-12-26','sports','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2355513&lang=2&reg=48'),
('2026-12-26','entertainment','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2355573&lang=2&reg=48'),
('2026-12-26','current_affairs',detail(2355425)),
('2026-12-27','sports','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2355641&lang=1&reg=22'),
('2026-12-27','entertainment','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2355638&lang=1&reg=3'),
('2026-12-27','current_affairs',detail(2355636)),
('2026-12-28','sports','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2355785&lang=2&reg=48'),
('2026-12-28','entertainment','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2356051&lang=2&reg=48'),
('2026-12-28','current_affairs',detail(2356087)),
('2026-12-29','sports',detail(2356385)),
('2026-12-29','entertainment',detail(2356369)),
('2026-12-29','current_affairs',detail(2356391)),
('2026-12-30','sports','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2357021&lang=2&reg=48'),
('2026-12-30','entertainment',detail(2357084)),
('2026-12-30','current_affairs',detail(2356949)),
]
def normal(t): return ' '.join(t.split())
def fetch(spec):
 day,topic,url=spec
 try:
  assert urlparse(url).hostname=='www.pib.gov.in'
  with urlopen(Request(url,headers={'User-Agent':'CrosswordLabEvidence/1.0 (educational evaluation; PIB public press releases)'}),timeout=20) as r:
   assert urlparse(r.geturl()).hostname=='www.pib.gov.in'
   raw=r.read()
  doc=html.fromstring(raw)
  if not doc.xpath('//*[@id="pibReleaseBody"]'):
   frames=doc.xpath('//iframe[contains(@src,"PRID=")]/@src')
   if frames:
    target=urljoin(url,frames[0])
    if urlparse(target).hostname!='www.pib.gov.in' or parse_qs(urlparse(target).query).get('PRID')!=parse_qs(urlparse(url).query).get('PRID'):raise ValueError('unexpected iframe source')
    with urlopen(Request(target,headers={'User-Agent':'CrosswordLabEvidence/1.0 (educational evaluation; PIB public press releases)'}),timeout=20) as r:
     assert urlparse(r.geturl()).hostname=='www.pib.gov.in'
     raw=r.read()
    doc=html.fromstring(raw)
  dd=doc.xpath('//*[@id="PrDateTime"]') or doc.xpath('//*[contains(@class,"dateTime") or contains(@class,"ReleaseDate")]')
  if not dd: raise ValueError('no verified release date')
  dt=normal(dd[0].text_content())
  md=re.search(r'(\d{1,2})\s+DEC\s+2026',dt,re.I)
  if not md or f'2026-12-{int(md.group(1)):02d}'!=day: raise ValueError('date mismatch '+dt)
  hh=doc.xpath('//h1[normalize-space()]') or doc.xpath('//h2[normalize-space()]')
  title=normal(hh[0].text_content())
  b=doc.xpath('//*[@id="pibReleaseBody"]')[0]
  for node in b.xpath('.//script|.//style|.//iframe|.//center[.//blockquote]|.//blockquote[contains(@class,"twitter")]'):
   node.drop_tree()
  # Government release's text only, original paragraph order. Ignore media and decorative separator.
  body='\n\n'.join(normal(v) for v in b.text_content().splitlines() if normal(v) and not re.fullmatch(r'[*\-\u2013\u2014]+',normal(v)))
  if len(body.split())<60 or not title or any(s in title.lower() for s in ['access denied','page not found']): raise ValueError('short or invalid full release')
  return (url,dict(body=body,published_date=day,title=title,topic=topic,sha256=hashlib.sha256(body.encode()).hexdigest(),html_sha256=hashlib.sha256(raw).hexdigest(),rights='PIB official text reuse permitted with acknowledgement, accurate and non-misleading context; third-party images/media excluded',license_url=LICENSE,extraction='PIB #pibReleaseBody text (full release; page chrome and third-party media embeds excluded)',retrieved_on='2026-12-31'))
 except Exception as e:return (url,dict(published_date=day,topic=topic,error=str(e)))
def main():
 previous=json.loads((P/'pib_bodies_private.json').read_text()) if (P/'pib_bodies_private.json').exists() else {}
 missing=[s for s in SOURCES if s[2] not in previous]
 with ThreadPoolExecutor(max_workers=6) as pool:
  results={**previous}
  for spec,result in zip(missing,pool.map(fetch,missing)):
   u,v=result;results[u]=v
   print(v['published_date'],v['topic'],v.get('title'),v.get('error'),flush=True)
 bodies={u:v for u,v in results.items() if 'body' in v}
 (P/'pib_bodies_private.json').write_text(json.dumps(bodies,ensure_ascii=False,indent=2)+'\n')
 manifest={u:{k:v for k,v in r.items() if k!='body'}|({'word_count':len(r['body'].split())} if 'body' in r else {}) for u,r in results.items()}
 (P/'pib_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 for u,v in manifest.items(): print(v['published_date'],v['topic'],v.get('word_count'),v.get('title'),v.get('error'),flush=True)
 print('Coverage',len(bodies),'/',len(results),flush=True)
if __name__=='__main__':main()
