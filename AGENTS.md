# AGENTS — Mneme

- **使用 Mneme**：讀 [app/SKILL.md](app/SKILL.md)。
- **改 app**：讀 [app/README.md](app/README.md)；改完執行 `python3 -m unittest discover -s app/tests`；改實驗執行 `python3 -m unittest discover -s experiments -t experiments`。
- **做實驗**：先讀 [experiments/README.md](experiments/README.md) 和 [INSIGHT.md](experiments/Pipeline/Search/INSIGHT.md)。

## 規則

1. `app/` 不能引用 `experiments/`，目前只用 Python 標準函式庫。實驗引用 `app/core/`；`app` 基準只用 app 的節點，讓測到的就是實際使用的。
2. 每個功能在 `app/<功能>/pipeline.json` 只留一份 DAG；候選的都放 `experiments/Pipeline/<功能>/<候選>/`。採用時把 DAG 和它用到的節點複製進 `app/`，實驗裡的變體保留不動。
3. 新方法要進 `app/`，必須在**沒用來調整過的題組**上明顯優於目前的 app，而且速度與下載大小可以接受。由使用者決定是否採用。
4. 私人文件的內容、檔名和題目不進 git，包括紀錄、測試和範例；實驗紀錄只寫整體數字。
5. 改到 `app/` 的切段或排名時，要重跑 `app` 基準並更新紀錄。
6. 下載模型前先問使用者，說明來源與大小。
