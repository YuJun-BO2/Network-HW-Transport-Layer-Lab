# 作業B: 實驗分析報告

- 1 設計與除錯: 至少指出 2 項原始程式問題：觀察到的現象、根本原因、修改方法與對應程式行號
- 2 T0–T5 對照表: 每項列 PASS/FAIL、重傳次數、交付訊息數及引用的紀錄檔
- 3 深入分析: 選 T2 與 T4：解釋 ACK 遺失與 ACK 延遲的共同點、不同點及重傳影響
- 4 限制: 說明本模擬不等同於 TCP，與真實網路量測的差異

## 1. 設計與除錯

以下行號以目前修改後的程式為準。

### 問題一：逾時後沒有重傳

- **現象**：修改前 T1 的第一個 DATA 被丟棄後，Sender 記錄 `TIMEOUT` 就結束；`results-before-fix/T1/result.json` 顯示 FAIL、重傳 0 次、交付 0 筆。
- **根本原因**：原始 Sender 在等待 ACK 逾時時直接回傳失敗，沒有再次送出相同資料。
- **修改方法**：`sender.py` 第 23–40、58–61 行對同一筆 DATA 設定最多六次送出嘗試，逾時後重傳，收到正確 ACK 才處理下一筆。每次送出使用固定的截止時間，避免無效 ACK 延長等待。修改後 T1 為 PASS，重傳 1 次且交付 3 筆，見 `results-after-fix/T1/sender.jsonl` 和 `result.json`。

### 問題二：Receiver 沒有驗證 CRC32

- **現象**：修改前 T3 注入資料損毀，`results-before-fix/T3/result.json` 顯示第一筆交付內容從 `M0-hello` 變成 `m0-hello`，測試 FAIL。
- **根本原因**：原始 Receiver 呼叫 `parse_packet` 時關閉 checksum 驗證，因此仍交付內容已改變的封包。
- **修改方法**：`receiver.py` 第 26–31 行啟用 CRC32 驗證，將不合法或損毀的封包記錄為 `CORRUPT` 並丟棄；第 35–40 行也拒絕無法以 UTF-8 解碼的內容。修改後 T3 逾時重傳 1 次，三筆資料正確交付，見 `results-after-fix/T3/receiver.jsonl` 和 `result.json`。

### 問題三：未處理重複 DATA，也未完整驗證 ACK

- **根本原因**：原始 Receiver 沒有記錄預期序號，收到 DATA 就交付；若 ACK 遺失後 Sender 重傳，可能重複交付。原始 Sender 只檢查封包類型是否為 ACK，沒有確認來源與序號。
- **修改方法**：`receiver.py` 第 18–20、34–49 行以交替序號辨識新資料與重複資料，只交付新資料，但仍對重複資料回送 ACK。`sender.py` 第 41–57 行檢查 ACK 來源、格式、CRC32、類型與序號，忽略不符合條件的 ACK。
- **證據與範圍**：修改後 T2 的 `receiver.jsonl` 對第一筆 `seq=0` 記錄兩次 `ACK_SEND`，但只記錄一次 `DELIVER`；本次公開測試結果不單獨證明錯誤來源或錯誤序號 ACK 的處理。

## 2. T0–T5 對照表

下表取自各情境的 `result.json`；重傳次數為第一次送出以後的額外送出次數，交付數為 Receiver 實際記錄的筆數。

| 情境 | 故障條件 | 修改前：結果／重傳／交付數 | 修改後：結果／重傳／交付數 | 紀錄檔 |
| --- | --- | --- | --- | --- |
| T0 | 無故障 | PASS／0／3 | PASS／0／3 | `results-before-fix/T0/result.json`、`results-after-fix/T0/result.json` |
| T1 | 第一次 DATA(seq=0) 遺失 | FAIL／0／0 | PASS／1／3 | `results-before-fix/T1/result.json`、`results-after-fix/T1/result.json` |
| T2 | 第一次 ACK(seq=0) 遺失 | FAIL／0／1 | PASS／1／3 | `results-before-fix/T2/result.json`、`results-after-fix/T2/result.json` |
| T3 | 第一次 DATA(seq=0) 損毀 | FAIL／0／3 | PASS／1／3 | `results-before-fix/T3/result.json`、`results-after-fix/T3/result.json` |
| T4 | 第一次 ACK(seq=0) 延遲 300 ms | FAIL／0／1 | PASS／1／3 | `results-before-fix/T4/result.json`、`results-after-fix/T4/result.json` |
| T5 | 第一次 DATA 和第一次 ACK(seq=0) 各遺失一次 | FAIL／0／0 | PASS／2／3 | `results-before-fix/T5/result.json`、`results-after-fix/T5/result.json` |

T3 修改前雖交付 3 筆，但第一筆內容損毀，故為 FAIL。修改後各情境均依序交付 `M0-hello`、`M1-網路測試`、`M2-finish`。

## 3. T2 與 T4 深入分析

T2 和 T4 的共同點是 Receiver 已收到第一筆 DATA 並交付，但 Sender 在 200 ms 的 RTO 內沒有收到對應 ACK，因此逾時並重傳 `seq=0`。Receiver 收到重複 DATA 時不再交付，而是再次送出 ACK。兩個情境修改後都重傳 1 次，最終各交付 3 筆；可對照各自的 `sender.jsonl`、`receiver.jsonl` 和 `result.json`。

兩者的差異在於：T2 的第一次 ACK 被 Proxy 丟棄，不會送達；T4 的第一次 ACK 被延遲 300 ms，超過 200 ms 的等待時間，故即使資料和 ACK 本身沒有遺失，仍發生不必要的重傳。T4 的 `proxy.jsonl` 記錄 `DELAY` 與後續 `FORWARD_DELAYED`。在這次紀錄中，Sender 先收到重傳後的 ACK 並完成三筆傳輸，延遲的原始 ACK 才由 Proxy 轉送，因此不能說 Sender 使用了該延遲 ACK。

T4 的 `proxy_console.txt` 在轉送延遲 ACK 後記錄 `ConnectionResetError: [WinError 10054]`。測試工具的 `result.json` 仍判定 PASS，且 Sender 已記錄 `COMPLETE`；這個 Proxy 錯誤應一併保留，不能把它描述成整個過程完全沒有錯誤。

## 4. 限制

本實驗是在 UDP 上實作 Stop-and-Wait／Alternating-Bit 教學協定，每次只等待一筆資料的 ACK，序號僅使用 0 和 1；它不是 TCP，不能推論 TCP 具備相同的封包格式、計時或重傳行為。實驗使用的 CRC32 也是自訂的教學檢查碼，不是 TCP 或 UDP 的標準 checksum。

所有通訊都在本機 `127.0.0.1` 進行，DATA 或 ACK 的遺失、損毀與延遲由 Fault Proxy 按規則注入；結果只能說明這些指定條件下的程式行為，不能當作真實網際網路封包遺失率或延遲的量測。本作業也不聲稱能處理無限期延遲的舊封包、多 Client 併發或長時間序號回繞。
