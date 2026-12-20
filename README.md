# 走近造橋 V3.2｜班級管理、學習任務、小紅花

這是 V3.1 的覆蓋更新包，給現有 GitHub repository `3465903351/zaoqiao-community` 使用。沿用原 Render Web Service、Neon PostgreSQL、V3.1 學生／教師帳號和隱藏管理員登入。本包不包含正式帳密或連線字串。

## 新功能

- 教師：建立班級、修改簡介、產生或更新 10 碼邀請碼、控制加入、移除與恢復成員、封存與恢復班級。
- 教師：發布全班文字任務，選擇站內主題教材、建議截止日期、核准獎勵（1～5 朵小紅花），查看待批閱作業、批准或退回並提供回饋。
- 教師：每次可手動發放 1～5 朵鼓勵獎勵，附預設鼓勵理由；誤發可撤回，保留紀錄。
- 學生：以邀請碼加入一個或多個班級，查看本人任務、送出文字答案、查看教師回饋、退回後重新繳交、查看小紅花總數與最近 50 筆獎勵紀錄。
- 隔離權限：教師僅管理自己班級；學生僅查看自己加入班級的任務及自身繳交／獎勵；管理員仍使用原帳號管理後台，不直接介入其他教師的班級。
- 任務批准與獎勵寫入同一筆交易，重複批准不會重複加花。不設公開排行榜、不開放班級聊天室。

## 更新前

1. 先依 [V3.1/V3.2 驗收清單](docs/acceptance-v3.1-v3.2.md) 測試現行 V3.1。
2. 在 GitHub 記錄原 commit（本次截圖為 `416f23b`），使用 Code > Download ZIP 備份程式。
3. 先備份 Neon（使用現有方案可用的備份或匯出方式），不要刪除現有資料庫、Render 服務或 repository。
4. V3.2 只新增教育班級資料表與索引；保留 V3.1 帳號、角色、審核及既有資料。

## GitHub 更新（Windows）

1. 解壓縮本 ZIP，資料夾內直接看到 app.py、accounts.py、database.py、classroom.py、content.py 等檔案及 static、templates、tests、docs。
2. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main
3. 把解壓縮後**內層的全部檔案及子資料夾**拖入 GitHub 上傳區；不要拖入 ZIP 或其外層資料夾。確認 app.py、classroom.py、database.py 在 repository 根目錄。
4. Commit message 建議填 `V3.2 Add classrooms and flower rewards`。
5. 選 Commit directly to the main branch（若設定分支保護，請依其規則建立 PR 並合併），點 Commit changes。
6. 保留原 repo 的 render.yaml、.gitignore；本包故意不包含這些檔案，也沒有 .env、正式連線字串、密碼、本機資料庫。

## Render 部署

既有 Web Service 保持原設定（不要改動環境變數）：

- Build Command：`pip install -r requirements.txt`
- Start Command：`gunicorn --workers 1 app:app`
- Health Check：`/health`
- Environment：保留既有 `DATABASE_URL`、`SECRET_KEY`、`ADMIN_USER_ID`。
- Auto-Deploy 開啟時等待最新 V3.2 顯示綠色成功標記；若未觸發，可在 Manual Deploy 選 Deploy latest commit。

開啟 https://zaoqiao-community.onrender.com/health 確認成功；首頁底部應顯示 V3.2。此版維持原 V3.1 登入 Cookie 及伺服器端工作階段；未過期的登入可繼續使用。

首次存取會非破壞式建立新資料表；需 Neon 既有帳號有正常建表權限。若失敗請查看 Render Logs，不要刪除資料庫。網站若不正常，可暫時回復之前成功的程式版本；回復程式不會自動撤銷新增的資料表或刪除已建立紀錄。

## 快速驗收

建議使用三個獨立的瀏覽器設定檔（管理員、教師、學生），或每次登出後切換。相同瀏覽器各分頁共享登入。只使用不含真實個資的測試代稱。

1. 登入已批准的教師帳號（如尚無帳號，先申請並請管理員批准）。
2. 教師中心 → 班級管理 → 建立「造橋文化測試班」，記下邀請碼。
3. 登入學生帳號 → 我的班級 → 輸入邀請碼 → 確認班級出現。
4. 教師發布「認識造橋酸柑茶」，選認識造橋教材，核准獎勵 3 朵。
5. 學生繳交文字心得：未核准前仍應為 0 朵。
6. 教師批准繳交，學生重新整理後應為 3 朵；重複批准不應增加。
7. 教師另給 2 朵「認真參與」，學生總數變為 5；撤回該手動獎勵，應回到 3。
8. 另測試退回修改、邀請碼更新、封存、帳號停用與角色隔離，詳見驗收清單。

## 本機操作（選用）

Python 3.11+，在解壓縮資料夾執行：

```powershell
python -m pip install -r requirements.txt
python app.py
```

開啟 http://127.0.0.1:5000 。沒有 DATABASE_URL 時使用本機 SQLite，且新本機資料庫無原管理員，請勿因此自行設定正式示範密碼。

```powershell
python -m unittest discover -s tests -v
```

同一套測試亦支援 `TEST_DATABASE_URL`，但只可指向**專用、可丟棄的 PostgreSQL 測試庫**，會建立與清理隔離 schema。絕不要填入正式 Neon URL。預設只使用暫存 SQLite。測試結果見 docs/v3.2-test-report.txt。

## 資料與限制

- 新增 `edu_classes`、`edu_members`、`edu_tasks`、`edu_submissions`、`edu_flowers`。
- 學生退班或被移除而非刪除帳號時，保留學習及獎勵紀錄；僅在班者可查看任務，學生仍可查看自己的獎勵歷史。退出者可持有效邀請碼重新加入；被教師移除者須由教師恢復。
- 封存後班級只讀（學生仍可退出），停止加入、繳交、審核與獎勵。恢復後加入預設關閉，教師可再次開啟。
- 永久刪除學生帳號會一併刪除其班級成員資格、繳交、獎勵；永久刪除教師帳號會一併刪除其所屬班級及班內所有學生的相關任務、繳交與小紅花。正式使用前需訂定保留、移轉、刪除政策；V3.2 不支援教師移交班級。
- 任務使用純文字，不上傳照片或檔案；建議截止日期只是提醒，由教師手動停止／恢復繳交。已批准任務的獎勵不可手動撤回，誤發的手動獎勵可撤回。
- 試用上限：每教師 30 班、每班 100 位在班學生、每班 100 任務，手動獎勵顯示最近 30 筆，學生最近 50 筆（總數計所有未撤回紀錄）。
- V3.1 教師人工審核、密碼至少 12 字元、角色權限、CSRF、防重複登入猜測等延續。文字敏感詞與部分聯絡資料檢測僅基本防護，不代表能發現所有個人資訊。
- 專題試用版未完成正式校園身分驗證、資安稽核或未成年人資料治理；請勿使用真實學生姓名、學號、生日、電話、地址等。
- 電子書站內預覽、多腔客語翻譯、線上創作、360 全景與 AR、文化小遊戲仍非本次已完成的功能。
- 本包尚未提交至正式 GitHub，也未對正式 Render／Neon 實際部署測試。
