#!/usr/bin/env python3
"""Mneme：在 Markdown 裡找段落，只讀需要的部分。只用標準函式庫。"""
import argparse
import json
import os
import re
import sys
import types
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# 不管這個資料夾叫什麼名字（例如安裝成 skill 時），都能用 app 引用
app = sys.modules['app'] = types.ModuleType('app')
app.__path__ = [str(ROOT)]
from app.core.config import CONFIG_FILE, ConfigError, read_config, select_files  # noqa: E402
from app.core.markdown import load_sections, parse_sections  # noqa: E402
from app.core.pipeline import PipelineError, Runner, feature  # noqa: E402
from app.core.text import query_terms  # noqa: E402

SNIPPET = 140


class UsageError(Exception):
    pass


def shown(file):
    return os.path.relpath(file)


def check_targets(targets):
    for target in targets:
        if not os.path.exists(target):
            raise UsageError(f'找不到搜尋範圍：{target}')


def snippet(body, terms):
    plain = ' '.join(body.split())
    lower, best, at = plain.lower(), -1, 0
    for i in range(0, len(plain), SNIPPET // 2):
        hits = sum(t in lower[i:i + SNIPPET] for t in terms)
        if hits > best:
            best, at = hits, i
    return ('…' if at else '') + plain[at:at + SNIPPET] + ('…' if at + SNIPPET < len(plain) else '')


def search(args):
    queries = [q for q in args.queries if q.strip()]
    if not queries:
        raise UsageError('請提供要搜尋的問法。')
    if not 1 <= args.limit <= 30:
        raise UsageError('--limit 必須是 1 到 30。')
    targets = args.targets or ['.']
    check_targets(targets)
    sections = load_sections(dict.fromkeys(f for t in targets for f in select_files(t)))
    dag, nodes, weights = feature('Search')
    ranking = Runner(nodes, weights).run(dag, {'queries': queries}, {'sections': sections})[:args.limit]
    by_id, terms = {s['id']: s for s in sections}, [t for q in queries for t in query_terms(q)]
    hits = []
    for hit in ranking:
        s = by_id[hit['id']]
        file, line = hit['id'].rsplit(':', 1)
        hits.append({'location': f'{shown(file)}:{line}', 'path': s['path'], 'chars': len(s['body']), 'snippet': snippet(s['body'], terms)})
    if args.json:
        return json.dumps(hits, ensure_ascii=False, indent=2)
    if not hits:
        return '沒有找到。換個說法，或同時用中文和英文各問一次。'
    return '\n\n'.join(f"{h['location']}  ({h['chars']} 字元)\n  {h['path']}\n  {h['snippet']}" for h in hits)


def read(args):
    out = []
    for location in args.locations:
        match = re.fullmatch(r'(.+):(\d+)', location)
        if not match:
            raise UsageError(f'位置要寫成「檔案:行號」：{location}')
        file, line = match[1], int(match[2])
        if not os.path.isfile(file):
            raise UsageError(f'找不到檔案：{file}')
        _, lines, sections = parse_sections(Path(file).read_text(encoding='utf-8', errors='replace'))
        index = next((i for i, s in enumerate(sections) if s['line'] <= line <= s['end']), None)
        if index is None:
            raise UsageError(f'{file} 只有 {len(lines)} 行。')
        section, children = sections[index], []
        for s in sections[index + 1:]:
            if section['level'] and s['level'] <= section['level']:
                break
            children.append(s)
        text = f"=== {file}:{section['line']}-{section['end']}\n" + '\n'.join(lines[section['line'] - 1:section['end']]).rstrip()
        if children:
            nearest = min(s['level'] for s in children)
            text += '\n\n[下層段落]\n' + '\n'.join(f"- {file}:{s['line']}  {s['heading']}" for s in children if s['level'] == nearest)
        out.append(text)
    return '\n\n'.join(out)


def status(args):
    targets = args.targets or ['.']
    check_targets(targets)
    out = []
    for target in targets:
        config = os.path.isdir(target) and read_config(target)
        out.append(f"{target}（{f'使用 {CONFIG_FILE}' if config else f'沒有 {CONFIG_FILE}，關鍵字搜尋納入全部'}）")
        for label, kind, note in (('關鍵字搜尋', 'keywords', ''), ('embedding', 'embeddings', '（尚未啟用，目前不會影響搜尋）')):
            files = select_files(target, kind)
            out.append(f'{label}：{len(files)} 個檔案{note}')
            parts = (Path(os.path.relpath(f, os.path.realpath(target))).parts for f in files)
            out += [f'  {name} {n}' for name, n in Counter(p[0] + '/' if len(p) > 1 else '（最上層）' for p in parts).items()]
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(prog='cli.py', description='在 Markdown 裡找段落，只讀需要的部分')
    sub = parser.add_subparsers(dest='command', required=True, metavar='指令')
    scope = argparse.ArgumentParser(add_help=False)
    scope.add_argument('--in', dest='targets', action='append', metavar='路徑', help='搜尋範圍，可重複；預設是目前資料夾')
    p = sub.add_parser('search', parents=[scope], help='找段落；可以同時給多種問法')
    p.add_argument('queries', nargs='+', metavar='問法')
    p.add_argument('--limit', type=int, default=8, help='最多幾筆（1–30）')
    p.add_argument('--json', action='store_true')
    p.set_defaults(func=search)
    p = sub.add_parser('read', help='讀指定的段落')
    p.add_argument('locations', nargs='+', metavar='檔案:行號')
    p.set_defaults(func=read)
    p = sub.add_parser('status', parents=[scope], help='列出哪些文件會被搜尋')
    p.set_defaults(func=status)
    args = parser.parse_args()
    try:
        print(args.func(args))
    except (UsageError, ConfigError, PipelineError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
