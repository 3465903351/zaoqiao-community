"""API-free composition studio; only explicit student lyric saves persist."""
import secrets
from flask import Blueprint, abort, render_template, request
from accounts import load_user
from classroom import require_role, write_start, lock_suffix, result, done, text_field
from creative import TOPICS, current_words, safe_text
from database import q, ensure_schema
from language_data import DIALECTS
from music_engine import STYLES, MOODS, INSTRUMENTS, compose, lyrics

bp=Blueprint('music',__name__,url_prefix='/creative/music')

def defaults():
    return dict(title='造橋的風',keywords='車站、茶香、山林',style='nursery',mood='bright',
        bpm=100,duration=30,instruments=['piano','flute'],percussion=True,seed=1,
        topic='free',dialect='sixian',zh_text='',hak_text='')

def parse():
    d={k:text_field(k,n,required=(k=='title')) for k,n in
       [('title',60),('keywords',120),('zh_text',500),('hak_text',700)]}
    for k,allowed in [('style',STYLES),('mood',MOODS),('topic',TOPICS),('dialect',DIALECTS)]:
        d[k]=request.form.get(k,'')
        if d[k] not in allowed: raise ValueError('選項無效，請重新選擇。')
    try:
        d['bpm']=int(request.form.get('bpm',''))
        d['duration']=int(request.form.get('duration',''))
    except ValueError:
        raise ValueError('請輸入正確的速度與長度。')
    if not 60<=d['bpm']<=160 or d['duration'] not in (30,60,90):
        raise ValueError('速度必須介於 60–160 BPM，長度選擇 30、60 或 90 秒。')
    d['instruments']=request.form.getlist('instruments')
    if not 1<=len(d['instruments'])<=5 or len(set(d['instruments']))!=len(d['instruments']) or any(i not in INSTRUMENTS for i in d['instruments']):
        raise ValueError('請選擇 1–5 種有效且不重複的樂器。')
    d['percussion']=request.form.get('percussion')=='1'
    d['seed']=secrets.randbelow(2**31)
    words=current_words()
    if any(not safe_text(d[k],words) for k in ('title','keywords','zh_text','hak_text')):
        raise ValueError('請移除敏感詞或疑似聯絡資料，不要輸入個人資訊。')
    return d

def page(settings=None,score=None,error=None,status=200):
    return render_template('music.html',settings=settings or defaults(),score=score,error=error,
        styles=STYLES,moods=MOODS,instruments=INSTRUMENTS,topics=TOPICS,dialects=DIALECTS),status

@bp.route('/',methods=['GET','POST'])
def studio():
    ensure_schema()
    if request.method=='GET': return page()
    action=request.form.get('action','')
    if action not in ('generate','lyrics','save'): abort(400)
    identity=require_role('student') if action=='save' else None
    try:
        d=parse()
        if action=='lyrics' or (action=='generate' and not d['zh_text']):
            d['zh_text']=lyrics(d)
            if not safe_text(d['zh_text'],current_words()):
                raise ValueError('產生的歌詞含限制詞語，請改用其他主題。')
        if action=='save':
            if not d['zh_text'] and not d['hak_text']:
                raise ValueError('請先寫下歌詞。')
            write_start()
            q('SELECT id FROM education_accounts WHERE id=?'+lock_suffix(True),(identity['id'],)).fetchone()
            if q('SELECT COUNT(*) AS n FROM edu_creative_drafts WHERE student_id=?',(identity['id'],)).fetchone()['n']>=30:
                return result('creative.studio','每位學生最多 30 份草稿。請先刪除不需要的草稿。')
            row=q("""INSERT INTO edu_creative_drafts(student_id,title,kind,topic,dialect,zh_text,hak_text,notes)
                VALUES(?,?,?,?,?,?,?,?) RETURNING id""",
                (identity['id'],d['title'],'song',d['topic'],d['dialect'],d['zh_text'],d['hak_text'],
                 f"音樂工作坊：{STYLES[d['style']]}、{MOODS[d['mood']]}、{d['bpm']} BPM。音樂檔另存於裝置。")).fetchone()
            return done('creative.edit','已儲存歌詞為私人歌謠草稿（不含音樂檔）。',draft_id=row['id'])
        return page(d,compose(d) if action=='generate' else None)
    except ValueError as e:
        # Display bounded, escaped form values wherever possible, never raw HTML.
        form=defaults()
        for k in ('title','keywords','zh_text','hak_text'):
            form[k]=request.form.get(k,'')[:{'title':60,'keywords':120,'zh_text':500,'hak_text':700}[k]]
        return page(form,error=str(e),status=400)
