"""V3.6 game grading, form boundaries, and classroom integration."""
import unittest
from werkzeug.datastructures import MultiDict
from database import db,q
from games import STEP_IDS,TEA_QUESTIONS,KILN_QUESTIONS,evaluate
import test_app as old
import test_classroom as cls

def correct(qs):
    return {f'q{i}':question['correct'] for i,question in enumerate(qs)}

class TestGameScoring(unittest.TestCase):
    def test_complete_zero_partial_and_invalid(self):
        tea=[q['correct'] for q in TEA_QUESTIONS]
        kiln=[q['correct'] for q in KILN_QUESTIONS]
        s=evaluate('tea',STEP_IDS,tea)
        self.assertEqual((s['hits'],s['total'],s['percent'],s['complete']),(9,9,100,True))
        s=evaluate('tea',STEP_IDS[1:]+STEP_IDS[:1],tea)
        self.assertEqual((s['hits'],s['total'],s['percent'],s['complete']),(3,9,33,False))
        self.assertEqual(len(s['steps']),6)
        s=evaluate('charcoal',[],[next(a for a,_ in q['options'] if a!=q['correct']) for q in KILN_QUESTIONS])
        self.assertEqual((s['hits'],s['total'],s['percent']), (0,5,0))
        self.assertEqual(evaluate('charcoal',[],kiln)['percent'],100)
        for args in [('tea',STEP_IDS[:-1],tea),('tea',[STEP_IDS[0]]*6,tea),('tea',STEP_IDS,['z']*3),('charcoal',[],kiln[:-1]),('invalid',[],[])]:
            with self.assertRaises(ValueError): evaluate(*args)

class TestGameRoutes(unittest.TestCase):
    setUp=cls.TestClassroom.setUp
    tearDown=cls.TestClassroom.tearDown
    post=old.TestV31.post
    login=old.TestV31.login
    account_id=old.TestV31.account_id
    make_class=cls.TestClassroom.make_class
    join=cls.TestClassroom.join
    submit=cls.TestClassroom.submit
    submission=cls.TestClassroom.submission
    review=cls.TestClassroom.review
    flowers=cls.TestClassroom.flowers

    def test_catalogue_and_guest_routes(self):
        for path in ('/info/games','/games/','/games/tea','/games/charcoal'):
            r=self.client.get(path)
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.headers.get('Cache-Control'),'no-store')
            self.assertIn('V3.6',r.get_data(as_text=True))
        html=self.client.get('/info/games').get_data(as_text=True)
        self.assertIn('href="/games/tea"',html)
        self.assertIn('href="/games/charcoal"',html)
        self.assertIn('V3.7 預留',html)
        self.assertEqual(self.client.get('/games/unknown').status_code,404)
        self.assertEqual(self.client.get('/info/walk').status_code,200)

    def test_tea_complete_and_incorrect(self):
        for c in (self.client,self.s1,self.t1):
            form=dict(step=STEP_IDS,**correct(TEA_QUESTIONS))
            r=self.post(c,'/games/tea',**form)
            self.assertEqual(r.status_code,200)
            html=r.get_data(as_text=True)
            self.assertIn('恭喜全對！',html)
            self.assertIn('9 / 9',html)
            self.assertIn('100 分',html)
        r=self.post(self.client,'/games/tea',step=STEP_IDS[::-1],**correct(TEA_QUESTIONS))
        self.assertEqual(r.status_code,200)
        self.assertIn('3 / 9',r.get_data(as_text=True))
        self.assertIn('這一格應為',r.get_data(as_text=True))

    def test_charcoal_complete_and_incorrect(self):
        r=self.post(self.client,'/games/charcoal',**correct(KILN_QUESTIONS))
        self.assertEqual(r.status_code,200)
        self.assertIn('5 / 5',r.get_data(as_text=True))
        wrong={f'q{i}':next(a for a,_ in q['options'] if a!=q['correct']) for i,q in enumerate(KILN_QUESTIONS)}
        r=self.post(self.client,'/games/charcoal',**wrong)
        self.assertEqual(r.status_code,200)
        self.assertIn('0 / 5',r.get_data(as_text=True))
        self.assertIn('正確答案',r.get_data(as_text=True))

    def test_invalid_csrf_and_payloads(self):
        r=self.client.post('/games/tea',data=dict(step=STEP_IDS,**correct(TEA_QUESTIONS)))
        self.assertEqual(r.status_code,400)
        for steps in ([],STEP_IDS[:-1],['fruit']*6,STEP_IDS[:-1]+['<script>alert(1)</script>'],STEP_IDS+['fruit']):
            r=self.post(self.client,'/games/tea',step=steps,**correct(TEA_QUESTIONS))
            self.assertEqual(r.status_code,400)
            self.assertNotIn('<script>alert(1)</script>',r.get_data(as_text=True))
        r=self.post(self.client,'/games/charcoal',q0='a')
        self.assertEqual(r.status_code,400)
        r=self.post(self.client,'/games/charcoal',**dict(correct(KILN_QUESTIONS),q0=['a','b']))
        self.assertEqual(r.status_code,400)
        r=self.post(self.client,'/games/tea',step=STEP_IDS,**dict(correct(TEA_QUESTIONS),q0='wrong'))
        self.assertEqual(r.status_code,400)

    def test_game_assignment_and_no_automatic_flowers(self):
        cid,code=self.make_class()
        self.join(cid,code)
        for key in ('game:tea','game:charcoal','games'):
            r=self.post(self.t1,f'/classroom/teacher/{cid}/tasks',title='文化闖關',instructions='完成遊戲並寫下心得。',resource_key=key,flower_value='2')
            self.assertEqual(r.status_code,302)
        with self.app.app_context():
            tasks=q('SELECT id,resource_key FROM edu_tasks WHERE class_id=? ORDER BY id',(cid,)).fetchall()
            self.assertEqual([r['resource_key'] for r in tasks],['game:tea','game:charcoal','games'])
            tid=tasks[0]['id']
        html=self.s1.get(f'/classroom/student/{cid}').get_data(as_text=True)
        self.assertIn('href="/games/tea"',html)
        self.assertIn('href="/games/charcoal"',html)
        self.post(self.s1,'/games/tea',step=STEP_IDS,**correct(TEA_QUESTIONS))
        self.assertEqual(self.flowers(),0)
        self.assertIsNone(self.submission(tid))
        self.submit(cid,tid,body='我學會了酸柑茶的惜物文化。')
        sub=self.submission(tid)
        self.assertEqual(sub['status'],'pending')
        self.assertEqual(self.flowers(),0)
        self.review(cid,tid,sub['id'],feedback='認識了文化，很棒！')
        self.assertEqual(self.flowers(),2)
        self.assertEqual(self.flowers(self.other_id),0)
