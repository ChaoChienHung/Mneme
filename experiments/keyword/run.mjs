// 基準：直接呼叫應用端的搜尋。用法：node keyword/run.mjs <題組> <run 名稱> [--queries 1|2]
import fs from 'node:fs';
import path from 'node:path';
import { parseArgs } from 'node:util';
import { loadSections, search } from '../../app/scripts/search.js';
import { key, openSet } from '../core/sections.mjs';

const { values, positionals: [set, run] } = parseArgs({ allowPositionals: true, options: { queries: { type: 'string', default: '2' } } });
if (!run) throw new Error('用法：node keyword/run.mjs <題組> <run 名稱> [--queries 1|2]');
const { root, questions } = openSet(set);
const sections = loadSections([root]);
const rankings = Object.fromEntries(questions.map((q) => [q.id, search(sections, q.queries.slice(0, Number(values.queries)), 30).map((h) => key(root, h))]));
const dir = path.resolve(import.meta.dirname, '../runs', set);
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, `${run}.json`), JSON.stringify({ method: 'keyword', queries: Number(values.queries), rankings }, null, 1));
