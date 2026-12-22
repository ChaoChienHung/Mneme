# AGENTS — Mneme

- **使用 Mneme**：讀 [app/SKILL.md](app/SKILL.md)。
- **改 app**：讀 [app/README.md](app/README.md)；改完在 `app/` 執行 `npm test`。
- **做實驗**：先讀 [experiments/README.md](experiments/README.md) 和 [INSIGHT.md](experiments/INSIGHT.md)。

## 規則

1. `app/` 不能引用 `experiments/`，也不加執行期套件。實驗可以引用 `app/`，讓所有方法搜同一批段落。
2. 新方法要進 `app/`，必須在**沒用來調整過的題組**上明顯優於目前的 app，而且速度與下載大小可以接受。由使用者決定是否採用。
3. 私人文件的內容、檔名和題目不進 git，包括紀錄、測試和範例；實驗紀錄只寫整體數字。
4. 改到 `app/` 的切段或排名時，要重跑關鍵字基準並更新紀錄。
5. 下載模型前先問使用者，說明來源與大小。
