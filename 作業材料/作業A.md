# 作業A: TCP/UDP封包觀察

- A1: 列出 TCP 三向交握的三個 Frame Number、旗標及 Seq/Ack Number；簡述作用。
- A2: 指出一個 TCP 與一個 UDP 封包的來源／目的 Port，說明協定差異。。
- A3: 說明兩次 TCP send() 為何不保證對應兩次 recv()；UDP 有何不同？
- A4: 指出你的封包證據、擷取介面和 Display Filter；說明是否觀察到重傳。。指出你的封包證據、擷取介面和 Display Filter；說明是否觀察到重傳。

## A1：TCP 三向交握

以下 Frame Number 以繳交的 `partA.pcapng` 為準，Seq 和 Ack 使用 Wireshark 的相對序號。

| Frame | 方向 | 旗標 | Seq | Ack | 作用 |
| --- | --- | --- | --- | --- | --- |
| 1 | Client → Server | SYN | 0 | 不適用 | Client 請求建立連線，並提出初始序號。 |
| 2 | Server → Client | SYN、ACK | 0 | 1 | Server 確認收到 Client 的 SYN，並提出自己的初始序號。 |
| 3 | Client → Server | ACK | 1 | 1 | Client 確認收到 Server 的 SYN，完成三向交握。 |

Frame 1 沒有設定 ACK 旗標，因此其 Ack 欄位不作為有效確認號。SYN 會佔用一個序號，所以收到 Seq=0 的 SYN 後，回覆的 Ack 為 1。

## A2：TCP 與 UDP 的 Port 和協定差異

Frame 1 是 TCP 封包，來源 Port 為 56527，目的 Port 為 39011；Frame 14 是 UDP 封包，來源 Port 為 59292，目的 Port 為 39012。兩者的來源和目的 IP 都是 127.0.0.1，表示通訊在本機進行。

TCP 是連線導向協定，先建立連線，再提供可靠、有順序的位元組串流。UDP 是非連線式協定，以資料報為單位傳送，不保證資料一定送達或依序送達。

## A3：TCP send() 與 recv() 的關係

TCP 提供位元組串流，不保留應用程式呼叫 `send()` 時的邊界。因此傳送端呼叫兩次 `send()`，接收端可能一次 `recv()` 就收到兩次傳送的資料，也可能需要多次 `recv()` 才收完，取決於資料到達時間、緩衝狀態與接收大小。本次 Frame 4 和 Frame 6 分別攜帶 9 和 6 個位元組，但不能因此推論每次 `send()` 都必定對應一次 `recv()`。

UDP 以資料報為單位，會保留每個資料報的邊界。一般而言，一次 `recvfrom()` 接收一個資料報；若接收緩衝區太小，資料報可能被截斷。UDP 不保證每個資料報都能送達。

## A4：封包證據與擷取設定

- 擷取介面：`Adapter for loopback traffic capture`。
- Display Filter：`tcp.port == 39011 || udp.port == 39012`。
- 封包證據：Frame 1–3 顯示 TCP 三向交握；Frame 14–15 顯示 UDP 資料報的傳送與回覆。
- 重傳：這份擷取結果中沒有觀察到 Wireshark 標示的 TCP 重傳；本次未觀察到重傳，不代表 TCP 不會重傳。

原始擷取畫面中的同一組 TCP 交握為 Frame 725–727、UDP 資料報為 Frame 746–747；匯出篩選後的封包時，Frame Number 重新編排，因此與 `partA.pcapng` 中的編號不同。
