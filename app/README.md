# Mneme app

給 agent 用的指令列工具，也是一份 skill：[SKILL.md](SKILL.md) 教 agent 什麼時候用、怎麼用。需要 Python 3.9 以上，不用安裝套件。以下指令都在 `app/` 執行。

## 使用

```sh
python3 cli.py search "怎麼部署" "how to deploy" --in ../../some-repo
python3 cli.py read "../../some-repo/docs/guide.md:42"
python3 cli.py status --in ../../some-repo
```

- `search`：列出段落的位置、標題和摘要。可以同時給多種問法，例如中文和英文，結果會合併。
- `read`：讀出指定的段落，並列出它的下層段落。
- `status`：列出哪些文件會被搜尋。

## 選擇要搜尋的資料夾

在被搜尋的專案根目錄放一份 `mneme.json`：

```json
{
  "keywords": ["wiki", "docs", "README.md"],
  "embeddings": ["wiki"],
  "exclude": ["docs/archive"]
}
```

| 設定 | 作用 | 沒寫時 |
| --- | --- | --- |
| `keywords` | 關鍵字搜尋納入的資料夾或檔案 | 全部納入 |
| `embeddings` | 語意搜尋納入的資料夾或檔案；**尚未實作，目前只有 `status` 會顯示** | 都不做 |
| `exclude` | 兩種搜尋都排除 | 不排除 |

設定只在 `--in` 指向該專案根目錄時生效；直接指定子資料夾，就搜尋整個子資料夾。隱藏資料夾和 `node_modules` 之類的目錄一律略過。

## 運作方式

- 依標題把文件切成段落，用 BM25 排名；中文切成相鄰兩字，標題權重較高。
- 多種問法各自排名，再依名次合併（RRF）。
- 每次都直接讀檔，不建索引，所以不會搜到舊內容，也不會留下文件副本。單一範圍接近 1,000 個檔案時會開始變慢（實測 1,220 個約 4–5 秒），到時再加索引。
- 只在本機執行，不連網。

## 限制

只比對字詞，不懂同義詞，也不會轉換繁簡體。所以 skill 要求 agent 用中英文各問一次。

## 開發

| 位置 | 內容 |
| --- | --- |
| `cli.py` | 輸入和顯示 |
| `pipelines/<功能>.json` | 這個功能使用的 DAG，每個功能只有一份 |
| `nodes/<階段>/` | DAG 用到的節點 |
| `core/` | 執行 DAG、切段、斷詞、設定、合併排名 |
| `tests/` | 測試 |

在 `app/` 執行 `python3 -m unittest discover -s tests`。不要把私人文件的內容寫進測試或範例。
