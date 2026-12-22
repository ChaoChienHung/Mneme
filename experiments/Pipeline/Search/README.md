# Search

在 Markdown 裡找出和問題相關的段落。輸入 `{"queries": [問法, ...]}`，輸出 `[{"id": "檔案:行號", "score": 數字}]`，由高到低。

| 候選 | 狀態 | 鏈路 |
| --- | --- | --- |
| `app` | **使用中**，也是基準 | BM25 |
| [`embedding/`](embedding/pipeline.json) | 已評估，未採用 | E5 |
| [`hybrid/`](hybrid/pipeline.json) | 已評估，未採用 | BM25＋E5，用 RRF 合併 |

結論在 [INSIGHT.md](INSIGHT.md)，紀錄在 [Experiment-log.md](Experiment-log.md)。
