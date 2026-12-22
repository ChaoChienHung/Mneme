import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP.parent))
from app.core.markdown import parse_sections  # noqa: E402
from app.core.text import tokenize  # noqa: E402

GARDEN = '---\ntitle: "庭園筆記"\n---\n\n前言。\n\n# 庭園\n\n## 澆水\n\n早上澆水最好。\n\n### 夏天\n\n傍晚再補一次。\n\n## Pruning\n\nCut dead branches in winter.\n'


class CliTest(unittest.TestCase):
    def project(self, files):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name, text in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding='utf-8')

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(APP / 'cli.py'), *args], cwd=self.root, capture_output=True, text=True, encoding='utf-8')

    def hits(self, *args):
        r = self.run_cli('search', *args, '--json')
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_sections_follow_headings_and_ignore_code(self):
        title, _, sections = parse_sections('# A\n\n```sh\n# 不是標題\n```\n\n## B\n\nb\n')
        self.assertEqual(title, 'A')
        self.assertEqual([(s['heading'], s['line'], s['end']) for s in sections], [('A', 1, 6), ('B', 7, 10)])
        self.assertEqual(sections[1]['trail'], ['A'])

    def test_tokenize(self):
        self.assertEqual(tokenize('澆水嗎 Branches status KV2'), ['branche', 'status', 'kv2', '澆水', '水嗎'])

    def test_search_location_goes_straight_to_read(self):
        self.project({'notes/garden.md': GARDEN, 'notes/other.md': '# 其他\n\n無關內容。\n'})
        hit = self.hits('澆水')[0]
        self.assertEqual((hit['location'], hit['path']), ('notes/garden.md:9', '庭園筆記 > 庭園 > 澆水'))
        out = self.run_cli('read', hit['location']).stdout
        self.assertIn('早上澆水最好', out)
        self.assertNotRegex(out, '傍晚|Pruning')
        self.assertIn('notes/garden.md:13  夏天', out)

    def test_any_phrasing_can_match(self):
        self.project({'garden.md': GARDEN})
        self.assertEqual(self.hits('修剪'), [])
        self.assertEqual(self.hits('修剪', 'pruning')[0]['path'], '庭園筆記 > 庭園 > Pruning')

    def test_edits_are_searchable_at_once(self):
        self.project({'a.md': '# A\n\n舊的\n'})
        self.assertEqual(self.hits('嶄新'), [])
        (self.root / 'a.md').write_text('# A\n\n嶄新\n', encoding='utf-8')
        self.assertEqual(len(self.hits('嶄新')), 1)

    def test_config_selects_folders(self):
        self.project({
            'mneme.json': json.dumps({'keywords': ['wiki', 'README.md'], 'embeddings': ['wiki'], 'exclude': ['wiki/old']}),
            'README.md': '# R\n\n蘋果\n', 'wiki/a.md': '# A\n\n蘋果\n', 'wiki/old/b.md': '# B\n\n蘋果\n',
            'wiki/older.md': '# C\n\n蘋果\n', 'drafts/c.md': '# D\n\n蘋果\n'})
        self.assertEqual(sorted(h['location'] for h in self.hits('蘋果')), ['README.md:1', 'wiki/a.md:1', 'wiki/older.md:1'])
        # 直接指定的資料夾優先於設定檔
        self.assertEqual(len(self.hits('蘋果', '--in', 'drafts')), 1)
        out = self.run_cli('status').stdout
        self.assertIn('關鍵字搜尋：3 個檔案', out)
        self.assertIn('embedding：2 個檔案', out)

    def test_bad_config_is_explained(self):
        self.project({'a.md': '# A\n\n蘋果\n'})
        for text, reason in (('{', '不是有效的 JSON'), ('{"keyword":["."]}', '不認得'), ('{"keywords":["wkii"]}', '不存在'),
                             ('{"keywords":[".."]}', '超出'), ('{"keywords":"."}', '清單')):
            (self.root / 'mneme.json').write_text(text, encoding='utf-8')
            r = self.run_cli('search', '蘋果')
            self.assertEqual(r.returncode, 2)
            self.assertIn(reason, r.stderr)

    def test_bad_input_returns_2(self):
        self.project({'a.md': '# A\n'})
        for args in (['search'], ['search', 'x', '--limit', '0'], ['search', 'x', '--in', 'nope'], ['read', 'a.md'],
                     ['read', 'a.md:99'], ['read', 'nope.md:1'], ['wat'], ['search', 'x', '--wat']):
            self.assertEqual(self.run_cli(*args).returncode, 2, args)


if __name__ == '__main__':
    unittest.main()
