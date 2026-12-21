"""V3.4 regression: vocabulary accuracy, practice, access and upgrade."""
import unittest
from app import create_app
from database import q, db, ensure_schema
from language_data import TERMS, DIALECTS
from language import lookup
import test_classroom as cls
import test_app as old

class TestLanguage(unittest.TestCase):
    setUp=cls.TestClassroom.setUp
    tearDown=cls.TestClassroom.tearDown
    post=old.TestV31.post
    login=old.TestV31.login
    account_id=old.TestV31.account_id
    admin_login=old.TestV31.admin_login
    make_class=cls.TestClassroom.make_class
    join=cls.TestClassroom.join
    submit=cls.TestClassroom.submit
    submission=cls.TestClassroom.submission
    review=cls.TestClassroom.review
    flowers=cls.TestClassroom.flowers

    def read(self,client,path):
        r=client.get(path)
        self.assertEqual(r.status_code,200)
        return r.get_data(as_text=True)

    def practice(self,client,correct=True,dialect='sixian'):
        self.read(client,'/language/quiz?dialect='+dialect)
        with client.session_transaction() as s:
            question=s['language_question'].copy()
        choice=question['term'] if correct else next(x for x in question['choices'] if x!=question['term'])
        answer=self.post(client,'/language/quiz',token=question['token'],choice=choice)
        self.assertEqual(answer.status_code,200)
        self.assertIn('答對了' if correct else '再複習一次',answer.get_data(as_text=True))
        return question,choice

    def test_verified_lexicon_and_direction(self):
        self.assertGreaterEqual(len(TERMS),23)
        for t in TERMS.values():
            self.assertEqual(set(t['hak']),set(DIALECTS))
            self.assertIn(t['id'],[x['id'] for x in lookup(t['zh'],'zh','sixian')])
            self.assertIn(t['id'],[x['id'] for x in lookup(t['nan'],'nan','sixian')])
            self.assertIn(t['id'],[x['id'] for x in lookup(t['tailo'],'nan','sixian')])
            for d in DIALECTS:
                self.assertIn(t['id'],[x['id'] for x in lookup(t['hak'][d]['roman'],'hak',d)])
            self.assertTrue(t['hak_url'].startswith('https://elearning.hakka.gov.tw/'))
            self.assertTrue(t['tai_url'].startswith('https://sutian.moe.edu.tw/'))
        self.assertEqual(TERMS['eat']['hak']['sixian']['roman'],'siid5 fan55')
        self.assertEqual(TERMS['eat']['hak']['hailu']['roman'],'shid2 pon33')
        self.assertEqual(TERMS['eat']['hak']['zhaoan']['roman'],'shied43 pon55')
        self.assertEqual(lookup('我今天要去造橋車站','zh','sixian'),[])
        for d, name in DIALECTS.items():
            body=self.read(self.client,'/language/?q=吃飯&source=zh&target=hak&dialect='+d)
            self.assertIn(name,body)
            self.assertIn(TERMS['eat']['hak'][d]['roman'],body)
        self.assertIn('房屋',self.read(self.client,'/language/?q=厝&source=nan&target=zh'))
        self.assertIn('tsia̍h-pn̄g',self.read(self.client,'/language/?q=食飯&source=hak&target=nan'))
        self.assertIn('目前詞庫尚未收錄',self.read(self.client,'/language/?q=未收錄長句'))
        self.assertEqual(self.client.get('/language/?dialect=fake').status_code,400)

    def test_public_routes_and_teacher_class_links(self):
        for path in ('/info/hakka','/language/','/language/cards','/language/quiz'):
            self.read(self.client,path)
        self.assertEqual(self.client.get('/language/mine').status_code,403)
        c,_=self.make_class(name='語言練習甲')
        other,_=self.make_class(self.t2,name='不應出現的班名')
        page=self.read(self.t1,'/language/')
        self.assertIn('語言練習甲',page)
        self.assertNotIn('不應出現的班名',page)
        self.assertIn(f'/classroom/teacher/{c}?language=1#tasks',page)
        self.assertIn('value="hakka" selected',self.read(self.t1,f'/classroom/teacher/{c}?language=1'))
        self.assertEqual(self.t1.get(f'/classroom/teacher/{other}').status_code,404)

    def test_private_progress_role_csrf_and_cascade(self):
        for bad in (self.client,self.t1,self.t2):
            self.assertEqual(self.post(bad,'/language/cards/eat',dialect='sixian',action='save').status_code,403)
        self.assertEqual(self.s1.post('/language/cards/eat',data={'dialect':'sixian','action':'save'}).status_code,400)
        for action in ('save','known'):
            self.assertEqual(self.post(self.s1,'/language/cards/eat',dialect='sixian',action=action,
                                       student_id=self.other_id).status_code,302)
        self.assertIn('★ 已收藏',self.read(self.s1,'/language/mine'))
        self.assertNotIn('★ 已收藏',self.read(self.s2,'/language/mine'))
        self.assertNotIn('★ 已收藏',self.read(self.s1,'/language/mine?dialect=hailu'))
        self.assertEqual(self.t1.get('/language/mine').status_code,403)
        self.assertEqual(self.post(self.s1,'/language/cards/unknown',dialect='sixian',action='save').status_code,400)
        self.post(self.s1,'/language/cards/eat',dialect='sixian',action='unsave')
        with self.app.app_context():
            row=q('SELECT * FROM edu_language_cards WHERE student_id=?',(self.student_id,)).fetchone()
            self.assertEqual(row['favorite'],0)
            self.assertEqual(row['learning_state'],'known')
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_language_cards WHERE student_id=?',(self.other_id,)).fetchone()['n'],0)
        self.post(self.s1,'/language/cards/eat',dialect='sixian',action='clear')
        self.assertNotIn('已熟悉（自評）',self.read(self.s1,'/language/mine'))
        self.post(self.s1,'/language/cards/eat',dialect='hailu',action='save')
        res=self.post(self.s1,'/account',action='delete',old_password=old.PW,confirm_delete='yes')
        self.assertEqual(res.status_code,302)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_language_cards WHERE student_id=?',(self.student_id,)).fetchone()['n'],0)

    def test_quiz_feedback_and_no_automatic_flowers(self):
        question,choice=self.practice(self.s1,True)
        other,_=self.practice(self.s1,False,'hailu')
        replay=self.post(self.s1,'/language/quiz',token=question['token'],choice=choice)
        self.assertEqual(replay.status_code,302)
        self.practice(self.client,True)
        self.practice(self.t1,True)
        with self.app.app_context():
            rows=q('SELECT * FROM edu_language_cards WHERE student_id=?',(self.student_id,)).fetchall()
            self.assertEqual(len(rows),2)
            self.assertEqual(sum(r['attempts'] for r in rows),2)
            self.assertEqual(sum(r['correct_count'] for r in rows),1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_language_cards').fetchone()['n'],2)
        self.assertEqual(self.flowers(),0)

    def test_language_assignment_existing_rewards(self):
        c,code=self.make_class()
        self.join(c,code)
        self.post(self.t1,f'/classroom/teacher/{c}/tasks',title='三語詞彙練習',
            instructions='寫出茶的三語意思',resource_key='hakka',flower_value='3')
        with self.app.app_context():
            task=q('SELECT id,resource_key FROM edu_tasks WHERE class_id=?',(c,)).fetchone()
        self.assertEqual(task['resource_key'],'hakka')
        self.assertIn('/info/hakka',self.read(self.s1,f'/classroom/student/{c}'))
        self.submit(c,task['id'],body='茶：客語和臺語發音不同。')
        sc=self.submission(task['id'])
        self.assertEqual(self.flowers(),0)
        self.review(c,task['id'],sc['id'])
        self.review(c,task['id'],sc['id'])
        self.assertEqual(self.flowers(),3)

    def test_additive_v33_upgrade(self):
        c,code=self.make_class()
        self.join(c,code)
        with self.app.app_context():
            book=q('SELECT id FROM edu_books WHERE seed_key=?',('468508',)).fetchone()['id']
            q('INSERT INTO edu_book_shelf(student_id,book_id,favorite) VALUES(?,?,1)',(self.student_id,book))
            # Simulate a V3.3 database before V3.4 first health check.
            q('DROP TABLE edu_creative_submissions')
            q('DROP TABLE edu_creative_drafts')
            q('DROP TABLE edu_language_cards')
            db().commit()
        upgraded=create_app(dict(self.app.config))
        self.assertEqual(upgraded.test_client().get('/health').data,b'ok')
        with upgraded.app_context():
            ensure_schema()
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_books').fetchone()['n'],5)
            self.assertEqual(q('SELECT favorite FROM edu_book_shelf WHERE student_id=? AND book_id=?',(self.student_id,book)).fetchone()['favorite'],1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_members WHERE class_id=?',(c,)).fetchone()['n'],1)
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_language_cards').fetchone()['n'],0)
