"""V3.3 isolation, seed migration, public catalogue, admin and reading tasks."""
import unittest
from app import create_app
from database import q, db
from library import safe_url
from library_catalog import BOOKS
import test_app as old
import test_classroom as tc


class TestLibrary(unittest.TestCase):
    # Reuse V3.2 fixture and helper methods without inheriting its test suite.
    setUp=tc.TestClassroom.setUp
    tearDown=tc.TestClassroom.tearDown
    post=tc.TestClassroom.post
    login=tc.TestClassroom.login
    admin_login=tc.TestClassroom.admin_login
    account_id=tc.TestClassroom.account_id
    make_class=tc.TestClassroom.make_class
    join=tc.TestClassroom.join
    submit=tc.TestClassroom.submit
    submission=tc.TestClassroom.submission
    review=tc.TestClassroom.review
    flowers=tc.TestClassroom.flowers

    def book_id(self,key='468503'):
        with self.app.app_context():
            return q('SELECT id FROM edu_books WHERE seed_key=?',(key,)).fetchone()['id']

    def admin(self):
        a=self.app.test_client()
        self.assertEqual(self.admin_login(a).status_code,302)
        return a

    def form(self,**changes):
        data=dict(title='課堂測試書',author='測試作者',publisher='測試出版單位',
                  pub_year='2025',pages='10',category='地方文化',age_group='國小高年級',
                  summary='測試館藏',reading_prompt='閱讀並寫心得',isbn='',
                  official_url='https://miaolilib.ebook.hyread.com.tw/bookDetail.jsp?id=9999',preview_url='')
        data.update(changes)
        return data

    def test_five_seed_books_search_and_media(self):
        for path in ('/info/library','/library/'):
            page=self.client.get(path)
            self.assertEqual(page.status_code,200)
            for key,title,*_ in BOOKS:
                self.assertIn(title,page.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_books').fetchone()['n'],5)
        for key,title,*_ in BOOKS:
            page=self.client.get('/library/book/'+str(self.book_id(key)))
            content=page.get_data(as_text=True)
            self.assertIn(title,content)
            self.assertIn('bookDetail.jsp?id='+key,content)
            self.assertIn(f'/library/media/{self.book_id(key)}/cover.webp',content)
            self.assertIn(f'/library/media/{self.book_id(key)}/qr.webp',content)
            self.assertNotIn('<iframe',content)
            self.assertNotIn('sid=',content)
            for suffix in ('cover','qr'):
                with self.client.get(f'/library/media/{self.book_id(key)}/{suffix}.webp') as image_response:
                    self.assertEqual(image_response.status_code,200)
        result=self.client.get('/library/',query_string={'q':'頭份','category':'地方文化'}).get_data(as_text=True)
        self.assertIn('頭份土牛沒有牛',result)
        self.assertNotIn('難忘鄉情',result)
        self.assertNotIn('起腳花',result)
        self.assertIn('找不到',self.client.get('/library/',query_string={'q':'%'}).get_data(as_text=True))
        self.assertEqual(self.client.get('/library/?category=bogus').status_code,400)

    def test_private_favorite_journal_and_delete(self):
        bid=self.book_id()
        detail=f'/library/book/{bid}'
        for _ in range(2):
            self.assertEqual(self.post(self.s1,detail+'/favorite',favorite='1').status_code,302)
        self.post(self.s1,detail+'/journal',reading_state='finished',reflection='我的私人閱讀測試心得',
                  student_id=self.other_id,amount='999')
        self.assertIn('我的私人閱讀測試心得',self.s1.get('/library/mine').get_data(as_text=True))
        self.assertNotIn('我的私人閱讀測試心得',self.s2.get(detail).get_data(as_text=True))
        self.assertNotIn('我的私人閱讀測試心得',self.s2.get('/library/mine').get_data(as_text=True))
        self.assertNotIn('我的私人閱讀測試心得',self.t1.get(detail).get_data(as_text=True))
        self.assertNotIn('我的私人閱讀測試心得',self.admin().get('/library/admin').get_data(as_text=True))
        self.assertEqual(self.t1.get('/library/mine').status_code,403)
        self.assertEqual(self.client.get('/library/mine').status_code,403)
        self.assertEqual(self.flowers(),0)
        self.post(self.s1,detail+'/favorite',favorite='0')
        with self.app.app_context():
            rows=q('SELECT * FROM edu_book_shelf').fetchall()
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['student_id'],self.student_id)
            self.assertEqual(rows[0]['favorite'],0)
            self.assertEqual(rows[0]['reading_state'],'finished')
        self.post(self.s2,detail+'/forget',confirm='yes')
        self.assertIn('我的私人閱讀測試心得',self.s1.get('/library/mine').get_data(as_text=True))
        self.assertEqual(self.post(self.s1,detail+'/forget',confirm='yes').status_code,302)
        self.assertNotIn('我的私人閱讀測試心得',self.s1.get('/library/mine').get_data(as_text=True))

    def test_admin_only_and_validation(self):
        bid=self.book_id()
        for c in (self.client,self.t1,self.s1):
            self.assertEqual(c.get('/library/admin').status_code,403)
            self.assertEqual(self.post(c,'/library/admin/create',**self.form()).status_code,403)
            self.assertEqual(self.post(c,f'/library/admin/book/{bid}/state',action='archive').status_code,403)
        a=self.admin()
        self.assertEqual(a.get('/library/admin').status_code,200)
        self.assertEqual(a.get(f'/library/admin/book/{bid}').status_code,200)
        self.assertEqual(a.post('/library/admin/create',data=self.form()).status_code,400)
        for link in ('javascript:alert(1)','https://miaolilib.ebook.hyread.com.tw@evil.example/bookDetail.jsp?id=1',
              'https://miaolilib.ebook.hyread.com.tw/openbook2.jsp?sid=123',
              'https://miaolilib.ebook.hyread.com.tw/bookDetail.jsp?id=1&sid=2',
              'http://miaolilib.ebook.hyread.com.tw/bookDetail.jsp?id=1'):
            self.post(a,'/library/admin/create',**self.form(official_url=link))
        self.post(a,'/library/admin/create',**self.form(preview_url='https://lib.miaoli.gov.tw/test.pdf'))
        self.post(a,'/library/admin/create',**self.form(preview_url='https://evil.example/test.pdf',preview_authorized='yes'))
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_books').fetchone()['n'],5)
        self.post(a,'/library/admin/create',**self.form())
        with self.app.app_context():
            new=q("SELECT * FROM edu_books WHERE title='課堂測試書'").fetchone()
            new_id=new['id']
            self.assertEqual(new['cover_visible'],0)
        self.post(a,f'/library/admin/book/{new_id}',**self.form(title='測試修改書',
            preview_url='https://lib.miaoli.gov.tw/test.pdf',preview_authorized='yes'))
        response=self.client.get(f'/library/book/{new_id}')
        self.assertIn('測試修改書',response.get_data(as_text=True))
        self.assertIn('iframe',response.get_data(as_text=True))
        self.assertIn('frame-src https://lib.miaoli.gov.tw',response.headers['Content-Security-Policy'])
        self.post(a,f'/library/admin/book/{new_id}',**self.form(title='測試修改書'))
        self.assertNotIn('<iframe',self.client.get(f'/library/book/{new_id}').get_data(as_text=True))

    def test_classroom_reading_task_and_archive(self):
        bid=self.book_id()
        cid,code=self.make_class()
        self.join(cid,code)
        details=self.t1.get(f'/library/book/{bid}').get_data(as_text=True)
        self.assertIn(f'/classroom/teacher/{cid}?book_id={bid}#tasks',details)
        self.assertNotIn(f'/classroom/teacher/{cid}?book_id=',self.t2.get(f'/library/book/{bid}').get_data(as_text=True))
        self.assertIn(f'value="book:{bid}" selected',self.t1.get(f'/classroom/teacher/{cid}?book_id={bid}').get_data(as_text=True))
        payload=dict(title='閱讀起腳花',instructions='閱讀並撰寫心得',resource_key=f'book:{bid}',flower_value='3',due_on='')
        self.assertEqual(self.post(self.t2,f'/classroom/teacher/{cid}/tasks',**payload).status_code,404)
        self.post(self.t1,f'/classroom/teacher/{cid}/tasks',**payload)
        with self.app.app_context():
            tid=q('SELECT id FROM edu_tasks WHERE class_id=?',(cid,)).fetchone()['id']
        self.assertIn(f'/library/book/{bid}',self.s1.get(f'/classroom/student/{cid}').get_data(as_text=True))
        self.assertIn(f'/library/book/{bid}',self.t1.get(f'/classroom/teacher/{cid}/tasks/{tid}').get_data(as_text=True))
        self.post(self.s1,f'/library/book/{bid}/favorite',favorite='1')
        self.submit(cid,tid,body='我從閱讀了解了地方文化。')
        self.assertEqual(self.flowers(),0)
        sub=self.submission(tid)
        self.review(cid,tid,sub['id'])
        self.review(cid,tid,sub['id'])
        self.assertEqual(self.flowers(),3)
        a=self.admin()
        self.post(a,f'/library/admin/book/{bid}/state',action='archive')
        self.assertEqual(self.client.get(f'/library/book/{bid}').status_code,404)
        self.assertEqual(self.client.get(f'/library/media/{bid}/cover.webp').status_code,404)
        self.assertEqual(self.client.get(f'/library/media/{bid}/qr.webp').status_code,404)
        self.assertNotIn('起腳花',self.client.get('/library/').get_data(as_text=True))
        self.assertIn('已下架',self.s1.get('/library/mine').get_data(as_text=True))
        self.assertIn('此書已下架',self.s1.get(f'/classroom/student/{cid}').get_data(as_text=True))
        self.post(self.t1,f'/classroom/teacher/{cid}/tasks',**payload)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_tasks WHERE class_id=?',(cid,)).fetchone()['n'],1)
        self.assertEqual(self.flowers(),3)
        self.post(a,f'/library/admin/book/{bid}/state',action='restore')
        self.assertEqual(self.client.get(f'/library/book/{bid}').status_code,200)

    def test_student_csrf_moderation_and_status(self):
        bid=self.book_id(); detail=f'/library/book/{bid}'
        self.assertEqual(self.s1.post(detail+'/journal',data={'reading_state':'finished'}).status_code,400)
        self.assertEqual(self.post(self.s1,detail+'/journal',reading_state='other').status_code,400)
        for client in (self.t1,self.client,self.admin()):
            self.assertEqual(self.post(client,detail+'/journal',reading_state='reading').status_code,403)
        for note in ('測試違規詞','a@example.com','字'*1501):
            self.post(self.s1,detail+'/journal',reading_state='reading',reflection=note)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_book_shelf').fetchone()['n'],0)
        self.post(self.s1,detail+'/journal',reading_state='reading',reflection='我想了解文化。')
        self.post(self.s1,'/account',action='delete',old_password=old.PW,confirm_delete='yes')
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_book_shelf').fetchone()['n'],0)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_books').fetchone()['n'],5)

    def test_v32_upgrade_seed_idempotent_and_retains_class(self):
        cid,code=self.make_class()
        self.join(cid,code)
        with self.app.app_context():
            q('DROP TABLE edu_creative_submissions')
            q('DROP TABLE edu_creative_drafts')
            q('DROP TABLE edu_language_cards')
            q('DROP TABLE edu_book_shelf')
            q('DROP TABLE edu_books')
            q("DELETE FROM moderation_meta WHERE key='seed_v33_books'")
            db().commit()
        token=self.s1.get_cookie('zaoqiao_v31').value
        fresh=create_app(dict(self.app.config))
        c=fresh.test_client();c.set_cookie('zaoqiao_v31',token)
        self.assertEqual(c.get('/health').data,b'ok')
        self.assertEqual(c.get(f'/classroom/student/{cid}').status_code,200)
        with fresh.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_books').fetchone()['n'],5)
            q("UPDATE edu_books SET active=0,title='已修改書名' WHERE seed_key='468503'")
            db().commit()
        fresh2=create_app(dict(self.app.config))
        self.assertEqual(fresh2.test_client().get('/health').data,b'ok')
        with fresh2.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_books').fetchone()['n'],5)
            r=q("SELECT title,active FROM edu_books WHERE seed_key='468503'").fetchone()
            self.assertEqual((r['title'],r['active']),('已修改書名',0))
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_members').fetchone()['n'],1)

if __name__=='__main__':
    unittest.main()
