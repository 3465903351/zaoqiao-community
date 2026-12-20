"""走近造橋 V3.0 — educational foundation; no destructive migration."""
import os
import secrets
import sqlite3

from flask import (
    Flask, abort, current_app, flash, g, redirect, render_template, request,
    session, url_for,
)
from werkzeug.security import check_password_hash

from content import CULTURE, MODULES, NAV, POLICIES, ROLES
from moderation import matches, normalize


def db():
    if 'db' not in g:
        url = current_app.config['DATABASE_URL']
        if url:
            import psycopg
            from psycopg.rows import dict_row
            g.db = psycopg.connect(
                url.replace('postgres://', 'postgresql://', 1),
                row_factory=dict_row, connect_timeout=10,
            )
        else:
            g.db = sqlite3.connect(current_app.config['SQLITE_PATH'])
            g.db.row_factory = sqlite3.Row
            g.db.execute('PRAGMA foreign_keys=ON')
    return g.db


def q(sql, args=()):
    return db().execute(
        sql.replace('?', '%s') if current_app.config['DATABASE_URL'] else sql, args
    )


def init_admin_schema():
    """Only additive operations. Never reads or changes archived forum rows."""
    if g.get('admin_schema_ready'):
        return
    pk = 'SERIAL PRIMARY KEY' if current_app.config['DATABASE_URL'] else 'INTEGER PRIMARY KEY AUTOINCREMENT'
    q(f'CREATE TABLE IF NOT EXISTS users(id {pk}, name VARCHAR(40) UNIQUE NOT NULL, password TEXT NOT NULL)')
    q('CREATE TABLE IF NOT EXISTS moderation_words(word TEXT PRIMARY KEY)')
    q(f'CREATE TABLE IF NOT EXISTS moderation_log(id {pk}, actor INTEGER, action TEXT NOT NULL, target TEXT NOT NULL, created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
    q('CREATE TABLE IF NOT EXISTS moderation_meta(key TEXT PRIMARY KEY)')
    if not q('SELECT key FROM moderation_meta WHERE key=?', ('seed_v21',)).fetchone():
        for word in ('去死吧', '你是垃圾', '測試違規詞'):
            q('INSERT INTO moderation_words(word) VALUES(?) ON CONFLICT DO NOTHING', (word,))
        q('INSERT INTO moderation_meta(key) VALUES(?) ON CONFLICT DO NOTHING', ('seed_v21',))
    db().commit()
    g.admin_schema_ready = True


def is_admin():
    uid = session.get('uid')
    admin_id = current_app.config['ADMIN_USER_ID']
    if not uid or not admin_id or str(uid) != str(admin_id):
        return False
    if 'admin_valid' not in g:
        init_admin_schema()
        g.admin_valid = bool(q('SELECT id FROM users WHERE id=?', (uid,)).fetchone())
    return g.admin_valid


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
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=bool(os.environ.get('RENDER')),
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    # Render must keep its existing persistent database; never silently use ephemeral SQLite.
    if os.environ.get('RENDER') and not app.config['TESTING']:
        if not os.environ.get('SECRET_KEY') or not app.config['DATABASE_URL']:
            raise RuntimeError('Render requires SECRET_KEY and DATABASE_URL environment variables.')

    @app.teardown_appcontext
    def close(_error):
        connection = g.pop('db', None)
        if connection is not None:
            connection.close()

    @app.before_request
    def protect():
        # Legacy AR files could still exist when uploading files over the old GitHub repo.
        if request.path.startswith('/static/models/') or request.path in (
            '/static/walk-ar.js', '/static/walk-ar.css'
        ):
            abort(404)
        if 'csrf' not in session:
            session['csrf'] = secrets.token_hex(32)
        if request.method == 'POST':
            token = request.form.get('csrf', '')
            if not secrets.compare_digest(token, session['csrf']):
                abort(400)

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        if request.path.startswith('/admin'):
            response.headers['Cache-Control'] = 'no-store'
            response.headers['X-Robots-Tag'] = 'noindex, nofollow'
        return response

    @app.context_processor
    def context():
        return dict(nav=NAV, csrf=session.get('csrf', ''), version='V3.0',
                    admin_active=is_admin())

    @app.get('/')
    def home():
        return render_template('home.html', modules=MODULES)

    @app.get('/info/culture')
    def culture():
        return render_template('culture.html', topics=CULTURE)

    @app.get('/info/<key>')
    def info(key):
        if key in POLICIES:
            return render_template('policy.html', title=POLICIES[key]['title'],
                                   paragraphs=POLICIES[key]['paragraphs'])
        if key not in MODULES:
            abort(404)
        return render_template('module.html', module=MODULES[key], key=key)

    @app.get('/login')
    def login():
        return render_template('roles.html', roles=ROLES)

    @app.get('/learning/<role>')
    def learning(role):
        if role not in ROLES:
            abort(404)
        return render_template('role.html', role=ROLES[role])

    @app.get('/profile')
    def profile():
        return redirect(url_for('admin') if is_admin() else url_for('login'))

    @app.post('/logout')
    def logout():
        session.clear()
        return redirect(url_for('home'))

    # Explicit removal rather than only hiding menu entries.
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
        q('SELECT 1')
        return 'ok', 200

    @app.route('/admin/login', methods=['GET', 'POST'])
    def admin_login():
        if is_admin():
            return redirect(url_for('admin'))
        if request.method == 'POST':
            init_admin_schema()
            admin_id = app.config['ADMIN_USER_ID']
            name = request.form.get('name', '').strip()
            password = request.form.get('password', '')
            user = None
            if admin_id and str(admin_id).isascii() and str(admin_id).isdigit() and len(str(admin_id)) <= 9 and 1 <= len(name) <= 40 and 1 <= len(password) <= 128:
                user = q('SELECT id, name, password FROM users WHERE id=? AND name=?',
                         (int(admin_id), name)).fetchone()
            if user and check_password_hash(user['password'], password):
                session.clear()
                session.update(uid=user['id'], name=user['name'],
                               csrf=secrets.token_hex(32))
                return redirect(url_for('admin'))
            flash('無法登入。請確認既有管理員帳號、密碼與管理員會員編號。')
        return render_template('admin_login.html')

    @app.route('/admin', methods=['GET', 'POST'])
    def admin():
        if not is_admin():
            if request.method == 'GET' and not session.get('uid'):
                return redirect(url_for('admin_login'))
            abort(403)
        init_admin_schema()
        result = None
        if request.method == 'POST':
            action = request.form.get('action', '')
            target = request.form.get('target', '').strip()
            if action == 'test':
                sample = request.form.get('sample', '')[:10000]
                result = violations(sample)
            elif action in ('add_word', 'delete_word'):
                if not 1 <= len(target) <= 80 or not normalize(target):
                    abort(400)
                if action == 'add_word':
                    q('INSERT INTO moderation_words(word) VALUES(?) ON CONFLICT DO NOTHING', (target,))
                else:
                    q('DELETE FROM moderation_words WHERE word=?', (target,))
                q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',
                  (session['uid'], action, target))
                db().commit()
                flash('詞庫已更新。')
                return redirect(url_for('admin'))
            else:
                # Old post/comment/report deletion endpoints are intentionally disabled.
                abort(400)
        return render_template('admin.html', result=result,
            words=q('SELECT word FROM moderation_words ORDER BY word').fetchall(),
            logs=q('SELECT * FROM moderation_log ORDER BY id DESC LIMIT 30').fetchall(),
            count=q('SELECT COUNT(*) AS n FROM users').fetchone()['n'])

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def error(e):
        messages = {
            400: ('無法處理此要求', '請重新整理頁面後再試。'),
            403: ('你沒有此權限', '請確認登入身分及權限。'),
            404: ('找不到這個頁面', '請從首頁選擇學習主題。'),
            413: ('輸入資料過長', '請縮短內容後再試。'),
        }
        title, message = messages[e.code]
        return render_template('error.html', code=e.code, title=title, message=message), e.code

    return app


app = create_app()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', '5000')))
