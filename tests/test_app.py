"""V3.0 smoke, access control, and non-destructive migration tests (SQLite)."""
import os
import tempfile
import unittest
from pathlib import Path
from werkzeug.security import generate_password_hash
from app import create_app, q, db, init_admin_schema


class TestV30(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app({
            'TESTING': True, 'SECRET_KEY': 'test-only-secret',
            'ADMIN_USER_ID': '1', 'DATABASE_URL': None,
            'SQLITE_PATH': str(Path(self.tmp.name) / 'legacy.db'),
            'SESSION_COOKIE_SECURE': False,
        })
        with self.app.app_context():
            init_admin_schema()
            for name in ('admin-demo', 'other-user'):
                q('INSERT INTO users(name,password) VALUES(?,?)',
                  (name, generate_password_hash('test-only-password')))
            q('CREATE TABLE posts(id INTEGER PRIMARY KEY, title TEXT)')
            q('INSERT INTO posts VALUES(1,?)', ('legacy-private-post',))
            q('CREATE TABLE comments(id INTEGER PRIMARY KEY, body TEXT)')
            q('INSERT INTO comments VALUES(1,?)', ('legacy-private-comment',))
            db().commit()
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, path, **data):
        self.client.get('/')
        with self.client.session_transaction() as sess:
            data['csrf'] = sess['csrf']
        return self.client.post(path, data=data)

    def login(self, name='admin-demo'):
        return self.post('/admin/login', name=name, password='test-only-password')

    def test_public_pages(self):
        for route in ('/', '/info/culture', '/info/hakka', '/info/library',
                      '/info/creative', '/info/games', '/info/walk',
                      '/info/classroom', '/login', '/learning/student',
                      '/learning/teacher', '/info/privacy', '/info/guidelines',
                      '/health', '/static/style.css', '/static/main.js'):
            with self.subTest(route=route):
                with self.client.get(route) as response:
                    self.assertEqual(response.status_code, 200)
        home = self.client.get('/').get_data(as_text=True)
        for text in ('走近造橋', '我是學生', '我是老師', '數位圖書館', '文化遊樂園'):
            self.assertIn(text, home)
        for forbidden in ('href="/forum"', 'href="/info/resources"', 'href="/info/events"',
                          'href="/admin"', 'href="/admin/login"', 'legacy-private-post'):
            self.assertNotIn(forbidden, home)
        self.assertIn('zaociao.ebook.hyread.com.tw', self.client.get('/info/library').get_data(as_text=True))
        self.assertIn('尚未實地拍攝', self.client.get('/info/walk').get_data(as_text=True))

    def test_removed_routes_and_legacy_rows(self):
        for route in ('/forum', '/forum/archive', '/new', '/post/1',
                      '/post/1/edit', '/info/events', '/info/resources', '/register'):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 410)
            self.assertNotIn(b'legacy-private-post', response.data)
        for route in ('/static/models/zaoqiao.glb', '/static/walk-ar.js', '/static/walk-ar.css'):
            self.assertEqual(self.client.get(route).status_code, 404)
        self.assertEqual(self.post('/post/1/delete').status_code, 410)
        self.assertEqual(self.post('/new', title='new').status_code, 410)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM posts').fetchone()['n'], 1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM comments').fetchone()['n'], 1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM users').fetchone()['n'], 2)

    def test_admin_permissions(self):
        self.assertEqual(self.client.get('/admin').status_code, 302)
        self.assertEqual(self.client.post('/admin/login', data={}).status_code, 400)
        self.assertEqual(self.login('other-user').status_code, 200)
        self.assertEqual(self.client.get('/admin').status_code, 302)
        with self.client.session_transaction() as sess:
            sess['uid'] = 2
        self.assertEqual(self.client.get('/admin').status_code, 403)
        self.assertEqual(self.post('/admin', action='add_word', target='wrong').status_code, 403)
        self.assertEqual(self.login().status_code, 302)
        self.assertEqual(self.client.get('/admin').status_code, 200)
        self.assertEqual(self.client.get('/admin').headers['Cache-Control'], 'no-store')
        response = self.post('/admin', action='test', sample='測試違規詞')
        self.assertIn('阻擋：'.encode(), response.data)
        self.assertEqual(self.post('/admin', action='add_word', target='測試詞').status_code, 302)
        self.assertIn('測試詞'.encode(), self.post('/admin', action='test', sample='一句測試詞').data)
        self.assertEqual(self.post('/admin', action='delete_word', target='測試詞').status_code, 302)
        self.assertEqual(self.post('/admin', action='delete_post', target='1').status_code, 400)
        self.assertEqual(self.post('/logout').status_code, 302)
        self.assertEqual(self.client.get('/admin').status_code, 302)

    def test_fresh_sqlite(self):
        fresh = create_app({'TESTING': True, 'SECRET_KEY': 'test',
                            'DATABASE_URL': None, 'SQLITE_PATH': str(Path(self.tmp.name) / 'new.db'),
                            'ADMIN_USER_ID': ''})
        c = fresh.test_client()
        self.assertEqual(c.get('/').status_code, 200)
        self.assertEqual(c.get('/health').status_code, 200)
        self.assertEqual(c.get('/admin/login').status_code, 200)
        self.assertEqual(c.get('/not-a-page').status_code, 404)


if __name__ == '__main__':
    unittest.main()
