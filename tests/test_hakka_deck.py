"""V3.5.1 regression: factual deck metadata, filtering, audio, role and lifecycle."""
import re
import unittest
from urllib.parse import urlencode
from app import create_app
from database import q, db
from language_data import CARD_TERMS, TERMS, DIALECTS, AUDIO_BASE
from language import entries, lookup, PAGE_SIZE
import test_app as old
import test_classroom as cls

class TestHakkaDeck(unittest.TestCase):
    setUp=cls.TestClassroom.setUp
    tearDown=cls.TestClassroom.tearDown
    post=old.TestV31.post
    login=old.TestV31.login
    account_id=old.TestV31.account_id
    admin_login=old.TestV31.admin_login

    def body(self, c, path):
        r=c.get(path)
        self.assertEqual(r.status_code,200)
        return r.get_data(as_text=True)

    def test_deck_coverage_and_source(self):
        self.assertEqual(len(CARD_TERMS),506)
        self.assertEqual(len(TERMS),23)
        self.assertEqual(len(set(CARD_TERMS)),506)
        self.assertEqual([len(entries(d)) for d in DIALECTS],[506,506,506,505,504,396])
        self.assertEqual([len(entries(d,audio='1')) for d in DIALECTS],[296,286,251,262,184,287])
        for t in CARD_TERMS.values():
            self.assertLessEqual(len(t['id']),40)
            self.assertTrue(t['zh'])
            if t['collection']=='basic':
                self.assertFalse(t['nan'])
                self.assertTrue(t['source_code'])
            for d,r in t['hak'].items():
                self.assertTrue(r['word'] and r['roman'])
                self.assertIn(r['notation'],('調值','調型'))
                if r['audio']:
                    i=list(DIALECTS).index(d)+1
                    self.assertRegex(r['audio'],rf'^(?:hk\d+-\d+-{i}|\d+-{i}-\d+-\d+-l)\.mp3$')
        for id,t in TERMS.items():
            for d,r in t['hak'].items():
                self.assertEqual(CARD_TERMS[id]['hak'][d]['word'],r['word'])
                self.assertEqual(CARD_TERMS[id]['hak'][d]['roman'],r['roman'])

    def test_pagination_filter_and_missing_audio(self):
        for d in DIALECTS:
            b=self.body(self.client,'/language/cards?dialect='+d+'&audio=1&collection=basic')
            self.assertEqual(b.count('class="paper flashcard"'),PAGE_SIZE)
            self.assertEqual(b.count('<audio controls preload="none"'),PAGE_SIZE)
            self.assertIn(AUDIO_BASE,b)
            self.assertIn('下一頁',b)
            self.assertNotIn('<nav class="lang-pagination',b.split('</title>',1)[0])
        one=self.body(self.client,'/language/cards?dialect=sixian&collection=basic&page=1')
        two=self.body(self.client,'/language/cards?dialect=sixian&collection=basic&page=2')
        self.assertNotEqual(re.findall(r'id="word-([^"]+)',one),re.findall(r'id="word-([^"]+)',two))
        self.assertFalse(set(re.findall(r'id="word-([^"]+)',one)) & set(re.findall(r'id="word-([^"]+)',two)))
        a=self.body(self.client,'/language/cards?collection=legacy&q=吃飯')
        self.assertIn('尚無已對應的站內音源',a)
        self.assertNotIn('<audio controls',a)
        self.assertEqual(self.client.get('/language/cards?page=0').status_code,400)
        self.assertEqual(self.client.get('/language/cards?collection=evil').status_code,400)

    def test_lookup_expanded_and_focus(self):
        key=next(t['id'] for t in entries('sixian',collection='basic',audio='1') if t['zh']=='爸爸')
        term=CARD_TERMS[key]
        b=self.body(self.client,'/language/?'+urlencode({'q':term['zh'],'dialect':'sixian','source':'zh'}))
        self.assertIn(term['hak']['sixian']['word'],b)
        self.assertIn('尚未收錄臺語對照',b)
        self.assertIn('focus='+key,b)
        reverse=lookup(term['hak']['sixian']['word'],'hak','sixian')
        self.assertIn(key,[t['id'] for t in reverse])
        for d in DIALECTS:
            term=next(t for t in entries(d,collection='basic',audio='1') if t['id'] in CARD_TERMS)
            b=self.body(self.client,'/language/cards?dialect='+d+'&collection=basic&focus='+term['id'])
            self.assertIn('word-'+term['id'],b)

    def test_added_card_private_progress_and_old_records(self):
        key=next(t['id'] for t in entries('sixian',collection='basic',audio='1'))
        for k in ['tea',key]:
            for action in ('save','review'):
                r=self.post(self.s1,'/language/cards/'+k,dialect='sixian',action=action,collection='basic' if k==key else 'legacy',page='2')
                self.assertEqual(r.status_code,302)
                self.assertIn('focus='+k,r.location)
        b=self.body(self.s1,'/language/mine?status=favorite')
        self.assertIn('word-'+key,b);self.assertIn('word-tea',b)
        b=self.body(self.s2,'/language/mine')
        self.assertNotIn('word-'+key,b)
        self.assertEqual(self.post(self.t1,'/language/cards/'+key,dialect='sixian',action='save').status_code,403)
        missing=next(t['id'] for t in CARD_TERMS.values() if 'south' not in t['hak'])
        self.assertEqual(self.post(self.s1,'/language/cards/'+missing,dialect='south',action='save').status_code,400)
        upgraded=create_app(dict(self.app.config))
        with upgraded.app_context():
            rows=q('SELECT term_id,learning_state FROM edu_language_cards WHERE student_id=?',(self.student_id,)).fetchall()
            self.assertEqual({r['term_id'] for r in rows},{key,'tea'})
            self.assertEqual({r['learning_state'] for r in rows},{'review'})

    def test_quiz_expanded_and_unique_choices(self):
        for d in DIALECTS:
            self.body(self.s1,'/language/quiz?collection=basic&dialect='+d)
            with self.s1.session_transaction() as s: question=s['language_question'].copy()
            self.assertTrue(question['term'].startswith('basic-'))
            choices=[CARD_TERMS[i] for i in question['choices']]
            self.assertEqual(len({t['zh'] for t in choices}),4)
            self.assertTrue(all(d in t['hak'] for t in choices))
            r=self.post(self.s1,'/language/quiz',token=question['token'],choice=question['term'])
            self.assertEqual(r.status_code,200)
            self.assertIn('答對了',r.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(q('SELECT COUNT(*) AS n FROM edu_language_cards WHERE student_id=?',(self.student_id,)).fetchone()['n'],6)
