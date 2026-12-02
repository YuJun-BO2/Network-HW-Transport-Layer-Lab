# AI 使用與查證紀錄

允許使用 AI 解釋概念、產生程式、修正 Bug 或整理報告。但必須提交 2 個具體的 AI 查證案例，每個案例至少包含：

1. 問題／提示詞摘要：你向 AI 詢問什麼？
2. AI 建議與採用內容：擷取一段核心做法，不需提交完整對話。
3. 你自己的「事前預測」：此做法應在哪些情境成功／失敗？
4. 驗證證據：指出 T0–T5、JSONL 的 event 與你的實際觀察。
5. 結論：AI 建議是否完整？限制或修正為何？

可使用 AI，但不得杜撰封包、偽造日誌、提交他人測試紀錄，或把 AI 回答當作實驗證據。

## 案例一

### 問題／提示詞摘要

我請 AI「修改 sender.py 與 receiver.py 來達成可靠性要求，跳過測試，我手動跑」。其中一個需要解決的問題是資料或 ACK 遺失時，Sender 如何繼續傳送。

### AI 建議與採用內容

採用 AI 修改的 `sender.py`：每筆 DATA 等待正確的 ACK；逾時後重傳相同的資料，最多送出六次。程式使用固定的截止時間，避免無效 ACK 不斷延長等待，也檢查 ACK 的來源、格式和序號。

### 事前預測

T1 第一次 DATA 遺失後應逾時重傳，然後依序交付三筆；若連續六次都收不到正確 ACK，Sender 應回報失敗。

### 驗證證據與實際觀察

修改前，`results-before-fix/T1/sender.jsonl` 記錄第一筆 `SEND` 後發生 `TIMEOUT`，沒有重傳；`result.json` 顯示 FAIL、交付 0 筆。修改後，`results-after-fix/T1/sender.jsonl` 記錄 `SEND` attempt=1、`TIMEOUT`、`SEND` attempt=2、`ACK_ACCEPT`，最後是 `COMPLETE` count=3；同一資料夾的 `result.json` 顯示 PASS、重傳 1 次、交付 3 筆。

### 結論與限制

這次 T1 紀錄支持逾時後重傳能處理第一次 DATA 遺失；T2 和 T5 的修改後結果也顯示 PASS。但這些結果不單獨證明連續六次失敗或錯誤來源 ACK 的處理，需要另設情境驗證。重傳也必須配合 Receiver 的重複資料判斷，才能避免重複交付。

## 案例二

### 問題／提示詞摘要

同一次請 AI 修改可靠 UDP 程式時，另一個問題是 Receiver 如何避免把 Proxy 損毀的 DATA 交付給應用程式。

### AI 建議與採用內容

採用 AI 修改的 `receiver.py`：解析封包時啟用 `verify_checksum=True`，若格式或 CRC32 不正確，就記錄 `CORRUPT` 並丟棄；收到有效且符合預期序號的資料才交付。對已交付的重複 DATA 則重新送出 ACK，而不再次交付。

### 事前預測

T3 的第一次 DATA 被損毀後，Receiver 應記錄 `CORRUPT`，Sender 逾時重傳後才正確交付；若重傳也持續損毀或遺失，Sender 最終應失敗。

### 驗證證據與實際觀察

修改前，`results-before-fix/T3/receiver.jsonl` 的第一筆 `DELIVER` 為 `m0-hello`，與原始訊息 `M0-hello` 不同；`result.json` 顯示 FAIL。修改後，`results-after-fix/T3/receiver.jsonl` 先記錄 `CORRUPT`，原因為 `checksum mismatch`，之後記錄三筆正確的 `DELIVER`；`result.json` 顯示 PASS、重傳 1 次、交付 3 筆。

### 結論與限制

這次 T3 紀錄支持 CRC32 驗證可拒絕測試中注入的損毀資料，再配合逾時重傳完成傳輸。CRC32 是本作業自訂的教學檢查碼，不是 TCP／UDP 的標準 checksum，也不能保證偵測所有可能的資料錯誤。單靠 CRC32 不能解決封包遺失或重複交付，仍需要重傳與序號判斷。
