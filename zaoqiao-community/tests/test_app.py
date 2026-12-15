import os,tempfile,unittest
os.environ.pop('DATABASE_URL',None)
os.environ['SQLITE_PATH']=tempfile.mktemp(suffix='.db')
from app import app
class Test(unittest.TestCase):
 def test_flow(self):
  c=app.test_client()
  def post(path,**data):
   c.get('/')
   with c.session_transaction() as s: data['csrf']=s['csrf']
   return c.post(path,data=data)
  self.assertEqual(c.get('/').status_code,200)
  self.assertEqual(c.post('/register').status_code,400)
  self.assertEqual(post('/register',name='測試甲',password='password123',agree='on').status_code,302)
  self.assertEqual(post('/login',name='測試甲',password='password123').status_code,302)
  self.assertEqual(post('/new',title='測試文章',body='公益交流',category='社區營造').status_code,302)
  self.assertIn('測試文章'.encode(),c.get('/forum?q=測試').data)
  self.assertEqual(post('/logout').status_code,302)
  post('/register',name='測試乙',password='password123',agree='on'); post('/login',name='測試乙',password='password123')
  self.assertEqual(post('/post/1/comment',body='測試留言').status_code,302)
  self.assertIn('測試留言'.encode(),c.get('/post/1').data)
  self.assertEqual(post('/post/1/delete').status_code,403)
  self.assertEqual(post('/post/1/save').status_code,302)
  self.assertIn('測試文章'.encode(),c.get('/profile').data)
if __name__=='__main__': unittest.main()
