"""語意搜尋。設定：model（experiments/models/ 裡的資料夾）、depth、per_file。

目前只支援 multilingual-e5 系列（query:／passage: 前綴、平均池化）。需要 torch 和 transformers。
"""
import hashlib
import json

import torch
from transformers import AutoModel, AutoTokenizer

from core.pipeline import PipelineError
from core.ranking import rrf, trim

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


def prepare(model, context):
    """載入模型並計算段落向量；向量存檔，段落或切法變了才重算。"""
    sections, encoder = context['sections'], Encoder(context['models'] / model)
    digest = hashlib.sha256(json.dumps(
        [model, WINDOW, OVERLAP, HEAD, [[s['id'], s['path'], s['body']] for s in sections]]).encode()).hexdigest()[:16]
    saved = context['cache'] / f'vectors-{digest}.pt'
    if not saved.exists():
        chunks, owner = [], []
        for n, s in enumerate(sections):
            new = list(encoder.chunks('passage: ', s['path'], s['body']))
            chunks += new
            owner += [n] * len(new)
        saved.parent.mkdir(parents=True, exist_ok=True)
        torch.save((encoder.encode(chunks), torch.tensor(owner)), saved)
    return (encoder, *torch.load(saved, weights_only=True))


def run(request, inputs, params, context):
    model = params['model']
    if 'e5' not in model:
        raise PipelineError('目前只支援 multilingual-e5 系列；其他模型的前綴和池化方式不同，要先加上。')
    memo, sections, depth = context.setdefault('memo', {}), context['sections'], params.get('depth', 30)
    if model not in memo:
        memo[model] = prepare(model, context)
    encoder, vectors, owner = memo[model]
    rankings = []
    for query in request['queries']:
        sims = encoder.encode([next(encoder.chunks('query: ', '', query))]) @ vectors.T
        best = torch.full((1, len(sections)), -1.0).scatter_reduce(1, owner[None], sims, 'amax')[0]
        top = best.topk(min(depth * 4, len(sections)))
        rankings.append([{'id': sections[i]['id'], 'score': s} for i, s in zip(top.indices.tolist(), top.values.tolist())])
    return trim(rrf(rankings), depth, params.get('per_file', 2))
