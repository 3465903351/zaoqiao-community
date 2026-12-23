"""走近造橋 V3.8.3 — protected owner and delegated administrators."""
import os
import secrets
from datetime import timedelta

from flask import (
    Flask, abort, flash, redirect, render_template, request, session, url_for,
)
from werkzeug.security import generate_password_hash

from database import db, q, configure_db, ensure_schema, init_admin_schema
from accounts import (
    ROLE_LABELS, STATUS_LABELS, SESSION_SECONDS, admin_id, is_admin, load_user,
    normalize_username, valid_username, valid_password, verify_password,
    education_material, start_session, end_session, revoke_subject, consume_limit,
    create_account, change_status, is_super_admin, active_admin_account,
    admin_education_material, change_admin_grant, lock_education_account, has_admin_grant,
)
from content import CULTURE, MODULES, NAV, POLICIES, ROLES
from moderation import matches, normalize
from classroom import bp as classroom_bp
from library import bp as library_bp, catalogue as library_catalogue
from language import bp as language_bp, catalogue as language_catalogue
from creative import bp as creative_bp, studio as creative_studio
from music import bp as music_bp
from games import bp as games_bp, catalogue as games_catalogue


def violations(value):
    words = q('SELECT word FROM moderation_words ORDER BY word').fetchall()
    return matches(value, [r['word'] for r in words])


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
        DATABASE_URL=os.environ.get('DATABASE_URL'),
        SQLITE_PATH=os.environ.get('SQLITE_PATH', 'community.db'),
        ADMIN_USER_ID=os.environ.get('ADMIN_USER_ID', '').strip(),
        # A different cookie name requires re-login after V3.0, preventing any
        # legacy forum/admin session id from being treated as an education id.
        SESSION_COOKIE_NAME='zaoqiao_v31',
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=bool(os.environ.get('RENDER')),
        PERMANENT_SESSION_LIFETIME=timedelta(seconds=SESSION_SECONDS),
        SESSION_REFRESH_EACH_REQUEST=False,
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    if os.environ.get('RENDER') and not app.config['TESTING']:
        if not os.environ.get('SECRET_KEY') or not app.config['DATABASE_URL']:
            raise RuntimeError('Render requires SECRET_KEY and DATABASE_URL environment variables.')
    configure_db(app)
    app.register_blueprint(classroom_bp)
    app.register_blueprint(library_bp)
    app.register_blueprint(language_bp)
    app.register_blueprint(creative_bp)
    app.register_blueprint(music_bp)
    app.register_blueprint(games_bp)

    @app.before_request
    def protect():
        if request.path.startswith('/static/models/') or request.path in (
                '/static/walk-ar.js', '/static/walk-ar.css'):
            abort(404)
        if 'csrf' not in session and request.endpoint not in ('static', 'health'):
            session['csrf'] = secrets.token_hex(32)
        if request.method == 'POST':
            token = request.form.get('csrf', '')
            if not session.get('csrf') or not secrets.compare_digest(
                    token.encode('utf-8'), session['csrf'].encode('utf-8')):
                abort(400)

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        if request.endpoint == 'library.detail':
            response.headers['Content-Security-Policy'] = "frame-src https://lib.miaoli.gov.tw https://webws.miaoli.gov.tw https://webc.hakka.gov.tw https://hac.gov.taipei; object-src 'none'; base-uri 'self'"
        if request.path.startswith(('/admin', '/login', '/register', '/learning', '/profile', '/account', '/logout', '/classroom', '/library', '/info/library', '/language', '/info/hakka', '/creative', '/info/creative', '/games', '/info/games')) or session.get('auth_token'):
            response.headers['Cache-Control'] = 'no-store'
            response.headers['X-Robots-Tag'] = 'noindex, nofollow'
        return response

    @app.context_processor
    def context():
        identity = load_user()
        return dict(nav=NAV, csrf=session.get('csrf', ''), version='V3.8.3',
                    identity=identity, admin_active=bool(identity and identity['role'] == 'admin'),
                    role_labels=ROLE_LABELS, status_labels=STATUS_LABELS)

    def rate_check(scope, identifier=''):
        allowed, retry = consume_limit(scope, identifier)
        if not allowed:
            return render_template('error.html', code=429, title='操作次數太多',
                message='請稍後再試，最多等待十分鐘。'), 429, {'Retry-After': str(retry)}
        return None

    def education_role(role):
        if role not in ROLES:
            abort(404)
        identity = load_user()
        if identity and identity['role'] != role:
            abort(403)
        return identity

    @app.get('/')
    def home():
        return render_template('home.html', modules=MODULES)

    @app.get('/info/culture')
    def culture():
        return render_template('culture.html', topics=CULTURE)

    @app.get('/info/<key>')
    def info(key):
        if key == 'walk':
            return render_template('walk.html', module=MODULES['walk'])
        if key == 'games':
            return games_catalogue()
        if key == 'hakka':
            return language_catalogue()
        if key == 'creative':
            return creative_studio()
        if key == 'library':
            return library_catalogue()
        if key in POLICIES:
            return render_template('policy.html', title=POLICIES[key]['title'],
                                   paragraphs=POLICIES[key]['paragraphs'])
        if key not in MODULES:
            abort(404)
        return render_template('module.html', module=MODULES[key], key=key)

    @app.get('/login')
    def login():
        if load_user():
            return redirect(url_for('profile'))
        return render_template('roles.html', roles=ROLES)

    @app.route('/login/<role>', methods=['GET', 'POST'])
    def role_login(role):
        if education_role(role):
            return redirect(url_for('learning', role=role))
        if request.method == 'POST':
            username = normalize_username(request.form.get('username', ''))
            password = request.form.get('password', '')
            blocked = rate_check('login', role + ':' + username[:32])
            if blocked:
                return blocked
            row = None
            if valid_username(username):
                row = q("""SELECT id,username,password_hash,role,status,auth_version
                          FROM education_accounts WHERE username=? AND role=?""",
                        (username, role)).fetchone()
            if verify_password(row['password_hash'] if row else None, password) and row:
                if row['status'] == 'active':
                    start_session(role, row['id'], education_material(row))
                    return redirect(url_for('learning', role=role))
                messages = {'pending': '教師申請正在等待管理員審核。通過後才能登入。',
                            'rejected': '教師申請尚未獲得核准，請聯絡專題管理員。',
                            'disabled': '此帳號已停用，請聯絡專題管理員。'}
                flash(messages.get(row['status'], '帳號目前無法登入。'))
            else:
                flash('帳號、密碼或登入身分不正確。')
        return render_template('auth.html', role_key=role, role=ROLES[role], mode='login')

    @app.route('/register/<role>', methods=['GET', 'POST'])
    def register_role(role):
        if education_role(role):
            return redirect(url_for('learning', role=role))
        if request.method == 'POST':
            blocked = rate_check('register')
            if blocked:
                return blocked
            username = normalize_username(request.form.get('username', ''))
            password = request.form.get('password', '')
            confirmation = request.form.get('password_confirm', '')
            if not valid_username(username):
                flash('請使用 4–32 個英文字母、數字或底線，第一個字元須為英文字母；不可使用保留名稱。')
            elif not valid_password(password):
                flash('密碼必須為 12–128 個字元，且不能全部是空白。')
            elif password != confirmation:
                flash('兩次輸入的密碼不一致。')
            elif request.form.get('agree') != 'yes':
                flash('請先閱讀隱私說明並勾選確認。')
            else:
                # The role comes exclusively from the validated URL; posted
                # status/role/id fields can never grant teacher/admin access.
                result = create_account(role, username, password)
                if result:
                    if role == 'teacher':
                        flash('教師申請已送出，請向專題管理員確認身分並等待審核。')
                    else:
                        flash('學生帳號已建立，請使用學生身分登入。')
                    return redirect(url_for('role_login', role=role))
                flash('這個帳號名稱無法使用，請改用其他名稱。')
        return render_template('auth.html', role_key=role, role=ROLES[role], mode='register')

    @app.get('/learning/<role>')
    def learning(role):
        identity = education_role(role)
        if not identity:
            return redirect(url_for('role_login', role=role))
        return render_template('role.html', role=ROLES[role], role_key=role)

    @app.get('/profile')
    def profile():
        identity = load_user()
        if not identity:
            return redirect(url_for('login'))
        if identity['role'] == 'admin':
            return redirect(url_for('admin'))
        return redirect(url_for('learning', role=identity['role']))

    @app.route('/account', methods=['GET', 'POST'])
    def account():
        identity = load_user()
        if not identity:
            return redirect(url_for('login'))
        if identity['role'] not in ('student', 'teacher'):
            abort(403)
        if request.method == 'POST':
            action = request.form.get('action', '')
            if action not in ('password', 'delete'):
                abort(400)
            old_password = request.form.get('old_password', '')
            blocked = rate_check('account', f"{identity['role']}:{identity['id']}")
            if blocked:
                return blocked
            row = q('SELECT id,password_hash,auth_version,status FROM education_accounts WHERE id=? AND role=?',
                    (identity['id'], identity['role'])).fetchone()
            if not row or row['status'] != 'active':
                abort(403)
            if not verify_password(row['password_hash'], old_password):
                flash('目前密碼不正確。')
            elif action == 'password':
                new_pw = request.form.get('new_password', '')
                if not valid_password(new_pw) or new_pw == old_password:
                    flash('新密碼需為 12–128 字元且與舊密碼不同。')
                elif new_pw != request.form.get('password_confirm'):
                    flash('兩次輸入的新密碼不一致。')
                else:
                    updated = q("""UPDATE education_accounts SET password_hash=?,auth_version=auth_version+1,
                                updated=CURRENT_TIMESTAMP WHERE id=? AND role=? AND status='active'
                                AND auth_version=? RETURNING id""",
                                (generate_password_hash(new_pw), identity['id'], identity['role'],
                                 row['auth_version'])).fetchone()
                    if not updated:
                        db().rollback()
                        abort(403)
                    revoke_subject(identity['role'], identity['id'])
                    revoke_subject('admin', -identity['id'])
                    db().commit()
                    end_session()
                    flash('密碼已更新，請使用新密碼重新登入。')
                    return redirect(url_for('role_login', role=identity['role']))
            elif request.form.get('confirm_delete') != 'yes':
                flash('請勾選永久刪除帳號的確認欄位。')
            else:
                # Self-deletion also revokes delegated authority; cascade removes the grant.
                lock_education_account(identity['id'])
                granted = has_admin_grant(identity['id'])
                removed = q("""DELETE FROM education_accounts WHERE id=? AND role=? AND status='active'
                               AND auth_version=? RETURNING id""",
                            (identity['id'], identity['role'], row['auth_version'])).fetchone()
                if not removed:
                    db().rollback()
                    abort(403)
                revoke_subject(identity['role'], identity['id'])
                revoke_subject('admin', -identity['id'])
                if granted:
                    q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',
                      (-identity['id'], 'admin_self_delete', f"education#{identity['id']}:{identity['username']}"))
                db().commit()
                end_session()
                flash('你的教育帳號已刪除。')
                return redirect(url_for('home'))
        return render_template('account.html')

    @app.post('/logout')
    def logout():
        end_session()
        return redirect(url_for('home'))

    # Old standalone registration is retired; only role-specific URLs are valid.
    @app.route('/forum', methods=['GET', 'POST'])
    @app.route('/forum/<path:legacy>', methods=['GET', 'POST'])
    @app.route('/post/<path:legacy>', methods=['GET', 'POST'])
    @app.route('/new', methods=['GET', 'POST'])
    @app.route('/register', methods=['GET', 'POST'])
    @app.route('/info/resources', methods=['GET', 'POST'])
    @app.route('/info/events', methods=['GET', 'POST'])
    def retired(legacy=None):
        return render_template('error.html', code=410, title='這個功能已退役',
                               message='走近造橋已改版為鄉土教育平台。請返回首頁探索新的學習內容。'), 410

    @app.get('/health')
    def health():
        ensure_schema()  # Additive migration runs on deploy health checks.
        q('SELECT 1')
        return 'ok', 200

    @app.route('/admin/login', methods=['GET', 'POST'])
    def admin_login():
        identity = load_user()
        if identity:
            if identity['role'] == 'admin':
                return redirect(url_for('admin'))
            abort(403)
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            password = request.form.get('password', '')
            kind = request.form.get('admin_type', 'legacy')
            if kind not in ('legacy', 'education'):
                abort(400)
            blocked = rate_check('admin-login', 'configured-admin' if kind == 'legacy' else
                                 'education:' + normalize_username(name)[:32])
            if blocked:
                return blocked
            user = None
            if kind == 'legacy':
                configured = admin_id()
                if configured is not None and 1 <= len(name) <= 40:
                    user = q('SELECT id,name,password FROM users WHERE id=? AND name=?',
                             (configured, name)).fetchone()
                if verify_password(user['password'] if user else None, password) and user:
                    start_session('admin', user['id'], user['password'])
                    return redirect(url_for('admin'))
            else:
                username = normalize_username(name)
                if valid_username(username):
                    user = q("SELECT id FROM education_accounts WHERE username=?", (username,)).fetchone()
                    user = active_admin_account(user['id']) if user else None
                if verify_password(user['password_hash'] if user else None, password) and user:
                    start_session('admin', -user['id'], admin_education_material(user))
                    return redirect(url_for('admin'))
            flash('無法登入。請確認管理員類型、帳號、密碼及授權狀態。')
        return render_template('admin_login.html')

    @app.route('/admin', methods=['GET', 'POST'])
    def admin():
        identity = load_user()
        if not is_admin():
            if request.method == 'GET' and not identity:
                return redirect(url_for('admin_login'))
            abort(403)
        ensure_schema()
        result = None
        if request.method == 'POST':
            action = request.form.get('action', '')
            target = request.form.get('target', '').strip()
            if action == 'test':
                result = violations(request.form.get('sample', '')[:10000])
            elif action in ('add_word', 'delete_word'):
                if not 1 <= len(target) <= 80 or not normalize(target):
                    abort(400)
                if action == 'add_word':
                    q('INSERT INTO moderation_words(word) VALUES(?) ON CONFLICT DO NOTHING', (target,))
                else:
                    q('DELETE FROM moderation_words WHERE word=?', (target,))
                q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',
                  (identity['id'], action, target))
                db().commit()
                flash('詞庫已更新。')
                return redirect(url_for('admin') + '#moderation')
            elif action in ('grant_admin', 'revoke_admin'):
                if not is_super_admin():
                    abort(403)
                if not (target.isascii() and target.isdigit() and 0 < len(target) <= 9 and int(target) > 0):
                    abort(400)
                username = normalize_username(request.form.get('target_username', ''))
                if not valid_username(username) or request.form.get('confirm_authority') != 'yes':
                    abort(400)
                blocked = rate_check('admin-permissions', 'configured-owner')
                if blocked:
                    return blocked
                owner = q('SELECT password FROM users WHERE id=?', (admin_id(),)).fetchone()
                if not verify_password(owner['password'] if owner else None, request.form.get('owner_password', '')):
                    flash('超級管理員密碼不正確，未變更授權。')
                elif change_admin_grant(int(target), username, action, identity['id']):
                    flash('已授予管理員資格。' if action == 'grant_admin' else '已撤銷管理員資格；舊管理員登入已失效。')
                else:
                    flash('帳號編號、名稱或狀態不符，或授權已變更；請重新確認。')
                return redirect(url_for('admin') + '#admin-permissions')
            elif action in ('approve', 'reject', 'disable', 'enable', 'delete_account'):
                if not (target.isascii() and target.isdigit() and 0 < len(target) <= 9 and int(target) > 0):
                    abort(400)
                if not lock_education_account(int(target)):
                    db().rollback()
                    flash('此帳號不存在。')
                    return redirect(url_for('admin') + '#accounts')
                if has_admin_grant(int(target)):
                    db().rollback()
                    flash('此帳號具有管理員資格；請由超級管理員先撤銷資格。')
                    return redirect(url_for('admin') + '#accounts')
                if action == 'delete_account':
                    if request.form.get('confirm_delete') != 'yes':
                        abort(400)
                    row = q("""DELETE FROM education_accounts WHERE id=? AND status IN ('disabled','rejected')
                               RETURNING role""", (int(target),)).fetchone()
                    if not row:
                        db().rollback()
                        flash('只能刪除已停用或未通過審核的教育帳號。')
                    else:
                        revoke_subject(row['role'], int(target))
                        q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',
                          (identity['id'], 'account_delete', f"{row['role']}#{target}"))
                        db().commit()
                        flash('教育帳號已永久刪除。')
                elif change_status(int(target), action, identity['id']):
                    flash('教育帳號狀態已更新。')
                else:
                    flash('此帳號不存在或目前不允許這項操作。')
                return redirect(url_for('admin') + '#accounts')
            else:
                abort(400)

        counts = {'student': 0, 'teacher': 0, 'pending': 0, 'disabled': 0}
        for row in q('SELECT role,status,COUNT(*) AS n FROM education_accounts GROUP BY role,status').fetchall():
            counts[row['role']] += row['n']
            if row['status'] in ('pending', 'disabled'):
                counts[row['status']] += row['n']
        role_filter = request.args.get('role', '')
        status_filter = request.args.get('status', '')
        search = request.args.get('q', '').strip().lower()[:32]
        filters, args = [], []
        if role_filter in ('student', 'teacher'):
            filters.append('role=?')
            args.append(role_filter)
        if status_filter in STATUS_LABELS:
            filters.append('status=?')
            args.append(status_filter)
        if search:
            # Escaped via parameters; search is a case-insensitive substring.
            filters.append('username LIKE ?')
            args.append('%' + search + '%')
        where = ' WHERE ' + ' AND '.join(filters) if filters else ''
        total = q('SELECT COUNT(*) AS n FROM education_accounts' + where, tuple(args)).fetchone()['n']
        pages = max(1, (total + 29) // 30)
        page = min(pages, max(1, request.args.get('page', 1, type=int)))
        members = q("""SELECT id,username,role,status,created FROM education_accounts""" + where +
                    """ ORDER BY CASE WHEN status='pending' THEN 0 ELSE 1 END,id DESC LIMIT 30 OFFSET ?""",
                    (*args, (page-1)*30)).fetchall()
        grants = q("""SELECT e.id,e.username,e.role,e.status,g.granted_at
                      FROM edu_admin_grants g JOIN education_accounts e ON e.id=g.account_id
                      ORDER BY g.granted_at DESC,e.id""").fetchall()
        return render_template('admin.html', result=result, accounts=members, counts=counts,
            super_admin=is_super_admin(), admin_grants=grants, granted_ids={r['id'] for r in grants},
            role_filter=role_filter, status_filter=status_filter, search=search,
            page=page, pages=pages, total=total,
            words=q('SELECT word FROM moderation_words ORDER BY word').fetchall(),
            logs=q('SELECT * FROM moderation_log ORDER BY id DESC LIMIT 30').fetchall(),
            legacy_count=q('SELECT COUNT(*) AS n FROM users').fetchone()['n'])

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def error(e):
        messages = {
            400: ('無法處理此要求', '請重新整理頁面後再試。'),
            403: ('你沒有此權限', '請確認登入身分；切換角色前請先登出。'),
            404: ('找不到這個頁面', '請從首頁選擇學習主題。'),
            413: ('輸入資料過長', '請縮短內容後再試。'),
        }
        title, message = messages[e.code]
        return render_template('error.html', code=e.code, title=title, message=message), e.code

    return app


app = create_app()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', '5000')))
