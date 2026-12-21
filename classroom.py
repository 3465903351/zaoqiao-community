"""V3.2 classroom, assignment, submission and red-flower workflows.

All mutations are POST requests with the app's global CSRF protection.
Class ownership, active membership and object relationships are checked
server-side. A class row lock (or SQLite write transaction) serializes
mutations, and DB uniqueness independently prevents duplicate task rewards.
"""
from datetime import date
import re
import secrets
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from accounts import load_user, consume_limit
from database import db, q, ensure_schema
from moderation import matches

bp = Blueprint('classroom', __name__, url_prefix='/classroom')
RESOURCE_LINKS = {
    'culture': ('認識造橋', '/info/culture'),
    'hakka': ('日日學客', '/info/hakka'),
    'library': ('數位圖書館', '/info/library'),
    'creative': ('創作工作坊', '/info/creative'),
    'games': ('文化遊樂園', '/info/games'),
    'game:tea': ('遊戲：酸柑茶小師傅', '/games/tea'),
    'game:charcoal': ('遊戲：木炭窯小職人', '/games/charcoal'),
    'game:cooking': ('遊戲：我是小廚神', '/games/cooking'),
    'game:hakka': ('遊戲：客語配對王', '/games/hakka'),
    'walk': ('地方走讀（全景預留）', '/info/walk'),
}
def resource_links():
    result = dict(RESOURCE_LINKS)
    for book in q('SELECT id,title FROM edu_books WHERE active=1 ORDER BY id').fetchall():
        result[f"book:{book['id']}"] = ('閱讀：'+book['title'], url_for('library.detail',book_id=book['id']))
    return result

REASONS = ('認真參與', '努力練習', '樂於合作', '主動探索', '持續進步')
MEMBER_LABELS = {'active': '在班', 'left': '已退出', 'removed': '已移除'}
SUBMISSION_LABELS = {'pending': '待教師審核', 'returned': '請重新繳交', 'approved': '已完成'}


def require_role(*roles):
    identity = load_user()
    if not identity:
        abort(403)
    if identity['role'] not in roles:
        abort(403)
    ensure_schema()
    return identity


def write_start():
    if not current_app.config['DATABASE_URL'] and not db().in_transaction:
        q('BEGIN IMMEDIATE')


def lock_suffix(mutate):
    return ' FOR UPDATE' if mutate and current_app.config['DATABASE_URL'] else ''


def owner_class(identity, class_id, mutate=False):
    if mutate:
        write_start()
    row = q('SELECT * FROM edu_classes WHERE id=? AND owner_id=?' + lock_suffix(mutate),
            (class_id, identity['id'])).fetchone()
    if not row:
        abort(404)
    return row


def member_class(identity, class_id, mutate=False):
    if mutate:
        write_start()
    # Lock the class before checking membership to serialize leave/removal/
    # submission against a concurrent teacher or student action.
    row = q('SELECT * FROM edu_classes WHERE id=?' + lock_suffix(mutate), (class_id,)).fetchone()
    if not row:
        abort(404)
    member = q("SELECT state FROM edu_members WHERE class_id=? AND student_id=? AND state='active'",
               (class_id, identity['id'])).fetchone()
    if not member:
        abort(404)
    return row


def active_class(row):
    if row['archived']:
        abort(403)


def result(endpoint, message, **kwargs):
    db().rollback()
    flash(message)
    return redirect(url_for(endpoint, **kwargs))


def done(endpoint, message, **kwargs):
    db().commit()
    flash(message)
    return redirect(url_for(endpoint, **kwargs))


def text_field(name, maxlen, required=True):
    value = request.form.get(name, '').strip()
    if (required and not value) or len(value) > maxlen:
        raise ValueError(f'請確認文字欄位，最多 {maxlen} 個字元。')
    if any(ord(c) < 32 and c not in '\n\t\r' for c in value):
        raise ValueError('文字包含無法接受的控制字元。')
    words = [r['word'] for r in q('SELECT word FROM moderation_words').fetchall()]
    if matches(value, words) or re.search(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', value):
        raise ValueError('內容含敏感詞或疑似聯絡資料。請勿填寫真實個人資訊，再重新送出。')
    return value


def int_field(name, low, high):
    value = request.form.get(name, '')
    if not value.isascii() or not value.isdigit() or len(value) > 9:
        raise ValueError('請輸入有效的數值。')
    n = int(value)
    if not low <= n <= high:
        raise ValueError(f'數值須介於 {low} 至 {high}。')
    return n


def make_code():
    return ''.join(secrets.choice('23456789ABCDEFGHJKLMNPQRSTUVWXYZ') for _ in range(10))


def flower_total(student_id, class_id=None):
    sql = 'SELECT COALESCE(SUM(amount),0) AS n FROM edu_flowers WHERE student_id=? AND revoked=0'
    args = (student_id,)
    if class_id is not None:
        sql += ' AND class_id=?'
        args += (class_id,)
    return q(sql, args).fetchone()['n']


@bp.get('/')
def dashboard():
    identity = load_user()
    if not identity:
        return redirect(url_for('login'))
    require_role('student', 'teacher')
    if identity['role'] == 'teacher':
        classes = q("""SELECT c.*,
            (SELECT COUNT(*) FROM edu_members m WHERE m.class_id=c.id AND m.state='active') AS members,
            (SELECT COUNT(*) FROM edu_submissions s JOIN edu_members m ON m.class_id=s.class_id AND m.student_id=s.student_id
               JOIN education_accounts a ON a.id=s.student_id
               WHERE s.class_id=c.id AND s.status='pending' AND m.state='active' AND a.status='active') AS pending
            FROM edu_classes c WHERE c.owner_id=? ORDER BY c.archived,c.id DESC""", (identity['id'],)).fetchall()
        return render_template('classroom_teacher.html', classes=classes)
    classes = q("""SELECT c.id,c.name,c.description,c.archived,a.username AS teacher,
            (SELECT COALESCE(SUM(f.amount),0) FROM edu_flowers f WHERE f.class_id=c.id AND f.student_id=m.student_id AND f.revoked=0) AS flowers
            FROM edu_members m JOIN edu_classes c ON c.id=m.class_id
            JOIN education_accounts a ON a.id=c.owner_id
            WHERE m.student_id=? AND m.state='active' ORDER BY c.archived,c.id DESC""", (identity['id'],)).fetchall()
    history = q("""SELECT f.kind,f.amount,f.reason,f.revoked,f.created,c.name AS class_name
                  FROM edu_flowers f JOIN edu_classes c ON c.id=f.class_id
                  WHERE f.student_id=? ORDER BY f.id DESC LIMIT 50""", (identity['id'],)).fetchall()
    return render_template('classroom_student.html', classes=classes, total=flower_total(identity['id']), history=history)


@bp.post('/teacher/create')
def create_class():
    identity = require_role('teacher')
    write_start()
    try:
        name = text_field('name', 60)
        description = text_field('description', 500, False)
    except ValueError as e:
        return result('classroom.dashboard', str(e))
    # Lock the owner row for the per-teacher classroom cap in PostgreSQL.
    q('SELECT id FROM education_accounts WHERE id=?' + lock_suffix(True), (identity['id'],)).fetchone()
    if q('SELECT COUNT(*) AS n FROM edu_classes WHERE owner_id=?', (identity['id'],)).fetchone()['n'] >= 30:
        return result('classroom.dashboard', '課程試用上限為每位教師 30 個班級。')
    for _ in range(6):
        row = q("""INSERT INTO edu_classes(owner_id,name,description,invite_code)
                 VALUES(?,?,?,?) ON CONFLICT(invite_code) DO NOTHING RETURNING id""",
                (identity['id'], name, description, make_code())).fetchone()
        if row:
            return done('classroom.teacher_class', '已建立班級，請將邀請碼私下提供給學生。', class_id=row['id'])
    return result('classroom.dashboard', '暫時無法產生邀請碼，請再試一次。')


@bp.post('/student/join')
def join_class():
    identity = require_role('student')
    allowed, retry = consume_limit('class-join', str(identity['id']))
    if not allowed:
        return render_template('error.html', code=429, title='操作次數太多',
            message='請稍後再嘗試輸入邀請碼。'), 429, {'Retry-After': str(retry)}
    code = request.form.get('invite_code', '').strip().upper()
    if not re.fullmatch(r'[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{10}', code):
        return result('classroom.dashboard', '邀請碼不正確或已停止加入。')
    write_start()
    row = q('SELECT * FROM edu_classes WHERE invite_code=?' + lock_suffix(True), (code,)).fetchone()
    if not row or row['archived'] or not row['join_open']:
        return result('classroom.dashboard', '邀請碼不正確或已停止加入。')
    teacher = q("SELECT id FROM education_accounts WHERE id=? AND role='teacher' AND status='active'", (row['owner_id'],)).fetchone()
    if not teacher:
        return result('classroom.dashboard', '邀請碼不正確或已停止加入。')
    member = q('SELECT state FROM edu_members WHERE class_id=? AND student_id=?', (row['id'], identity['id'])).fetchone()
    if member and member['state'] == 'active':
        return result('classroom.student_class', '你已加入此班級。', class_id=row['id'])
    if member and member['state'] == 'removed':
        return result('classroom.dashboard', '請聯絡班級教師協助恢復成員資格。')
    if q("SELECT COUNT(*) AS n FROM edu_members WHERE class_id=? AND state='active'", (row['id'],)).fetchone()['n'] >= 100:
        return result('classroom.dashboard', '此班級已達試用人數上限。')
    if member:
        q("UPDATE edu_members SET state='active' WHERE class_id=? AND student_id=? AND state='left'", (row['id'], identity['id']))
    else:
        q("INSERT INTO edu_members(class_id,student_id,state) VALUES(?,?,'active')", (row['id'], identity['id']))
    return done('classroom.student_class', '已加入班級。', class_id=row['id'])


@bp.get('/teacher/<int:class_id>')
def teacher_class(class_id):
    identity = require_role('teacher')
    classroom = owner_class(identity, class_id)
    members = q("""SELECT m.student_id,m.state,a.username,a.status AS account_status,
        (SELECT COALESCE(SUM(f.amount),0) FROM edu_flowers f WHERE f.class_id=m.class_id AND f.student_id=m.student_id AND f.revoked=0) AS flowers
        FROM edu_members m JOIN education_accounts a ON a.id=m.student_id
        WHERE m.class_id=? ORDER BY CASE WHEN m.state='active' THEN 0 ELSE 1 END,a.username""", (class_id,)).fetchall()
    tasks = q("""SELECT t.*,
        (SELECT COUNT(*) FROM edu_submissions s JOIN edu_members m ON m.class_id=s.class_id AND m.student_id=s.student_id
            JOIN education_accounts a ON a.id=s.student_id
            WHERE s.task_id=t.id AND s.status='pending' AND m.state='active' AND a.status='active') AS pending,
        (SELECT COUNT(*) FROM edu_submissions s WHERE s.task_id=t.id AND s.status='approved') AS completed
        FROM edu_tasks t WHERE t.class_id=? ORDER BY t.id DESC""", (class_id,)).fetchall()
    manual = q("""SELECT f.id,f.amount,f.reason,f.revoked,f.created,a.username
          FROM edu_flowers f JOIN education_accounts a ON a.id=f.student_id
          WHERE f.class_id=? AND f.kind='manual' ORDER BY f.id DESC LIMIT 30""", (class_id,)).fetchall()
    return render_template('classroom_manage.html', classroom=classroom, members=members, tasks=tasks, manual=manual,
        active_count=sum(m['state']=='active' for m in members), member_labels=MEMBER_LABELS,
        resources=resource_links(), selected_book=request.args.get("book_id",type=int), reasons=REASONS, manual_keys={m['student_id']: secrets.token_hex(24) for m in members})


@bp.post('/teacher/<int:class_id>/settings')
def class_settings(class_id):
    identity = require_role('teacher')
    classroom = owner_class(identity, class_id, True)
    action = request.form.get('action', '')
    if action == 'restore':
        q('UPDATE edu_classes SET archived=0,join_open=0 WHERE id=?', (class_id,))
        return done('classroom.teacher_class', '班級已恢復；加入功能仍關閉，可手動開啟。', class_id=class_id)
    active_class(classroom)
    if action == 'rename':
        try:
            name = text_field('name', 60)
            description = text_field('description', 500, False)
        except ValueError as e:
            return result('classroom.teacher_class', str(e), class_id=class_id)
        q('UPDATE edu_classes SET name=?,description=? WHERE id=?', (name, description, class_id))
    elif action == 'rotate':
        # Generate a distinct code; if a collision occurs, rollback to the
        # previous invite code instead of leaving the transaction failed.
        code = make_code()
        while code == classroom['invite_code'] or q('SELECT id FROM edu_classes WHERE invite_code=?', (code,)).fetchone():
            code = make_code()
        # A 10-character random code makes concurrent collisions negligible;
        # the UNIQUE constraint still rejects them atomically.
        q('UPDATE edu_classes SET invite_code=? WHERE id=?', (code, class_id))
    elif action in ('open_join', 'close_join'):
        q('UPDATE edu_classes SET join_open=? WHERE id=?', (1 if action=='open_join' else 0, class_id))
    elif action == 'archive':
        q('UPDATE edu_classes SET archived=1,join_open=0 WHERE id=?', (class_id,))
    else:
        abort(400)
    return done('classroom.teacher_class', '班級設定已更新。', class_id=class_id)


@bp.post('/teacher/<int:class_id>/member/<int:student_id>')
def manage_member(class_id, student_id):
    identity = require_role('teacher')
    classroom = owner_class(identity, class_id, True)
    active_class(classroom)
    action = request.form.get('action', '')
    if action == 'remove':
        updated = q("UPDATE edu_members SET state='removed' WHERE class_id=? AND student_id=? AND state='active' RETURNING student_id", (class_id,student_id)).fetchone()
    elif action == 'restore':
        if q("SELECT COUNT(*) AS n FROM edu_members WHERE class_id=? AND state='active'", (class_id,)).fetchone()['n'] >= 100:
            return result('classroom.teacher_class', '班級已達人數上限。', class_id=class_id)
        updated = q("""UPDATE edu_members SET state='active' WHERE class_id=? AND student_id=? AND state='removed'
                       AND EXISTS(SELECT 1 FROM education_accounts a WHERE a.id=edu_members.student_id AND a.role='student' AND a.status='active')
                       RETURNING student_id""", (class_id,student_id)).fetchone()
    else:
        abort(400)
    if not updated:
        return result('classroom.teacher_class', '目前無法變更這個成員。', class_id=class_id)
    return done('classroom.teacher_class', '成員狀態已更新，既有學習紀錄保留。', class_id=class_id)


@bp.post('/teacher/<int:class_id>/tasks')
def create_task(class_id):
    identity = require_role('teacher')
    classroom = owner_class(identity, class_id, True)
    active_class(classroom)
    try:
        title = text_field('title',80)
        instructions = text_field('instructions',1500)
        amount = int_field('flower_value',1,5)
        resource = request.form.get('resource_key','')
        if resource not in ('', *resource_links()):
            raise ValueError('請選擇有效的教材主題。')
        due = request.form.get('due_on','').strip()
        if due and (len(due)!=10 or date.fromisoformat(due).isoformat()!=due):
            raise ValueError('請輸入有效的截止日期。')
    except ValueError as e:
        return result('classroom.teacher_class', str(e), class_id=class_id)
    if q('SELECT COUNT(*) AS n FROM edu_tasks WHERE class_id=?', (class_id,)).fetchone()['n'] >= 100:
        return result('classroom.teacher_class','試用上限為每班 100 個任務。',class_id=class_id)
    q("""INSERT INTO edu_tasks(class_id,title,instructions,resource_key,due_on,flower_value)
         VALUES(?,?,?,?,?,?)""", (class_id,title,instructions,resource,due or None,amount))
    return done('classroom.teacher_class','任務已發布給班級學生。',class_id=class_id)


def task_in_class(class_id, task_id):
    task = q('SELECT * FROM edu_tasks WHERE id=? AND class_id=?', (task_id,class_id)).fetchone()
    if not task:
        abort(404)
    return task


@bp.post('/teacher/<int:class_id>/tasks/<int:task_id>/state')
def task_state(class_id,task_id):
    identity = require_role('teacher')
    classroom = owner_class(identity,class_id,True)
    active_class(classroom)
    task_in_class(class_id,task_id)
    action = request.form.get('action','')
    if action not in ('close','open'):
        abort(400)
    q('UPDATE edu_tasks SET is_open=? WHERE class_id=? AND id=?', (1 if action=='open' else 0,class_id,task_id))
    return done('classroom.review_task','任務繳交狀態已更新。',class_id=class_id,task_id=task_id)


@bp.get('/teacher/<int:class_id>/tasks/<int:task_id>')
def review_task(class_id,task_id):
    identity = require_role('teacher')
    classroom = owner_class(identity,class_id)
    task = task_in_class(class_id,task_id)
    rows = q("""SELECT s.*,a.username,a.status AS account_status,m.state AS member_state,
        x.submission_id AS creative_id,x.consent AS creative_consent,x.featured AS creative_featured
        FROM edu_submissions s JOIN education_accounts a ON a.id=s.student_id
        JOIN edu_members m ON m.class_id=s.class_id AND m.student_id=s.student_id
        LEFT JOIN edu_creative_submissions x ON x.submission_id=s.id
        WHERE s.class_id=? AND s.task_id=?
        ORDER BY CASE WHEN s.status='pending' THEN 0 WHEN s.status='returned' THEN 1 ELSE 2 END,s.id DESC""", (class_id,task_id)).fetchall()
    return render_template('classroom_review.html',classroom=classroom,task=task,submissions=rows,
        submission_labels=SUBMISSION_LABELS,member_labels=MEMBER_LABELS,resources=resource_links())


@bp.post('/teacher/<int:class_id>/tasks/<int:task_id>/review/<int:submission_id>')
def review_submission(class_id,task_id,submission_id):
    identity = require_role('teacher')
    classroom = owner_class(identity,class_id,True)
    active_class(classroom)
    task = task_in_class(class_id,task_id)
    action = request.form.get('action','')
    if action not in ('approve','return'):
        abort(400)
    try:
        feedback = text_field('feedback',500,action=='return')
    except ValueError as e:
        return result('classroom.review_task',str(e),class_id=class_id,task_id=task_id)
    # A teacher cannot act on a pending entry outside their own class, and
    # an already approved submission cannot be rewarded a second time.
    updated = q("""UPDATE edu_submissions SET status=?,feedback=?,reviewed=CURRENT_TIMESTAMP
        WHERE id=? AND class_id=? AND task_id=? AND status='pending'
        AND EXISTS(SELECT 1 FROM edu_members m JOIN education_accounts a ON a.id=m.student_id
             WHERE m.class_id=edu_submissions.class_id AND m.student_id=edu_submissions.student_id
             AND m.state='active' AND a.status='active')
        RETURNING id,student_id""", ('approved' if action=='approve' else 'returned',feedback,submission_id,class_id,task_id)).fetchone()
    if not updated:
        return result('classroom.review_task','此繳交已處理、不屬於本任務或成員已不在班。',class_id=class_id,task_id=task_id)
    if action=='approve':
        reward = q("""INSERT INTO edu_flowers(class_id,student_id,submission_id,kind,amount,reason)
            VALUES(?,?,?,'task',?,?) ON CONFLICT(submission_id) DO NOTHING RETURNING id""",
            (class_id,updated['student_id'],updated['id'],task['flower_value'],task['title'])).fetchone()
        if not reward:
            return result('classroom.review_task','此任務已有獎勵紀錄，未重複發放。',class_id=class_id,task_id=task_id)
    return done('classroom.review_task','審核完成，已發放小紅花。' if action=='approve' else '已退回並留下回饋。',class_id=class_id,task_id=task_id)


@bp.post('/teacher/<int:class_id>/flowers/<int:student_id>')
def grant_flower(class_id,student_id):
    identity = require_role('teacher')
    classroom = owner_class(identity,class_id,True)
    active_class(classroom)
    member = q("""SELECT m.student_id FROM edu_members m JOIN education_accounts a ON a.id=m.student_id
        WHERE m.class_id=? AND m.student_id=? AND m.state='active' AND a.role='student' AND a.status='active'""", (class_id,student_id)).fetchone()
    if not member:
        abort(404)
    try:
        amount = int_field('amount',1,5)
        reason = request.form.get('reason','')
        key = request.form.get('request_key','')
        if reason not in REASONS or not re.fullmatch(r'[0-9a-f]{48}',key):
            raise ValueError('請重新整理頁面並選擇鼓勵原因。')
    except ValueError as e:
        return result('classroom.teacher_class',str(e),class_id=class_id)
    reward = q("""INSERT INTO edu_flowers(class_id,student_id,kind,amount,reason,request_key)
        VALUES(?,?,'manual',?,?,?) ON CONFLICT(request_key) DO NOTHING RETURNING id""",
        (class_id,student_id,amount,reason,key)).fetchone()
    if not reward:
        return result('classroom.teacher_class','本次鼓勵已送出，未重複發放。',class_id=class_id)
    return done('classroom.teacher_class','已發放鼓勵小紅花。',class_id=class_id)


@bp.post('/teacher/<int:class_id>/flowers/revoke/<int:reward_id>')
def revoke_flower(class_id,reward_id):
    identity = require_role('teacher')
    classroom = owner_class(identity,class_id,True)
    active_class(classroom)
    if request.form.get('confirm')!='yes':
        abort(400)
    row = q("""UPDATE edu_flowers SET revoked=1 WHERE id=? AND class_id=? AND kind='manual' AND revoked=0 RETURNING id""",
            (reward_id,class_id)).fetchone()
    if not row:
        return result('classroom.teacher_class','獎勵已撤回或不允許撤回。',class_id=class_id)
    return done('classroom.teacher_class','已撤回誤發的手動鼓勵；保留紀錄。',class_id=class_id)


@bp.get('/student/<int:class_id>')
def student_class(class_id):
    identity = require_role('student')
    classroom = member_class(identity,class_id)
    tasks = q("""SELECT t.*,s.status,s.body,s.feedback,s.submitted
        FROM edu_tasks t LEFT JOIN edu_submissions s ON s.task_id=t.id AND s.class_id=t.class_id AND s.student_id=?
        WHERE t.class_id=? ORDER BY t.id DESC""", (identity['id'],class_id)).fetchall()
    return render_template('classroom_learn.html',classroom=classroom,tasks=tasks,flowers=flower_total(identity['id'],class_id),
        resources=resource_links(),submission_labels=SUBMISSION_LABELS)


@bp.post('/student/<int:class_id>/tasks/<int:task_id>/submit')
def submit_task(class_id,task_id):
    identity = require_role('student')
    classroom = member_class(identity,class_id,True)
    active_class(classroom)
    task = task_in_class(class_id,task_id)
    if not task['is_open']:
        return result('classroom.student_class','此任務已停止繳交。',class_id=class_id)
    if task['resource_key']=='creative':
        db().rollback()
        return redirect(url_for('creative.choose',class_id=class_id,task_id=task_id))
    try:
        body = text_field('body',1500)
    except ValueError as e:
        return result('classroom.student_class',str(e),class_id=class_id)
    # Students cannot set a status, change a reward value, submit for another
    # member, or overwrite pending/approved submissions.
    row = q("""INSERT INTO edu_submissions(class_id,task_id,student_id,body,status)
        VALUES(?,?,?,?,'pending')
        ON CONFLICT(task_id,student_id) DO UPDATE SET body=excluded.body,status='pending',feedback='',
        submitted=CURRENT_TIMESTAMP,reviewed=NULL WHERE edu_submissions.status='returned'
        RETURNING id""", (class_id,task_id,identity['id'],body)).fetchone()
    if not row:
        return result('classroom.student_class','你已繳交任務，請等待教師審核。',class_id=class_id)
    return done('classroom.student_class','已繳交，等待教師審核，不會立即發放小紅花。',class_id=class_id)


@bp.post('/student/<int:class_id>/leave')
def leave_class(class_id):
    identity = require_role('student')
    member_class(identity,class_id,True)
    if request.form.get('confirm')!='yes':
        abort(400)
    q("UPDATE edu_members SET state='left' WHERE class_id=? AND student_id=? AND state='active'", (class_id,identity['id']))
    return done('classroom.dashboard','已退出班級。已獲得的小紅花仍保留；可透過有效邀請碼重新加入。')
