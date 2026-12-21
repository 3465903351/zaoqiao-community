"""V3.5.1: expanded six-dialect flashcards and verified source-audio references."""
import secrets
import unicodedata
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from accounts import load_user
from classroom import require_role
from database import q, db, ensure_schema
from language_data import TERMS, CARD_TERMS, DIALECTS, LANGUAGES, CARD_THEMES, COLLECTIONS, AUDIO_BASE

bp = Blueprint('language', __name__, url_prefix='/language')
PAGE_SIZE=24

def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().strip().strip('。！？!?.,，').split())

def lookup(value, source, dialect):
    key=normalized(value)
    if not key: return []
    result=[]
    for term in CARD_TERMS.values():
        if dialect not in term['hak']: continue
        if source=='zh':
            values=[term['zh'], *term['aliases']]
        elif source=='nan':
            values=[term['nan'],term['tailo'],term['tailo'].replace('-',' ')]
        else:
            reading=term['hak'][dialect]
            values=[reading['word'],reading['roman']]
        if key in {normalized(v) for v in values if v}:
            result.append(term)
    return result

def options():
    dialect=request.args.get('dialect','sixian')
    theme=request.args.get('theme','')
    if dialect not in DIALECTS or theme not in ('',*CARD_THEMES): abort(400)
    return dialect,theme

def filters(mapping):
    collection=mapping.get('collection','')
    search=mapping.get('q','').strip()
    audio=mapping.get('audio','')
    status=mapping.get('status','')
    raw_page=mapping.get('page','1')
    if collection not in COLLECTIONS or len(search)>100 or audio not in ('','1') or status not in ('','favorite','known','review') or not raw_page.isascii() or not raw_page.isdigit() or len(raw_page)>5 or int(raw_page)<1: abort(400)
    return dict(collection=collection,search=search,audio=audio,status=status,page=int(raw_page))

def entries(dialect, theme='',collection='',audio='',search='',status='',progress=None):
    needle=normalized(search)
    progress=progress or {}
    result=[]
    for t in CARD_TERMS.values():
        r=t['hak'].get(dialect)
        if not r or (theme and t['theme']!=theme) or (collection and collection!=t['collection']) or (audio and not r.get('audio')):continue
        p=progress.get((t['id'],dialect),{})
        if status=='favorite' and not p.get('favorite'):continue
        if status in ('known','review') and p.get('learning_state')!=status:continue
        if needle and not any(needle in normalized(v) for v in (t['zh'],r['word'],r['roman'],t.get('nan',''),t.get('tailo',''),*t['aliases'])):continue
        result.append(t)
    return result

def get_progress(identity):
    if not identity or identity['role']!='student': return {}
    return {(r['term_id'],r['dialect']):dict(r) for r in q(
        'SELECT * FROM edu_language_cards WHERE student_id=?',(identity['id'],)).fetchall()}

def ctx(**kwargs):
    coverage={d:sum(d in t['hak'] for t in CARD_TERMS.values()) for d in DIALECTS}
    audio_coverage={d:sum(bool(t['hak'].get(d,{}).get('audio')) for t in CARD_TERMS.values()) for d in DIALECTS}
    return dict(dialects=DIALECTS,languages=LANGUAGES,themes=CARD_THEMES,count=len(CARD_TERMS),
                coverage=coverage,audio_coverage=audio_coverage,legacy_count=len(TERMS),
                collections=COLLECTIONS,audio_base=AUDIO_BASE,**kwargs)

@bp.get('/')
def catalogue():
    ensure_schema()
    dialect,theme=options()
    source=request.args.get('source','zh')
    target=request.args.get('target','all')
    value=request.args.get('q','').strip()
    if source not in LANGUAGES or target not in ('all',*LANGUAGES) or len(value)>100: abort(400)
    hits=lookup(value,source,dialect)
    identity=load_user()
    classes=[]
    if identity and identity['role']=='teacher':
        classes=q('SELECT id,name FROM edu_classes WHERE owner_id=? AND archived=0 ORDER BY id',
                  (identity['id'],)).fetchall()
    return render_template('language_lookup.html',**ctx(dialect=dialect, source=source,
        target=target,search=value,hits=hits,classes=classes,
        examples=[CARD_TERMS[k] for k in ('eat','drink_tea','tea_leaf','train','house','hakka','radish','homework','pencil')],progress=get_progress(identity)))

def card_page(identity,mine):
    dialect,theme=options()
    f=filters(request.args)
    progress=get_progress(identity)
    items=entries(dialect,theme,f['collection'],f['audio'],f['search'],f['status'],progress)
    if mine:items=[t for t in items if (t['id'],dialect) in progress]
    total=len(items)
    pages=max(1,(total+PAGE_SIZE-1)//PAGE_SIZE)
    page=min(f['page'],pages)
    focus=request.args.get('focus','')
    if focus:
        if focus not in CARD_TERMS:abort(400)
        for i,t in enumerate(items):
            if t['id']==focus: page=i//PAGE_SIZE+1;break
    items=items[(page-1)*PAGE_SIZE:page*PAGE_SIZE]
    args=dict(dialect=dialect,theme=theme,collection=f['collection'],q=f['search'],audio=f['audio'],status=f['status'])
    return render_template('language_cards.html',**ctx(dialect=dialect,theme=theme,
        items=items,progress=progress,mine=mine,total=total,page=page,pages=pages,
        query_args=args,collection=f['collection'],search=f['search'],audio=f['audio'],status=f['status']))

@bp.get('/cards')
def cards():
    return card_page(load_user(),False)

@bp.get('/mine')
def mine():
    return card_page(require_role('student'),True)

@bp.post('/cards/<term_id>')
def save(term_id):
    identity=require_role('student')
    dialect=request.form.get('dialect','')
    action=request.form.get('action','')
    theme=request.form.get('theme','')
    target=request.form.get('view','cards')
    f=filters(request.form)
    if term_id not in CARD_TERMS or dialect not in DIALECTS or dialect not in CARD_TERMS[term_id]['hak'] or action not in ('save','unsave','known','review','clear') or theme not in ('',*CARD_THEMES) or target not in ('cards','mine'):abort(400)
    params=(identity['id'],term_id,dialect)
    if action=='clear':
        q('DELETE FROM edu_language_cards WHERE student_id=? AND term_id=? AND dialect=?',params)
    elif action in ('save','unsave'):
        q("""INSERT INTO edu_language_cards(student_id,term_id,dialect,favorite)
          VALUES(?,?,?,?) ON CONFLICT(student_id,term_id,dialect) DO UPDATE SET
          favorite=excluded.favorite,updated=CURRENT_TIMESTAMP""",(*params,int(action=='save')))
    else:
        q("""INSERT INTO edu_language_cards(student_id,term_id,dialect,learning_state)
          VALUES(?,?,?,?) ON CONFLICT(student_id,term_id,dialect) DO UPDATE SET
          learning_state=excluded.learning_state,updated=CURRENT_TIMESTAMP""",(*params,action))
    db().commit()
    flash({'save':'已收藏詞卡。','unsave':'已取消收藏，保留練習紀錄。','known':'已標記為熟悉（自行回報）。',
           'review':'已標記為待複習。','clear':'已清除這張詞卡的個人紀錄。'}[action])
    return redirect(url_for('language.'+target,dialect=dialect,theme=theme,collection=f['collection'],
        q=f['search'],audio=f['audio'],status=f['status'],page=f['page'],focus=term_id)+'#word-'+term_id)

@bp.get('/quiz')
def quiz():
    dialect,theme=options()
    collection=request.args.get('collection','')
    if collection not in COLLECTIONS:abort(400)
    items=entries(dialect,theme,collection)
    if not items:
        flash('這個腔調與主題目前沒有詞卡，已切換為全部主題。')
        return redirect(url_for('language.quiz',dialect=dialect))
    term=secrets.choice(items)
    # Keep different display meanings and avoid ambiguous same-word / pronunciation choices.
    wrong={}
    rr=term['hak'][dialect]
    for t in entries(dialect,collection=collection):
        tr=t['hak'][dialect]
        if normalized(t['zh'])==normalized(term['zh']) or normalized(tr['word'])==normalized(rr['word']) or normalized(tr['roman'])==normalized(rr['roman']):continue
        wrong.setdefault(normalized(t['zh']),t)
    if len(wrong)<3:
        return redirect(url_for('language.quiz',dialect=dialect))
    choices=[term,*secrets.SystemRandom().sample(list(wrong.values()),3)]
    secrets.SystemRandom().shuffle(choices)
    token=secrets.token_hex(16)
    session['language_question']={'token':token,'term':term['id'],'dialect':dialect,'theme':theme,'collection':collection,
                                 'choices':[t['id'] for t in choices]}
    return render_template('language_quiz.html',**ctx(term=term,dialect=dialect,theme=theme,collection=collection,
        choices=choices,token=token,result=None))

@bp.post('/quiz')
def answer():
    from hmac import compare_digest
    question=session.get('language_question') or {}
    token=request.form.get('token','')
    choice=request.form.get('choice','')
    if (not isinstance(question,dict) or not token.isascii() or not compare_digest(question.get('token',''),token)
            or choice not in question.get('choices',[]) or choice not in CARD_TERMS or question.get('term') not in CARD_TERMS):
        flash('這道題目已作答或失效，請重新開始。')
        return redirect(url_for('language.quiz'))
    session.pop('language_question',None)
    term=CARD_TERMS[question['term']]
    dialect,theme=question['dialect'],question['theme']
    collection=question.get('collection','')
    if dialect not in term['hak']:return redirect(url_for('language.quiz'))
    correct=choice==term['id']
    identity=load_user()
    if identity and identity['role']=='student':
        q("""INSERT INTO edu_language_cards(student_id,term_id,dialect,attempts,correct_count)
          VALUES(?,?,?,1,?) ON CONFLICT(student_id,term_id,dialect) DO UPDATE SET
          attempts=edu_language_cards.attempts+1,
          correct_count=edu_language_cards.correct_count+excluded.correct_count,
          updated=CURRENT_TIMESTAMP""",(identity['id'],term['id'],dialect,int(correct)))
        db().commit()
    return render_template('language_quiz.html',**ctx(term=term,dialect=dialect,theme=theme,collection=collection,
        result=correct,selected=CARD_TERMS[choice]))
