"""V3.2 integration cases run against temporary SQLite or isolated PostgreSQL."""
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from werkzeug.security import generate_password_hash
from app import create_app
from database import q, db, ensure_schema
import test_app as old


class TestClassroom(unittest.TestCase):
    post = old.TestV31.post
    login = old.TestV31.login
    admin_login = old.TestV31.admin_login
    account_id = old.TestV31.account_id
    tearDown = old.TestV31.tearDown

    def setUp(self):
        old.TestV31.setUp(self)
        with self.app.app_context():
            hashed = generate_password_hash(old.PW)
            for name,role in [('teach_one','teacher'),('teach_two','teacher'),
                              ('student_one','student'),('student_two','student')]:
                q('INSERT INTO education_accounts(username,password_hash,role,status) VALUES(?,?,?,?)',
                    (name,hashed,role,'active'))
            db().commit()
        self.t1,self.t2,self.s1,self.s2 = [self.app.test_client() for _ in range(4)]
        for client,role,name in [(self.t1,'teacher','teach_one'),(self.t2,'teacher','teach_two'),
                                 (self.s1,'student','student_one'),(self.s2,'student','student_two')]:
            self.assertEqual(self.login(client,role,name).status_code,302)
        self.student_id = self.account_id('student_one')
        self.other_id = self.account_id('student_two')

    def make_class(self,client=None,name='探索班'):
        client = client or self.t1
        res = self.post(client,'/classroom/teacher/create',name=name,description='一起探索地方文化')
        self.assertEqual(res.status_code,302)
        cid = int(res.location.rsplit('/',1)[-1])
        with self.app.app_context():
            code = q('SELECT invite_code FROM edu_classes WHERE id=?',(cid,)).fetchone()['invite_code']
        return cid,code

    def join(self,cid,code,client=None):
        response=self.post(client or self.s1,'/classroom/student/join',invite_code=code)
        self.assertTrue(response.location.endswith(f'/student/{cid}'),response.location)
        return response

    def make_task(self,cid,client=None,title='認識造橋心得',value='3'):
        res=self.post(client or self.t1,f'/classroom/teacher/{cid}/tasks',
                      title=title,instructions='閱讀教材，寫下兩個收穫。',resource_key='culture',
                      due_on='2027-01-15',flower_value=value)
        self.assertEqual(res.status_code,302)
        with self.app.app_context():
            return q('SELECT id FROM edu_tasks WHERE class_id=? ORDER BY id DESC',(cid,)).fetchone()['id']

    def submit(self,cid,tid,client=None,body='我認識了造橋車站和地方工藝。',**extra):
        return self.post(client or self.s1,f'/classroom/student/{cid}/tasks/{tid}/submit',body=body,**extra)

    def submission(self,tid,sid=None):
        with self.app.app_context():
            row=q('SELECT * FROM edu_submissions WHERE task_id=? AND student_id=?',
                  (tid,sid or self.student_id)).fetchone()
            return dict(row) if row else None

    def review(self,cid,tid,submission_id,action='approve',client=None,feedback='做得很好'):
        return self.post(client or self.t1,f'/classroom/teacher/{cid}/tasks/{tid}/review/{submission_id}',action=action,feedback=feedback)

    def flowers(self,sid=None,cid=None):
        with self.app.app_context():
            sql='SELECT COALESCE(SUM(amount),0) AS n FROM edu_flowers WHERE student_id=? AND revoked=0'
            args=(sid or self.student_id,)
            if cid is not None:
                sql+=' AND class_id=?'
                args+=(cid,)
            return q(sql,args).fetchone()['n']

    def test_full_workflow_and_idempotent_approval(self):
        self.assertEqual(self.client.get('/classroom/').status_code,302)
        self.assertIn('班級',self.t1.get('/learning/teacher').get_data(as_text=True))
        self.assertEqual(self.t1.get('/classroom/').status_code,200)
        self.assertEqual(self.s1.get('/classroom/').status_code,200)
        cid,code=self.make_class()
        teacher_page=self.t1.get(f'/classroom/teacher/{cid}').get_data(as_text=True)
        self.assertIn(code,teacher_page)
        self.join(cid,code)
        self.join(cid,code)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_members WHERE class_id=?',(cid,)).fetchone()['n'],1)
        tid=self.make_task(cid,value='3')
        page=self.s1.get(f'/classroom/student/{cid}').get_data(as_text=True)
        self.assertIn('認識造橋心得',page)
        self.assertNotIn(code,page)
        self.assertEqual(self.submit(cid,tid,status='approved',flower_value='999',student_id=self.other_id).status_code,302)
        sub=self.submission(tid)
        self.assertEqual(sub['status'],'pending')
        self.assertEqual(self.flowers(),0)
        self.submit(cid,tid,body='不應覆蓋待審核繳交')
        self.assertNotIn('不應覆蓋',self.submission(tid)['body'])
        self.assertIn('我認識了造橋車站',self.t1.get(f'/classroom/teacher/{cid}/tasks/{tid}').get_data(as_text=True))
        self.assertEqual(self.review(cid,tid,sub['id']).status_code,302)
        self.review(cid,tid,sub['id'])
        self.assertEqual(self.submission(tid)['status'],'approved')
        self.assertEqual(self.flowers(),3)
        self.assertEqual(self.flowers(self.other_id),0)
        self.assertIn('已獲得 3 朵小紅花',self.s1.get(f'/classroom/student/{cid}').get_data(as_text=True))
        self.assertIn('✿ +3',self.s1.get('/classroom/').get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_flowers WHERE submission_id=?',(sub['id'],)).fetchone()['n'],1)

    def test_teacher_review_return_reopen_and_archive(self):
        cid,code=self.make_class()
        self.join(cid,code)
        tid=self.make_task(cid)
        self.submit(cid,tid)
        sid=self.submission(tid)['id']
        self.review(cid,tid,sid,'return',feedback='')
        self.assertEqual(self.submission(tid)['status'],'pending')
        self.review(cid,tid,sid,'return',feedback='請補充心得')
        self.assertEqual(self.submission(tid)['status'],'returned')
        self.assertEqual(self.flowers(),0)
        self.post(self.t1,f'/classroom/teacher/{cid}/tasks/{tid}/state',action='close')
        self.submit(cid,tid,body='補充內容')
        self.assertEqual(self.submission(tid)['status'],'returned')
        self.post(self.t1,f'/classroom/teacher/{cid}/tasks/{tid}/state',action='open')
        self.submit(cid,tid,body='補充內容')
        self.assertEqual(self.submission(tid)['status'],'pending')
        self.assertEqual(self.submission(tid)['id'],sid)
        self.post(self.t1,f'/classroom/teacher/{cid}/settings',action='archive')
        self.assertEqual(self.review(cid,tid,sid).status_code,403)
        self.assertEqual(self.submit(cid,tid).status_code,403)
        self.assertEqual(self.s1.get(f'/classroom/student/{cid}').status_code,200)
        self.post(self.t1,f'/classroom/teacher/{cid}/settings',action='restore')
        self.review(cid,tid,sid)
        self.assertEqual(self.flowers(),3)
        with self.app.app_context():
            self.assertEqual(q('SELECT join_open FROM edu_classes WHERE id=?',(cid,)).fetchone()['join_open'],0)

    def test_cross_role_cross_class_and_private_data(self):
        cid,code=self.make_class(name='班級甲')
        other,other_code=self.make_class(self.t2,'班級乙')
        self.join(cid,code)
        self.join(other,other_code,self.s2)
        tid=self.make_task(cid)
        other_tid=self.make_task(other,self.t2)
        self.submit(cid,tid)
        other_sub=self.submit(other,other_tid,self.s2)
        self.assertEqual(other_sub.status_code,302)
        oid=self.submission(other_tid,self.other_id)['id']
        self.assertEqual(self.t2.get(f'/classroom/teacher/{cid}').status_code,404)
        self.assertEqual(self.s1.get(f'/classroom/student/{other}').status_code,404)
        self.assertEqual(self.s1.get(f'/classroom/teacher/{cid}').status_code,403)
        self.assertEqual(self.t1.get(f'/classroom/student/{cid}').status_code,403)
        self.assertEqual(self.t1.get(f'/classroom/teacher/{cid}/tasks/{other_tid}').status_code,404)
        self.assertEqual(self.submit(cid,other_tid).status_code,404)
        self.assertEqual(self.review(other,other_tid,oid).status_code,404)
        self.assertEqual(self.post(self.t1,f'/classroom/teacher/{other}/settings',action='archive').status_code,404)
        self.assertEqual(self.post(self.s1,f'/classroom/teacher/{cid}/flowers/{self.student_id}',amount=5,reason='努力練習',request_key=secrets.token_hex(24)).status_code,403)
        self.assertEqual(self.post(self.t1,f'/classroom/teacher/{cid}/flowers/{self.other_id}',amount=5,reason='努力練習',request_key=secrets.token_hex(24)).status_code,404)
        self.assertEqual(self.client.get(f'/classroom/student/{cid}').status_code,403)
        self.assertEqual(self.admin_login().status_code,302)
        self.assertEqual(self.client.get(f'/classroom/teacher/{cid}').status_code,403)
        self.assertNotIn('student_two',self.s1.get(f'/classroom/student/{cid}').get_data(as_text=True))
        self.assertNotIn('班級乙',self.s1.get('/classroom/').get_data(as_text=True))
        self.assertEqual(self.flowers(),0)
        self.assertEqual(self.flowers(self.other_id),0)

    def test_join_rotation_remove_restore_and_leave(self):
        cid,code=self.make_class()
        self.join(cid,code)
        self.post(self.t1,f'/classroom/teacher/{cid}/settings',action='rotate')
        with self.app.app_context():
            new_code=q('SELECT invite_code FROM edu_classes WHERE id=?',(cid,)).fetchone()['invite_code']
        self.assertNotEqual(code,new_code)
        response=self.post(self.s2,'/classroom/student/join',invite_code=code)
        self.assertTrue(response.location.endswith('/classroom/'))
        self.post(self.t1,f'/classroom/teacher/{cid}/settings',action='close_join')
        response=self.post(self.s2,'/classroom/student/join',invite_code=new_code)
        self.assertTrue(response.location.endswith('/classroom/'))
        self.post(self.t1,f'/classroom/teacher/{cid}/settings',action='open_join')
        self.join(cid,new_code,self.s2)
        self.post(self.t1,f'/classroom/teacher/{cid}/member/{self.student_id}',action='remove')
        self.assertEqual(self.s1.get(f'/classroom/student/{cid}').status_code,404)
        response=self.post(self.s1,'/classroom/student/join',invite_code=new_code)
        self.assertTrue(response.location.endswith('/classroom/'))
        self.post(self.t1,f'/classroom/teacher/{cid}/member/{self.student_id}',action='restore')
        self.assertEqual(self.s1.get(f'/classroom/student/{cid}').status_code,200)
        self.post(self.s1,f'/classroom/student/{cid}/leave',confirm='yes')
        self.assertEqual(self.s1.get(f'/classroom/student/{cid}').status_code,404)
        self.join(cid,new_code)

    def test_manual_rewards_idempotence_and_revoke_only_manual(self):
        cid,code=self.make_class()
        self.join(cid,code)
        tid=self.make_task(cid)
        self.submit(cid,tid)
        sid=self.submission(tid)['id']
        self.review(cid,tid,sid)
        key=secrets.token_hex(24)
        for _ in range(2):
            self.assertEqual(self.post(self.t1,f'/classroom/teacher/{cid}/flowers/{self.student_id}',
                             amount='2',reason='努力練習',request_key=key).status_code,302)
        self.assertEqual(self.flowers(),5)
        with self.app.app_context():
            manual=q("SELECT id FROM edu_flowers WHERE kind='manual'").fetchone()['id']
            task=q("SELECT id FROM edu_flowers WHERE kind='task'").fetchone()['id']
        self.post(self.t1,f'/classroom/teacher/{cid}/flowers/revoke/{task}',confirm='yes')
        self.assertEqual(self.flowers(),5)
        self.post(self.t1,f'/classroom/teacher/{cid}/flowers/revoke/{manual}',confirm='yes')
        self.post(self.t1,f'/classroom/teacher/{cid}/flowers/revoke/{manual}',confirm='yes')
        self.assertEqual(self.flowers(),3)
        self.assertIn('已撤回',self.s1.get('/classroom/').get_data(as_text=True))

    def test_student_and_teacher_deletion_cascade(self):
        cid,code=self.make_class()
        other,other_code=self.make_class(self.t2,'另班')
        self.join(cid,code)
        self.join(cid,code,self.s2)
        self.join(other,other_code,self.s2)
        tid=self.make_task(cid)
        self.submit(cid,tid)
        self.review(cid,tid,self.submission(tid)['id'])
        self.submit(cid,tid,self.s2)
        self.review(cid,tid,self.submission(tid,self.other_id)['id'])
        self.assertEqual(self.flowers(self.other_id),3)
        # Student account deletion removes only this student's membership and records.
        self.assertEqual(self.post(self.s1,'/account',action='delete',old_password=old.PW,confirm_delete='yes').status_code,302)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_members WHERE student_id=?',(self.student_id,)).fetchone()['n'],0)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_flowers WHERE student_id=?',(self.student_id,)).fetchone()['n'],0)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_submissions WHERE student_id=?',(self.student_id,)).fetchone()['n'],0)
        self.assertEqual(self.flowers(self.other_id),3)
        # Teacher deletion removes only that teacher's classes and their records.
        self.assertEqual(self.post(self.t1,'/account',action='delete',old_password=old.PW,confirm_delete='yes').status_code,302)
        self.assertEqual(self.s2.get(f'/classroom/student/{cid}').status_code,404)
        self.assertEqual(self.s2.get(f'/classroom/student/{other}').status_code,200)
        self.assertEqual(self.flowers(self.other_id),0)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_tasks WHERE class_id=?',(cid,)).fetchone()['n'],0)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM users').fetchone()['n'],2)

    def test_validation_moderation_and_csrf(self):
        self.assertEqual(self.t1.post('/classroom/teacher/create',data={'name':'不應成立'}).status_code,400)
        res=self.post(self.t1,'/classroom/teacher/create',name='測試違規詞',description='')
        self.assertTrue(res.location.endswith('/classroom/'))
        cid,code=self.make_class()
        self.join(cid,code)
        for amount,due in [('99','2027-01-01'),('2','not-date')]:
            self.post(self.t1,f'/classroom/teacher/{cid}/tasks',title='錯誤任務',instructions='請寫心得',
                resource_key='culture',due_on=due,flower_value=amount)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_tasks WHERE class_id=?',(cid,)).fetchone()['n'],0)
        tid=self.make_task(cid)
        self.submit(cid,tid,body='student@example.test')
        self.assertIsNone(self.submission(tid))
        self.submit(cid,tid,body='測試違規詞')
        self.assertIsNone(self.submission(tid))
        self.submit(cid,tid,body='良好心得')
        self.assertEqual(self.submission(tid)['status'],'pending')

    def test_concurrent_approval_exactly_once(self):
        cid,code=self.make_class()
        self.join(cid,code)
        tid=self.make_task(cid)
        self.submit(cid,tid)
        sid=self.submission(tid)['id']
        another=self.app.test_client()
        self.assertEqual(self.login(another,'teacher','teach_one').status_code,302)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(self.review,cid,tid,sid,'approve',client) for client in (self.t1,another)]
            self.assertTrue(all(f.result(timeout=20).status_code==302 for f in futures))
        self.assertEqual(self.flowers(),3)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_flowers WHERE submission_id=?',(sid,)).fetchone()['n'],1)

    def test_v31_upgrade_keeps_existing_accounts_and_sessions(self):
        # Simulate the pre-V3.2 DB by removing ONLY new tables in this disposable test DB.
        # Existing V3.1 education accounts, sessions and old users remain.
        with self.app.app_context():
            for table in ('edu_creative_submissions','edu_creative_drafts','edu_language_cards',
                          'edu_book_shelf','edu_books','edu_flowers','edu_submissions','edu_tasks','edu_members','edu_classes'):
                q('DROP TABLE '+table)
            q("DELETE FROM moderation_meta WHERE key='seed_v33_books'")
            db().commit()
        token=self.s1.get_cookie('zaoqiao_v31').value
        restarted=create_app(dict(self.app.config))
        existing=restarted.test_client()
        existing.set_cookie('zaoqiao_v31',token)
        self.assertEqual(existing.get('/health').data,b'ok')
        self.assertEqual(existing.get('/learning/student').status_code,200)
        self.assertEqual(existing.get('/classroom/').status_code,200)
        with restarted.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM education_accounts').fetchone()['n'],4)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_classes').fetchone()['n'],0)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM users').fetchone()['n'],2)


if __name__=='__main__':
    unittest.main()
