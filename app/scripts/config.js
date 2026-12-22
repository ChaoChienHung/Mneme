// 讀取專案根目錄的 mneme.json，決定哪些文件納入搜尋。
import fs from 'node:fs';
import path from 'node:path';
import { listMarkdown } from './markdown.js';

export const CONFIG_FILE = 'mneme.json';
const KEYS = ['keywords', 'embeddings', 'exclude'];

export class ConfigError extends Error {}

export function readConfig(root) {
  const file = path.join(root, CONFIG_FILE);
  if (!fs.existsSync(file)) return null;
  let config;
  try { config = JSON.parse(fs.readFileSync(file, 'utf8')); }
  catch (error) { throw new ConfigError(`${file} 不是有效的 JSON：${error.message}`); }
  if (!config || typeof config !== 'object' || Array.isArray(config)) throw new ConfigError(`${file} 必須是一個 JSON 物件。`);
  for (const [key, value] of Object.entries(config)) {
    if (!KEYS.includes(key)) throw new ConfigError(`${file} 有不認得的設定「${key}」，可用的是 ${KEYS.join('、')}。`);
    if (!Array.isArray(value) || value.some((v) => typeof v !== 'string' || !v)) throw new ConfigError(`${file} 的「${key}」必須是路徑清單。`);
    for (const entry of value) {
      const inside = path.relative(root, path.resolve(root, entry));
      if (inside === '..' || inside.startsWith(`..${path.sep}`) || path.isAbsolute(inside)) throw new ConfigError(`${file} 的「${entry}」超出專案資料夾。`);
      if (!fs.existsSync(path.join(root, entry))) throw new ConfigError(`${file} 的「${entry}」不存在。`);
    }
  }
  return config;
}

/** kind 是 keywords 或 embeddings。沒寫 keywords 等於全部納入；沒寫 embeddings 等於都不做。 */
export function selectFiles(target, kind = 'keywords') {
  const root = path.resolve(target);
  const config = fs.statSync(root).isDirectory() ? readConfig(root) : null;
  const include = config?.[kind] ?? (kind === 'keywords' ? ['.'] : []);
  const excluded = (config?.exclude ?? []).map((e) => path.resolve(root, e));
  const files = include.flatMap((e) => listMarkdown(path.resolve(root, e)));
  return [...new Set(files)].filter((f) => !excluded.some((e) => f === e || f.startsWith(e + path.sep)));
}
