import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT.parent / 'app')]
from core.pipeline import APP_NODES, Runner, load, plan  # noqa: E402
from evaluate import answer_rank, paired_p, summary  # noqa: E402


class EvaluateTest(unittest.TestCase):
    def test_answer_rank_counts_each_file_once(self):
        self.assertEqual(answer_rank(['a.md:1', 'a.md:9', 'b.md:3'], ['b.md']), 2)
        self.assertIsNone(answer_rank(['a.md:1'], ['b.md']))

    def test_summary(self):
        s = summary([1, 4, 6, None])
        self.assertEqual((s['hit1'], s['hit5'], s['n']), (1, 2, 4))
        self.assertAlmostEqual(s['mrr'], (1 + 1 / 4 + 1 / 6) / 4)

    def test_paired_p(self):
        self.assertEqual(paired_p([1, None], [1, None]), (0, 0, 1.0))
        self.assertEqual(paired_p([None] * 5, [1] * 5), (5, 0, 0.0625))

    def test_every_dag_is_valid_and_app_does_not_need_experiments(self):
        dags = sorted((ROOT / 'pipelines').glob('*/*.json'))
        self.assertTrue(dags)
        for path in dags:
            runner = Runner([APP_NODES, ROOT / 'nodes'])
            for name in plan(load(path)):
                runner.find(load(path)['nodes'][name]['use'])
        for path in sorted((ROOT.parent / 'app/pipelines').glob('*.json')):
            for name in plan(load(path)):
                Runner().find(load(path)['nodes'][name]['use'])


if __name__ == '__main__':
    unittest.main()
