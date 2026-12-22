"""用 RRF 合併既有的 run。用法：python -m hybrid.run <題組> <run 名稱> <來源 run> <來源 run> ..."""
import json
import sys

from core.ranking import rrf, run_path, save_run, trim


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    name, run, *sources = sys.argv[1:]
    runs = [json.loads(run_path(name, s).read_text())['rankings'] for s in sources]
    if any(r.keys() != runs[0].keys() for r in runs):
        sys.exit('來源 run 的題目不一致，請重跑。')
    save_run(name, run, {'method': 'hybrid', 'sources': sources}, {q: trim(rrf([r[q] for r in runs])) for q in runs[0]})


if __name__ == '__main__':
    main()
