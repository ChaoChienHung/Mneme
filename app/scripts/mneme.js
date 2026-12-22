#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { parseArgs } from 'node:util';
import { CONFIG_FILE, ConfigError, readConfig, selectFiles } from './config.js';
import { parseSections } from './markdown.js';
import { loadSections, search } from './search.js';

const HELP = `mneme — 在 Markdown 裡找段落，只讀需要的部分

  mneme search <問法> [另一種問法 ...] [--in 資料夾或檔案] [--limit 8] [--json]
  mneme read <檔案:行號> [更多位置 ...]
  mneme status [--in 資料夾]

  --in      搜尋範圍，可重複；預設是目前資料夾
  --limit   最多幾筆（1–50）
  --json    以 JSON 輸出搜尋結果
`;

class UsageError extends Error {}
const shown = (file) => path.relative(process.cwd(), file) || file;

function checkTargets(targets) {
  for (const target of targets) if (!fs.existsSync(target)) throw new UsageError(`找不到搜尋範圍：${target}`);
}

function runStatus(targets) {
  checkTargets(targets);
  return targets.map((target) => {
    const config = fs.statSync(target).isDirectory() && readConfig(path.resolve(target));
    const line = (label, kind, note) => {
      const files = selectFiles(target, kind);
      const folders = new Map();
      for (const f of files) {
        const [top, ...rest] = path.relative(path.resolve(target), f).split(path.sep);
        const name = rest.length ? `${top}/` : '（最上層）';
        folders.set(name, (folders.get(name) ?? 0) + 1);
      }
      return [`${label}：${files.length} 個檔案${note}`, ...[...folders].map(([name, n]) => `  ${name} ${n}`)].join('\n');
    };
    return `${target}（${config ? `使用 ${CONFIG_FILE}` : `沒有 ${CONFIG_FILE}，關鍵字搜尋納入全部`}）\n`
      + `${line('關鍵字搜尋', 'keywords', '')}\n${line('embedding', 'embeddings', '（尚未實作，目前不會影響搜尋）')}`;
  }).join('\n\n');
}

function runSearch(queries, options) {
  if (!queries.some((q) => q.trim())) throw new UsageError('請提供要搜尋的問法。');
  const limit = Number(options.limit);
  if (!Number.isInteger(limit) || limit < 1 || limit > 50) throw new UsageError('--limit 必須是 1 到 50 的整數。');
  checkTargets(options.in);
  const hits = search(loadSections(options.in), queries.filter((q) => q.trim()), limit)
    .map((h) => ({ location: `${shown(h.file)}:${h.line}`, path: h.path, chars: h.chars, snippet: h.snippet }));
  if (options.json) return JSON.stringify(hits, null, 2);
  if (!hits.length) return '沒有找到。換個說法，或同時用中文和英文各問一次。';
  return hits.map((h) => `${h.location}  (${h.chars} 字元)\n  ${h.path}\n  ${h.snippet}`).join('\n\n');
}

function runRead(locations) {
  if (!locations.length) throw new UsageError('請提供位置，例如 docs/guide.md:12。');
  return locations.map((location) => {
    const match = location.match(/^(.+):(\d+)$/);
    if (!match) throw new UsageError(`位置要寫成「檔案:行號」：${location}`);
    const [, file, lineText] = match;
    if (!fs.existsSync(file) || !fs.statSync(file).isFile()) throw new UsageError(`找不到檔案：${file}`);
    const line = Number(lineText);
    const { lines, sections } = parseSections(fs.readFileSync(file, 'utf8'));
    const index = sections.findIndex((s) => line >= s.line && line <= s.end);
    if (index < 0) throw new UsageError(`${file} 只有 ${lines.length} 行。`);
    const section = sections[index];
    const children = [];
    for (const s of sections.slice(index + 1)) {
      if (section.level && s.level <= section.level) break;
      children.push(s);
    }
    const nearest = Math.min(...children.map((s) => s.level));
    const list = children.filter((s) => s.level === nearest).map((s) => `- ${file}:${s.line}  ${s.heading}`);
    return `=== ${file}:${section.line}-${section.end}\n${lines.slice(section.line - 1, section.end).join('\n').trimEnd()}`
      + (list.length ? `\n\n[下層段落]\n${list.join('\n')}` : '');
  }).join('\n\n');
}

try {
  const { values, positionals: [command, ...rest] } = parseArgs({
    allowPositionals: true,
    options: {
      in: { type: 'string', multiple: true, default: ['.'] },
      limit: { type: 'string', default: '8' },
      json: { type: 'boolean', default: false },
      help: { type: 'boolean', short: 'h', default: false },
    },
  });
  if (values.help || !command) console.log(HELP);
  else if (command === 'search') console.log(runSearch(rest, values));
  else if (command === 'read') console.log(runRead(rest));
  else if (command === 'status') console.log(runStatus(values.in));
  else throw new UsageError(`沒有這個指令：${command}`);
} catch (error) {
  if (!(error instanceof UsageError) && !(error instanceof ConfigError) && !error.code?.startsWith('ERR_PARSE_ARGS')) throw error;
  console.error(`${error.message}\n執行 mneme --help 看用法。`);
  process.exitCode = 2;
}
