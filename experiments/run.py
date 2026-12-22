#!/usr/bin/env python3
"""用一份 DAG 跑完一個題組，把排名存成 run。

  python run.py <題組> <DAG> [--output 節點] [--queries 1] [--name run 名稱]

DAG 寫 app 代表目前應用使用的那一份，其他名稱對應 pipelines/search/<名稱>.json。
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT.parent / 'app'
sys.path.insert(0, str(APP))
from core.config import select_files  # noqa: E402
from core.markdown import load_sections  # noqa: E402
from core.pipeline import APP_NODES, PipelineError, Runner, load, plan  # noqa: E402


def load_set(name):
    folder = ROOT / 'data' / name
    corpus = (folder / json.loads((folder / 'set.json').read_text(encoding='utf-8'))['corpus']).resolve()
    questions = json.loads((folder / 'questions.json').read_text(encoding='utf-8'))
    for q in questions:
        for answer in q['answers']:
            if not (corpus / answer).exists():
                raise PipelineError(f"{q['id']} 的答案不存在：{answer}")
    return questions, load_sections(select_files(corpus), base=corpus)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('set', metavar='題組')
    p.add_argument('dag', metavar='DAG')
    p.add_argument('--output', metavar='節點', help='只跑到這個節點，單獨評估它')
    p.add_argument('--queries', type=int, help='每題只用前幾種問法；預設全部')
    p.add_argument('--name', help='run 名稱；預設由 DAG、節點和問法數組成')
    a = p.parse_args()
    if a.queries is not None and a.queries < 1:
        p.error('--queries 至少是 1')
    try:
        dag = load(APP / 'pipelines/search.json' if a.dag == 'app' else ROOT / 'pipelines/search' / f'{a.dag}.json')
        plan(dag, a.output)
        questions, sections = load_set(a.set)
        fingerprint = hashlib.sha256(json.dumps(sections, ensure_ascii=False).encode()).hexdigest()
        context = {'sections': sections, 'models': ROOT / 'models', 'cache': ROOT / 'cache'}
        runner = Runner([APP_NODES, ROOT / 'nodes'], cache=ROOT / 'cache/nodes')
        rankings = {q['id']: [h['id'] for h in runner.run(dag, {'queries': q['queries'][:a.queries]}, context, a.output, fingerprint)]
                    for q in questions}
    except PipelineError as error:
        sys.exit(str(error))
    name = a.name or '-'.join([a.dag, *([a.output] if a.output else []), *([f'{a.queries}q'] if a.queries else [])])
    path = ROOT / 'runs' / a.set / f'{name}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'dag': dag, 'output': a.output or dag['output'], 'queries': a.queries or 'all',
                                'corpus': fingerprint, 'rankings': rankings}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{name}：{len(questions)} 題、{len(sections)} 段')


if __name__ == '__main__':
    main()
