"""評分：看正確檔案的名次，同一個檔案的多段只算一次。"""
from app.core.ranking import file_of

K = 5


def answer_rank(ranking, answers):
    files = list(dict.fromkeys(file_of(i) for i in ranking))
    return next((n for n, f in enumerate(files, 1) if f in answers), None)


def score(questions, rankings, k=K):
    ranks = [answer_rank(rankings[q['id']], q['answers']) for q in questions]
    return {'questions': len(ranks), 'top1': sum(r == 1 for r in ranks), f'top{k}': sum(bool(r) and r <= k for r in ranks),
            'mrr': sum(1 / r for r in ranks if r) / len(ranks)}
