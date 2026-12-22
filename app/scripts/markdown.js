// 找出 Markdown 檔，並依標題切成段落。
import fs from 'node:fs';
import path from 'node:path';

const SKIP_DIRS = new Set(['node_modules', 'venv', 'dist', 'build', 'coverage', '__pycache__', 'vendor']);

export function listMarkdown(target) {
  if (!fs.statSync(target).isDirectory()) return [target];
  const files = [];
  for (const entry of fs.readdirSync(target, { withFileTypes: true })) {
    if (entry.name.startsWith('.')) continue;
    const full = path.join(target, entry.name);
    if (entry.isDirectory()) {
      if (!SKIP_DIRS.has(entry.name)) files.push(...listMarkdown(full));
    } else if (entry.isFile() && /\.(md|mdx|markdown)$/i.test(entry.name)) files.push(full);
  }
  return files.sort();
}

/** 每段有 line（標題所在行，從 1 起算）、end（最後一行）、level、heading、trail（上層標題）與 body。 */
export function parseSections(text, fallbackTitle = '') {
  const lines = text.split(/\r?\n/);
  let start = 0;
  let title = '';
  if (lines[0]?.trim() === '---') {
    const close = lines.findIndex((l, i) => i > 0 && l.trim() === '---');
    if (close > 0) {
      start = close + 1;
      const found = lines.slice(1, close).map((l) => l.match(/^title:\s*(.+?)\s*$/)).find(Boolean);
      if (found) title = found[1].replace(/^(["'])(.*)\1$/, '$2');
    }
  }

  const heads = [];
  let fence = null;
  for (let i = start; i < lines.length; i++) {
    const mark = lines[i].match(/^ {0,3}(`{3,}|~{3,})(.*)$/);
    if (fence) {
      if (mark && mark[1][0] === fence[0] && mark[1].length >= fence.length && !mark[2].trim()) fence = null;
      continue;
    }
    if (mark) { fence = mark[1]; continue; }
    const head = lines[i].match(/^ {0,3}(#{1,6})\s+(.+?)(?:\s+#+)?\s*$/);
    if (head) heads.push({ line: i + 1, level: head[1].length, heading: head[2] });
  }
  title ||= heads.find((h) => h.level === 1)?.heading || fallbackTitle;

  // 第一個標題之前的內容（含 frontmatter）自成一段
  const all = heads[0]?.line === 1 ? heads : [{ line: 1, level: 0, heading: '' }, ...heads];
  const stack = [];
  const sections = all.map((h, i) => {
    while (stack.length && stack.at(-1).level >= h.level) stack.pop();
    const trail = stack.map((s) => s.heading).filter(Boolean);
    if (h.level) stack.push(h);
    const end = (all[i + 1]?.line ?? lines.length + 1) - 1;
    return { ...h, end, trail, body: lines.slice(h.level ? h.line : h.line - 1, end).join('\n').trim() };
  });
  return { title, lines, sections };
}
