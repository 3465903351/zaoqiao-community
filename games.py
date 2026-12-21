"""V3.7.4 original HTML5 culture games. Stateless rounds; grading is server-side.
No new DB tables, account writes, automatic flowers, or external game services.
"""
import secrets
from flask import Blueprint, abort, current_app, render_template, request, url_for
from itsdangerous import URLSafeTimedSerializer, BadData
from language_data import CARD_TERMS, CARD_THEMES, DIALECTS, AUDIO_BASE
from language import normalized
from content import MODULES

bp=Blueprint('games',__name__,url_prefix='/games')
RNG=secrets.SystemRandom()

# Cultural teaching summaries, not real cooking or kiln operation instructions.
TEA_STEPS=[
    ('fruit','🍊','認識酸柑','選擇適合做酸柑茶的柑果。'),
    ('shell','🍃','分離果肉','保留果殼，準備果肉，認識惜物精神。'),
    ('mix','🫖','果肉與茶葉相遇','將果肉和茶葉作為主要材料。'),
    ('fill','🍊','填回果殼','把混合好的材料放回原來的果殼。'),
    ('tie','🧵','整理與綑綁','由製茶師整理外形，固定果殼。'),
    ('dry','☀️','反覆蒸壓與乾燥','認識職人反覆處理、乾燥及熟成的耐心。'),
]
TEA_QUESTIONS=[
    dict(title='果殼為什麼要保留？',scene='好好珍惜一顆酸柑。',icon='🍊',
         options=[('a','做為容納茶料的天然外殼'),('b','把所有水果丟掉'),('c','拿來做磚塊')],
         correct='a', explanation='傳統酸柑茶會利用柑果外殼，呈現惜物與巧思。'),
    dict(title='酸柑茶的主要特色是什麼？',scene='想想果香與茶香的組合。',icon='🍵',
         options=[('a','只有白開水'),('b','柑果與茶葉結合'),('c','由木炭磨成茶粉')],
         correct='b', explanation='酸柑茶結合柑果與茶葉，是竹苗客庄重要的飲食文化。'),
    dict(title='為什麼成品需要時間？',scene='製茶不是按一下就能完成。',icon='☀️',
         options=[('a','只因為包裝需要上色'),('b','因為忘記準備茶葉'),('c','製作會經過反覆處理及乾燥熟成')],
         correct='c', explanation='傳統作法常經多次蒸、壓、曬等程序，各家工法略有差異。'),
]
KILN_QUESTIONS=[
    dict(title='第一站｜走進相思樹林',scene='從造橋山林的資源，找出昔日炭業的原料。',icon='🌳',
        prompt='造橋傳統木炭的重要原料是哪一種？',
        options=[('a','竹竿'),('b','相思木'),('c','玻璃')],
        correct='b',explanation='造橋早年盛產相思木，形成木炭產業與地方生活的連結。'),
    dict(title='第二站｜認識古炭窯',scene='眼前是以磚材砌成的傳統窯體示意。',icon='🧱',
        prompt='古炭窯的主要用途是什麼？',
        options=[('a','協助職人將木材轉化成木炭'),('b','儲藏冰塊'),('c','作為火車車廂')],
        correct='a',explanation='木炭窯是傳統製炭工藝的設備，和陶窯、瓦窯的用途不同。'),
    dict(title='第三站｜理解炭化',scene='這裡用概念圖認識木材的變化，不操作真實火源。',icon='🪵',
        prompt='木材經由職人控制的炭化過程，會成為什麼？',
        options=[('a','金屬'),('b','陶土'),('c','木炭')],
        correct='c',explanation='炭化是木材在特殊受控條件下轉變的過程，需要專業技術，不能自行模仿。'),
    dict(title='第四站｜職人的工作',scene='窯裡的材料正在變化，職人累積多年經驗。',icon='🧑‍🏭',
        prompt='為什麼不能自己進入或接觸仍在運作的炭窯？',
        options=[('a','因為窯裡一定有玩具'),('b','高溫、煙氣等可能造成傷害'),('c','因為只有晚上可以進去')],
        correct='b',explanation='木炭窯涉及高溫及煙氣，參訪時應由成人陪同並遵守場地安全規定。'),
    dict(title='第五站｜文化傳承',scene='從昔日燃料經濟，到今日工藝與文化教育。',icon='🏡',
        prompt='哪一種方式能幫助保存炭窯文化？',
        options=[('a','記錄職人故事與技藝，珍惜文化資產'),('b','破壞古窯'),('c','不顧環境地砍伐所有樹木')],
        correct='a',explanation='記錄地方產業歷史、參訪文化展示並尊重環境，是傳承的方式。'),
]
# Ingredient cards are based on illustrative versions of three dishes.
# Educational matching only: no quantities, knives, heat or home-cooking instructions.
RECIPES=[
    dict(title='第一道｜客家小炒',icon='🍽️',scene='收到客家小炒的訂單。到市場找出這個代表性版本的三種主要食材。',
         ingredients=[('pork','🥩','豬五花肉'),('squid','🦑','魷魚乾'),('tofu','🟫','豆干'),('rice','🍚','米'),('radish','🥕','蘿蔔絲'),('orange','🍊','酸柑')],
         correct_ingredients=['pork','squid','tofu'],prompt='這道菜為什麼讓人想起客家的飲食文化？',
         options=[('a','由豬肉、魷魚乾、豆干等食材組合出風味'),('b','只使用柑果與茶葉'),('c','是以米漿做成的麵條')],
         correct='a',explanation='客家小炒的代表性組合包含豬五花肉、魷魚乾和豆干；不同家庭可能加入各種辛香料。'),
    dict(title='第二道｜豬籠粄（菜包）',icon='🥟',scene='客人想吃米食菜包。選出本關米製外皮和兩種代表性餡料。',
         ingredients=[('rice','🍚','米'),('radish','🥕','蘿蔔絲'),('mushroom','🍄','香菇'),('squid','🦑','魷魚乾'),('tea','🍃','茶葉'),('milk','🥛','牛奶')],
         correct_ingredients=['rice','radish','mushroom'],prompt='傳統菜包利用曬乾蘿蔔絲，體現哪一種生活智慧？',
         options=[('a','將食物全部丟棄'),('b','珍惜收成並運用保存過的食材'),('c','所有食物都必須從國外進口')],
         correct='b',explanation='菜包是客家的米食之一，代表性餡料有蘿蔔絲、香菇等，也常見肉末。保存蘿蔔是珍惜產物的方式。'),
    dict(title='第三道｜粄條',icon='🍜',scene='最後一張訂單是粄條。找出製作米漿的兩種基本原料。',
         ingredients=[('rice','🍚','米'),('water','💧','水'),('egg','🥚','雞蛋'),('flour','🌾','小麥麵粉'),('tea','🍃','茶葉'),('tofu','🟫','豆干')],
         correct_ingredients=['rice','water'],prompt='粄條與一般小麥麵條的主要差異是什麼？',
         options=[('a','粄條一定要用柑果製作'),('b','粄條不能有任何變化'),('c','傳統粄條的特色是以米為主要原料')],
         correct='c',explanation='粄條屬於客家米食，可做湯粄條或乾拌等不同吃法。這裡只介紹代表性的米漿概念，不是完整食譜。'),
]

GAMES={
    'tea':dict(title='酸柑茶小師傅',tag='2D 像素製茶',tone='gold',description='在像素製茶工坊拖曳原料與工具，親手完成六道虛擬製茶工序。',duration='約 5 分鐘',icon='🍊',questions=TEA_QUESTIONS,
       sources=[('客家委員會｜食食客客：酸柑茶','https://webc.hakka.gov.tw/findhakkafood/tea_inside3_cht.html'),
                ('國家文化記憶庫｜酸柑茶製作','https://tcmb.culture.tw/zh-tw/detail?id=276083&indexCode=Culture_Event')]),
    'charcoal':dict(title='木炭窯小職人',tag='2D 像素炭窯',tone='green',description='走進山林炭窯，拖曳木料與觀察道具，體驗六道簡化製炭工序。',duration='約 5 分鐘',icon='🧱',questions=KILN_QUESTIONS,
       sources=[('國家文化記憶庫｜木炭窯','https://tcmb.culture.tw/zh-tw/detail?id=202948&indexCode=Culture_Object'),
                ('國家文化記憶庫｜造橋炭窯','https://tcmb.culture.tw/zh-tw/detail?id=332384&indexCode=Culture_Place')]),
    'cooking':dict(title='我是小廚神',tag='2D 像素餐廳',tone='peach',description='招呼顧客、接單備料、烹調與出餐，認識客家及閩南風味的臺灣小吃。',duration='約 4–6 分鐘',icon='🍳',questions=RECIPES,
       sources=[('客家委員會｜客庄好食：客家小炒','https://romantichakka.hakka.gov.tw/zh-TW/explore/articles?a=67'),
                ('客家委員會｜食食客客：菜包','https://webc.hakka.gov.tw/findhakkafood/rice_inside4_cht.html'),
                ('客家委員會｜食食客客：粄條','https://webc.hakka.gov.tw/findhakkafood/rice_inside2_cht.html')]),
    'hakka':dict(title='客語配對王',tag='記憶翻牌配對',tone='blue',description='蓋牌挑戰記憶力，翻出華語與客語相同詞義的兩張牌。四種難度、六種腔調任你選。',duration='約 2–5 分鐘',icon='🗣️',questions=[],
       sources=[('教育部｜臺灣客語辭典','https://hakkadict.moe.edu.tw/'),
                ('客家委員會｜認證基礎級教材','https://elearning.hakka.gov.tw/hakka/download-files?c=2')]),
}
STEP_IDS=[s[0] for s in TEA_STEPS]

def evaluate(key,steps,answers):
    """Reject invalid or duplicate option IDs; return truthful per-item feedback."""
    if key not in ('tea','charcoal'): raise ValueError('不支援的關卡。')
    game=GAMES[key]
    if key=='tea' and (len(steps)!=len(STEP_IDS) or set(steps)!=set(STEP_IDS)):
        raise ValueError('請把六張不同的工序卡全部排好，不可重複。')
    if len(answers)!=len(game['questions']): raise ValueError('請完成每一道挑戰。')
    feedback=[]
    for question,ans in zip(game['questions'],answers):
        mapping=dict(question['options'])
        if ans not in mapping: raise ValueError('請完成每一道挑戰。')
        feedback.append(dict(title=question.get('prompt',question['title']),
            selected=mapping[ans],correct=mapping[question['correct']],
            ok=ans==question['correct'],explanation=question['explanation']))
    steps_feedback=[]
    if key=='tea':
        lookup={s[0]:s[2] for s in TEA_STEPS}
        steps_feedback=[dict(selected=lookup[s],correct=lookup[t],ok=s==t) for s,t in zip(steps,STEP_IDS)]
    hits=sum(item['ok'] for item in feedback+steps_feedback)
    total=len(feedback)+len(steps_feedback)
    percent=round(hits*100/total)
    return dict(hits=hits,total=total,percent=percent,details=feedback,steps=steps_feedback,
                complete=hits==total)

def grade_cooking(selections, answers):
    if len(selections)!=len(RECIPES) or len(answers)!=len(RECIPES):
        raise ValueError('請完成三道料理訂單。')
    details=[]; hits=0; total=0
    for recipe, selected, answer in zip(RECIPES,selections,answers):
        names={item[0]:item[2] for item in recipe['ingredients']}
        expected=set(recipe['correct_ingredients'])
        option_names=dict(recipe['options'])
        if len(selected)!=len(expected) or len(set(selected))!=len(selected) or not set(selected)<=names.keys():
            raise ValueError(f"{recipe['title']}：請選擇指定數量且不重複的食材。")
        if answer not in option_names:
            raise ValueError('每一道料理都要完成文化知識題。')
        good=len(set(selected)&expected)
        hits+=good+int(answer==recipe['correct']);total+=len(expected)+1
        details.append(dict(title=recipe['title']+' · 食材',
            selected='、'.join(names[x] for x in selected),
            correct='、'.join(names[x] for x in recipe['correct_ingredients']),
            ok=good==len(expected),explanation=f'食材選對 {good} / {len(expected)} 項。'+recipe['explanation']))
        details.append(dict(title=recipe['prompt'],selected=option_names[answer],
            correct=option_names[recipe['correct']],ok=answer==recipe['correct'],explanation=recipe['explanation']))
    return dict(hits=hits,total=total,percent=round(hits*100/total),details=details,steps=[],complete=hits==total)

PAIR_SIZES=(4,6,8)
PAIR_MODES=('text','audio')
LETTERS='ABCDEFGH'
MAX_ROUND_AGE=2*60*60

def pair_pool(dialect,mode,theme):
    pool=[]
    for t in CARD_TERMS.values():
        r=t['hak'].get(dialect)
        if not r or not r.get('word') or not r.get('roman') or (theme and t['theme']!=theme):
            continue
        if mode=='audio' and not r.get('audio'): continue
        pool.append(t)
    return pool

def distinct_cards(pool,dialect,mode,limit):
    # One-to-one meaning, writing and pronunciation; don't put ambiguous
    # homonyms or duplicated recordings in a single round.
    pool=list(pool);RNG.shuffle(pool)
    used_zh=set();used_words=set();used_roman=set();used_audio=set();chosen=[]
    for t in pool:
        r=t['hak'][dialect]
        zh,word,roman=(normalized(t['zh']),normalized(r['word']),normalized(r['roman']))
        if zh in used_zh or word in used_words or roman in used_roman or (mode=='audio' and r['audio'] in used_audio):continue
        chosen.append(t)
        used_zh.add(zh);used_words.add(word);used_roman.add(roman)
        if mode=='audio':used_audio.add(r['audio'])
        if len(chosen)==limit:break
    return chosen

def pair_config(mapping):
    dialect=mapping.get('dialect','sixian');mode=mapping.get('mode','text')
    theme=mapping.get('theme','');size=mapping.get('size','4')
    if dialect not in DIALECTS or mode not in PAIR_MODES or theme not in ('',*CARD_THEMES) or str(size) not in tuple(str(n) for n in PAIR_SIZES):
        raise ValueError('請選擇有效的腔調、模式、主題與難度。')
    return dict(dialect=dialect,mode=mode,theme=theme,size=int(size))

def serializer():
    return URLSafeTimedSerializer(current_app.secret_key,salt='zaoqiao-v37-hakka-pairs')

def new_round(config):
    cards=distinct_cards(pair_pool(config['dialect'],config['mode'],config['theme']),config['dialect'],config['mode'],config['size'])
    if len(cards)!=config['size']:
        # Never silently shorten a selected challenge or mix in another dialect.
        raise ValueError('這個腔調、主題與模式的不同詞彙不足以組成所選組數。請選較少組數或全部主題。')
    left=[t['id'] for t in cards]
    right=left.copy();RNG.shuffle(right)
    # Guarantee the shuffled board isn't completely aligned.
    if right==left:right=right[1:]+right[:1]
    return dict(config,left=left,right=right)

def load_round(token):
    if not token or len(token)>8000:raise ValueError('找不到有效回合，請重新開始。')
    try:
        data=serializer().loads(token,max_age=MAX_ROUND_AGE)
    except BadData as exc:
        raise ValueError('這局已逾時或回合資料無效，請重新開始。') from exc
    if not isinstance(data,dict):raise ValueError('回合資料無效。')
    cfg=pair_config(data)
    left=data.get('left');right=data.get('right')
    if (not isinstance(left,list) or not isinstance(right,list) or
        len(left)!=cfg['size'] or len(right)!=cfg['size'] or
        any(not isinstance(x,str) for x in left+right) or
        len(set(left))!=cfg['size'] or set(right)!=set(left)):
        raise ValueError('回合資料無效。')
    pool={t['id'] for t in pair_pool(cfg['dialect'],cfg['mode'],cfg['theme'])}
    if not set(left)<=pool:raise ValueError('詞卡資料已更新，請重新開始。')
    return dict(cfg,left=left,right=right)

def grade_pairs(data,answers):
    n=data['size'];dialect=data['dialect'];left=data['left'];right=data['right']
    if len(answers)!=n or set(answers)!=set(LETTERS[:n]):
        raise ValueError('請完成全部配對，每張客語卡只能使用一次。')
    details=[]
    for i,letter in enumerate(answers):
        correct_id=left[i];selected_id=right[LETTERS.index(letter)]
        term=CARD_TERMS[correct_id];selected_term=CARD_TERMS[selected_id]
        r=term['hak'][dialect];sr=selected_term['hak'][dialect]
        details.append(dict(title=term['zh'],selected=f"{letter} · {sr['word']}（{sr['roman']}）",
            correct=f"{LETTERS[right.index(correct_id)]} · {r['word']}（{r['roman']}）",
            ok=correct_id==selected_id,explanation=f"{DIALECTS[dialect]}：{r['word']}　{r['roman']}（{r['notation']}）",
            term=term,reading=r))
    hits=sum(item['ok'] for item in details)
    return dict(hits=hits,total=n,percent=round(hits*100/n),details=details,steps=[],complete=hits==n)

def pair_page():
    config=pair_config({});data=None;token='';answers=[];score=None;error=None;status=200
    if request.method=='GET':
        try:
            config=pair_config(request.args)
            data=new_round(config);token=serializer().dumps(data)
        except ValueError as exc:
            error=str(exc);status=400
    else:
        token=request.form.get('round','')
        try:
            if len(request.form.getlist('round'))!=1:raise ValueError('回合資料無效。')
            data=load_round(token);config=data
            answers=[request.form.get(f'p{i}','') for i in range(data['size'])]
            if any(len(request.form.getlist(f'p{i}'))!=1 for i in range(data['size'])):
                raise ValueError('請完成全部配對，每張客語卡只能使用一次。')
            score=grade_pairs(data,answers)
        except ValueError as exc:
            error=str(exc);status=400
            if data is None:token=''
            else:answers=[a if a in LETTERS[:data['size']] and len(a)==1 else '' for a in answers]
    left=[];right=[]
    if data:
        left=[CARD_TERMS[x] for x in data['left']]
        right=[dict(letter=LETTERS[i],term=CARD_TERMS[x],reading=CARD_TERMS[x]['hak'][data['dialect']]) for i,x in enumerate(data['right'])]
    return render_template('games.html',module=MODULES['games'],games=GAMES,game=GAMES['hakka'],key='hakka',
        config=config,dialects=DIALECTS,themes=CARD_THEMES,sizes=PAIR_SIZES,left=left,right=right,token=token,
        answers=answers,score=score,error=error,audio_base=AUDIO_BASE),status

MEMORY_DIFFICULTIES = {6:'入門',12:'初級',18:'進階',24:'高手'}

def memory_config(mapping):
    dialect=mapping.get('dialect','sixian')
    theme=mapping.get('theme','')
    size=str(mapping.get('cards','6'))
    if dialect not in DIALECTS or theme not in ('',*CARD_THEMES) or size not in tuple(map(str,MEMORY_DIFFICULTIES)):
        raise ValueError('請選擇有效的腔調、主題與牌數。')
    return dict(dialect=dialect,theme=theme,cards=int(size))

def memory_round(config):
    dialect=config['dialect']
    terms=distinct_cards(pair_pool(dialect,'text',config['theme']),dialect,'text',config['cards']//2)
    if len(terms)!=config['cards']//2:
        raise ValueError('這個腔調與主題的不同詞彙不足以組成所選牌數。請減少牌數或選全部主題。')
    cards=[];review=[]
    for i,t in enumerate(terms):
        r=t['hak'][dialect]
        audio=AUDIO_BASE+r['audio'] if r.get('audio') else ''
        cards.extend((dict(pair=i,lang='zh',word=t['zh']),
                      dict(pair=i,lang='hak',word=r['word'],roman=r['roman'],notation=r['notation'],audio=audio)))
        review.append(dict(zh=t['zh'],word=r['word'],roman=r['roman'],notation=r['notation'],audio=audio,
            url=url_for('language.cards',dialect=dialect,focus=t['id'],_anchor='word-'+t['id'])))
    RNG.shuffle(cards)
    # Every pair is one Mandarin card and one Hakka card. All positions are shuffled.
    return dict(cards=cards,review=review)

def memory_page():
    config=memory_config({});data=None;message=None;status=200
    try:
        config=memory_config(request.args)
        data=memory_round(config)
    except ValueError as exc:
        message=str(exc);status=400
    return render_template('memory_game.html',game=GAMES['hakka'],config=config,
        dialects=DIALECTS,themes=CARD_THEMES,difficulties=MEMORY_DIFFICULTIES,data=data,message=message),status

def cooking_page():
    selections=[[] for _ in RECIPES];answers=['']*len(RECIPES)
    score=None;error=None;status=200
    if request.method=='POST':
        selections=[request.form.getlist(f'ingredient{i}') for i in range(len(RECIPES))]
        answers=[request.form.get(f'q{i}','') for i in range(len(RECIPES))]
        try:
            if any(len(request.form.getlist(f'q{i}'))!=1 for i in range(len(RECIPES))):
                raise ValueError('每一道料理都要完成文化知識題。')
            score=grade_cooking(selections,answers)
        except ValueError as exc:
            error=str(exc);status=400
        selections=[[x for x in selection[:6] if x in {v[0] for v in recipe['ingredients']}] for selection,recipe in zip(selections,RECIPES)]
        answers=[a if a in dict(r['options']) else '' for a,r in zip(answers,RECIPES)]
    recipes=[]
    for recipe in RECIPES:
        ingredients=recipe['ingredients'].copy();RNG.shuffle(ingredients)
        options=recipe['options'].copy();RNG.shuffle(options)
        recipes.append(dict(recipe,ingredients=ingredients,options=options,count=len(recipe['correct_ingredients'])))
    return render_template('games.html',module=MODULES['games'],games=GAMES,game=GAMES['cooking'],key='cooking',
        recipes=recipes,selections=selections,answers=answers,score=score,error=error),status

@bp.get('/')
def catalogue():
    return render_template('games.html', module=MODULES['games'], games=GAMES, game=None)

@bp.route('/<key>',methods=['GET','POST'])
def play(key):
    game=GAMES.get(key)
    if game is None: abort(404)
    if key=='hakka':
        if request.method=='POST' or request.args.get('classic')=='1':return pair_page()
        return memory_page()
    if key=='cooking':
        if request.method=='GET' and request.args.get('classic')!='1':
            return render_template('restaurant_pixel.html',game=game)
        return cooking_page()
    if key in ('tea','charcoal') and request.method=='GET' and request.args.get('classic')!='1':
        return render_template('tea_pixel.html' if key=='tea' else 'kiln_pixel.html',game=game)
    steps=[]; answers=['']*len(game['questions']); score=None; error=None; status=200
    if request.method=='POST':
        steps=request.form.getlist('step') if key=='tea' else []
        answers=[request.form.get(f'q{i}','') for i in range(len(game['questions']))]
        try:
            if any(len(request.form.getlist(f'q{i}'))!=1 for i in range(len(answers))):
                raise ValueError('請完成每一道挑戰。')
            score=evaluate(key,steps,answers)
        except ValueError as e:
            error=str(e); status=400
        # Keep only known bounded values when displaying errors.
        steps=[s if s in STEP_IDS else '' for s in steps[:len(STEP_IDS)]]
        answers=[a if a in dict(q['options']) else '' for a,q in zip(answers,game['questions'])]
    shuffled=TEA_STEPS.copy(); RNG.shuffle(shuffled)
    questions=[]
    for question in game['questions']:
        options=question['options'].copy(); RNG.shuffle(options)
        questions.append(dict(question,options=options))
    return render_template('games.html',module=MODULES['games'],games=GAMES,game=game,key=key,
        cards=shuffled,questions=questions,steps=steps,answers=answers,score=score,error=error),status
