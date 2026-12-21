# V3.5.1 詞卡資料來源與對應方式

整理日期 2026-12-21。hakka_deck.json 是教育用途的詞彙索引，不是完整辭典、題庫或大量音檔副本。

1. 教育部臺灣客語辭典，六腔文字 ODS（2026-10-20 更新）：
https://hakkadict.moe.edu.tw/resource_download/
版權說明 https://hakkadict.moe.edu.tw/directions/
CC 姓名標示—禁止改作 3.0 臺灣 https://creativecommons.org/licenses/by-nd/3.0/tw/
字詞、拼音、明確對應音檔名稱取自公開下載資料。保留原音檔不改作；播放器直接請求同一官方來源，逐項標示教育部辭典。未轉載例句、完整定義、音檔內容或網站介面。
2. 哈客網路學院 115 年度客語能力認證基礎級詞彙（四縣、海陸、大埔、饒平、詔安）：
https://elearning.hakka.gov.tw/hakka/download-files?c=2
以公開詞目、短詞義、原始標音等詞彙事實建立索引。未複製課文、例句、題庫、完整解釋或重新散布教材與音檔 ZIP。
3. 教育部客語拼音聲調表：https://language.moe.gov.tw/files/people_files/hakka_pinyin1.pdf
對應調型轉調值時區分一般與入聲尾；調型原資料有區域異讀時取一個原始詞形及標音，不據此聲稱其他異讀錯誤。
4. 舊 23 組三語資料與原來源照舊，可見 language_data.py。

## 數量與限制
總計 506 張（23 舊＋483 認證；492 種華語顯示詞義）。這是詞卡條目數，並非 506 組完整六腔三語或 506 個不重複概念。
| 腔調 | 詞卡 | 有對應官方音源 |
|---|---:|---:|
| 四縣 | 506 | 296 |
| 海陸 | 506 | 286 |
| 大埔 | 506 | 251 |
| 饒平 | 505 | 262 |
| 詔安 | 504 | 184 |
| 南四縣 | 396 | 287 |
共 1,566 筆詞卡×腔調音源對應（不是 1,566 個皆經逐一人工試聽的檔案）。沒有音源就不播放，保留官方辭典去查詢。
五腔基礎級資料依認證詞目編號與基本詞義對齊；遇空缺或不同意義不強合併。以原詞及轉換後調值比對辭典時，只有明確可對應的音檔欄位納入。未能核對辭典時保持認證原始調型；南四縣必須已有同詞、共享辭典音檔識別或相同釋義才納入。不用其他腔調音檔替代。程式核對不等同母語教師逐筆審閱；部分近義詞可能重疊、首個詞形不涵蓋所有異讀。

## 再生資料（選用，不影響部署）
tools/rebuild_hakka_deck.py 可在本機讀入以下 11 個 ODS。依上方官方頁下載六腔辭典、五腔基礎詞彙，重新命名至同一資料夾，再執行 `python tools/rebuild_hakka_deck.py 原始資料夾`。重建時先保護舊檔與穩定 ID，核對授權和詞目編號版本變更；不直接覆蓋正式站。音檔不必下載。
- `dapu-basic.ods` — SHA256 `c6c84e4da2dd05b74dd5eb5faf49075b5e33b55a510b0e0031e51a9961c30874`
- `dapu.ods` — SHA256 `3f485900e79119f095008f619359de3a1c2753ac3301c2fab9b39613eb0ee0f6`
- `hailu-basic.ods` — SHA256 `9b750224906a9a186fb47b970d3b7cfdb790a3607acd157cbb2afde3ac91ae78`
- `hailu.ods` — SHA256 `c80b526bb1ca4deed82e6494d3a86594e9980d4a00e2420fe6194e56e84874e9`
- `raoping-basic.ods` — SHA256 `6003546bbbedcf4a129b49d8ae294ffc45654d0800bf04e2ee33543bcd0de20b`
- `raoping.ods` — SHA256 `a71dfe9da7133e17ada3d157312f303388a9e169d85f3b701877c97fbca4eba4`
- `sixian-basic.ods` — SHA256 `2110ce1def3e17c4f2e623a96563f6a4dece480704e8c006a43fc95d2e83caac`
- `sixian.ods` — SHA256 `0bd70cc35775fada60c2ec134b3179917728e77567af181a22f29347f26083bd`
- `south.ods` — SHA256 `27bb395e52b62cbc53573cf06b5d49c61fa5a2a33cba88d563d3c567fd89455b`
- `zhaoan-basic.ods` — SHA256 `4dba2c7303000feef8e6af334998b835668d4c4d716bbfc7add6e08a69cf1bb4`
- `zhaoan.ods` — SHA256 `5837165350bc1c9c962b088eb7c7ffeea68d4fbdc604e1eab64f5a98b16f6d0f`
