"""用名次合併多個上游（Reciprocal Rank Fusion）。設定：k、depth、per_file。"""
from app.core.ranking import rrf, trim


def run(request, inputs, params, context):
    return trim(rrf(inputs, params.get('k', 60)), params.get('depth', 30), params.get('per_file', 2))
