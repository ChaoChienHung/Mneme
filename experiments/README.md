# 實驗

比較不同搜尋方法能不能找到正確的文件。每種方法都搜同一批段落、回答同一批題目，再用同一支程式評分。

## 結構

依研究對象分，和 Kuriyo 相同：階段 → 家族 → 變體；`Pipeline/` 也一樣，功能等於家族，候選鏈路等於變體。大寫資料夾是研究對象，小寫是共用工具。

| 位置 | 內容 |
| --- | --- |
| `<階段>/<家族>/<變體>/` | 一種做法的全部東西，至少有 `node.py`；需要時再加訓練程式、`tests/` 和 `runs/` |
| `Pipeline/<功能>/<候選>/` | 把各階段接起來的整條鏈路，不放模型程式：`pipeline.json` 與它的 `runs/` |
| `core/` | 讀題組、run 版面、評分、比較 |
| `data/`、`cache/`、`models/`、各處的 `runs/` | 題組、快取、模型、結果；**不進 git** |

README、Experiment-log 和 INSIGHT 放在家族層或功能層，才能在同一份檔案比較不同變體。變體之間不互相引用；有結果記進紀錄後就不再改，要改就複製成新的變體。

關鍵字搜尋（`Retrieval/BM25/baseline`）已經採用，複製到 `app/Search/nodes/Retrieval/`。app 只放選定的做法，所以節點只有一層名稱，不分家族和變體。

## 鏈路與節點

```json
{
  "nodes": {
    "keyword": { "use": "Retrieval/BM25/baseline" },
    "embedding": { "use": "Retrieval/E5/small" },
    "merge": { "use": "Fusion/RRF/baseline", "inputs": ["keyword", "embedding"] }
  },
  "output": "merge"
}
```

`use` 是變體的位置，先找 `experiments/`，再找 app 的節點；`inputs` 是上游節點，其他欄位是該節點的設定。節點只要有 `run(request, inputs, params, context)`；目前的階段都回傳 `[{"id": "檔案:行號", "score": 數字}]`，由高到低。

- **比較組合**：複製一個候選資料夾，一次只改一個節點。
- **單獨評估一個節點**：加 `--output <節點>`。
- **快取**：節點程式、設定、上游、問法、文件和 `app/core/` 的共用程式都沒變，就重用先前的結果。換了同名模型的權重時，要自己刪除 `cache/`。

## Run

```text
runs/<run>/
├── settings.json          DAG、問法數、程式版本
├── events.log
├── validation/<題組>/     metrics.json、rankings.json
└── test/<題組>/           同樣兩個檔案，只能寫一次
```

設定不同時不能沿用同一個 run 名稱，程式會拒絕。

## 題組

`data/<題組>/` 放兩個檔案：

- `set.json`：`{"corpus": "<文件資料夾，相對於這個檔案>", "split": "validation"}`；驗收用的題組把 `split` 寫成 `test`，沒寫就是 `validation`
- `questions.json`：每題有 `id`、`kind`（題型）、`queries`（第一個是原問法，第二個是另一種語言的直譯）和 `answers`（正確檔案，相對於 corpus）

題組分兩種用途。**dev** 用來開發和調整；**test** 只在最後驗收時跑一次。看過 test 的逐題結果並據此修改後，它就變成 dev，要另外出題。

## 執行

在 `experiments/` 執行。E5 需要 `torch` 和 `transformers`；其他只需要標準函式庫。候選寫 `app` 代表應用目前使用的鏈路，也就是基準。

```sh
python -m Pipeline.run Search app nexus-dev
python -m Pipeline.run Search hybrid nexus-dev
python -m Pipeline.run Search hybrid nexus-dev --output embedding
python -m core.compare nexus-dev Pipeline/Search/app/runs/main Pipeline/Search/hybrid/runs/main
python -m unittest discover -s . -t .
```

`--queries 1 --run 1q` 只用第一種問法，並另存成 `1q`。

## 評分

- **主要指標**：正確檔案排進前 5 名的題數；同一個檔案的多段只算一次。
- **次要指標**：排第 1 名的題數、MRR，以及各題型的結果。
- **比較**：列出比基準多中和少中的題數，用精確 McNemar 檢定。題目少時 p 值很難變小，「不顯著」不代表兩種方法一樣好。
- 跑之前先在 該功能的 `Experiment-log.md` 寫下預期，跑完補上結果。
