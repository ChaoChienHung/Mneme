# 實驗

比較不同搜尋方法能不能找到正確的文件。每種方法都搜同一批段落、回答同一批題目，再用同一支程式評分。

## 結構

| 位置 | 內容 |
| --- | --- |
| `core/` | 匯出段落、合併排名、評分 |
| `keyword/` | 基準，直接呼叫 `app/` 的搜尋 |
| `embedding/` | 語意搜尋，目前支援 multilingual-e5 系列 |
| `hybrid/` | 用 RRF 合併其他方法的結果 |
| `data/`、`runs/`、`models/` | 題組、逐題結果、模型；**不進 git** |

新增方法就新增一個資料夾，輸出相同格式的 run：每題一份 `檔案:行號` 排名，存到 `runs/<題組>/<run>.json`。

## 題組

`data/<題組>/` 放兩個檔案：

- `set.json`：`{"corpus": "<文件資料夾，相對於這個檔案>"}`
- `questions.json`：每題有 `id`、`kind`（題型）、`queries`（第一個是原問法，第二個是另一種語言的直譯）和 `answers`（正確檔案，相對於 corpus）

題組分兩種用途。**dev** 用來開發和調整；**test** 只在最後驗收時跑一次。看過 test 的逐題結果並據此修改後，它就變成 dev，要另外出題。

## 執行

在 `experiments/` 執行。Python 需要 `torch` 和 `transformers`；評分只需要標準函式庫。

```sh
node core/sections.mjs nexus-dev
node keyword/run.mjs nexus-dev keyword-2q
python -m embedding.run nexus-dev e5-small-2q --model multilingual-e5-small
python -m hybrid.run nexus-dev hybrid-2q keyword-2q e5-small-2q
python -m core.evaluate nexus-dev keyword-2q e5-small-2q hybrid-2q
python -m unittest
```

文件改過後，要重新匯出段落並重跑所有要比較的 run。模型放在 `models/<名稱>/`，從 [intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) 下載，約 0.5 GB。

## 評分

- **主要指標**：正確檔案排進前 5 名的題數；同一個檔案的多段只算一次。
- **次要指標**：排第 1 名的題數、MRR，以及各題型的結果。
- **比較**：列出比基準多中和少中的題數，用精確 McNemar 檢定。題目少時 p 值很難變小，「不顯著」不代表兩種方法一樣好。
- 跑之前先在 [Experiment-log.md](Experiment-log.md) 寫下預期，跑完補上結果。
