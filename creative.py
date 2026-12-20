"""V3.5 creative studio. Authenticated drafts, immutable submitted copies,
existing classroom feedback/reward workflow, optional consented class gallery.
"""
import re
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for, Response
from accounts import load_user
from classroom import (require_role, write_start, lock_suffix, member_class, owner_class,
                       active_class, task_in_class, text_field, result, done)
from database import q, db, ensure_schema
from moderation import matches
from language_data import DIALECTS, TERMS

bp = Blueprint('creative', __name__, url_prefix='/creative')
KINDS = {'story':'客語故事','song':'客語歌謠'}
TOPICS = {
    'station': ('造橋車站','在車站遇見一位旅人','寫出人物、搭車經過，以及一件印象深刻的事情。'),
    'tea': ('酸柑茶','家人教我認識酸柑茶','找出製茶文化中的氣味、動作和家人的記憶。'),
    'charcoal': ('木炭窯','探訪昔日炭窯','想像與職人對話的故事；描述工作、土地與傳承。'),
    'food': ('客家美食','一起準備家鄉的菜包','寫下食材、團聚的一刻和你想對家人說的話。'),
    'school': ('校園生活','我的一天','從課堂、同學及下課後的生活尋找創作素材。'),
    'free': ('自由創作','我想說的家鄉故事','自訂符合課堂主題的內容。'),
}
LIMITS = {'title':60, 'zh_text':500, 'hak_text':700, 'notes':120}
# Extra guard for content shared with other students; not a general PII detector.
PRIVATE_PATTERN = re.compile(r'https?://|www\.|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?<!\d)09(?:[\s-]?\d){8}(?!\d)|(?<!\d)0[2-8](?:[\s-]?\d){7,8}(?!\d)',re.I)

def context(**kw):
    return dict(kinds=KINDS,topics=TOPICS,dialects=DIALECTS,limits=LIMITS,**kw)

def safe_text(value, words):
    return not (PRIVATE_PATTERN.search(value) or matches(value, words)
                or any(ord(c)<32 and c not in '\n\r\t' for c in value))

def current_words():
    return [r['word'] for r in q('SELECT word FROM moderation_words').fetchall()]

def fields():
    data={name:text_field(name,maxlen,required=name=='title') for name,maxlen in LIMITS.items()}
    for label,choices in [('kind',KINDS),('dialect',DIALECTS),('topic',TOPICS)]:
        value=request.form.get(label,'')
        if value not in choices:
            raise ValueError('請選擇有效的作品類型、主題及客語腔調。')
        data[label]=value
    if any(PRIVATE_PATTERN.search(v) for k,v in data.items() if k in LIMITS):
        raise ValueError('請勿在作品中放入電話、電子郵件、網址或其他聯絡資訊。')
    return data

def own_draft(identity,draft_id,mutate=False):
    if mutate:
        write_start()
    work=q('SELECT * FROM edu_creative_drafts WHERE id=? AND student_id=?'+lock_suffix(mutate),
           (draft_id,identity['id'])).fetchone()
    if not work:
        abort(404)
    return work

def eligible_tasks(identity):
    return q("""SELECT t.id,t.class_id,t.title,t.instructions,t.flower_value,c.name AS class_name,s.status
        FROM edu_tasks t JOIN edu_classes c ON c.id=t.class_id
        JOIN edu_members m ON m.class_id=c.id
        LEFT JOIN edu_submissions s ON s.task_id=t.id AND s.student_id=m.student_id
        WHERE m.student_id=? AND m.state='active' AND c.archived=0 AND t.is_open=1
          AND t.resource_key='creative' AND (s.status IS NULL OR s.status='returned')
        ORDER BY t.id DESC""",(identity['id'],)).fetchall()

def snapshot_body(work):
    # Old V3.4 classroom reviewer can read the submitted copy as plain text.
    return (f"【{KINDS[work['kind']]}】{work['title']}\n"
            f"主題：{TOPICS[work['topic']][0]}｜腔調：{DIALECTS[work['dialect']]}\n\n"
            f"客語作品：\n{work['hak_text']}\n\n"
            f"華語對照：\n{work['zh_text'] or '（未填）'}\n\n"
            f"創作說明：\n{work['notes'] or '（未填）'}")

def valid_snapshot(work):
    if not work['hak_text'].strip():
        raise ValueError('請先完成客語作品內容；還沒完成可以先儲存私人草稿。')
    body=snapshot_body(work)
    if len(body)>1500 or not safe_text(body,current_words()):
        raise ValueError('作品含敏感詞、疑似聯絡資料或超過繳交上限，請修改草稿後再送出。')
    return body

@bp.get('/')
def studio():
    ensure_schema()
    identity=load_user()
    works=[]; tasks=[]; classes=[]; submitted=[]
    if identity and identity['role']=='student':
        works=q('SELECT * FROM edu_creative_drafts WHERE student_id=? ORDER BY updated DESC,id DESC',
                (identity['id'],)).fetchall()
        tasks=eligible_tasks(identity)
        classes=q("""SELECT c.id,c.name FROM edu_classes c JOIN edu_members m ON m.class_id=c.id
                WHERE m.student_id=? AND m.state='active' AND c.archived=0 ORDER BY c.id DESC""",
                (identity['id'],)).fetchall()
        # Student may withdraw consent even if they have left their former class.
        submitted=q("""SELECT x.*,s.status,s.feedback,t.title AS task_title,c.name AS class_name
                FROM edu_creative_submissions x JOIN edu_submissions s ON s.id=x.submission_id
                JOIN edu_tasks t ON t.id=s.task_id JOIN edu_classes c ON c.id=s.class_id
                WHERE s.student_id=? ORDER BY s.submitted DESC,s.id DESC""",(identity['id'],)).fetchall()
    elif identity and identity['role']=='teacher':
        classes=q('SELECT id,name FROM edu_classes WHERE owner_id=? AND archived=0 ORDER BY id DESC',
                  (identity['id'],)).fetchall()
    return render_template('creative_home.html',**context(works=works,tasks=tasks,classes=classes,submitted=submitted))

@bp.route('/new',methods=['GET','POST'])
def new():
    identity=require_role('student')
    if request.method=='GET':
        kind=request.args.get('kind','story')
        topic=request.args.get('topic','free')
        if kind not in KINDS or topic not in TOPICS:
            abort(400)
        work=dict(kind=kind,topic=topic,dialect='sixian',title='',zh_text='',hak_text='',notes='')
        return render_template('creative_editor.html',**context(work=work,new=True,terms=list(TERMS.values())))
    write_start()
    try:
        data=fields()
    except ValueError as e:
        work={k:request.form.get(k,'')[:LIMITS.get(k,40)] for k in ('title','zh_text','hak_text','notes','kind','topic','dialect')}
        db().rollback()
        return render_template('creative_editor.html',**context(work=work,new=True,terms=list(TERMS.values()),error=str(e))),400
    # Serializes per-account quota checks on PostgreSQL; SQLite starts IMMEDIATE.
    q('SELECT id FROM education_accounts WHERE id=?'+lock_suffix(True),(identity['id'],)).fetchone()
    if q('SELECT COUNT(*) AS n FROM edu_creative_drafts WHERE student_id=?',(identity['id'],)).fetchone()['n']>=30:
        return result('creative.studio','每位學生最多 30 份草稿。請先刪除不需要的草稿。')
    row=q("""INSERT INTO edu_creative_drafts(student_id,title,kind,topic,dialect,zh_text,hak_text,notes)
          VALUES(?,?,?,?,?,?,?,?) RETURNING id""",
          (identity['id'],*(data[k] for k in ('title','kind','topic','dialect','zh_text','hak_text','notes')))).fetchone()
    return done('creative.edit','已儲存私人草稿。',draft_id=row['id'])

@bp.route('/draft/<int:draft_id>',methods=['GET','POST'])
def edit(draft_id):
    identity=require_role('student')
    work=own_draft(identity,draft_id,request.method=='POST')
    if request.method=='POST':
        try:
            data=fields()
        except ValueError as e:
            posted={k:request.form.get(k,'')[:LIMITS.get(k,40)] for k in ('title','zh_text','hak_text','notes','kind','topic','dialect')}
            posted['id']=draft_id
            db().rollback()
            return render_template('creative_editor.html',**context(work=posted,new=False,terms=list(TERMS.values()),error=str(e))),400
        q("""UPDATE edu_creative_drafts SET title=?,kind=?,topic=?,dialect=?,zh_text=?,hak_text=?,notes=?,
            updated=CURRENT_TIMESTAMP WHERE id=? AND student_id=?""",
          (*(data[k] for k in ('title','kind','topic','dialect','zh_text','hak_text','notes')),draft_id,identity['id']))
        return done('creative.edit','已儲存修改。班級中已繳交的副本不受影響。',draft_id=draft_id)
    return render_template('creative_editor.html',**context(work=work,new=False,terms=list(TERMS.values()),
        tasks=eligible_tasks(identity)))

@bp.post('/draft/<int:draft_id>/delete')
def delete(draft_id):
    identity=require_role('student')
    own_draft(identity,draft_id,True)
    if request.form.get('confirm')!='yes':
        abort(400)
    q('DELETE FROM edu_creative_drafts WHERE id=? AND student_id=?',(draft_id,identity['id']))
    return done('creative.studio','私人草稿已刪除；先前繳交的副本及獎勵仍保留。')

@bp.get('/draft/<int:draft_id>/export')
def export(draft_id):
    identity=require_role('student')
    work=own_draft(identity,draft_id)
    return Response(snapshot_body(work),mimetype='text/plain',headers={
        'Content-Disposition':f'attachment; filename="zaoqiao-work-{draft_id}.txt"'})

@bp.get('/class/<int:class_id>/task/<int:task_id>')
def choose(class_id,task_id):
    identity=require_role('student')
    classroom=member_class(identity,class_id)
    active_class(classroom)
    task=task_in_class(class_id,task_id)
    if task['resource_key']!='creative':
        abort(404)
    prior=q('SELECT status FROM edu_submissions WHERE task_id=? AND student_id=?',(task_id,identity['id'])).fetchone()
    if not task['is_open'] or prior and prior['status']!='returned':
        return result('classroom.student_class','此任務目前不能再繳交。',class_id=class_id)
    works=q('SELECT * FROM edu_creative_drafts WHERE student_id=? ORDER BY updated DESC,id DESC',
            (identity['id'],)).fetchall()
    return render_template('creative_submit.html',**context(classroom=classroom,task=task,works=works))

@bp.post('/class/<int:class_id>/task/<int:task_id>/submit')
def submit(class_id,task_id):
    identity=require_role('student')
    classroom=member_class(identity,class_id,True)
    active_class(classroom)
    task=task_in_class(class_id,task_id)
    if task['resource_key']!='creative':
        abort(404)
    if not task['is_open']:
        return result('classroom.student_class','此任務已停止繳交。',class_id=class_id)
    draft_id=request.form.get('draft_id','')
    if not (draft_id.isascii() and draft_id.isdigit() and 1<=len(draft_id)<=9):
        abort(400)
    work=own_draft(identity,int(draft_id),True)
    consent=request.form.get('consent','no')
    if consent not in ('yes','no'):
        abort(400)
    try:
        body=valid_snapshot(work)
    except ValueError as e:
        return result('creative.choose',str(e),class_id=class_id,task_id=task_id)
    saved=q("""INSERT INTO edu_submissions(class_id,task_id,student_id,body,status)
        VALUES(?,?,?,?,'pending')
        ON CONFLICT(task_id,student_id) DO UPDATE SET body=excluded.body,status='pending',feedback='',
        submitted=CURRENT_TIMESTAMP,reviewed=NULL WHERE edu_submissions.status='returned'
        RETURNING id""",(class_id,task_id,identity['id'],body)).fetchone()
    if not saved:
        return result('classroom.student_class','你已繳交任務，請等待教師審核。',class_id=class_id)
    q("""INSERT INTO edu_creative_submissions(submission_id,title,kind,topic,dialect,zh_text,hak_text,notes,consent,featured)
      VALUES(?,?,?,?,?,?,?,?,?,0) ON CONFLICT(submission_id) DO UPDATE SET
      title=excluded.title,kind=excluded.kind,topic=excluded.topic,dialect=excluded.dialect,
      zh_text=excluded.zh_text,hak_text=excluded.hak_text,notes=excluded.notes,consent=excluded.consent,featured=0""",
      (saved['id'],*(work[k] for k in ('title','kind','topic','dialect','zh_text','hak_text','notes')),int(consent=='yes')))
    return done('classroom.student_class','作品已繳交。老師核准後才會發放小紅花。',class_id=class_id)

@bp.get('/gallery/<int:class_id>')
def gallery(class_id):
    identity=require_role('student','teacher')
    classroom=(owner_class if identity['role']=='teacher' else member_class)(identity,class_id)
    active_class(classroom)
    words=current_words()
    page=request.args.get('page',1,type=int)
    if not 1<=page<=500:
        abort(400)
    items=q("""SELECT x.*,s.body AS submitted_body FROM edu_creative_submissions x
        JOIN edu_submissions s ON s.id=x.submission_id JOIN edu_tasks t ON t.id=s.task_id
        JOIN edu_members m ON m.class_id=s.class_id AND m.student_id=s.student_id
        JOIN education_accounts a ON a.id=s.student_id
        WHERE s.class_id=? AND s.status='approved' AND t.resource_key='creative'
          AND m.state='active' AND a.status='active' AND x.consent=1 AND x.featured=1
        ORDER BY s.reviewed DESC,s.id DESC LIMIT 25 OFFSET ?""",(class_id,(page-1)*24)).fetchall()
    has_next=len(items)>24
    items=items[:24]
    items=[w for w in items if snapshot_body(w)==w['submitted_body'] and
           all(safe_text(w[k],words) for k in ('title','hak_text','zh_text'))]
    # Never reveal other student IDs/usernames, their feedback or notes in the gallery.
    return render_template('creative_gallery.html',**context(classroom=classroom,items=items,page=page,has_next=has_next))

@bp.post('/gallery/<int:class_id>/task/<int:task_id>/<int:submission_id>')
def feature(class_id,task_id,submission_id):
    identity=require_role('teacher')
    classroom=owner_class(identity,class_id,True)
    task=task_in_class(class_id,task_id)
    if task['resource_key']!='creative':
        abort(404)
    action=request.form.get('action','')
    if action not in ('feature','hide'):
        abort(400)
    row=q("""SELECT x.*,s.status,s.body AS submitted_body,a.status AS account_status,m.state AS member_state
         FROM edu_creative_submissions x JOIN edu_submissions s ON s.id=x.submission_id
         JOIN education_accounts a ON a.id=s.student_id
         JOIN edu_members m ON m.class_id=s.class_id AND m.student_id=s.student_id
         WHERE s.id=? AND s.class_id=? AND s.task_id=?""",(submission_id,class_id,task_id)).fetchone()
    if not row:
        abort(404)
    if action=='feature':
        active_class(classroom)
        words=current_words()
        if (row['status']!='approved' or not row['consent'] or row['account_status']!='active'
                or row['member_state']!='active' or snapshot_body(row)!=row['submitted_body']
                or not all(safe_text(row[k],words) for k in ('title','hak_text','zh_text'))):
            return result('classroom.review_task','只能展出學生同意、已核准且符合內容規範的作品。',class_id=class_id,task_id=task_id)
        changed=q('UPDATE edu_creative_submissions SET featured=1 WHERE submission_id=? AND consent=1 RETURNING submission_id',
                  (submission_id,)).fetchone()
        if not changed:
            return result('classroom.review_task','學生已撤回展示同意。',class_id=class_id,task_id=task_id)
    else:
        q('UPDATE edu_creative_submissions SET featured=0 WHERE submission_id=?',(submission_id,))
    return done('classroom.review_task','已加入班級作品展。' if action=='feature' else '已從班級作品展撤下。',
                class_id=class_id,task_id=task_id)

@bp.post('/submission/<int:submission_id>/consent')
def consent(submission_id):
    identity=require_role('student')
    action=request.form.get('action','')
    if action not in ('allow','withdraw'):
        abort(400)
    write_start()
    # Owner may withdraw at any point, even when the class is archived or they left.
    updated=q("""UPDATE edu_creative_submissions SET consent=?,featured=0
        WHERE submission_id=? AND EXISTS(SELECT 1 FROM edu_submissions s
            WHERE s.id=edu_creative_submissions.submission_id AND s.student_id=?)
        RETURNING submission_id""",(int(action=='allow'),submission_id,identity['id'])).fetchone()
    if not updated:
        abort(404)
    return done('creative.studio','已更改展示同意；展出須由教師再確認。' if action=='allow' else '已撤回展示同意並立即撤下作品。')
