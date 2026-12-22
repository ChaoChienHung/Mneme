# E5

用 [multilingual-e5](https://huggingface.co/intfloat/multilingual-e5-small) 把段落和問法轉成向量，再比相似度。長段落切成重疊的小塊，每塊都帶標題。

| 變體 | 狀態 | 說明 |
| --- | --- | --- |
| `small/` | 已評估，未採用 | multilingual-e5-small，約 0.5 GB，放在 `experiments/models/multilingual-e5-small/` |

需要 `torch` 和 `transformers`。結果見 [搜尋鏈路的實驗紀錄](../../Pipeline/Search/Experiment-log.md)。
