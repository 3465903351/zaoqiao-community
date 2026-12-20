# 走近造橋 V3.3｜數位圖書館、閱讀任務與私人書架

給既有 GitHub repository `3465903351/zaoqiao-community` 的 V3.2 覆蓋更新包。沿用原本 Render Web Service、Neon PostgreSQL、學生／教師帳號、管理員與 V3.2 班級及小紅花資料。不需重新建立資料庫，也不需新增環境變數。

## 本版完成
- 五本苗栗縣政府出版品，使用你提供的五張封面和五張官方借閱 QR Code，搭配正式 HyRead 書目。
- 數位書架、書名／作者／摘要搜尋、分類及建議年級篩選，獨立書籍詳情頁。
- 官方書目與借閱入口、QR Code；授權公開 PDF 站內預覽設定（本批五本皆沒有可直接嵌入的完整檔案，預設走官方入口）。
- 學生私人書架、收藏／取消收藏、閱讀狀態自填、心得儲存及刪除。
- 教師可從書籍頁選擇自己未封存的班級，在既有 V3.2 任務表單中帶入該書教材；提交後教師審核才發放小紅花，不重複獎勵。
- 管理員新增／編輯／下架／重新上架書籍；設定授權公開 PDF、控制既有封面與 QR 顯示。下架保留歷史，不刪除學生心得及任務。
- V3.2 班級與原有角色登入保留。

## 更新前與上傳（Windows）

1. 先備份 GitHub 現有 main 與 Neon，確認 V3.2 網站正常。記下目前成功部署的 commit。
2. 解壓縮本 ZIP，確認內層直接有 `app.py`、`database.py`、`classroom.py`、`library.py`、`library_catalog.py`、`library_media/`、`static/`、`templates/`、`tests/`、`docs/`。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main
4. 拖入全部**解壓縮後的內層檔案與資料夾**（不包含 ZIP 本身或外層資料夾）。保留檔案的相對路徑，特別是 library_media 內 10 張 WebP。
5. Commit message 建議填 `V3.3 Add digital library and reading tasks`。
6. 選 Commit directly to the main branch（若有分支保護，依規則建立 PR 合併），點 Commit changes。
7. 本包故意不包含 render.yaml、.gitignore、.env、正式連線資訊或本機資料庫；原 GitHub 的 render.yaml、.gitignore 不要刪。

## Render

原本 Build Command、Start Command、Health Check 及環境設定維持不變：
- Build: `pip install -r requirements.txt`
- Start: `gunicorn --workers 1 app:app`
- Health: `/health`
- 保留既有 `DATABASE_URL`、`SECRET_KEY`、`ADMIN_USER_ID`。

開啟 https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 查看最新 V3.3 commit 部署成功。若未自動部署，Manual Deploy → Deploy latest commit。
前往 https://zaoqiao-community.onrender.com/health 應顯示 ok、首頁底部 V3.3。首次健康檢查以非破壞式新增 edu_books 與 edu_book_shelf、索引和一次性初始館藏資料，保留既有 V3.2 帳號／班級／小紅花。館藏編輯不會被網站重啟覆蓋。

若部署失敗請看 Logs；不要為了更新而刪除正式 Neon 或重建 Render。可暫時回復以前成功的程式版本；回復不會撤銷新增資料表或資料。

## 使用方式

- 數位圖書館：https://zaoqiao-community.onrender.com/info/library （或 /library/）。
- 學生登入 → 數位圖書館 → 書籍 → 加入收藏／讀後自行填閱讀進度與心得。我的書架：/library/mine。
- 如需獎勵：教師登入 → 書籍介紹頁 → 指派班級閱讀任務 → 選自己的班級 → 確認相關教材已選書籍 → 填寫任務名稱、說明、獎勵 1～5 朵 → 發布。學生於班級頁繳交，教師核准後才獲獎。私人心得不會自動交作業，也不給獎勵。
- 管理員登入：/admin/login → 管理後台 → 館藏管理（/library/admin）。可改書目、下架、再上架、新增官方網址與授權 PDF。新書以文字封面呈現，暫未實作圖片上傳、任意網站嵌入、檔案上傳。
- 舊版 V3.2 使用規則見 docs/v3.2-readme.md；新功能驗收見 docs/acceptance-v3.3.md。

## 館藏與授權邊界

- 五本書的官方書目源自苗栗縣立圖書館 HyRead，不宣稱皆屬造橋鄉立圖書館自身採購館藏。保留造橋鄉立圖書館的獨立官方入口。
- 你提供的封面、借閱 QR Code 原樣收錄為 WebP。正式公開部署前請確認封面公開展示與 QR 使用許可（本次未取得權利人證明）。管理員可關閉顯示，且下架後網站的媒體請求拒絕；若不宜公開，**先從封包移除 library_media 中該圖片再提交公開 GitHub**，不要把隱藏顯示當成檔案撤回或權利授權。書籍文字卡片仍可使用。
- 沒有完整 PDF、沒有重製整本電子書、未儲存含 sid、vid 的試閱 URL。使用官方書目頁，讀者於官方網站或 HyRead APP 閱讀及借閱。
- QR 已機器解碼確認為苗栗縣立圖書館 HyRead openReader.jsp；未實際用 HyRead APP 借書、未驗證借閱流程或者個人權限。
- 若獲得確認授權且可公開直連的 PDF，管理後台可填寫指定官方政府網域下的 https://.../book.pdf （無查詢參數）、勾選授權確認，再顯示站內 iframe。不代理下載、不能繞過登入、DRM 或跨站嵌入限制。未設定 PDF 時僅顯示官方閱讀入口，並誠實提示。
- 正式授權與來源的 iframe 技術相容性尚未驗證；並未承諾任意外站可嵌入。未取得內容異動或 API 授權，本版不自動同步官方館藏；以管理員人工維護為主。

## 隱私與限制

- 閱讀進度由學生自行回報，不會蒐集或同步 HyRead 借閱證、實際頁碼、閱讀時長等資訊。
- 私人心得只供本人查閱、修改和刪除。教師只看自己的班級內已提交的作業；管理員僅管理館藏／帳號，不會讀取私人心得。學生刪除自己的教育帳號會連帶刪除私人書架與班級個人紀錄。
- 刪除教師帳號仍沿用 V3.2 規則：連帶刪除其班級所有任務、繳交及相關獎勵。試用時不要刪除真實教師帳號。
- 管理員只提供下架而非物理刪除館藏；最多 300 本。新增館藏無檔案上傳。
- 本站為專題展示，非政府或學校官方網站。系統非正式校園資安或隱私稽核結果，勿填真實學生姓名、學號、住址、聯絡資訊。
- 本次未上傳正式 GitHub、未部署正式 Render、未連線正式 Neon。

## 本機測試（選用）

Python 3.11+，解壓縮資料夾：
```powershell
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -s tests -v
```
本機未設 DATABASE_URL 使用 SQLite；不要把真實帳密及 Neon 連線字串分享或上傳。測試可選擇專用可丟棄的 PostgreSQL `TEST_DATABASE_URL`，切勿使用正式庫。詳見 docs/v3.3-test-report.txt。
