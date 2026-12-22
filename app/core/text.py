"""中英文斷詞。"""
import re
import unicodedata

WORD = re.compile(r'(?:[a-z0-9\u00aa\u00ba\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u02b8\u1e00-\u1eff]|\d)+')
CJK = re.compile('[\u2e80-\u2fd5\u3005\u3007\u3021-\u3029\u3041-\u3096\u309d-\u309f\u30a1-\u30fa\u30fd-\u30ff'
                 '\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uac00-\ud7a3\U00020000-\U000323af]+')
PLURAL = re.compile(r'[a-z]{3,}[a-hj-rtv-z]s')
STOPWORDS = frozenset((
    'a an the and or but if of to in on at by for from with without into over under between about as is are was were be been being '
    'do does did can could may might will would should must have has had not no it its it this that these those i me my you your we our '
    'they them their he she his her what which who whom whose when where why how there here than then so such only each some any one '
    '怎麼 什麼 為何 如何 可以 一個 一種 時候 我們 你們 他們 這個 那個 哪些 是否 以及 或者 還是'
).split())


def tokenize(text):
    lower = unicodedata.normalize('NFKC', text).lower()
    # 只去掉英文複數的 s，讓 negatives 找得到 negative
    tokens = [w[:-1] if PLURAL.fullmatch(w) else w for w in WORD.findall(lower) if len(w) > 1]
    # 中日韓文字沒有空格，切成相鄰兩字
    for run in CJK.findall(lower):
        tokens += [run] if len(run) == 1 else [run[i:i + 2] for i in range(len(run) - 1)]
    return tokens


def query_terms(query):
    terms = list(dict.fromkeys(tokenize(query)))
    return [t for t in terms if t not in STOPWORDS] or terms
