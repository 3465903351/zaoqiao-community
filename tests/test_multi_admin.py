"""V3.8.3 multi-administrator, authority isolation and revocation tests."""
import unittest
import test_app as old
from test_app import PW, NEW_PW
from app import create_app
from database import q, db


class TestMultiAdmin(unittest.TestCase):
    setUp = old.TestV31.setUp
    tearDown = old.TestV31.tearDown
    post = old.TestV31.post
    register = old.TestV31.register
    login = old.TestV31.login
    admin_login = old.TestV31.admin_login
    account_id = old.TestV31.account_id
    action = old.TestV31.action

    def owner(self):
        c = self.app.test_client()
        self.assertEqual(self.admin_login(c).status_code, 302)
        return c

    def person(self, name='hakka', role='student'):
        c = self.app.test_client()
        self.assertEqual(self.register(c, role, name).status_code, 302)
        return c, self.account_id(name)

    def grant(self, owner, account_id, name='hakka', action='grant_admin', **kwargs):
        fields = dict(target_username=name, owner_password=PW, confirm_authority='yes')
        fields.update(kwargs)
        return self.action(owner, action, account_id, **fields)

    def delegated(self, name='hakka', pw=PW, expected=302):
        c = self.app.test_client()
        response = self.post(c, '/admin/login', name=name, password=pw, admin_type='education')
        self.assertEqual(response.status_code, expected)
        return c

    def test_explicit_grant_preserves_student_role_and_legacy_id_collision(self):
        s, sid = self.person()
        self.assertEqual(sid, 1)  # legacy super administrator also has ID 1
        self.delegated(expected=200)
        owner = self.owner()
        self.assertIn('超級管理員', owner.get('/admin').get_data(as_text=True))
        self.assertEqual(self.grant(owner, sid).status_code, 302)
        self.assertEqual(self.login(s, 'student', 'hakka').status_code, 302)
        self.assertEqual(s.get('/learning/student').status_code, 200)
        self.assertEqual(s.get('/admin').status_code, 403)
        d = self.delegated()
        page = d.get('/admin').get_data(as_text=True)
        self.assertIn('一般管理員', page)
        self.assertNotIn('name="owner_password"', page)
        self.assertEqual(d.get('/learning/student').status_code, 403)
        self.assertEqual(owner.get('/admin').status_code, 200)
        with self.app.app_context():
            self.assertEqual(q('SELECT role FROM education_accounts WHERE id=?', (sid,)).fetchone()['role'], 'student')
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_admin_grants').fetchone()['n'], 1)
            ids = {r['subject_id'] for r in q("SELECT subject_id FROM education_sessions WHERE role='admin'").fetchall()}
            self.assertEqual(ids, {1, -1})
            self.assertEqual(q("SELECT COUNT(*) AS n FROM moderation_log WHERE action='grant_admin'").fetchone()['n'], 1)

    def test_unprivileged_and_delegated_cannot_grant_or_revoke(self):
        s, sid = self.person()
        t, tid = self.person('another')
        owner = self.owner()
        self.assertEqual(self.login(s, 'student', 'hakka').status_code, 302)
        self.assertEqual(self.grant(s, sid).status_code, 403)
        self.assertEqual(self.grant(owner, sid).status_code, 302)
        d = self.delegated()
        self.assertEqual(self.grant(d, tid, 'another').status_code, 403)
        self.assertEqual(self.grant(d, sid, 'hakka', 'revoke_admin').status_code, 403)
        self.assertEqual(self.action(d, 'disable', sid).status_code, 302)
        self.assertEqual(d.get('/admin').status_code, 200)
        self.assertEqual(self.action(d, 'disable', tid).status_code, 302)
        with self.app.app_context():
            self.assertEqual(q('SELECT status FROM education_accounts WHERE id=?',(sid,)).fetchone()['status'], 'active')
            self.assertEqual(q('SELECT status FROM education_accounts WHERE id=?',(tid,)).fetchone()['status'], 'disabled')
        self.assertEqual(owner.get('/admin').status_code, 200)

    def test_reauth_csrf_name_and_status_required(self):
        s, sid = self.person()
        t, tid = self.person('teacher1', 'teacher')
        owner = self.owner()
        self.assertEqual(owner.post('/admin', data={'action':'grant_admin','target':sid}).status_code,400)
        self.assertEqual(self.grant(owner,sid,owner_password='wrong').status_code,302)
        self.assertEqual(self.grant(owner,sid,'wrongname').status_code,302)
        self.assertEqual(self.grant(owner,sid,confirm_authority='no').status_code,400)
        self.assertEqual(self.grant(owner,tid,'teacher1').status_code,302)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_admin_grants').fetchone()['n'],0)
        self.assertEqual(self.grant(owner,sid).status_code,302)
        self.assertEqual(self.grant(owner,sid).status_code,302)  # duplicate is a no-op
        self.assertEqual(self.grant(owner,sid,action='revoke_admin',owner_password='wrong').status_code,302)
        self.delegated()
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_admin_grants').fetchone()['n'],1)
            self.assertEqual(q("SELECT COUNT(*) AS n FROM moderation_log WHERE action='grant_admin'").fetchone()['n'],1)

    def test_revoke_all_admin_sessions_regrant_does_not_replay(self):
        s,sid = self.person()
        owner = self.owner()
        self.grant(owner,sid)
        a,b = self.delegated(),self.delegated()
        old = b.get_cookie('zaoqiao_v31').value
        self.assertEqual(self.login(s,'student','hakka').status_code,302)
        self.assertEqual(self.grant(owner,sid,action='revoke_admin').status_code,302)
        self.assertEqual(a.get('/admin').status_code,302)
        self.assertEqual(b.get('/library/admin').status_code,403)
        self.assertEqual(s.get('/learning/student').status_code,200)
        self.delegated(expected=200)
        self.grant(owner,sid)
        replay=self.app.test_client()
        replay.set_cookie('zaoqiao_v31',old)
        self.assertEqual(replay.get('/admin').status_code,302)
        self.delegated()
        self.assertEqual(owner.get('/admin').status_code,200)

    def test_password_change_and_self_delete_invalidate_admin(self):
        s,sid = self.person()
        owner=self.owner()
        self.grant(owner,sid)
        d=self.delegated()
        self.login(s,'student','hakka')
        self.assertEqual(self.post(s,'/account',action='password',old_password=PW,new_password=NEW_PW,password_confirm=NEW_PW).status_code,302)
        self.assertEqual(d.get('/admin').status_code,302)
        self.delegated(expected=200)
        d=self.delegated(pw=NEW_PW)
        self.login(s,'student','hakka',password=NEW_PW)
        self.assertEqual(self.post(s,'/account',action='delete',old_password=NEW_PW,confirm_delete='yes').status_code,302)
        self.assertEqual(d.get('/admin').status_code,302)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_admin_grants').fetchone()['n'],0)
            self.assertIsNone(q('SELECT id FROM education_accounts WHERE id=?',(sid,)).fetchone())
            self.assertEqual(q("SELECT COUNT(*) AS n FROM moderation_log WHERE action='admin_self_delete'").fetchone()['n'],1)

    def test_delegated_catalogue_moderation_audit(self):
        s,sid=self.person()
        owner=self.owner()
        self.grant(owner,sid)
        d=self.delegated()
        self.assertEqual(d.get('/library/admin').status_code,200)
        self.assertEqual(self.post(d,'/admin',action='add_word',target='測試詞彙').status_code,302)
        fields=dict(title='管理員測試',author='測試作者',publisher='測試出版',pub_year='2025',pages='10',
          category='地方文化',age_group='國小高年級',summary='測試館藏',reading_prompt='閱讀',isbn='',
          official_url='https://miaolilib.ebook.hyread.com.tw/bookDetail.jsp?id=9999',preview_url='')
        self.assertEqual(self.post(d,'/library/admin/create',**fields).status_code,302)
        with self.app.app_context():
            self.assertIsNotNone(q('SELECT id FROM edu_books WHERE title=?',('管理員測試',)).fetchone())
            rows=q("SELECT actor,action FROM moderation_log WHERE action IN ('add_word','book_create')").fetchall()
            self.assertEqual({(r['actor'],r['action']) for r in rows},{(-sid,'add_word'),(-sid,'book_create')})
        self.assertIn(f'一般管理員（教育帳號 #{sid}）',owner.get('/admin').get_data(as_text=True))

    def test_additive_upgrade_and_restart_preserve_existing_data(self):
        s,sid=self.person()
        self.login(s,'student','hakka')
        cookie=s.get_cookie('zaoqiao_v31').value
        # Simulate V3.8.2 with all old tables/data but no grant table.
        with self.app.app_context():
            q('DROP TABLE edu_admin_grants')
            db().commit()
        old_app=self.app
        self.app=create_app(dict(old_app.config))
        self.assertEqual(self.app.test_client().get('/health').data,b'ok')
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_admin_grants').fetchone()['n'],0)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM users').fetchone()['n'],2)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM posts').fetchone()['n'],1)
            self.assertEqual(q('SELECT id FROM education_accounts WHERE username=?',('hakka',)).fetchone()['id'],sid)
        s2=self.app.test_client()
        s2.set_cookie('zaoqiao_v31',cookie)
        self.assertEqual(s2.get('/learning/student').status_code,200)
        owner=self.owner()
        self.grant(owner,sid)
        d=self.delegated()
        admin_cookie=d.get_cookie('zaoqiao_v31').value
        self.app=create_app(dict(self.app.config))
        restored=self.app.test_client()
        restored.set_cookie('zaoqiao_v31',admin_cookie)
        self.assertEqual(restored.get('/admin').status_code,200)

if __name__=='__main__':
    unittest.main()
