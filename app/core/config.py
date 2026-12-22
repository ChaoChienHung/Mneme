"""讀取被搜尋專案根目錄的 mneme.json，決定哪些文件納入搜尋。"""
import json
import os
from pathlib import Path

from .markdown import list_markdown

CONFIG_FILE = 'mneme.json'
KEYS = ('keywords', 'embeddings', 'exclude')


class ConfigError(Exception):
    pass


def read_config(root):
    root = Path(root).resolve()
    file = root / CONFIG_FILE
    if not file.exists():
        return None
    try:
        config = json.loads(file.read_text(encoding='utf-8'))
    except json.JSONDecodeError as error:
        raise ConfigError(f'{file} 不是有效的 JSON：{error}')
    if not isinstance(config, dict):
        raise ConfigError(f'{file} 必須是一個 JSON 物件。')
    for key, value in config.items():
        if key not in KEYS:
            raise ConfigError(f'{file} 有不認得的設定「{key}」，可用的是 {"、".join(KEYS)}。')
        if not isinstance(value, list) or any(not isinstance(v, str) or not v for v in value):
            raise ConfigError(f'{file} 的「{key}」必須是路徑清單。')
        for entry in value:
            path = Path(os.path.normpath(root / entry))
            if path != root and root not in path.parents:
                raise ConfigError(f'{file} 的「{entry}」超出專案資料夾。')
            if not path.exists():
                raise ConfigError(f'{file} 的「{entry}」不存在。')
    return config


def select_files(target, kind='keywords'):
    """kind 是 keywords 或 embeddings。沒寫 keywords 等於全部納入；沒寫 embeddings 等於都不做。"""
    root = Path(target).resolve()
    config = (read_config(root) if root.is_dir() else None) or {}
    include = config.get(kind, ['.'] if kind == 'keywords' else [])
    excluded = [os.path.normpath(root / e) for e in config.get('exclude', [])]
    files = dict.fromkeys(f for e in include for f in list_markdown(os.path.normpath(root / e)))
    return [f for f in files if not any(f == e or f.startswith(e + os.sep) for e in excluded)]
