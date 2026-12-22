"""比較多個 run，第一個當基準。用法：python evaluate.py <題組> <基準 run> [其他 run ...]"""
import json
import sys
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def file_of(item_id):
    return item_id.rsplit(':', 1)[0]


def answer_rank(ranking, answers):
    """正確檔案的名次；同一個檔案的多段只算一次。沒找到是 None。"""
    files = list(dict.fromkeys(file_of(k) for k in ranking))
    return next((i for i, f in enumerate(files, 1) if f in answers), None)


def summary(ranks):
    n = len(ranks)
    return {'hit1': sum(r == 1 for r in ranks), 'hit5': sum(bool(r) and r <= 5 for r in ranks),
            'mrr': sum(1 / r for r in ranks if r) / n, 'n': n}


def paired_p(base, other):
    """前 5 名命中的精確 McNemar 檢定（雙尾），回傳（多中, 少中, p）。"""
    hit = lambda r: bool(r) and r <= 5
    gain = sum(hit(o) and not hit(b) for b, o in zip(base, other))
    loss = sum(hit(b) and not hit(o) for b, o in zip(base, other))
    n = gain + loss
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(gain, loss) + 1)) / 2 ** n) if n else 1.0
    return gain, loss, p


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    name, *names = sys.argv[1:]
    questions = json.loads((ROOT / 'data' / name / 'questions.json').read_text(encoding='utf-8'))
    kinds = list(dict.fromkeys(q['kind'] for q in questions))
    print('| run | 第 1 名 | 前 5 名 | MRR | ' + ' | '.join(f'{k} 前 5' for k in kinds) + ' | 和基準比（多中／少中，p） |')
    print('| --- ' * (5 + len(kinds)) + '|')
    base = corpus = None
    for run in names:
        saved = json.loads((ROOT / 'runs' / name / f'{run}.json').read_text(encoding='utf-8'))
        rankings, corpus = saved['rankings'], corpus or saved.get('corpus')
        if saved.get('corpus') != corpus:
            sys.exit(f'{run} 搜尋的文件版本和基準不同，請重跑。')
        if rankings.keys() != {q['id'] for q in questions}:
            sys.exit(f'{run} 的題目和題組不一致，請重跑。')
        ranks = [answer_rank(rankings[q['id']], q['answers']) for q in questions]
        s = summary(ranks)
        by = [summary([r for r, q in zip(ranks, questions) if q['kind'] == k]) for k in kinds]
        versus = '基準' if base is None else '+{}／-{}，p={:.3f}'.format(*paired_p(base, ranks))
        base = base or ranks
        print(f"| {run} | {s['hit1']}/{s['n']} | {s['hit5']}/{s['n']} | {s['mrr']:.2f} | " + ' | '.join(f"{b['hit5']}/{b['n']}" for b in by) + f' | {versus} |')


if __name__ == '__main__':
    main()
