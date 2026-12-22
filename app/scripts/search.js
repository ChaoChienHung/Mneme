// 關鍵字搜尋（BM25）。每次直接讀檔，不建索引，所以不會搜到舊內容。
import fs from 'node:fs';
import path from 'node:path';
import { selectFiles } from './config.js';
import { parseSections } from './markdown.js';

const K1 = 1.5;
const B = 0.75;
const HEADING_WEIGHT = 3;
const TITLE_WEIGHT = 2;
const PER_FILE = 2;
const SNIPPET = 140;

const STOPWORDS = new Set((
  'a an the and or but if of to in on at by for from with without into over under between about as is are was were be been being '
  + 'do does did can could may might will would should must have has had not no it its this that these those i me my you your we our '
  + 'they them their he she his her what which who whom whose when where why how there here than then so such only each some any one '
  + '怎麼 什麼 為何 如何 可以 一個 一種 時候 我們 你們 他們 這個 那個 哪些 是否 以及 或者 還是'
).split(' '));

export function tokenize(text) {
  const lower = text.normalize('NFKC').toLowerCase();
  const tokens = [];
  for (const [word] of lower.matchAll(/[\p{Script=Latin}\p{N}]+/gu)) {
    // 只去掉英文複數的 s，讓 negatives 找得到 negative
    if (word.length > 1) tokens.push(/^[a-z]{3,}[a-hj-rtv-z]s$/.test(word) ? word.slice(0, -1) : word);
  }
  // 中日韓文字沒有空格，切成相鄰兩字
  for (const [run] of lower.matchAll(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]+/gu)) {
    const chars = [...run];
    if (chars.length === 1) tokens.push(run);
    for (let i = 0; i < chars.length - 1; i++) tokens.push(chars[i] + chars[i + 1]);
  }
  return tokens;
}

function queryTerms(query) {
  const all = [...new Set(tokenize(query))];
  const useful = all.filter((t) => !STOPWORDS.has(t));
  return useful.length ? useful : all;
}

export function loadSections(targets) {
  const files = [...new Set(targets.flatMap((t) => selectFiles(t)))];
  return files.flatMap((file) => {
    const { title, sections } = parseSections(fs.readFileSync(file, 'utf8'), path.basename(file).replace(/\.\w+$/, ''));
    return sections.filter((s) => s.body).map((s) => {
      const tf = new Map();
      let length = 0;
      const add = (text, weight) => {
        for (const t of tokenize(text)) { tf.set(t, (tf.get(t) ?? 0) + weight); length += weight; }
      };
      add(title, TITLE_WEIGHT);
      if (s.heading !== title) add(s.heading, HEADING_WEIGHT);
      add(s.body, 1);
      return { file, title, ...s, tf, length };
    });
  });
}

function rank(sections, terms) {
  const average = sections.reduce((n, s) => n + s.length, 0) / sections.length || 1;
  const idf = new Map(terms.map((t) => {
    const n = sections.reduce((count, s) => count + (s.tf.has(t) ? 1 : 0), 0);
    return [t, Math.log(1 + (sections.length - n + 0.5) / (n + 0.5))];
  }));
  return sections
    .map((section) => {
      let score = 0;
      for (const t of terms) {
        const tf = section.tf.get(t);
        if (tf) score += idf.get(t) * tf * (K1 + 1) / (tf + K1 * (1 - B + B * section.length / average));
      }
      return { section, score };
    })
    .filter((r) => r.score > 0)
    .sort((a, b) => b.score - a.score);
}

function snippet(body, terms) {
  const plain = body.replace(/\s+/g, ' ');
  const lower = plain.toLowerCase();
  let best = { hits: -1, at: 0 };
  for (let at = 0; at < plain.length; at += SNIPPET / 2) {
    const part = lower.slice(at, at + SNIPPET);
    const hits = terms.filter((t) => part.includes(t)).length;
    if (hits > best.hits) best = { hits, at };
  }
  return (best.at ? '…' : '') + plain.slice(best.at, best.at + SNIPPET) + (best.at + SNIPPET < plain.length ? '…' : '');
}

/** 多個問法各自排名，再依名次合併（RRF），所以中英文問法可以一起傳。 */
export function search(sections, queries, limit = 8) {
  const merged = new Map();
  const terms = queries.map(queryTerms);
  for (const t of terms) {
    rank(sections, t).forEach(({ section }, i) => merged.set(section, (merged.get(section) ?? 0) + 1 / (60 + i + 1)));
  }
  const perFile = new Map();
  return [...merged]
    .sort((a, b) => b[1] - a[1])
    .filter(([s]) => {
      const n = (perFile.get(s.file) ?? 0) + 1;
      perFile.set(s.file, n);
      return n <= PER_FILE;
    })
    .slice(0, limit)
    .map(([s]) => ({
      file: s.file,
      line: s.line,
      path: [...new Set([s.title, ...s.trail, s.heading].filter(Boolean))].join(' > '),
      chars: s.body.length,
      snippet: snippet(s.body, terms.flat()),
    }));
}
