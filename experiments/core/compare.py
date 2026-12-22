#!/usr/bin/env python3
"""比較多個 run，第一個當基準。用法：python -m core.compare <題組> <run 資料夾> [其他 run 資料夾 ...]"""
import argparse
import json
import sys
from math import comb
from pathlib import Path

from core.data import load_set
from core.scoring import K, answer_rank, score


def paired_p(base, other):
    """命中與否的精確 McNemar 檢定（雙尾），回傳（多中, 少中, p）。"""
    gain = sum(o and not b for b, o in zip(base, other))
    loss = sum(b and not o for b, o in zip(base, other))
    n = gain + loss
    return gain, loss, min(1.0, 2 * sum(comb(n, i) for i in range(min(gain, loss) + 1)) / 2 ** n) if n else 1.0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('set', metavar='題組')
    parser.add_argument('runs', nargs='+', type=Path, metavar='run 資料夾')
    args = parser.parse_args()
    info, questions, version = load_set(args.set)
    kinds = list(dict.fromkeys(q['kind'] for q in questions))
    print(f'| run | 第 1 名 | 前 {K} 名 | MRR | ' + ' | '.join(f'{k} 前 {K}' for k in kinds) + ' | 和基準比（多中／少中，p） |')
    print('| --- ' * (5 + len(kinds)) + '|')
    base = corpus = None
    for run in args.runs:
        folder = run / info.get('split', 'validation') / args.set
        if not (folder / 'metrics.json').exists():
            sys.exit(f'{run} 沒有 {args.set} 的結果。')
        saved = json.loads((folder / 'metrics.json').read_text(encoding='utf-8'))
        corpus = corpus or saved['context']
        if (saved['data'], saved['context']) != (version, corpus):
            sys.exit(f'{run} 的題目或文件版本不同，請重跑。')
        rankings = json.loads((folder / 'rankings.json').read_text(encoding='utf-8'))
        total, n = score(questions, rankings), len(questions)
        hits = [(answer_rank(rankings[q['id']], q['answers']) or K + 1) <= K for q in questions]
        versus = '基準' if base is None else '+{}／-{}，p={:.3f}'.format(*paired_p(base, hits))
        base = hits if base is None else base
        by = [[h for h, q in zip(hits, questions) if q['kind'] == k] for k in kinds]
        print(f"| {run} | {total['top1']}/{n} | {sum(hits)}/{n} | {total['mrr']:.2f} | " + ' | '.join(f'{sum(b)}/{len(b)}' for b in by) + f' | {versus} |')


if __name__ == '__main__':
    main()
