"""V3.1 integration and regression tests. SQLite by default.
Set TEST_DATABASE_URL to an explicitly disposable empty PostgreSQL database
to run the same tests in isolated temporary schemas (never production).
"""
import os
import secrets
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
from werkzeug.security import generate_password_hash
from app import create_app
from database import db, q, ensure_schema

PW = 'demo-password-1234'
NEW_PW = 'changed-password-5678'


class TestV31(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pg = os.environ.get('TEST_DATABASE_URL')
        self.pg_schema = None
        test_url = None
        if self.pg:
            import psycopg
            self.pg_schema = 'zaoqiao_test_' + secrets.token_hex(8)
            with psycopg.connect(self.pg, autocommit=True) as conn:
                from psycopg import sql
                conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(self.pg_schema)))
            parts = urlsplit(self.pg)
            query = dict(parse_qsl(parts.query))
            query['options'] = '-csearch_path=' + self.pg_schema
            test_url = urlunsplit(parts._replace(query=urlencode(query)))
        self.app = create_app({
            'TESTING': True, 'SECRET_KEY': 'test-only-secret',
            'ADMIN_USER_ID': '1', 'DATABASE_URL': test_url,
            'SQLITE_PATH': str(Path(self.tmp.name) / 'legacy.db'),
            'SESSION_COOKIE_SECURE': False,
        })
        with self.app.app_context():
            # Simulate V3.0 tables with actual data before running the migration.
            pk = 'SERIAL PRIMARY KEY' if self.pg else 'INTEGER PRIMARY KEY AUTOINCREMENT'
            q(f'CREATE TABLE users(id {pk}, name VARCHAR(40) UNIQUE NOT NULL, password TEXT NOT NULL)')
            q('CREATE TABLE moderation_words(word TEXT PRIMARY KEY)')
            q('CREATE TABLE moderation_meta(key TEXT PRIMARY KEY)')
            q('INSERT INTO moderation_meta(key) VALUES(?)', ('seed_v21',))
            q('INSERT INTO moderation_words(word) VALUES(?)', ('測試違規詞',))
            q('INSERT INTO moderation_words(word) VALUES(?)', ('舊詞庫',))
            for name in ('admin-demo', 'other-user'):
                q('INSERT INTO users(name,password) VALUES(?,?)', (name, generate_password_hash(PW)))
            q('CREATE TABLE posts(id INTEGER PRIMARY KEY, title TEXT)')
            q('INSERT INTO posts VALUES(1,?)', ('legacy-private-post',))
            q('CREATE TABLE comments(id INTEGER PRIMARY KEY, body TEXT)')
            q('INSERT INTO comments VALUES(1,?)', ('legacy-private-comment',))
            db().commit()
            ensure_schema()
        self.client = self.app.test_client()

    def tearDown(self):
        if self.pg_schema:
            import psycopg
            from psycopg import sql
            with psycopg.connect(self.pg, autocommit=True) as conn:
                conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(self.pg_schema)))
        self.tmp.cleanup()

    def post(self, client, path, **data):
        client.get('/')
        with client.session_transaction() as sess:
            data['csrf'] = sess['csrf']
        return client.post(path, data=data)

    def register(self, client, route_role, name, **extra):
        data = dict(username=name, password=PW, password_confirm=PW, agree='yes')
        data.update(extra)
        return self.post(client, '/register/' + route_role, **data)

    def login(self, client, route_role, name, password=PW, **extra):
        return self.post(client, '/login/' + route_role, username=name, password=password, **extra)

    def admin_login(self, client=None, name='admin-demo', password=PW):
        return self.post(client or self.client, '/admin/login', name=name, password=password)

    def account_id(self, name):
        with self.app.app_context():
            return q('SELECT id FROM education_accounts WHERE username=?', (name,)).fetchone()['id']

    def action(self, admin, action, target, **extra):
        return self.post(admin, '/admin', action=action, target=str(target), **extra)

    def test_public_pages_and_no_admin_entry(self):
        for route in ('/', '/info/culture', '/info/hakka', '/info/library', '/info/creative',
                      '/info/games', '/info/walk', '/info/classroom', '/login',
                      '/login/student', '/login/teacher', '/register/student',
                      '/register/teacher', '/info/privacy', '/info/guidelines',
                      '/health', '/static/style.css', '/static/main.js'):
            with self.subTest(route=route):
                with self.client.get(route) as response:
                    self.assertEqual(response.status_code, 200)
        home = self.client.get('/').get_data(as_text=True)
        for phrase in ('走近造橋', '我是學生', '我是老師', '數位圖書館', '文化遊樂園', 'V3.5.1'):
            self.assertIn(phrase, home)
        for forbidden in ('href="/forum"', 'href="/info/resources"', 'href="/info/events"',
                          'href="/admin"', 'href="/admin/login"', 'legacy-private-post'):
            self.assertNotIn(forbidden, home)
        self.assertEqual(self.client.get('/learning/student').status_code, 302)
        self.assertEqual(self.client.get('/learning/teacher').status_code, 302)
        self.assertEqual(self.client.get('/account').status_code, 302)
        self.assertEqual(self.client.get('/register/admin').status_code, 404)
        self.assertEqual(self.client.get('/login/admin').status_code, 404)
        self.assertEqual(self.client.get('/not-a-page').status_code, 404)
        self.assertIn('zaociao.ebook.hyread.com.tw', self.client.get('/info/library').get_data(as_text=True))

    def test_legacy_preservation_and_retired_routes(self):
        for route in ('/forum', '/forum/archive', '/new', '/post/1',
                      '/post/1/edit', '/info/events', '/info/resources', '/register'):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 410)
            self.assertNotIn(b'legacy-private-post', response.data)
        for route in ('/static/models/zaoqiao.glb', '/static/walk-ar.js', '/static/walk-ar.css'):
            self.assertEqual(self.client.get(route).status_code, 404)
        self.assertEqual(self.post(self.client, '/post/1/delete').status_code, 410)
        with self.app.app_context():
            ensure_schema()
            self.assertEqual(q('SELECT COUNT(*) AS n FROM posts').fetchone()['n'], 1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM comments').fetchone()['n'], 1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM users').fetchone()['n'], 2)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM education_accounts').fetchone()['n'], 0)
            self.assertIsNotNone(q('SELECT word FROM moderation_words WHERE word=?', ('舊詞庫',)).fetchone())

    def test_student_registration_and_role_isolation(self):
        self.assertEqual(self.register(self.client, 'student', 'Student_One', role='admin',
                                       status='active', id='1').status_code, 302)
        with self.app.app_context():
            row = q('SELECT * FROM education_accounts').fetchone()
            self.assertEqual(row['username'], 'student_one')
            self.assertEqual(row['role'], 'student')
            self.assertEqual(row['status'], 'active')
            self.assertNotEqual(row['password_hash'], PW)
        self.assertEqual(self.login(self.client, 'teacher', 'student_one').status_code, 200)
        self.assertEqual(self.client.get('/learning/teacher').status_code, 302)
        self.assertEqual(self.login(self.client, 'student', 'STUDENT_ONE', role='admin').status_code, 302)
        self.assertIn('student_one', self.client.get('/learning/student').get_data(as_text=True))
        self.assertEqual(self.client.get('/learning/teacher').status_code, 403)
        self.assertEqual(self.client.get('/admin').status_code, 403)
        self.assertEqual(self.client.get('/admin/login').status_code, 403)
        self.assertEqual(self.action(self.client, 'approve', 1).status_code, 403)
        self.assertEqual(self.client.get('/register/teacher').status_code, 403)
        self.assertEqual(self.client.get('/account').status_code, 200)
        self.assertEqual(self.post(self.client, '/logout').status_code, 302)
        self.assertEqual(self.client.get('/learning/student').status_code, 302)

    def test_invalid_registration_csrf_and_duplicates(self):
        self.assertEqual(self.client.post('/register/student', data={'username':'student1'}).status_code, 400)
        for name, extra in [('admin', {}), ('名字', {}), ('ab', {}), ('student1', {'password':'short'}),
                            ('student1', {'agree':'no'}), ('student1', {'password_confirm':'different'})]:
            self.assertEqual(self.register(self.client, 'student', name, **extra).status_code, 200)
        self.assertEqual(self.register(self.client, 'student', 'student1').status_code, 302)
        self.assertEqual(self.register(self.client, 'teacher', 'STUDENT1').status_code, 200)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM education_accounts').fetchone()['n'], 1)

    def test_teacher_approval_and_rejection(self):
        teacher = self.app.test_client()
        admin = self.app.test_client()
        self.assertEqual(self.register(teacher, 'teacher', 'teacher1', role='student', status='active').status_code, 302)
        teacher_id = self.account_id('teacher1')
        self.assertIn('等待管理員審核', self.login(teacher, 'teacher', 'teacher1').get_data(as_text=True))
        self.assertEqual(teacher.get('/learning/teacher').status_code, 302)
        self.assertEqual(self.admin_login(admin).status_code, 302)
        self.assertIn('teacher1', admin.get('/admin?status=pending').get_data(as_text=True))
        self.assertEqual(self.action(admin, 'reject', teacher_id).status_code, 302)
        self.assertIn('尚未獲得核准', self.login(teacher, 'teacher', 'teacher1').get_data(as_text=True))
        self.assertEqual(self.action(admin, 'approve', teacher_id).status_code, 302)
        self.assertEqual(self.login(teacher, 'teacher', 'teacher1').status_code, 302)
        self.assertIn('審核通過', teacher.get('/learning/teacher').get_data(as_text=True))
        self.assertEqual(teacher.get('/learning/student').status_code, 403)
        self.assertEqual(teacher.get('/admin').status_code, 403)
        self.assertNotIn('teacher1', self.client.get('/').get_data(as_text=True))

    def test_disable_revokes_sessions_and_enable_requires_login(self):
        student = self.app.test_client()
        admin = self.app.test_client()
        self.register(student, 'student', 'example1')
        self.login(student, 'student', 'example1')
        self.admin_login(admin)
        pid = self.account_id('example1')
        self.action(admin, 'approve', pid)
        self.assertEqual(student.get('/learning/student').status_code, 200)
        self.action(admin, 'disable', pid)
        self.assertEqual(student.get('/learning/student').status_code, 302)
        self.assertIn('已停用', self.login(student, 'student', 'example1').get_data(as_text=True))
        self.action(admin, 'enable', pid)
        self.assertEqual(student.get('/learning/student').status_code, 302)
        self.assertEqual(self.login(student, 'student', 'example1').status_code, 302)
        self.assertEqual(self.action(admin, 'delete_account', pid, confirm_delete='yes').status_code, 302)
        self.assertEqual(student.get('/learning/student').status_code, 200)  # active deletion refused
        self.action(admin, 'disable', pid)
        self.assertEqual(self.action(admin, 'delete_account', pid).status_code, 400)
        self.assertEqual(self.action(admin, 'delete_account', pid, confirm_delete='yes').status_code, 302)
        with self.app.app_context():
            self.assertIsNone(q('SELECT id FROM education_accounts WHERE id=?', (pid,)).fetchone())
            self.assertEqual(q('SELECT COUNT(*) AS n FROM users').fetchone()['n'], 2)

    def test_password_rotation_logout_and_bearer_revocation(self):
        a, b = self.app.test_client(), self.app.test_client()
        self.register(a, 'student', 'rotate1')
        self.login(a, 'student', 'rotate1')
        self.login(b, 'student', 'rotate1')
        cookie = b.get_cookie('zaoqiao_v31').value
        response = self.post(a, '/account', action='password', old_password=PW,
                             new_password=NEW_PW, password_confirm=NEW_PW)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(a.get('/learning/student').status_code, 302)
        self.assertEqual(b.get('/learning/student').status_code, 302)
        replay = self.app.test_client()
        replay.set_cookie('zaoqiao_v31', cookie)
        self.assertEqual(replay.get('/learning/student').status_code, 302)
        self.assertEqual(self.login(a, 'student', 'rotate1', password=PW).status_code, 200)
        self.assertEqual(self.login(a, 'student', 'rotate1', password=NEW_PW).status_code, 302)
        cookie2 = a.get_cookie('zaoqiao_v31').value
        self.post(a, '/logout')
        replay.set_cookie('zaoqiao_v31', cookie2)
        self.assertEqual(replay.get('/learning/student').status_code, 302)

    def test_self_delete_requires_password_and_confirmation(self):
        self.register(self.client, 'student', 'delete1')
        self.login(self.client, 'student', 'delete1')
        self.assertEqual(self.post(self.client, '/account', action='delete', old_password='wrong',
                                   confirm_delete='yes').status_code, 200)
        self.assertEqual(self.post(self.client, '/account', action='delete', old_password=PW).status_code, 200)
        self.assertEqual(self.client.get('/learning/student').status_code, 200)
        self.assertEqual(self.post(self.client, '/account', action='delete', old_password=PW,
                                   confirm_delete='yes').status_code, 302)
        self.assertEqual(self.client.get('/learning/student').status_code, 302)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM education_accounts').fetchone()['n'], 0)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM education_sessions').fetchone()['n'], 0)

    def test_admin_existing_login_moderation_and_no_legacy_uid(self):
        self.assertEqual(self.client.get('/admin').status_code, 302)
        self.assertEqual(self.client.post('/admin/login', data={}).status_code, 400)
        self.assertEqual(self.admin_login(name='other-user').status_code, 200)
        with self.client.session_transaction() as sess:
            sess['uid'] = 1
            sess['role'] = 'admin'
        self.assertEqual(self.client.get('/admin').status_code, 302)
        self.assertEqual(self.admin_login().status_code, 302)
        page = self.client.get('/admin')
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.headers['Cache-Control'], 'no-store')
        response = self.post(self.client, '/admin', action='test', sample='測試違規詞')
        self.assertIn('阻擋：', response.get_data(as_text=True))
        self.assertEqual(self.post(self.client, '/admin', action='add_word', target='測試詞').status_code, 302)
        self.assertIn('測試詞', self.post(self.client, '/admin', action='test', sample='一句測試詞').get_data(as_text=True))
        self.assertEqual(self.post(self.client, '/admin', action='delete_word', target='測試詞').status_code, 302)
        self.assertEqual(self.post(self.client, '/admin', action='delete_post', target='1').status_code, 400)
        self.assertEqual(self.client.get('/account').status_code, 403)
        self.assertEqual(self.post(self.client, '/logout').status_code, 302)

    def test_rate_limit_persistent_and_no_plaintext(self):
        for n in range(8):
            self.assertEqual(self.login(self.client, 'student', 'missing1', password='wrong').status_code, 200)
        another = self.app.test_client()
        response = self.login(another, 'student', 'missing1', password='wrong')
        self.assertEqual(response.status_code, 429)
        self.assertGreater(int(response.headers['Retry-After']), 0)
        with self.app.app_context():
            rows = q('SELECT throttle_key FROM education_auth_limits').fetchall()
            self.assertTrue(all(len(row['throttle_key']) == 64 for row in rows))
            self.assertFalse(any('missing1' in row['throttle_key'] for row in rows))

    def test_restart_and_expired_session(self):
        self.register(self.client, 'student', 'persist1')
        self.login(self.client, 'student', 'persist1')
        cookie = self.client.get_cookie('zaoqiao_v31').value
        restart = create_app(dict(self.app.config))
        other = restart.test_client()
        other.set_cookie('zaoqiao_v31', cookie)
        self.assertEqual(other.get('/learning/student').status_code, 200)
        with restart.app_context():
            q('UPDATE education_sessions SET expires_at=?', (0,))
            db().commit()
        self.assertEqual(other.get('/learning/student').status_code, 302)

    def test_admin_filter_and_sensitive_field_not_exposed(self):
        s, t, admin = self.app.test_client(), self.app.test_client(), self.app.test_client()
        self.register(s, 'student', 'student_search')
        self.register(t, 'teacher', 'teacher_search')
        self.admin_login(admin)
        page = admin.get('/admin?role=teacher&status=pending&q=teacher').get_data(as_text=True)
        self.assertIn('teacher_search', page)
        self.assertNotIn('student_search', page)
        with self.app.app_context():
            password_hash = q('SELECT password_hash FROM education_accounts WHERE username=?', ('teacher_search',)).fetchone()['password_hash']
        self.assertNotIn(password_hash, page)
        self.assertNotIn(PW, page)

    def test_health_fresh_sqlite(self):
        fresh = create_app({'TESTING': True, 'SECRET_KEY': 'test', 'DATABASE_URL': None,
            'SQLITE_PATH': str(Path(self.tmp.name) / 'fresh.db'), 'ADMIN_USER_ID': '',
            'SESSION_COOKIE_SECURE': False})
        self.assertEqual(fresh.test_client().get('/health').data, b'ok')
        with fresh.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM education_accounts').fetchone()['n'], 0)

if __name__ == '__main__':
    unittest.main()
