import unittest
from moderation import matches
class ModerationTest(unittest.TestCase):
 def test_rules(self):
  self.assertEqual(matches('家暴防治與社區關懷',['測試違規詞']),[])
  self.assertEqual(matches('測 試違規詞',['測試違規詞']),['測試違規詞'])
  self.assertIn('疑似手機號碼',matches('0912-000-000',[]))
  self.assertIn('疑似身分證字號',matches('A123456789',[]))
