"""所有 run 共用同一個版面，不管是單一變體還是整條鏈路。

  runs/<run>/
  ├── settings.json              這個 run 是什麼：DAG、程式版本、問法數
  ├── events.log                 發生過什麼，每行一個 JSON
  ├── validation/<題組>/         metrics.json 與 rankings.json；可以重寫
  └── test/<題組>/               同樣兩個檔案；只能寫一次
"""
import json
import subprocess
from datetime import datetime, timezone

from core import ROOT


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    temp.replace(path)


def git_revision():
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


class Run:
    def __init__(self, folder, settings):
        """建立 run；設定相同時沿用既有的。"""
        self.folder, path = folder, folder / 'settings.json'
        settings = json.loads(json.dumps(settings))
        if path.exists():
            saved = json.loads(path.read_text(encoding='utf-8'))['settings']
            changed = sorted(k for k in saved.keys() | settings.keys() if saved.get(k) != settings.get(k))
            if changed:
                raise SystemExit(f'{folder.name} 已存在，但 {"、".join(changed)} 不同，請換一個 run 名稱。')
        else:
            write_json(path, {'settings': settings, 'git_revision': git_revision(), 'created': self.now()})
        self.event('started')

    @staticmethod
    def now():
        return datetime.now(timezone.utc).isoformat(timespec='seconds')

    def event(self, name, **details):
        with open(self.folder / 'events.log', 'a', encoding='utf-8') as f:
            f.write(json.dumps({'time': self.now(), 'event': name, **details}, ensure_ascii=False) + '\n')

    def check_unused(self, split, name):
        if split == 'test' and (self.folder / 'test' / name).exists():
            raise SystemExit(f'{self.folder.name} 已經在 {name} 跑過 test；每個 run 只能跑一次。')

    def save(self, split, name, metrics, rankings):
        self.check_unused(split, name)
        write_json(self.folder / split / name / 'rankings.json', rankings)
        write_json(self.folder / split / name / 'metrics.json', metrics)
        self.event(split, set=name, **metrics)
