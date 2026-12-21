"""V3.6 original HTML5 culture games. Stateless rounds; grading is server-side.
No new DB tables, account writes, automatic flowers, or external game services.
"""
import secrets
from flask import Blueprint, abort, render_template, request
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
GAMES={
    'tea':dict(title='酸柑茶小師傅',tag='工序排序',tone='gold',description='把六張製茶卡排成正確順序，完成惜物文化小測驗。',duration='約 3–5 分鐘',icon='🍊',questions=TEA_QUESTIONS,
       sources=[('客家委員會｜食食客客：酸柑茶','https://webc.hakka.gov.tw/findhakkafood/tea_inside3_cht.html'),
                ('國家文化記憶庫｜酸柑茶製作','https://tcmb.culture.tw/zh-tw/detail?id=276083&indexCode=Culture_Event')]),
    'charcoal':dict(title='木炭窯小職人',tag='情境探險',tone='green',description='穿越山林、古炭窯與職人場景，用五道挑戰認識造橋炭業。',duration='約 3–5 分鐘',icon='🧱',questions=KILN_QUESTIONS,
       sources=[('國家文化記憶庫｜木炭窯','https://tcmb.culture.tw/zh-tw/detail?id=202948&indexCode=Culture_Object'),
                ('國家文化記憶庫｜造橋炭窯','https://tcmb.culture.tw/zh-tw/detail?id=332384&indexCode=Culture_Place')]),
}
STEP_IDS=[s[0] for s in TEA_STEPS]

def evaluate(key,steps,answers):
    """Reject invalid or duplicate option IDs; return truthful per-item feedback."""
    if key not in GAMES: raise ValueError('不支援的關卡。')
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

@bp.get('/')
def catalogue():
    return render_template('games.html', module=MODULES['games'], games=GAMES, game=None)

@bp.route('/<key>',methods=['GET','POST'])
def play(key):
    game=GAMES.get(key)
    if game is None: abort(404)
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
