#!/usr/bin/env python3
"""用一條鏈路跑完一個題組。

  python -m Pipeline.run <功能> <候選> <題組> [--run main] [--output 節點] [--queries 1]

候選寫 app 代表目前應用使用的鏈路，而且只用 app 的節點；其他對應 Pipeline/<功能>/<候選>/pipeline.json。
"""
import argparse

from core import ROOT
from core.data import load_context, load_set
from core.runs import Run
from core.scoring import score
from app.core.pipeline import PipelineError, Runner, feature, plan


def open_candidate(name, candidate, cache=None):
    """app 只用應用端的節點；其他候選先找實驗的變體，再找應用端的。"""
    path = None if candidate == 'app' else ROOT / 'Pipeline' / name / candidate / 'pipeline.json'
    dag, nodes, weights = feature(name, path)
    if path:
        nodes, weights = [ROOT, *nodes], [str(ROOT / '{use}/runs/{run}/checkpoints'), *weights]
    return dag, Runner(nodes, weights, cache)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('feature', metavar='功能')
    p.add_argument('candidate', metavar='候選')
    p.add_argument('set', metavar='題組')
    p.add_argument('--run', help='run 名稱；預設 main，或 --output 的節點名稱')
    p.add_argument('--output', metavar='節點', help='只跑到這個節點，單獨評估它')
    p.add_argument('--queries', type=int, help='每題只用前幾種問法；預設全部')
    a = p.parse_args()
    if a.queries is not None and a.queries < 1:
        p.error('--queries 至少是 1')
    folder = ROOT / 'Pipeline' / a.feature / a.candidate
    try:
        dag, runner = open_candidate(a.feature, a.candidate, ROOT / 'cache/nodes')
        code = {n: runner.digest(runner.find(dag['nodes'][n]['use']).glob('*.py')) for n in plan(dag, a.output)}
        info, questions, version = load_set(a.set)
        split = info.get('split', 'validation')
        context, corpus = load_context(a.set)
        run = Run(folder / 'runs' / (a.run or a.output or 'main'), {
            'pipeline': dag, 'output': a.output or dag['output'], 'queries': a.queries or 'all', 'code': {**code, 'app/core': runner.shared}})
        run.check_unused(split, a.set)
        rankings = {q['id']: [h['id'] for h in runner.run(dag, {'queries': q['queries'][:a.queries]}, context, a.output, corpus)] for q in questions}
    except PipelineError as error:
        raise SystemExit(str(error))
    metrics = score(questions, rankings)
    run.save(split, a.set, {**metrics, 'data': version, 'context': corpus}, rankings)
    print(f'{run.folder.relative_to(ROOT)}：{metrics}')


if __name__ == '__main__':
    main()
