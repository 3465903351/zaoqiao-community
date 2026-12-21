"""Independent starter vocabulary index. Each entry contains lexical facts only.
Tone numbers are pitch values (not tone categories), as displayed in the
Hakka Council dictionary / MOE Taiwan Hakka dictionary. No copied definitions,
examples, audio files, or full dictionary dataset.
"""
from urllib.parse import urlencode

DIALECTS = {'sixian':'四縣腔', 'hailu':'海陸腔', 'dapu':'大埔腔',
            'raoping':'饒平腔', 'zhaoan':'詔安腔', 'south':'南四縣腔'}
LANGUAGES = {'zh':'華語', 'hak':'客語', 'nan':'臺語'}
THEMES = ('飲食與生活', '自然與環境', '地方與文化', '校園與學習')
HAKKA_SOURCE = 'https://elearning.hakka.gov.tw/hakka/dictionary'
TAI_SOURCE = 'https://sutian.moe.edu.tw/zh-hant/'
# id, theme, Mandarin, aliases, Hakka headword, tone-number readings in
# dialect order above, Taiwanese headword, Tâi-lô, Hakka search key, Taiwan URL
_ROWS = [
 ('eat','飲食與生活','吃飯',('用餐',),'食飯',
  'siid5 fan55|shid2 pon33|shid54 pon53|shed5 pon24|shied43 pon55|siid5 fan55',
  '食飯','tsia̍h-pn̄g','食飯','https://sutian.moe.edu.tw/zh-hant/tshiau/?lui=hua_ku&tsha=%E5%90%83%E9%A3%AF'),
 ('drink_tea','飲食與生活','喝茶',('飲茶',),'食茶',
  'siid5 ca11|shid2 ca55|shid54 ca113|shed5 ca55|shied43 ca53|siid5 ca11',
  '啉茶','lim tê','食','https://sutian.moe.edu.tw/zh-hant/su/7046/'),
 ('tea','飲食與生活','茶',(),'茶','ca11|ca55|ca113|ca55|ca53|ca11',
  '茶','tê','茶',''),
 ('rice','飲食與生活','米',('稻米','白米'),'米','mi31|mi24|mi31|mi53|mi31|mi31',
  '米','bí','米',''),
 ('sky','自然與環境','天空',('天',),'天','tien24|tien53|tien33|tien11|teen11|tien24',
  '天','thinn','天',''),
 ('house','地方與文化','房屋',('房子','屋子'),'屋','vug2|vug5|vug21|vug2|bbu24|vug2',
  '厝','tshù','屋',''),
 ('train','地方與文化','火車',(),'火車','fo31 ca24|fo24 cha53|fo31 cha33|fo53 cha11|foo31 cha11|fo31 ca24',
  '火車','hué-tshia','初','https://sutian.moe.edu.tw/zh-hant/su/1242/'),
 ('sun','自然與環境','太陽',('日頭',),'日頭','ngid2 teu11|ngid5 teu55|ngid21 teu113|ngid2 teu55|ngid24 teu53|ngid2 teu11',
  '日頭','ji̍t-thâu','日','https://sutian.moe.edu.tw/zh-hant/su/1168/'),
 ('rain','自然與環境','雨水',('雨',),'雨水','i31 sui31|rhi24 shui24|rhi31 shui31|vu53 fi53|bbu31 fi31|i31 sui31',
  '雨水','hōo-tsuí','節氣',''),
 ('song','地方與文化','山歌',(),'山歌','san24 go24|san53 go53|san33 go33|san11 go11|san11 goo11|san24 go24',
  '山歌','san-ko','歌','https://sutian.moe.edu.tw/zh-hant/su/25444/'),
 ('red','地方與文化','紅包',(),'紅包','fung11 bau24|fung55 bau53|fung113 bau33|fung55 bau11|fung53 bau11|fung11 bau24',
  '紅包','âng-pau','日',''),
 ('worker','地方與文化','工人',(),'工人','gung24 ngin11|gung53 ngin55|gung33 ngin113|gung11 ngin55|gung11 ngin53|gung24 ngin11',
  '工人','kang-lâng','工',''),
 ('tea_leaf','飲食與生活','茶葉',(),'茶葉',
  'ca11 iab5|ca55 rhab2|ca113 rhab54|ca55 rhiab5|ca53 rhiab43|ca11 iab5',
  '茶葉','tê-hio̍h','茶',''),
 ('tofu','飲食與生活','豆腐',(),'豆腐','teu55 fu55|teu33 fu33|teu53 fu53|teu24 fu24|teu55 fu55|teu55 fu55',
  '豆腐','tāu-hū','豆腐','https://sutian.moe.edu.tw/zh-hant/su/3490/'),
 ('radish','飲食與生活','蘿蔔乾',('菜脯',),'菜脯','coi55 pu31|coi11 bu24|coi53 bu31|coi53 bu53|coi31 bu31|coi55 pu31',
  '菜脯','tshài-póo','蘿蔔',''),
 ('pencil','校園與學習','鉛筆',(),'鉛筆','ien11 bid2|rhan55 bid5|rhen113 bid21|vien55 bid2|rhen53 bid24|ian11 bid2',
  '鉛筆','iân-pit','筆',''),
 ('birthday','地方與文化','生日',(),'生日','sang24 ngid2|sang53 ngid5|sang33 ngid21|sang11 ngid2|sang11 ngid24|sang24 ngid2',
  '生日','senn-ji̍t','日',''),
 ('hakka','地方與文化','客家',(),'客家','hag2 ga24|hag5 ga53|kag21 ga33|kag2 ga11|ka24 ga11|hag2 ga24',
  '客家','Kheh-ka','人生',''),
 ('festival','地方與文化','節日',(),'節日','jied2 ngid2|zied5 ngid5|zied21 ngid21|zied2 ngid2|zied24 ngid24|jied2 ngid2',
  '節日','tseh-ji̍t','日',''),
 ('homework','校園與學習','功課',('作業',),'功課','gung24 ko55|gung53 ko11|gung33 ko53|gung11 ko53|gung11 koo31|gung24 ko55',
  '功課','kong-khò','人生',''),
 ('essay','校園與學習','作文',(),'作文','zog2 vun11|zog5 vun55|zog21 vun113|zog5 vun55|zoo24 bbun53|zog2 vun11',
  '作文','tsok-bûn','表達',''),
 ('midautumn','地方與文化','中秋節',('中秋',),'中秋','zung24 qiu24|zhung53 ciu53|zhung33 ciu33|zhung11 ciu11|zhung11 ciu11|zung24 qiu24',
  '中秋','Tiong-tshiu','餅',''),
 ('bun','飲食與生活','菜包',(),'菜包','coi55 bau24|coi11 bau53|coi53 bau33|coi53 bau11|coi31 bau11|coi55 bau24',
  '菜包','tshài-pau','蘿蔔',''),

]

def _make(row):
    key,theme,zh,aliases,hak,readings,nan,tailo,query,tai_url=row
    tones=readings.split('|')
    assert len(tones)==len(DIALECTS)
    return dict(id=key,theme=theme,zh=zh,aliases=aliases,
                hak={d:dict(word=hak,roman=r) for d,r in zip(DIALECTS,tones)},
                nan=nan,tailo=tailo,
                hak_url=HAKKA_SOURCE+'?'+urlencode({'keyword':query,'main_word':hak,**({'mode':'all'} if key in ('train','red','birthday','festival') else {})}),
                tai_url=tai_url or TAI_SOURCE+'tshiau/?'+urlencode({'lui':'tai_su','tsha':nan}))

TERMS = {row[0]:_make(row) for row in _ROWS}

# V3.5.1: additive educational deck; keep original 23 IDs and three-language
# lexical facts intact so saved progress and the original creative tool survive.
import json
from pathlib import Path
from copy import deepcopy

AUDIO_BASE = 'https://hakkadict.moe.edu.tw/static/audio/'
MOE_DICT = 'https://hakkadict.moe.edu.tw/'
MOE_SOURCE = 'https://hakkadict.moe.edu.tw/resource_download/'
BASIC_SOURCE = 'https://elearning.hakka.gov.tw/hakka/download-files?c=2'
BASIC_DATA = json.loads(Path(__file__).with_name('hakka_deck.json').read_text(encoding='utf-8'))
CARD_TERMS = deepcopy(TERMS)
for key, t in CARD_TERMS.items():
    t.update(collection='legacy', level='三語入門')
    for d, r in t['hak'].items():
        r.update(notation='調值', audio=BASIC_DATA['legacy_audio'].get(key,{}).get(d,''), source='legacy')
for t in BASIC_DATA['basic']:
    t.update(aliases=(), nan='', tailo='', tai_url='', hak_url=MOE_DICT)
    CARD_TERMS[t['id']] = t
CARD_THEMES = tuple(dict.fromkeys((*THEMES, *(t['theme'] for t in CARD_TERMS.values()))))
COLLECTIONS = {'':'全部詞卡', 'legacy':'三語入門', 'basic':'認證基礎級'}
