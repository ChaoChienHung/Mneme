// 用應用端的切段方式匯出段落，讓每種方法都搜同一批段落。
// 用法：node core/sections.mjs <題組>
import fs from 'node:fs';
import path from 'node:path';
import { loadSections } from '../../app/scripts/search.js';

export function openSet(name) {
  if (!name) throw new Error('請指定題組，例如 nexus-dev');
  const dir = path.resolve(import.meta.dirname, '../data', name);
  const { corpus } = JSON.parse(fs.readFileSync(path.join(dir, 'set.json'), 'utf8'));
  const root = path.resolve(dir, corpus);
  const questions = JSON.parse(fs.readFileSync(path.join(dir, 'questions.json'), 'utf8'));
  for (const q of questions) for (const a of q.answers) if (!fs.existsSync(path.join(root, a))) throw new Error(`${q.id} 的答案不存在：${a}`);
  return { dir, root, questions };
}

export const key = (root, s) => `${path.relative(root, s.file)}:${s.line}`;

if (process.argv[1] === import.meta.filename) {
  const { dir, root } = openSet(process.argv[2]);
  const sections = loadSections([root]).map((s) => ({
    key: key(root, s), title: [...new Set([s.title, ...s.trail, s.heading].filter(Boolean))].join(' > '), body: s.body,
  }));
  fs.writeFileSync(path.join(dir, 'sections.json'), JSON.stringify(sections));
  console.log(`${sections.length} 段`);
}
