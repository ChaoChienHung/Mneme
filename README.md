# Mneme

研究並提供一件事：讓 agent 在大量 Markdown 裡找到需要的段落，只讀那幾段，省下 token 和時間。

名字是希臘文的「記憶」。

| 位置 | 內容 |
| --- | --- |
| [app/](app/README.md) | 可以直接使用的 skill 和指令列工具；只用 Python 標準函式庫 |
| [experiments/](experiments/README.md) | 比較不同搜尋方法；搜尋的結論在 [INSIGHT.md](experiments/Pipeline/Search/INSIGHT.md)，紀錄在 [Experiment-log.md](experiments/Pipeline/Search/Experiment-log.md) |

兩邊用同一支程式執行 DAG（`app/core/pipeline.py`）：實驗比較不同的 DAG，選定的那一份放進 app。

目前 app 使用關鍵字搜尋，並要求 agent 用中英文各問一次。小型 embedding 模型在目前的題目上沒有帶來明顯提升，所以還沒放進 app。
