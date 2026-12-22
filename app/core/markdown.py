"""找出 Markdown 檔，並依標題切成段落。"""
import os
import re
from pathlib import Path

SKIP = {'node_modules', 'venv', 'dist', 'build', 'coverage', '__pycache__', 'vendor'}
SUFFIXES = ('.md', '.mdx', '.markdown')
FENCE = re.compile(r' {0,3}(`{3,}|~{3,})(.*)$')
HEADING = re.compile(r' {0,3}(#{1,6})\s+(.+?)(?:\s+#+)?\s*$')


def list_markdown(target):
    if os.path.isfile(target):
        return [str(target)]
    files = []
    for folder, dirs, names in os.walk(target):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in SKIP]
        files += [os.path.join(folder, n) for n in names
                  if not n.startswith('.') and n.lower().endswith(SUFFIXES) and not os.path.islink(os.path.join(folder, n))]
    return sorted(files)


def parse_sections(text, fallback=''):
    """回傳（標題, 行, 段落）。段落有 line（標題行，從 1 起算）、end、level、heading、trail（上層標題）與 body。"""
    lines = text.replace('\r\n', '\n').split('\n')
    start, title = 0, ''
    if lines[0].strip() == '---':
        close = next((i for i, l in enumerate(lines) if i and l.strip() == '---'), 0)
        if close:
            start = close + 1
            found = next((m for m in (re.match(r'title:\s*(.+?)\s*$', l) for l in lines[1:close]) if m), None)
            if found:
                title = re.sub(r'^(["\'])(.*)\1$', r'\2', found[1])
    heads, fence = [], None
    for i in range(start, len(lines)):
        mark = FENCE.match(lines[i])
        if fence:
            if mark and mark[1][0] == fence[0] and len(mark[1]) >= len(fence) and not mark[2].strip():
                fence = None
        elif mark:
            fence = mark[1]
        elif head := HEADING.match(lines[i]):
            heads.append({'line': i + 1, 'level': len(head[1]), 'heading': head[2]})
    title = title or next((h['heading'] for h in heads if h['level'] == 1), fallback)
    # 第一個標題之前的內容（含 frontmatter）自成一段
    if not heads or heads[0]['line'] != 1:
        heads.insert(0, {'line': 1, 'level': 0, 'heading': ''})
    stack, sections = [], []
    for i, h in enumerate(heads):
        while stack and stack[-1]['level'] >= h['level']:
            stack.pop()
        trail = [s['heading'] for s in stack]
        if h['level']:
            stack.append(h)
        end = heads[i + 1]['line'] - 1 if i + 1 < len(heads) else len(lines)
        body = '\n'.join(lines[h['line'] if h['level'] else h['line'] - 1:end]).strip()
        sections.append({**h, 'end': end, 'trail': trail, 'body': body})
    return title, lines, sections


def load_sections(files, base=None):
    """每段加上 id（檔案:行號）與 path（標題路徑）；給 base 時 id 用相對路徑。空段落略過。"""
    out = []
    for file in files:
        title, _, sections = parse_sections(Path(file).read_text(encoding='utf-8', errors='replace'), Path(file).stem)
        name = os.path.relpath(file, base) if base else str(file)
        for s in sections:
            if s['body']:
                path = ' > '.join(dict.fromkeys(x for x in [title, *s['trail'], s['heading']] if x))
                out.append({**s, 'id': f"{name}:{s['line']}", 'title': title, 'path': path})
    return out
