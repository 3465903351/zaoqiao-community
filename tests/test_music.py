"""V3.5.4 composition, boundaries, permissions, prior draft integration."""
import json
import re
import unittest
from music import defaults
from music_engine import compose, lyrics, STYLES, MOODS, INSTRUMENTS
from database import q
import test_app as old
import test_classroom as cls

class TestMusicEngine(unittest.TestCase):
    def test_style_mood_matrix_and_event_bounds(self):
        for style in STYLES:
            for mood in MOODS:
                for bpm in (60,160):
                    s=defaults()
                    s.update(style=style,mood=mood,bpm=bpm,duration=90,instruments=list(INSTRUMENTS))
                    score=compose(s)
                    self.assertEqual(score,compose(s))
                    self.assertLess(abs(score['seconds']-90),3)
                    self.assertEqual(len(score['chords']),score['bars'])
                    self.assertEqual({e[4] for e in score['events']},set(INSTRUMENTS)|{'drums'})
                    self.assertTrue(all(0<=e[0]<score['beats'] and 0<e[1]<=score['beats']-e[0]+.001 and 0<=e[2]<=127 and 0<e[3]<128 for e in score['events']))
        s=defaults()
        a=compose(s)
        s['seed']=1234
        self.assertNotEqual(a['melody'],compose(s)['melody'])
        s.update(instruments=['flute'],percussion=False)
        self.assertEqual({e[4] for e in compose(s)['events']},{'flute'})
    def test_lyrics_bounds(self):
        s=defaults()
        s.update(title='山'*60,keywords='茶'*120)
        self.assertLessEqual(len(lyrics(s)),500)
        self.assertIn('【副歌】',lyrics(s))

class TestMusicRoutes(unittest.TestCase):
    setUp=cls.TestClassroom.setUp
    tearDown=cls.TestClassroom.tearDown
    post=old.TestV31.post
    login=old.TestV31.login
    account_id=old.TestV31.account_id
    def params(self,**kw):
        d=defaults();d['percussion']='1';d['action']='generate';d.update(kw)
        return d
    def score(self,r):
        self.assertEqual(r.status_code,200)
        m=re.search(r'<script id="music-score" type="application/json">(.*?)</script>',r.get_data(as_text=True),re.S)
        self.assertIsNotNone(m)
        return json.loads(m.group(1))
    def test_public_and_teacher_generate(self):
        visitor=self.app.test_client()
        self.assertIn('/creative/music/',visitor.get('/creative/').get_data(as_text=True))
        self.assertEqual(visitor.get('/creative/music/').status_code,200)
        for c in (visitor,self.t1,self.s1):
            s=self.score(self.post(c,'/creative/music/',**self.params()))
            self.assertEqual(s['bpm'],100)
            self.assertGreater(len(s['events']),20)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_creative_drafts').fetchone()['n'],0)
    def test_validation_and_escaped_content(self):
        for changes in ({'bpm':161},{'duration':25},{'instruments':['bad']},{'instruments':[]},{'mood':'fake'},
                        {'title':'測試違規詞'},{'keywords':'0912345678'},{'hak_text':'https://example.com'},
                        {'title':'A123456789'},{'title':'x'*61}):
            self.assertEqual(self.post(self.s1,'/creative/music/',**self.params(**changes)).status_code,400,changes)
        r=self.post(self.s1,'/creative/music/',**self.params(title='<script>alert(1)</script>',zh_text='自己的歌詞'))
        self.score(r)
        self.assertNotIn('<script>alert(1)</script>',r.get_data(as_text=True))
        self.assertIn('自己的歌詞',r.get_data(as_text=True))
        r=self.app.test_client().post('/creative/music/',data=self.params())
        self.assertEqual(r.status_code,400)
    def test_lyrics_only_and_student_save(self):
        visitor=self.app.test_client()
        r=self.post(visitor,'/creative/music/',**self.params(action='lyrics'))
        self.assertEqual(r.status_code,200)
        self.assertIn('【副歌】',r.get_data(as_text=True))
        self.assertNotIn('id="music-score"',r.get_data(as_text=True))
        payload=self.params(action='save',title='茶香與車站',zh_text='自己寫的歌詞',hak_text='食茶')
        for c in (visitor,self.t1):
            self.assertEqual(self.post(c,'/creative/music/',**payload).status_code,403)
        r=self.post(self.s1,'/creative/music/',**payload)
        self.assertEqual(r.status_code,302)
        self.assertIn('/creative/draft/',r.location)
        self.assertIn('自己寫的歌詞',self.s1.get(r.location).get_data(as_text=True))
        self.assertEqual(self.s2.get(r.location).status_code,404)
        with self.app.app_context():
            w=q('SELECT * FROM edu_creative_drafts WHERE student_id=?',(self.student_id,)).fetchone()
            self.assertEqual(w['kind'],'song')
            self.assertEqual(w['hak_text'],'食茶')
    def test_draft_quota(self):
        from database import db
        with self.app.app_context():
            for i in range(30):
                q("""INSERT INTO edu_creative_drafts(student_id,title,kind,topic,dialect,zh_text,hak_text,notes)
                    VALUES(?,?,?,?,?,?,?,?)""",(self.student_id,str(i),'song','free','sixian','','',''))
            db().commit()
        r=self.post(self.s1,'/creative/music/',**self.params(action='save',zh_text='歌詞'))
        self.assertEqual(r.status_code,302)
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_creative_drafts WHERE student_id=?',(self.student_id,)).fetchone()['n'],30)
