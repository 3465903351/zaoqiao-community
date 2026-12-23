"""V3.7.4 game grading, form boundaries, and classroom integration."""
import unittest
from werkzeug.datastructures import MultiDict
from database import db,q
from games import (STEP_IDS,TEA_QUESTIONS,KILN_QUESTIONS,RECIPES,evaluate,grade_cooking,
                   new_round,grade_pairs,load_round,serializer,pair_config,LETTERS,memory_config,memory_round)
from language_data import CARD_TERMS,DIALECTS
from language import normalized
import re,html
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
        for path in ('/info/games','/games/','/games/tea','/games/charcoal','/games/cooking','/games/hakka'):
            r=self.client.get(path)
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.headers.get('Cache-Control'),'no-store')
            self.assertIn('V3.8.3',r.get_data(as_text=True))
        html=self.client.get('/info/games').get_data(as_text=True)
        self.assertIn('href="/games/tea"',html)
        self.assertIn('/static/tea-pixel-preview.png',html)
        self.assertIn('href="/games/charcoal"',html)
        self.assertIn('href="/games/cooking"',html)
        self.assertIn('href="/games/hakka"',html)
        self.assertNotIn('V3.7.4 預留',html)
        self.assertEqual(self.client.get('/games/unknown').status_code,404)
        self.assertEqual(self.client.get('/info/walk').status_code,200)

    def test_pixel_restaurant_routes_and_assets(self):
        for c in (self.client,self.s1,self.t1):
            response=c.get('/games/cooking')
            self.assertEqual(response.status_code,200)
            page=response.get_data(as_text=True)
            for name in ('我是小廚神','顧客隊伍','目前訂單','食材原料','rest-canvas','rest-prep-zone','rest-serve-zone','restaurant-pixel.js','restaurant-pixel.css'):
                self.assertIn(name,page)
            self.assertIn('/games/cooking?classic=1',page)
            legacy=c.get('/games/cooking?classic=1')
            self.assertEqual(legacy.status_code,200)
            self.assertNotIn('id="rest-canvas"',legacy.get_data(as_text=True))
        for asset in ('restaurant-pixel.js','restaurant-pixel.css','restaurant-pixel-preview.png'):
            response=self.client.get('/static/'+asset)
            self.assertEqual(response.status_code,200)
            response.close()
        self.assertIn('/static/restaurant-pixel-preview.png',self.client.get('/games/').get_data(as_text=True))

    def test_pixel_tea_routes_and_assets(self):
        for c in (self.client,self.s1,self.t1):
            response=c.get('/games/tea')
            self.assertEqual(response.status_code,200)
            page=response.get_data(as_text=True)
            self.assertIn('id="tea-scene"',page)
            self.assertEqual(page.count('data-pixel-stage='),6)
            self.assertEqual(page.count('data-item='),11)
            self.assertIn('/games/tea?classic=1',page)
            classic=c.get('/games/tea?classic=1').get_data(as_text=True)
            self.assertIn('id="culture-game"',classic)
        for path in ('/static/tea-pixel.js','/static/tea-pixel.css'):
            response=self.client.get(path)
            self.assertEqual(response.status_code,200)
            self.assertGreater(len(response.data),1000)
            response.close()
        self.assertEqual(self.flowers(),0)

    def test_pixel_charcoal_routes_and_assets(self):
        for c in (self.client,self.s1,self.t1):
            page=c.get('/games/charcoal')
            self.assertEqual(page.status_code,200)
            body=page.get_data(as_text=True)
            self.assertIn('id="kiln-scene"',body)
            self.assertEqual(body.count('data-pixel-stage='),6)
            self.assertEqual(body.count('data-item='),10)
            self.assertIn('/games/charcoal?classic=1',body)
            self.assertIn('id="culture-game"',c.get('/games/charcoal?classic=1').get_data(as_text=True))
        self.assertIn('/static/kiln-pixel-preview.png',self.client.get('/games/').get_data(as_text=True))
        for path in ('/static/kiln-pixel.js','/static/kiln-pixel.css','/static/kiln-pixel-preview.png'):
            r=self.client.get(path)
            self.assertEqual(r.status_code,200)
            self.assertGreater(len(r.data),500)
            r.close()
        self.assertEqual(self.flowers(),0)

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
        for key in ('game:tea','game:charcoal','game:cooking','game:hakka','games'):
            r=self.post(self.t1,f'/classroom/teacher/{cid}/tasks',title='文化闖關',instructions='完成遊戲並寫下心得。',resource_key=key,flower_value='2')
            self.assertEqual(r.status_code,302)
        with self.app.app_context():
            tasks=q('SELECT id,resource_key FROM edu_tasks WHERE class_id=? ORDER BY id',(cid,)).fetchall()
            self.assertEqual([r['resource_key'] for r in tasks],['game:tea','game:charcoal','game:cooking','game:hakka','games'])
            tid=tasks[0]['id']
        html=self.s1.get(f'/classroom/student/{cid}').get_data(as_text=True)
        self.assertIn('href="/games/tea"',html)
        self.assertIn('href="/games/charcoal"',html)
        self.assertIn('href="/games/cooking"',html)
        self.assertIn('href="/games/hakka"',html)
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

class TestV37Scoring(unittest.TestCase):
    def test_cooking_full_partial_and_invalid(self):
        selections=[r['correct_ingredients'] for r in RECIPES]
        right=[r['correct'] for r in RECIPES]
        self.assertEqual(grade_cooking(selections,right)['hits'],11)
        self.assertEqual(grade_cooking(selections,right)['percent'],100)
        wrong=[[x[0] for x in r['ingredients'] if x[0] not in r['correct_ingredients']][:len(r['correct_ingredients'])] for r in RECIPES]
        wrong_q=[next(x for x,_ in r['options'] if x!=r['correct']) for r in RECIPES]
        self.assertEqual(grade_cooking(wrong,wrong_q)['hits'],0)
        for invalid in ([],[selections[0],selections[1],['rice','rice']], [selections[0],selections[1],['iron','water']]):
            with self.assertRaises(ValueError):grade_cooking(invalid,right)
        with self.assertRaises(ValueError):grade_cooking(selections,['x','b','c'])

    def test_pair_matrix_unique_and_scored(self):
        for dialect in DIALECTS:
            for mode in ('text','audio'):
                for size in (4,6,8):
                    with self.subTest(dialect=dialect,mode=mode,size=size):
                        data=new_round(dict(dialect=dialect,mode=mode,theme='',size=size))
                        self.assertNotEqual(data['left'],data['right'])
                        self.assertEqual(set(data['left']),set(data['right']))
                        terms=[CARD_TERMS[i] for i in data['left']]
                        readings=[t['hak'][dialect] for t in terms]
                        for xs in ([normalized(t['zh']) for t in terms],
                                   [normalized(r['word']) for r in readings],
                                   [normalized(r['roman']) for r in readings]):
                            self.assertEqual(len(set(xs)),size)
                        if mode=='audio':
                            self.assertTrue(all(r['audio'] for r in readings))
                            self.assertEqual(len({r['audio'] for r in readings}),size)
                        answers=[LETTERS[data['right'].index(x)] for x in data['left']]
                        self.assertEqual(grade_pairs(data,answers)['percent'],100)
                        self.assertEqual(grade_pairs(data,answers[1:]+answers[:1])['hits'],0)
                        with self.assertRaises(ValueError):grade_pairs(data,['A']*size)

    def test_invalid_config_or_sparse_theme(self):
        for key,value in [('mode','record'),('size','99'),('dialect','fake'),('theme','fake')]:
            with self.assertRaises(ValueError):pair_config({key:value})
        with self.assertRaises(ValueError):new_round(dict(dialect='zhaoan',mode='audio',theme='地方與文化',size=8))

class TestV37Routes(unittest.TestCase):
    setUp=cls.TestClassroom.setUp
    tearDown=cls.TestClassroom.tearDown
    post=old.TestV31.post
    login=old.TestV31.login
    account_id=old.TestV31.account_id
    flowers=cls.TestClassroom.flowers
    def token_for(self,client,url):
        r=client.get(url)
        self.assertEqual(r.status_code,200)
        page=r.get_data(as_text=True)
        token=html.unescape(re.search(r'name="round" value="([^"]+)"',page).group(1))
        with self.app.app_context():data=load_round(token)
        return token,data,page

    def test_cooking_route_and_bad_input(self):
        payload={f'ingredient{i}':r['correct_ingredients'] for i,r in enumerate(RECIPES)}
        payload.update({f'q{i}':r['correct'] for i,r in enumerate(RECIPES)})
        for c in (self.client,self.t1,self.s1):
            r=self.post(c,'/games/cooking',**payload)
            self.assertEqual(r.status_code,200)
            self.assertIn('11 / 11',r.get_data(as_text=True))
        for overrides in ({'ingredient0':['pork','pork','squid']},{'ingredient2':['rice']},{'ingredient1':['rice','radish','<script>x</script>']},{'q2':['a','c']}):
            r=self.post(self.client,'/games/cooking',**dict(payload,**overrides))
            self.assertEqual(r.status_code,400)
            self.assertNotIn('<script>x</script>',r.get_data(as_text=True))
        self.assertEqual(self.flowers(),0)
    
    def test_memory_routes_and_difficulty(self):
        import json
        for c in (self.client,self.t1,self.s1):
            r=c.get('/games/hakka')
            self.assertEqual(r.status_code,200)
            page=r.get_data(as_text=True)
            self.assertEqual(page.count('data-card='),6)
            self.assertIn('記憶',page)
            self.assertIn('memory-game.js',page)
            self.assertIn('/games/hakka?classic=1',page)
        for d in DIALECTS:
            for n in (6,12,18,24):
                r=self.client.get(f'/games/hakka?dialect={d}&cards={n}')
                self.assertEqual(r.status_code,200)
                page=r.get_data(as_text=True)
                self.assertEqual(page.count('data-card='),n)
                data=json.loads(re.search(r'<script id="mem-data" type="application/json">(.*?)</script>',page,re.S).group(1))
                self.assertEqual(len(data['cards']),n)
                self.assertEqual(len(data['review']),n//2)
                for pair in range(n//2):
                    self.assertEqual({x['lang'] for x in data['cards'] if x['pair']==pair},{'zh','hak'})
                self.assertEqual(len({x['word'] for x in data['cards'] if x['lang']=='zh'}),n//2)
                self.assertEqual(len({x['word'] for x in data['cards'] if x['lang']=='hak'}),n//2)
                self.assertTrue(all(x.get('roman') for x in data['cards'] if x['lang']=='hak'))
        for query in ('cards=1','cards=999','dialect=bad','theme=bad'):
            self.assertEqual(self.client.get('/games/hakka?'+query).status_code,400)
        r=self.client.get('/games/hakka?dialect=zhaoan&theme=地方與文化&cards=24')
        self.assertIn(r.status_code,(200,400))
        if r.status_code==400:self.assertIn('詞彙不足',r.get_data(as_text=True))
        for file in ('memory-game.css','memory-game.js'):
            r=self.client.get('/static/'+file)
            self.assertEqual(r.status_code,200)
            r.close()
        self.assertEqual(self.flowers(),0)

    def test_hakka_text_audio_and_scoring(self):
        for mode in ('text','audio'):
            token,data,page=self.token_for(self.s1,f'/games/hakka?classic=1&dialect=hailu&mode={mode}&size=6')
            self.assertEqual(data['mode'],mode)
            self.assertEqual(data['size'],6)
            self.assertIn('海陸腔',page)
            if mode=='audio':self.assertEqual(page.count('<summary>查看文字提示</summary>'),6)
            answers={f'p{i}':LETTERS[data['right'].index(x)] for i,x in enumerate(data['left'])}
            r=self.post(self.s1,'/games/hakka',round=token,**answers)
            self.assertEqual(r.status_code,200)
            self.assertIn('6 / 6',r.get_data(as_text=True))
            self.assertIn('複習這張詞卡',r.get_data(as_text=True))
            wrong={f'p{i}':LETTERS[data['right'].index(data['left'][(i+1)%6])] for i in range(6)}
            r=self.post(self.s1,'/games/hakka',round=token,**wrong)
            self.assertEqual(r.status_code,200)
            self.assertIn('0 / 6',r.get_data(as_text=True))
        self.assertEqual(self.flowers(),0)

    def test_hakka_signed_round_and_strict_forms(self):
        token,data,page=self.token_for(self.client,'/games/hakka?classic=1')
        good={f'p{i}':LETTERS[data['right'].index(x)] for i,x in enumerate(data['left'])}
        for bad in ['invalid','',token[:-3]+'xxx']:
            self.assertEqual(self.post(self.client,'/games/hakka',round=bad,**good).status_code,400)
        with self.app.app_context():
            signed=serializer().dumps(dict(data,right=['x']*4))
        self.assertEqual(self.post(self.client,'/games/hakka',round=signed,**good).status_code,400)
        for override in ({'p0':['A','B']},{'p0':'X'},{'p0':'','p1':'A'},{'p0':'A','p1':'A'}):
            self.assertEqual(self.post(self.client,'/games/hakka',round=token,**dict(good,**override)).status_code,400)
        self.assertEqual(self.client.post('/games/hakka',data=dict(round=token,**good)).status_code,400)
        r=self.client.get('/games/hakka?classic=1&dialect=zhaoan&mode=audio&theme=地方與文化&size=8')
        self.assertEqual(r.status_code,400)
        self.assertIn('詞彙不足',r.get_data(as_text=True))
        self.assertEqual(self.client.get('/games/hakka?classic=1&size=42').status_code,400)
