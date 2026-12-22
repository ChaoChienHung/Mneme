# 實驗

比較不同搜尋方法能不能找到正確的文件。每種方法都搜同一批段落、回答同一批題目，再用同一支程式評分。

## 結構

| 位置 | 內容 |
| --- | --- |
| `pipelines/<功能>/` | 候選的 DAG，一個檔案就是一種組合 |
| `nodes/<階段>/` | 還沒進 app 的節點；app 已有的節點直接用 app 的 |
| `run.py`、`evaluate.py` | 跑一份 DAG、比較多個 run |
| `data/`、`runs/`、`cache/`、`models/` | 題組、逐題結果、節點快取、模型；**不進 git** |

## DAG 與節點

```json
{
  "nodes": {
    "keyword": { "use": "retrieval/keyword" },
    "embedding": { "use": "retrieval/embedding", "model": "multilingual-e5-small" },
    "merge": { "use": "fusion/rrf", "inputs": ["keyword", "embedding"] }
  },
  "output": "merge"
}
```

`use` 對應 `nodes/<階段>/<節點>.py`，`inputs` 是上游節點，其他欄位是該節點的設定。節點只要有 `run(request, inputs, params, context)`；目前的階段都回傳 `[{"id": "檔案:行號", "score": 數字}]`，由高到低。

- **比較組合**：複製一份 DAG，一次只改一個節點。
- **單獨評估一個節點**：加 `--output <節點>`，只跑到那裡。
- **快取**：節點程式、設定、上游、問法、文件和 `app/core/` 的共用程式都沒變，就重用先前的結果。換了同名模型的權重時，要自己刪除 `cache/`。

## 題組

`data/<題組>/` 放兩個檔案：

- `set.json`：`{"corpus": "<文件資料夾，相對於這個檔案>"}`
- `questions.json`：每題有 `id`、`kind`（題型）、`queries`（第一個是原問法，第二個是另一種語言的直譯）和 `answers`（正確檔案，相對於 corpus）

題組分兩種用途。**dev** 用來開發和調整；**test** 只在最後驗收時跑一次。看過 test 的逐題結果並據此修改後，它就變成 dev，要另外出題。

## 執行

在 `experiments/` 執行。`retrieval/embedding` 需要 `torch` 和 `transformers`；其他只需要標準函式庫。DAG 名稱寫 `app` 代表應用目前使用的那一份，也就是基準。

```sh
python run.py nexus-dev app
python run.py nexus-dev hybrid
python run.py nexus-dev hybrid --output embedding
python evaluate.py nexus-dev app hybrid hybrid-embedding
python -m unittest discover -s tests
```

加 `--queries 1` 只用第一種問法。模型放在 `models/<名稱>/`，從 [intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) 下載，約 0.5 GB。

## 評分

- **主要指標**：正確檔案排進前 5 名的題數；同一個檔案的多段只算一次。
- **次要指標**：排第 1 名的題數、MRR，以及各題型的結果。
- **比較**：列出比基準多中和少中的題數，用精確 McNemar 檢定。題目少時 p 值很難變小，「不顯著」不代表兩種方法一樣好。
- 跑之前先在 [Experiment-log.md](Experiment-log.md) 寫下預期，跑完補上結果。
