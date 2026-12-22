import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { parseSections } from '../scripts/markdown.js';
import { tokenize } from '../scripts/search.js';

const CLI = fileURLToPath(new URL('../scripts/mneme.js', import.meta.url));

function project(t, files) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'mneme-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  for (const [name, text] of Object.entries(files)) {
    fs.mkdirSync(path.dirname(path.join(root, name)), { recursive: true });
    fs.writeFileSync(path.join(root, name), text);
  }
  const run = (...args) => {
    const r = spawnSync(process.execPath, [CLI, ...args], { cwd: root, encoding: 'utf8' });
    return { ...r, hits: args.includes('--json') && r.status === 0 ? JSON.parse(r.stdout) : null };
  };
  return { root, run };
}

const GARDEN = '---\ntitle: "庭園筆記"\n---\n\n前言。\n\n# 庭園\n\n## 澆水\n\n早上澆水最好。\n\n### 夏天\n\n傍晚再補一次。\n\n## Pruning\n\nCut dead branches in winter.\n';

test('依標題切段，忽略程式碼區塊裡的 #', () => {
  const { title, sections } = parseSections('# A\n\n```sh\n# 不是標題\n```\n\n## B\n\nb\n');
  assert.equal(title, 'A');
  assert.deepEqual(sections.map((s) => [s.heading, s.line, s.end]), [['A', 1, 6], ['B', 7, 10]]);
  assert.deepEqual(sections[1].trail, ['A']);
});

test('中文切成相鄰兩字，英文去掉複數', () => {
  assert.deepEqual(tokenize('澆水嗎 Branches status KV2'), ['branche', 'status', 'kv2', '澆水', '水嗎']);
});

test('search 的位置可以直接交給 read，而且只讀那一段', (t) => {
  const { run } = project(t, { 'notes/garden.md': GARDEN, 'notes/other.md': '# 其他\n\n無關內容。\n' });
  const { hits } = run('search', '澆水', '--json');
  assert.equal(hits[0].location, 'notes/garden.md:9');
  assert.equal(hits[0].path, '庭園筆記 > 庭園 > 澆水');
  const { stdout } = run('read', hits[0].location);
  assert.match(stdout, /早上澆水最好/);
  assert.doesNotMatch(stdout, /傍晚|Pruning/);
  assert.match(stdout, /notes\/garden\.md:13 {2}夏天/);
});

test('可以同時用中英文問法，任一種找到就會列出', (t) => {
  const { run } = project(t, { 'garden.md': GARDEN });
  assert.equal(run('search', '修剪', '--json').hits.length, 0);
  assert.equal(run('search', '修剪', 'pruning', '--json').hits[0].path, '庭園筆記 > 庭園 > Pruning');
});

test('改過檔案後馬上搜得到', (t) => {
  const { root, run } = project(t, { 'a.md': '# A\n\n舊的\n' });
  assert.equal(run('search', '嶄新', '--json').hits.length, 0);
  fs.writeFileSync(path.join(root, 'a.md'), '# A\n\n嶄新\n');
  assert.equal(run('search', '嶄新', '--json').hits.length, 1);
});

test('mneme.json 分開指定關鍵字與 embedding 的資料夾', (t) => {
  const { run } = project(t, {
    'mneme.json': JSON.stringify({ keywords: ['wiki', 'README.md'], embeddings: ['wiki'], exclude: ['wiki/old'] }),
    'README.md': '# R\n\n蘋果\n', 'wiki/a.md': '# A\n\n蘋果\n', 'wiki/old/b.md': '# B\n\n蘋果\n', 'wiki/older.md': '# C\n\n蘋果\n', 'drafts/c.md': '# D\n\n蘋果\n',
  });
  assert.deepEqual(run('search', '蘋果', '--json').hits.map((h) => h.location).sort(), ['README.md:1', 'wiki/a.md:1', 'wiki/older.md:1']);
  // 直接指定的資料夾優先於設定檔
  assert.equal(run('search', '蘋果', '--in', 'drafts', '--json').hits.length, 1);
  const { stdout } = run('status');
  assert.match(stdout, /關鍵字搜尋：3 個檔案/);
  assert.match(stdout, /embedding：2 個檔案/);
});

test('設定檔有錯時說明原因，不會默默少搜文件', (t) => {
  const { root, run } = project(t, { 'a.md': '# A\n\n蘋果\n' });
  for (const [text, reason] of [['{', /不是有效的 JSON/], ['{"keyword":["."]}', /不認得/], ['{"keywords":["wkii"]}', /不存在/], ['{"keywords":[".."]}', /超出/], ['{"keywords":"."}', /清單/]]) {
    fs.writeFileSync(path.join(root, 'mneme.json'), text);
    const r = run('search', '蘋果');
    assert.equal(r.status, 2);
    assert.match(r.stderr, reason);
  }
});

test('輸入錯誤回傳狀態碼 2', (t) => {
  const { run } = project(t, { 'a.md': '# A\n' });
  for (const args of [['search'], ['search', 'x', '--limit', '0'], ['search', 'x', '--in', 'nope'], ['read', 'a.md'], ['read', 'a.md:99'], ['read', 'nope.md:1'], ['wat'], ['search', 'x', '--wat']]) {
    assert.equal(run(...args).status, 2, args.join(' '));
  }
});
