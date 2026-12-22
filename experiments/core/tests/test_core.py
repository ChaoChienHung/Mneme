import tempfile
import unittest
from pathlib import Path

from core.compare import paired_p
from core.runs import Run
from core.scoring import answer_rank, score


class CoreTest(unittest.TestCase):
    def test_scoring_counts_each_file_once(self):
        self.assertEqual(answer_rank(['a.md:1', 'a.md:9', 'b.md:3'], ['b.md']), 2)
        questions = [{'id': 'x', 'answers': ['b.md']}, {'id': 'y', 'answers': ['z.md']}]
        self.assertEqual(score(questions, {'x': ['a.md:1', 'b.md:3'], 'y': ['a.md:1']}), {'questions': 2, 'top1': 0, 'top5': 1, 'mrr': 0.25})

    def test_paired_p(self):
        self.assertEqual(paired_p([True, False], [True, False]), (0, 0, 1.0))
        self.assertEqual(paired_p([False] * 5, [True] * 5), (5, 0, 0.0625))

    def test_run_refuses_changed_settings_and_a_second_test(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Run(Path(temp) / 'r1', {'queries': 1})
            run.save('validation', 's', {}, {})
            run.save('validation', 's', {}, {})
            with self.assertRaisesRegex(SystemExit, 'queries 不同'):
                Run(Path(temp) / 'r1', {'queries': 2})
            run.save('test', 's', {}, {})
            with self.assertRaisesRegex(SystemExit, '只能跑一次'):
                run.save('test', 's', {}, {})


if __name__ == '__main__':
    unittest.main()
