"""各方法共用：讀題組、合併排名、寫出 run。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPTH = 30
PER_FILE = 2  # 和應用端相同，同一個檔案最多兩段


def file_of(key):
    return key.rsplit(':', 1)[0]


def load_set(name):
    folder = ROOT / 'data' / name
    return json.loads((folder / 'questions.json').read_text()), json.loads((folder / 'sections.json').read_text())


def trim(ranking):
    seen, out = {}, []
    for key in ranking:
        seen[file_of(key)] = seen.get(file_of(key), 0) + 1
        if seen[file_of(key)] <= PER_FILE:
            out.append(key)
        if len(out) == DEPTH:
            break
    return out


def rrf(rankings, k=60):
    score = {}
    for ranking in rankings:
        for rank, key in enumerate(ranking, 1):
            score[key] = score.get(key, 0) + 1 / (k + rank)
    return sorted(score, key=lambda key: -score[key])


def run_path(name, run):
    return ROOT / 'runs' / name / f'{run}.json'


def save_run(name, run, info, rankings):
    path = run_path(name, run)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**info, 'rankings': rankings}, ensure_ascii=False, indent=1))
