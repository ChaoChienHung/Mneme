"""讀 DAG 設定、照順序執行節點、需要時重用先前結果。只用標準函式庫，也不知道節點在做什麼。

DAG 是一份 JSON：
  {"nodes": {"名稱": {"use": "階段/家族/變體", "inputs": ["上游名稱"], ...其他設定}}, "output": "名稱"}

節點是 <階段>/<家族>/<變體>/node.py，要有：
  def run(request, inputs, params, context) -> 可以轉成 JSON 的結果
可以用 `from .model import ...` 引用同資料夾的檔案。設定裡有 "run" 時，params["weights"] 是那個 run 的權重資料夾。
"""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent


class PipelineError(Exception):
    pass


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise PipelineError(f'找不到檔案：{path}')
    except json.JSONDecodeError as error:
        raise PipelineError(f'{path} 不是有效的 JSON：{error}')


def plan(dag, output=None):
    """回傳要執行的節點順序；只包含 output 用得到的節點。"""
    nodes, output = dag.get('nodes') or {}, output or dag.get('output')
    if output not in nodes:
        raise PipelineError(f'output「{output}」不是 DAG 裡的節點，可用的是 {"、".join(nodes)}')
    order, visiting = [], []

    def visit(name, parent=None):
        if name not in nodes:
            raise PipelineError(f'節點「{parent}」的上游「{name}」不存在')
        if name in visiting:
            raise PipelineError(f'DAG 有循環：{" -> ".join([*visiting[visiting.index(name):], name])}')
        if name in order:
            return
        if not nodes[name].get('use'):
            raise PipelineError(f'節點「{name}」沒有寫 use')
        visiting.append(name)
        for upstream in nodes[name].get('inputs', []):
            visit(upstream, name)
        visiting.pop()
        order.append(name)

    visit(output)
    return order


def feature(name, path=None):
    """功能的鏈路，以及它的節點與權重位置；`path` 可換成候選鏈路。"""
    places = [APP / name / 'pipeline', HERE]
    return load(path or places[0] / 'pipeline.json'), [p / 'nodes' for p in places], [str(p / 'models/{use}/{run}') for p in places]


class Runner:
    """依序在指定的位置尋找節點和權重；app 只給自己的，實驗再加上實驗用的。"""

    def __init__(self, folders, weights=(), cache=None):
        self.folders, self.weights, self.cache = [Path(f) for f in folders], weights, cache and Path(cache)
        self.modules = {}
        # 節點共用的程式也會影響結果；這支只負責排程，改了不必重跑
        self.shared = self.digest(p for p in HERE.glob('*.py') if p != Path(__file__).resolve())

    @staticmethod
    def digest(paths):
        return hashlib.sha256(b''.join(p.name.encode() + p.read_bytes() for p in sorted(paths))).hexdigest()

    def find(self, use):
        path = next((f / use for f in self.folders if (f / use / 'node.py').is_file()), None)
        if path is None:
            raise PipelineError(f'找不到節點「{use}」')
        return path

    def find_weights(self, use, run):
        path = next((Path(w.format(use=use, run=run)) for w in self.weights if Path(w.format(use=use, run=run)).is_dir()), None)
        if path is None:
            raise PipelineError(f'「{use}」沒有 run「{run}」的權重，請先訓練或下載')
        return path

    def module(self, use):
        # 真的要執行才載入，所以結果都在快取時，不必安裝節點需要的套件
        if use not in self.modules:
            folder = self.find(use)
            # 當成套件載入，節點才能引用同資料夾的檔案
            name = 'node_' + re.sub(r'\W', '_', use) + '_' + hashlib.sha256(str(folder).encode()).hexdigest()[:8]
            spec = importlib.util.spec_from_file_location(name, folder / 'node.py', submodule_search_locations=[str(folder)])
            module = sys.modules[name] = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
            except ModuleNotFoundError as error:
                raise PipelineError(f'節點「{use}」需要安裝 {error.name}')
            self.modules[use] = module
        return self.modules[use]

    def run(self, dag, request, context, output=None, fingerprint=''):
        """fingerprint 代表 context 裡的資料版本；資料變了就要給不同的值，否則會用到舊結果。"""
        results, keys = {}, {}
        for name in plan(dag, output):
            config = dag['nodes'][name]
            source = self.digest(self.find(config['use']).glob('*.py'))
            params = {k: v for k, v in config.items() if k not in ('use', 'inputs')}
            upstream = config.get('inputs', [])
            keys[name] = hashlib.sha256(json.dumps(
                [self.shared, source, params, [keys[u] for u in upstream], request, fingerprint],
                sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            saved = self.cache and self.cache / keys[name][:2] / f'{keys[name]}.json'
            if saved and saved.exists():
                results[name] = json.loads(saved.read_text(encoding='utf-8'))
                continue
            if 'run' in config:
                params['weights'] = self.find_weights(config['use'], config['run'])
            results[name] = self.module(config['use']).run(request, [results[u] for u in upstream], params, context)
            if saved:
                saved.parent.mkdir(parents=True, exist_ok=True)
                temp = saved.with_suffix('.tmp')
                temp.write_text(json.dumps(results[name], ensure_ascii=False), encoding='utf-8')
                temp.replace(saved)
        return results[name]
