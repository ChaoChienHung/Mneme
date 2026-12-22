"""BM25 關鍵字搜尋。設定：depth（保留幾段）、per_file（同一檔案最多幾段）。"""
import math
from collections import Counter

from app.core.ranking import rrf, trim
from app.core.text import query_terms, tokenize

K1, B = 1.5, 0.75
TITLE_WEIGHT, HEADING_WEIGHT = 2, 3


def index(sections):
    counts = []
    for s in sections:
        tf = Counter(tokenize(s['body']))
        for text, weight in ((s['title'], TITLE_WEIGHT), (s['heading'] if s['heading'] != s['title'] else '', HEADING_WEIGHT)):
            for t in tokenize(text):
                tf[t] += weight
        counts.append((s['id'], tf, sum(tf.values())))
    return counts, (sum(n for _, _, n in counts) / len(counts) if counts else 0) or 1


def rank(counts, average, terms):
    idf = {}
    for t in terms:
        n = sum(t in tf for _, tf, _ in counts)
        idf[t] = math.log(1 + (len(counts) - n + 0.5) / (n + 0.5))
    hits = []
    for item, tf, length in counts:
        score = 0
        for t in terms:
            if t in tf:
                score += idf[t] * tf[t] * (K1 + 1) / (tf[t] + K1 * (1 - B + B * length / average))
        if score > 0:
            hits.append({'id': item, 'score': score})
    return sorted(hits, key=lambda h: -h['score'])


def run(request, inputs, params, context):
    memo = context.setdefault('memo', {})
    if 'keyword' not in memo:
        memo['keyword'] = index(context['sections'])
    counts, average = memo['keyword']
    # 各問法各自排名再合併，所以中英文問法可以一起給
    merged = rrf([rank(counts, average, query_terms(q)) for q in request['queries']])
    return trim(merged, params.get('depth', 30), params.get('per_file', 2))
