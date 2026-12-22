"""retrieval、fusion、rerank 節點共用。它們都輸出同一種格式：[{"id": "檔案:行號", "score": 數字}, ...]，由高到低。"""


def file_of(item_id):
    return item_id.rsplit(':', 1)[0]


def trim(hits, depth=30, per_file=2):
    """同一個檔案最多 per_file 段，避免整份結果都是同一篇。"""
    seen, out = {}, []
    for hit in hits:
        name = file_of(hit['id'])
        seen[name] = seen.get(name, 0) + 1
        if seen[name] <= per_file:
            out.append(hit)
        if len(out) == depth:
            break
    return out


def rrf(rankings, k=60):
    """只看名次的合併，所以分數單位不同的方法也能合併。"""
    score = {}
    for hits in rankings:
        for rank, hit in enumerate(hits, 1):
            score[hit['id']] = score.get(hit['id'], 0) + 1 / (k + rank)
    return [{'id': i, 'score': s} for i, s in sorted(score.items(), key=lambda x: -x[1])]
