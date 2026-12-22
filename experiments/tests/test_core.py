import unittest

from core.evaluate import answer_rank, paired_p, summary
from core.ranking import rrf, trim


class CoreTest(unittest.TestCase):
    def test_answer_rank_counts_each_file_once(self):
        self.assertEqual(answer_rank(['a.md:1', 'a.md:9', 'b.md:3'], ['b.md']), 2)
        self.assertIsNone(answer_rank(['a.md:1'], ['b.md']))

    def test_summary(self):
        s = summary([1, 4, 6, None])
        self.assertEqual((s['hit1'], s['hit5'], s['n']), (1, 2, 4))
        self.assertAlmostEqual(s['mrr'], (1 + 1 / 4 + 1 / 6) / 4)

    def test_paired_p(self):
        self.assertEqual(paired_p([1, None], [1, None]), (0, 0, 1.0))
        gain, loss, p = paired_p([None] * 5, [1] * 5)
        self.assertEqual((gain, loss), (5, 0))
        self.assertAlmostEqual(p, 0.0625)

    def test_rrf_rewards_agreement(self):
        self.assertEqual(rrf([['a', 'b'], ['b', 'c']])[0], 'b')

    def test_trim_limits_sections_per_file(self):
        self.assertEqual(trim(['a.md:1', 'a.md:2', 'a.md:3', 'b.md:1']), ['a.md:1', 'a.md:2', 'b.md:1'])


if __name__ == '__main__':
    unittest.main()
