"""Prepare factual headword/meaning/transcription fields; no definitions or sample sentences copied."""
import zipfile,xml.etree.ElementTree as E,re,collections,json,sys,hashlib,unicodedata
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description='Rebuild V3.5.1 deck from original ODS files listed in docs/hakka-deck-source.md')
parser.add_argument('source_dir',type=Path)
args=parser.parse_args()
ROOT=args.source_dir.resolve()
DEST=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(DEST))
from language_data import TERMS,DIALECTS
DIALECTS=list(DIALECTS)
ns={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','x':'urn:oasis:names:tc:opendocument:xmlns:text:1.0'}
def rows(p):
 r=E.fromstring(zipfile.ZipFile(p).read('content.xml'))
 for tr in r.findall('.//t:table-row',ns):
  cells=[]
  for c in tr:
   v='\n'.join(''.join(t.itertext()) for t in c.findall('x:p',ns)).strip()
   n=int(c.get('{'+ns['t']+'}number-columns-repeated','1'))
   cells.extend([v]*min(n,12))
  yield cells
def norm(s): return ' '.join(unicodedata.normalize('NFC',s).replace('＋','+').replace('⁺','+').split())
def basic(d): return {r[0]:r for r in rows(ROOT/(d+'-basic.ods')) if len(r)>=10 and re.fullmatch(r'\d+-\d+',r[0])}
def index(d):
 ix=collections.defaultdict(list)
 for r in rows(ROOT/(d+'.ods')):
  if len(r)>=11 and r[0].isdigit() and r[1] and r[4]: ix[r[1]].append(r)
 return ix
b={d:basic(d) for d in DIALECTS[:-1]}
m={d:index(d) for d in DIALECTS}
tone={'sixian':{'ˊ':'24','ˇ':'11','ˋ':'31','':'55'},'hailu':{'ˋ':'53','':'55','ˊ':'24','ˇ':'11','+':'33'},'dapu':{'+':'33','ˊ':'35','ˇ':'113','^':'31','ˋ':'53'},'raoping':{'ˇ':'11','':'55','ˋ':'53','ˊ':'24'},'zhaoan':{'ˇ':'11','ˋ':'53','^':'31','':'55'},'south':{'ˊ':'24','ˇ':'11','ˋ':'31','':'55','+':'33'}}
checked={'sixian':{'ˋ':'2','':'5'},'hailu':{'':'5','ˋ':'2'},'dapu':{'^':'21','ˋ':'54'},'raoping':{'ˋ':'2','':'5'},'zhaoan':{'ˊ':'24','ˋ':'43'},'south':{'ˋ':'2','':'5'}}
def primary(s): return norm(re.split(r'[（(【／/；;、\n]',s)[0])
def pitch(p,d):
 out=[]
 for syll in norm(p).split():
  a=re.fullmatch(r'([a-z]+)([ˊˇˋ+^]?)',syll)
  if not a:return None
  stem,s=a.groups()
  t=(checked[d] if stem[-1] in 'bdgptk' and not stem.endswith('ng') else tone[d]).get(s)
  if t is None:return None
  out.append(stem+t)
 return ' '.join(out)
def read_pitch(r): return norm(re.split(r'\u3000|又讀|\n',r[4])[0].removeprefix('特'))
def audio_name(r):
 # Do not guess an ID or attach an example recording. Only one clear word recording.
 v=re.findall(r'(?<![\w-])(?:hk\d+-\d+-[1-6]|\d+-[1-6]-\d+-\d+-l)(?:\.mp3)?(?![\w-])',r[10])
 if len(set(v))!=1:return ''
 a=v[0]
 return a if a.endswith('.mp3') else a+'.mp3'
def stem(a):
 if not a:return ''
 return re.sub(r'-[1-6]\.mp3$','',a) if a.startswith('hk') else re.sub(r'^(\d+)-[1-6]-',r'\1-',a)
def reading(r):
 a=audio_name(r)
 return {'word':r[1],'roman':read_pitch(r),'notation':'調值','audio':a,'source':'moe'}
def pick(d,word,roman):
 candidates=[r for r in m[d].get(word,[]) if read_pitch(r)==roman]
 # identical lexical facts but ambiguous recordings: leave audio blank if conflicting.
 if not candidates:return None
 if len(candidates)>1:
  if len(set(audio_name(r) for r in candidates))>1:return None
 return candidates[0]
def get_reading(d,r):
 word, contour=primary(r[1]),primary(r[2])
 if not word or not contour:return None,None
 p=pitch(contour,d)
 match=pick(d,word,p) if p else None
 if match:return reading(match),match
 return {'word':word,'roman':contour,'notation':'調型','audio':'','source':'basic'},None
def same_south(four):
 if four is None:return None
 a=stem(audio_name(four))
 c=m['south'].get(four[1],[])
 # Match shared dictionary audio entry code; otherwise require exact same definition.
 same=[r for r in c if a and stem(audio_name(r))==a]
 if not same:same=[r for r in c if norm(r[6]) and norm(r[6])==norm(four[6])]
 if len(same)==1:return reading(same[0])
 return None
def gloss(s):
 # Only short lexical gloss, not explanatory passages, examples or definitions.
 s=norm(s)
 return re.split(r'[，,。；;（(「]',s)[0].strip()
items=[]; legacy={}
for k,t in TERMS.items():
 legacy[k]={}
 for d,r in t['hak'].items():
  found=pick(d,r['word'],r['roman'])
  if found and audio_name(found):legacy[k][d]=audio_name(found)
themes={'1':'人體與健康','2':'情緒與感受','3':'日常動作','4':'事物狀態','5':'形容與概念','6':'人際與家庭','7':'飲食與生活','8':'自然與環境','9':'自然與環境','11':'交通與旅遊','12':'職業與經濟','13':'校園與學習','14':'地方與文化','15':'代詞與語法','16':'數字與量詞','17':'代詞與語法','18':'時間與空間'}
for key,r in b['sixian'].items():
 zh=gloss(r[3])
 if not zh or len(zh)>24 or not r[1] or not r[2]:continue
 hak={}; four=None
 for d in DIALECTS[:-1]:
  x=b[d].get(key)
  if not x or not x[3] or gloss(x[3])!=zh:continue
  result,matched=get_reading(d,x)
  if result:hak[d]=result
  if d=='sixian':four=matched
 south=same_south(four)
 if south:hak['south']=south
 if not hak:continue
 items.append({'id':'basic-'+key,'zh':zh,'theme':themes.get(key.split('-')[0],'日常詞彙'),'hak':hak,'level':'基礎級','collection':'basic','source_code':key})
# No fabricated Southern Sixian reading. Additional explicitly matched common terms
# from lexicon for any missing dialect are not inferred.
out={'basic':items,'legacy_audio':legacy}
(DEST/'hakka_deck.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('basic cards',len(items),'legacy',len(legacy))
for d in DIALECTS:
 r=[t['hak'][d] for t in items if d in t['hak']]
 print(d,'cards',len(r),'audio',sum(bool(x['audio']) for x in r),'legacy audio',sum(d in x for x in legacy.values()),'moe matches',sum(x['source']=='moe' for x in r))
print('sample',json.dumps(items[:4],ensure_ascii=False))
print('legacy audio',legacy)
print('source file hashes:',{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*.ods')})
