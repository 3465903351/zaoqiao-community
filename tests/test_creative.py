"""V3.5 regression tests for private works, class submissions, and gallery."""
import unittest
from app import create_app
from database import q,db,ensure_schema
from creative import snapshot_body
import test_app as old
import test_classroom as cls

class TestCreative(unittest.TestCase):
    setUp=cls.TestClassroom.setUp
    tearDown=cls.TestClassroom.tearDown
    post=old.TestV31.post
    login=old.TestV31.login
    admin_login=old.TestV31.admin_login
    account_id=old.TestV31.account_id
    make_class=cls.TestClassroom.make_class
    make_task=cls.TestClassroom.make_task
    join=cls.TestClassroom.join
    submit=cls.TestClassroom.submit
    submission=cls.TestClassroom.submission
    review=cls.TestClassroom.review
    flowers=cls.TestClassroom.flowers

    def read(self,client,path):
        r=client.get(path)
        self.assertEqual(r.status_code,200)
        return r.get_data(as_text=True)

    def payload(self,**kw):
        return dict({'title':'茶香故事測試','kind':'story','topic':'tea','dialect':'sixian',
                     'zh_text':'今天喝茶。','hak_text':'茶葉、食茶。','notes':'私人說明不公開'},**kw)

    def new_work(self,client=None,**kw):
        r=self.post(client or self.s1,'/creative/new',**self.payload(**kw))
        self.assertEqual(r.status_code,302)
        self.assertIn('/creative/draft/',r.location)
        return int(r.location.rsplit('/',1)[-1])

    def creative_task(self,cid,client=None):
        r=self.post(client or self.t1,f'/classroom/teacher/{cid}/tasks',title='客語創作測試',
            instructions='以造橋為題寫一篇客語故事或歌謠。',resource_key='creative',flower_value='3')
        self.assertEqual(r.status_code,302)
        with self.app.app_context():
            return q('SELECT id FROM edu_tasks WHERE class_id=? ORDER BY id DESC',(cid,)).fetchone()['id']

    def hand_in(self,cid,tid,wid,client=None,consent='no',**extra):
        return self.post(client or self.s1,f'/creative/class/{cid}/task/{tid}/submit',
            draft_id=str(wid),consent=consent,**extra)

    def feature(self,cid,tid,sid,client=None,action='feature'):
        return self.post(client or self.t1,f'/creative/gallery/{cid}/task/{tid}/{sid}',action=action)

    def snapshot(self,sid):
        with self.app.app_context():
            row=q('SELECT * FROM edu_creative_submissions WHERE submission_id=?',(sid,)).fetchone()
            return dict(row) if row else None

    def test_private_editor_two_genres_and_export(self):
        for url in ('/info/creative','/creative/'):
            self.assertIn('客語故事',self.read(self.client,url))
        self.assertEqual(self.client.get('/creative/new').status_code,403)
        self.assertEqual(self.t1.get('/creative/new').status_code,403)
        self.assertEqual(self.s1.get('/creative/new?kind=invalid').status_code,400)
        self.assertEqual(self.s1.post('/creative/new',data=self.payload()).status_code,400)
        self.admin_login(self.client)
        self.assertEqual(self.client.get('/creative/new').status_code,403)
        page=self.read(self.s1,'/creative/new?kind=song&topic=station')
        self.assertIn('歌謠提示',page)
        self.assertIn('value="song" selected',page)
        self.assertIn('shid2 pon33',page)
        w=self.new_work(title='私人作品甲')
        song=self.new_work(kind='song',title='私人歌謠',dialect='zhaoan',hak_text='')
        self.assertIn('私人歌謠',self.read(self.s1,'/creative/'))
        for c in (self.s2,self.t1,self.t2,self.client):
            self.assertNotIn('私人作品甲',self.read(c,'/creative/'))
            self.assertIn(c.get(f'/creative/draft/{w}').status_code,(403,404))
            self.assertIn(c.get(f'/creative/draft/{w}/export').status_code,(403,404))
        self.assertEqual(self.post(self.s2,f'/creative/draft/{w}',**self.payload()).status_code,404)
        self.assertEqual(self.post(self.s2,f'/creative/draft/{w}/delete',confirm='yes').status_code,404)
        body=self.read(self.s1,f'/creative/draft/{w}')
        self.assertIn('私人作品甲',body)
        self.assertIn('no-store',self.s1.get(f'/creative/draft/{w}').headers['Cache-Control'])
        r=self.post(self.s1,f'/creative/draft/{w}',**self.payload(title='已修改作品',hak_text='<script>alert(1)</script>'))
        self.assertEqual(r.status_code,302)
        body=self.read(self.s1,f'/creative/draft/{w}')
        self.assertIn('&lt;script&gt;',body)
        self.assertNotIn('<script>alert(1)</script>',body)
        r=self.s1.get(f'/creative/draft/{w}/export')
        self.assertEqual(r.status_code,200)
        self.assertIn('attachment',r.headers['Content-Disposition'])
        self.assertIn('已修改作品',r.get_data(as_text=True))
        self.assertEqual(self.post(self.s1,f'/creative/draft/{song}/delete',confirm='yes').status_code,302)
        self.assertEqual(self.s1.get(f'/creative/draft/{song}').status_code,404)
        self.assertEqual(self.flowers(),0)

    def test_validation_moderation_and_draft_quota(self):
        for changes in ({'title':''},{'title':'x'*61},{'hak_text':'x'*701},
                        {'dialect':'fake'},{'kind':'fake'},{'topic':'fake'},
                        {'zh_text':'測試違規詞'},{'notes':'contact@example.test'},
                        {'hak_text':'http://example.test/'},{'hak_text':'0912-345-678'}):
            r=self.post(self.s1,'/creative/new',**self.payload(**changes))
            self.assertEqual(r.status_code,400,changes)
        w=self.new_work()
        # Error leaves prior saved draft intact.
        r=self.post(self.s1,f'/creative/draft/{w}',**self.payload(title='不該儲存',notes='測試違規詞'))
        self.assertEqual(r.status_code,400)
        self.assertIn('茶香故事測試',self.read(self.s1,f'/creative/draft/{w}'))
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_creative_drafts').fetchone()['n'],1)
            for i in range(29):
                q("""INSERT INTO edu_creative_drafts(student_id,title,kind,topic,dialect)
                    VALUES(?,?,'story','free','sixian')""",(self.student_id,f'草稿{i}'))
            db().commit()
        r=self.post(self.s1,'/creative/new',**self.payload())
        self.assertTrue(r.location.endswith('/creative/'))
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_creative_drafts').fetchone()['n'],30)

    def test_submission_snapshot_review_gallery_consent(self):
        cid,code=self.make_class(name='創作班甲')
        self.join(cid,code)
        self.join(cid,code,self.s2)
        w=self.new_work(title='茶香作品甲')
        tid=self.creative_task(cid)
        teacher=self.read(self.t1,'/creative/')
        self.assertIn(f'/classroom/teacher/{cid}?creative=1#tasks',teacher)
        self.assertIn('value="creative" selected',self.read(self.t1,f'/classroom/teacher/{cid}?creative=1'))
        page=self.read(self.s1,f'/classroom/student/{cid}')
        self.assertIn(f'/creative/class/{cid}/task/{tid}',page)
        self.assertIn('茶香作品甲',self.read(self.s1,f'/creative/class/{cid}/task/{tid}'))
        self.assertNotIn('茶香作品甲',self.read(self.s2,f'/creative/class/{cid}/task/{tid}'))
        self.assertEqual(self.hand_in(cid,tid,w,self.s2).status_code,404)
        self.assertEqual(self.hand_in(cid,tid,w,consent='yes',status='approved',flower_value='999').status_code,302)
        s=self.submission(tid)
        self.assertEqual(s['status'],'pending')
        self.assertEqual(self.flowers(),0)
        self.assertEqual(s['body'],snapshot_body(self.snapshot(s['id'])))
        self.assertIn('茶香作品甲',self.read(self.t1,f'/classroom/teacher/{cid}/tasks/{tid}'))
        self.feature(cid,tid,s['id'])
        self.assertEqual(self.snapshot(s['id'])['featured'],0)
        self.assertNotIn('茶香作品甲',self.read(self.s2,f'/creative/gallery/{cid}'))
        # Update draft without mutating immutable submitted copy.
        self.post(self.s1,f'/creative/draft/{w}',**self.payload(title='新版私人作品'))
        self.hand_in(cid,tid,w,consent='yes')
        self.assertIn('茶香作品甲',self.submission(tid)['body'])
        self.assertNotIn('新版私人作品',self.submission(tid)['body'])
        self.review(cid,tid,s['id'])
        self.review(cid,tid,s['id'])
        self.assertEqual(self.flowers(),3)
        self.assertNotIn('茶香作品甲',self.read(self.s2,f'/creative/gallery/{cid}'))
        self.feature(cid,tid,s['id'])
        page=self.read(self.s2,f'/creative/gallery/{cid}')
        self.assertIn('茶香作品甲',page)
        self.assertNotIn('私人說明不公開',page)
        self.assertNotIn('student_one',page)
        self.assertNotIn('做得很好',page)
        self.assertEqual(self.t2.get(f'/creative/gallery/{cid}').status_code,404)
        self.assertEqual(self.feature(cid,tid,s['id'],self.t2).status_code,404)
        self.assertEqual(self.post(self.s2,f'/creative/submission/{s["id"]}/consent',action='withdraw').status_code,404)
        self.post(self.s1,f'/creative/draft/{w}/delete',confirm='yes')
        self.assertIn('茶香作品甲',self.read(self.s2,f'/creative/gallery/{cid}'))
        self.post(self.s1,f'/creative/submission/{s["id"]}/consent',action='withdraw')
        self.assertNotIn('茶香作品甲',self.read(self.s2,f'/creative/gallery/{cid}'))
        self.assertEqual(self.snapshot(s['id'])['featured'],0)
        self.assertEqual(self.flowers(),3)

    def test_return_resubmit_without_consent_then_allow(self):
        cid,code=self.make_class()
        self.join(cid,code);self.join(cid,code,self.s2)
        tid=self.creative_task(cid)
        w=self.new_work(kind='song',title='歌謠第一次')
        self.hand_in(cid,tid,w,consent='yes')
        s=self.submission(tid)
        self.review(cid,tid,s['id'],action='return',feedback='請增加一句客語')
        self.assertIn('請增加一句客語',self.read(self.s1,'/creative/'))
        self.post(self.s1,f'/creative/draft/{w}',**self.payload(kind='song',title='歌謠第二次'))
        self.hand_in(cid,tid,w,consent='no')
        self.assertEqual(self.submission(tid)['id'],s['id'])
        self.assertEqual(self.submission(tid)['status'],'pending')
        self.assertEqual(self.snapshot(s['id'])['title'],'歌謠第二次')
        self.assertEqual(self.snapshot(s['id'])['consent'],0)
        self.review(cid,tid,s['id'])
        self.assertEqual(self.flowers(),3)
        self.feature(cid,tid,s['id'])
        self.assertNotIn('歌謠第二次',self.read(self.s2,f'/creative/gallery/{cid}'))
        self.post(self.s1,f'/creative/submission/{s["id"]}/consent',action='allow')
        self.assertNotIn('歌謠第二次',self.read(self.s2,f'/creative/gallery/{cid}'))
        self.feature(cid,tid,s['id'])
        self.assertIn('歌謠第二次',self.read(self.s2,f'/creative/gallery/{cid}'))
        self.feature(cid,tid,s['id'],action='hide')
        self.assertNotIn('歌謠第二次',self.read(self.s2,f'/creative/gallery/{cid}'))
        self.assertEqual(self.flowers(),3)

    def test_closed_archived_cross_class_and_legacy_write(self):
        cid,code=self.make_class()
        other,other_code=self.make_class(self.t2)
        self.join(cid,code)
        self.join(other,other_code,self.s2)
        tid=self.creative_task(cid)
        tid2=self.creative_task(other,self.t2)
        normal=self.make_task(cid)
        w=self.new_work(hak_text='')
        self.assertEqual(self.hand_in(cid,tid,w).status_code,302)
        self.assertIsNone(self.submission(tid))
        self.post(self.s1,f'/creative/draft/{w}',**self.payload())
        self.assertEqual(self.hand_in(other,tid2,w).status_code,404)
        self.assertEqual(self.hand_in(cid,tid2,w).status_code,404)
        self.assertEqual(self.hand_in(cid,normal,w).status_code,404)
        self.assertEqual(self.submit(cid,tid).status_code,302)
        self.assertIsNone(self.submission(tid))
        self.post(self.t1,f'/classroom/teacher/{cid}/tasks/{tid}/state',action='close')
        self.hand_in(cid,tid,w)
        self.assertIsNone(self.submission(tid))
        self.post(self.t1,f'/classroom/teacher/{cid}/tasks/{tid}/state',action='open')
        self.hand_in(cid,tid,w,consent='yes')
        s=self.submission(tid)
        self.review(cid,tid,s['id'])
        self.feature(cid,tid,s['id'])
        self.post(self.s1,f'/classroom/student/{cid}/leave',confirm='yes')
        self.assertEqual(self.s1.get(f'/creative/gallery/{cid}').status_code,404)
        self.assertNotIn('茶香故事測試',self.read(self.t1,f'/creative/gallery/{cid}'))
        self.assertEqual(self.post(self.s1,f'/creative/submission/{s["id"]}/consent',action='withdraw').status_code,302)
        self.join(cid,code)
        self.assertNotIn('茶香故事測試',self.read(self.t1,f'/creative/gallery/{cid}'))
        self.post(self.t1,f'/classroom/teacher/{cid}/settings',action='archive')
        self.assertEqual(self.s1.get(f'/creative/gallery/{cid}').status_code,403)
        self.assertEqual(self.hand_in(cid,tid,w).status_code,403)

    def test_cascade_migration_and_prior_data(self):
        cid,code=self.make_class();self.join(cid,code)
        with self.app.app_context():
            book=q('SELECT id FROM edu_books WHERE seed_key=?',('468508',)).fetchone()['id']
            q('INSERT INTO edu_book_shelf(student_id,book_id,favorite) VALUES(?,?,1)',(self.student_id,book))
            q("INSERT INTO edu_language_cards(student_id,term_id,dialect,favorite) VALUES(?,'tea','sixian',1)",(self.student_id,))
            q('DROP TABLE edu_creative_submissions')
            q('DROP TABLE edu_creative_drafts')
            db().commit()
        newapp=create_app(dict(self.app.config))
        self.assertEqual(newapp.test_client().get('/health').data,b'ok')
        with newapp.app_context():
            ensure_schema()
            self.assertEqual(q('SELECT favorite FROM edu_language_cards WHERE student_id=?',(self.student_id,)).fetchone()['favorite'],1)
            self.assertEqual(q('SELECT favorite FROM edu_book_shelf WHERE student_id=?',(self.student_id,)).fetchone()['favorite'],1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_members WHERE class_id=?',(cid,)).fetchone()['n'],1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_creative_drafts').fetchone()['n'],0)
        w=self.new_work()
        tid=self.creative_task(cid)
        self.hand_in(cid,tid,w,consent='yes')
        sub=self.submission(tid)
        self.review(cid,tid,sub['id'])
        self.feature(cid,tid,sub['id'])
        self.assertEqual(self.post(self.s1,'/account',action='delete',old_password=old.PW,confirm_delete='yes').status_code,302)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_creative_drafts').fetchone()['n'],0)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_creative_submissions').fetchone()['n'],0)

    def test_moderation_rechecked_and_unauthorized_gallery(self):
        cid,code=self.make_class();self.join(cid,code);self.join(cid,code,self.s2)
        tid=self.creative_task(cid)
        w=self.new_work(title='新敏感詞測試')
        with self.app.app_context():
            q('INSERT INTO moderation_words(word) VALUES(?)',('新敏感詞測試',));db().commit()
        self.hand_in(cid,tid,w,consent='yes')
        self.assertIsNone(self.submission(tid))
        w2=self.new_work(title='另一作品測試')
        self.hand_in(cid,tid,w2,consent='yes')
        sid=self.submission(tid)['id']
        self.review(cid,tid,sid);self.feature(cid,tid,sid)
        self.assertIn('另一作品測試',self.read(self.s2,f'/creative/gallery/{cid}'))
        with self.app.app_context():
            q('INSERT INTO moderation_words(word) VALUES(?)',('另一作品測試',));db().commit()
        self.assertNotIn('另一作品測試',self.read(self.s2,f'/creative/gallery/{cid}'))
        self.assertEqual(self.client.get(f'/creative/gallery/{cid}').status_code,403)
        self.assertEqual(self.s1.post(f'/creative/submission/{sid}/consent',data={'action':'withdraw'}).status_code,400)
        self.assertEqual(self.feature(cid,tid,sid,self.s1).status_code,403)
