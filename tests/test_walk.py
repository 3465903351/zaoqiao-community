"""V3.8.2 virtual walk integration tests (uses an isolated SQLite database)."""
import re
import tempfile
import unittest
from pathlib import Path

from app import create_app


class TestWalk(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app(dict(TESTING=True, SECRET_KEY='walk-test-only',
                                   DATABASE_URL=None,
                                   SQLITE_PATH=str(Path(self.temp.name) / 'walk.db')))
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_selector_and_home(self):
        r = self.client.get('/info/walk')
        self.assertEqual(r.status_code, 200)
        page = r.get_data(as_text=True)
        self.assertIn('V3.8.2', page)
        self.assertIn('造橋驛站與火車站', page)
        self.assertIn('龍昇湖', page)
        self.assertIn('鄭漢紀念碑', page)
        self.assertIn('待開放', page)
        self.assertEqual(page.count('class="button walk-enter"'), 2)
        self.assertIn('/static/360/zaoqiao-station/index.html', page)
        self.assertIn('/static/360/longsheng-lake/index.html', page)
        self.assertNotIn('等待實地拍攝', page)
        home = self.client.get('/').get_data(as_text=True)
        self.assertRegex(home, r'href="/info/walk"[\s\S]*?已開放[\s\S]*?360° 地方走讀')

    def test_every_static_tour_asset_served(self):
        root = Path(self.app.static_folder) / '360'
        station = root / 'zaoqiao-station'
        lake = root / 'longsheng-lake'
        self.assertEqual(len(list((station / 'assets/panoramas').glob('*-b.js'))), 8)
        self.assertEqual(len(list((station / 'assets/photos').glob('*.webp'))), 18)
        self.assertEqual(len(list((station / 'assets/thumbs').glob('*.webp'))), 8)
        self.assertEqual(len(list((station / 'assets/walk').glob('*.webp'))), 3)
        self.assertEqual(len(list((lake / 'assets/panoramas').glob('*.jpg'))), 3)
        for path in root.rglob('*'):
            if path.is_file():
                url = '/static/360/' + path.relative_to(root).as_posix()
                with self.subTest(url=url), self.client.get(url) as r:
                    self.assertEqual(r.status_code, 200)
                    self.assertGreater(len(r.data), 0)

    def test_separate_viewers_and_back_links(self):
        for sub in ('zaoqiao-station', 'longsheng-lake'):
            with self.client.get('/static/360/' + sub + '/index.html') as r:
                page = r.get_data(as_text=True)
                self.assertIn('href="/info/walk"', page)
                self.assertIn('class="', page)
                self.assertNotIn('drive.google.com', page)
        self.assertEqual(self.client.get('/static/360/zheng-han/index.html').status_code, 404)
        self.assertEqual(self.client.get('/static/models/zaoqiao.glb').status_code, 404)

    def test_station_high_resolution_only(self):
        root = Path(self.app.static_folder) / '360' / 'zaoqiao-station'
        html = (root / 'index.html').read_text(encoding='utf-8')
        js = (root / 'assets/tour.js').read_text(encoding='utf-8')
        self.assertNotIn('data-mode=', html)
        self.assertNotIn('id="split"', html)
        self.assertNotIn('id="tabs"', html)
        self.assertNotIn('-a.js', js)
        self.assertNotIn('secondary', js)
        self.assertIn('primary=scene.B', js)
        expected = {'back', 'bridge', 'door', 'entry', 'forecourt', 'gate', 'hall', 'square'}
        self.assertEqual({p.name[:-5] for p in (root / 'assets/panoramas').glob('*-b.js')}, expected)
