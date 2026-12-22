"""語意搜尋。目前只支援 multilingual-e5 系列（query:／passage: 前綴、平均池化）。

用法：python -m embedding.run <題組> <run 名稱> --model multilingual-e5-small [--queries 1|2]
"""
import argparse
import hashlib
import json
import time

import torch
from transformers import AutoModel, AutoTokenizer

from core.ranking import DEPTH, ROOT, load_set, rrf, save_run, trim

WINDOW, OVERLAP, HEAD = 510, 50, 120


class Encoder:
    def __init__(self, folder):
        self.device = 'mps' if torch.backends.mps.is_available() else 'cuda' if torch.cuda.is_available() else 'cpu'
        self.tok = AutoTokenizer.from_pretrained(folder, local_files_only=True)
        self.model = AutoModel.from_pretrained(folder, local_files_only=True).to(self.device).eval()

    def ids(self, text):
        return self.tok(text, add_special_tokens=False, verbose=False)['input_ids']

    def chunks(self, prefix, title, body):
        """太長的段落切成重疊的小塊，每塊都帶標題。"""
        head = self.ids(f'{prefix}{title}\n' if title else prefix)[:HEAD]
        ids, size = self.ids(body), WINDOW - len(head)
        for i in range(0, max(len(ids), 1), size - OVERLAP):
            yield [self.tok.cls_token_id, *head, *ids[i:i + size], self.tok.sep_token_id]
            if i + size >= len(ids):
                break

    def encode(self, chunks, batch=16):
        order, out = sorted(range(len(chunks)), key=lambda i: len(chunks[i])), [None] * len(chunks)
        with torch.inference_mode():
            for i in range(0, len(order), batch):
                part = order[i:i + batch]
                x = self.tok.pad({'input_ids': [chunks[j] for j in part]}, return_tensors='pt').to(self.device)
                mask = x['attention_mask'].unsqueeze(-1)
                vec = (self.model(**x).last_hidden_state.float() * mask).sum(1) / mask.sum(1)
                for j, v in zip(part, torch.nn.functional.normalize(vec, dim=-1).cpu()):
                    out[j] = v
        return torch.stack(out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('set'); p.add_argument('run'); p.add_argument('--model', required=True)
    p.add_argument('--queries', type=int, choices=(1, 2), default=2)
    a = p.parse_args()
    if 'e5' not in a.model:
        p.error('目前只支援 multilingual-e5 系列；其他模型的前綴和池化方式不同，要先加上。')
    questions, sections = load_set(a.set)
    enc = Encoder(ROOT / 'models' / a.model)

    digest = hashlib.sha256(json.dumps([a.model, WINDOW, OVERLAP, HEAD, sections]).encode()).hexdigest()[:12]
    cache = ROOT / 'data' / a.set / f'vectors-{digest}.pt'
    if not cache.exists():
        start, chunks, owner = time.time(), [], []
        for n, s in enumerate(sections):
            new = list(enc.chunks('passage: ', s['title'], s['body']))
            chunks += new
            owner += [n] * len(new)
        torch.save((enc.encode(chunks), torch.tensor(owner)), cache)
        print(f'{len(sections)} 段、{len(chunks)} 塊，{time.time() - start:.0f} 秒')
    vectors, owner = torch.load(cache, weights_only=True)

    rankings = {}
    for q in questions:
        each = []
        for query in q['queries'][:a.queries]:
            sims = enc.encode([next(enc.chunks('query: ', '', query))]) @ vectors.T
            best = torch.full((1, len(sections)), -1.0).scatter_reduce(1, owner[None], sims, 'amax')[0]
            each.append([sections[i]['key'] for i in best.topk(min(DEPTH * 4, len(sections))).indices.tolist()])
        rankings[q['id']] = trim(rrf(each))
    save_run(a.set, a.run, {'method': 'embedding', 'model': a.model, 'queries': a.queries}, rankings)


if __name__ == '__main__':
    main()
