"""V3.4: local three-language lookup, dialect flashcards and private practice."""
import secrets
import unicodedata
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from accounts import load_user
from classroom import require_role
from database import q, db, ensure_schema
from language_data import TERMS, DIALECTS, LANGUAGES, THEMES

bp = Blueprint('language', __name__, url_prefix='/language')

def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().strip().strip('。！？!?.,，').split())

def lookup(value, source, dialect):
    key=normalized(value)
    if not key:
        return []
    result=[]
    for term in TERMS.values():
        if source=='zh':
            values=[term['zh'], *term['aliases']]
        elif source=='nan':
            values=[term['nan'],term['tailo'],term['tailo'].replace('-',' ')]
        else:
            reading=term['hak'][dialect]
            values=[reading['word'],reading['roman']]
        if key in {normalized(v) for v in values}:
            result.append(term)
    return result

def options():
    dialect=request.args.get('dialect','sixian')
    theme=request.args.get('theme','')
    if dialect not in DIALECTS or theme not in ('',*THEMES):
        abort(400)
    return dialect,theme

def get_progress(identity):
    if not identity or identity['role']!='student':
        return {}
    return {(r['term_id'],r['dialect']):dict(r) for r in q(
        'SELECT * FROM edu_language_cards WHERE student_id=?',(identity['id'],)).fetchall()}

def ctx(**kwargs):
    return dict(dialects=DIALECTS,languages=LANGUAGES,themes=THEMES,count=len(TERMS),**kwargs)

@bp.get('/')
def catalogue():
    ensure_schema()
    dialect,theme=options()
    source=request.args.get('source','zh')
    target=request.args.get('target','all')
    value=request.args.get('q','').strip()
    if source not in LANGUAGES or target not in ('all',*LANGUAGES) or len(value)>100:
        abort(400)
    hits=lookup(value,source,dialect)
    identity=load_user()
    classes=[]
    if identity and identity['role']=='teacher':
        classes=q('SELECT id,name FROM edu_classes WHERE owner_id=? AND archived=0 ORDER BY id',
                  (identity['id'],)).fetchall()
    return render_template('language_lookup.html',**ctx(dialect=dialect, source=source,
        target=target,search=value,hits=hits,classes=classes,
        examples=[TERMS[k] for k in ('eat','drink_tea','tea_leaf','train','house','hakka','radish','homework','pencil')],progress=get_progress(identity)))

@bp.get('/cards')
def cards():
    identity=load_user()
    dialect,theme=options()
    progress=get_progress(identity)
    items=[t for t in TERMS.values() if not theme or t['theme']==theme]
    return render_template('language_cards.html',**ctx(dialect=dialect,theme=theme,
        items=items,progress=progress,mine=False))

@bp.get('/mine')
def mine():
    identity=require_role('student')
    dialect,theme=options()
    progress=get_progress(identity)
    items=[t for t in TERMS.values() if (not theme or t['theme']==theme) and
           (t['id'],dialect) in progress]
    return render_template('language_cards.html',**ctx(dialect=dialect,theme=theme,items=items,
        progress=progress,mine=True))

@bp.post('/cards/<term_id>')
def save(term_id):
    identity=require_role('student')
    dialect=request.form.get('dialect','')
    action=request.form.get('action','')
    theme=request.form.get('theme','')
    target=request.form.get('view','cards')
    if term_id not in TERMS or dialect not in DIALECTS or action not in ('save','unsave','known','review','clear') or theme not in ('',*THEMES) or target not in ('cards','mine'):
        abort(400)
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
    return redirect(url_for('language.'+target,dialect=dialect,theme=theme)+'#word-'+term_id)

@bp.get('/quiz')
def quiz():
    dialect,theme=options()
    items=[t for t in TERMS.values() if not theme or t['theme']==theme]
    # One question per signed session token, options from distinct Mandarin meanings.
    term=secrets.choice(items)
    wrong=[t for t in TERMS.values() if t['id']!=term['id']]
    choices=[term,*secrets.SystemRandom().sample(wrong,3)]
    secrets.SystemRandom().shuffle(choices)
    token=secrets.token_hex(16)
    session['language_question']={'token':token,'term':term['id'],'dialect':dialect,'theme':theme,
                                 'choices':[t['id'] for t in choices]}
    return render_template('language_quiz.html',**ctx(term=term,dialect=dialect,theme=theme,
        choices=choices,token=token,result=None))

@bp.post('/quiz')
def answer():
    from hmac import compare_digest
    question=session.get('language_question') or {}
    token=request.form.get('token','')
    choice=request.form.get('choice','')
    if (not isinstance(question,dict) or not token.isascii() or not compare_digest(question.get('token',''),token)
            or choice not in question.get('choices',[])):
        flash('這道題目已作答或失效，請重新開始。')
        return redirect(url_for('language.quiz'))
    session.pop('language_question',None)
    term=TERMS[question['term']]
    dialect,theme=question['dialect'],question['theme']
    correct=choice==term['id']
    identity=load_user()
    if identity and identity['role']=='student':
        q("""INSERT INTO edu_language_cards(student_id,term_id,dialect,attempts,correct_count)
          VALUES(?,?,?,1,?) ON CONFLICT(student_id,term_id,dialect) DO UPDATE SET
          attempts=edu_language_cards.attempts+1,
          correct_count=edu_language_cards.correct_count+excluded.correct_count,
          updated=CURRENT_TIMESTAMP""",(identity['id'],term['id'],dialect,int(correct)))
        db().commit()
    return render_template('language_quiz.html',**ctx(term=term,dialect=dialect,theme=theme,
        result=correct,selected=TERMS[choice]))
