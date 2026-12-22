"""題組：data/<題組>/ 放 set.json 與 questions.json。"""
import hashlib
import json

from core import ROOT
from app.core.config import select_files
from app.core.markdown import load_sections
from app.core.pipeline import PipelineError


def load_set(name):
    """回傳題組設定、題目與題目檔的版本。"""
    folder = ROOT / 'data' / name
    raw = (folder / 'questions.json').read_bytes()
    return json.loads((folder / 'set.json').read_text(encoding='utf-8')), json.loads(raw), hashlib.sha256(raw).hexdigest()


def load_context(name):
    """回傳節點要用的段落與路徑，以及文件版本。"""
    info, questions, _ = load_set(name)
    corpus = (ROOT / 'data' / name / info['corpus']).resolve()
    for q in questions:
        for answer in q['answers']:
            if not (corpus / answer).exists():
                raise PipelineError(f"{q['id']} 的答案不存在：{answer}")
    sections = load_sections(select_files(corpus), base=corpus)
    version = hashlib.sha256(json.dumps(sections, ensure_ascii=False).encode()).hexdigest()
    return {'sections': sections, 'models': ROOT / 'models', 'cache': ROOT / 'cache'}, version
