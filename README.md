# 走近造橋 V3.1｜學生、教師、管理員登入與權限

本次是 V3.0 的覆蓋更新包，供既有 `3465903351/zaoqiao-community` 使用。沿用原 Render Web Service、Neon PostgreSQL 和既有管理員帳號；不必新增資料庫，也不需更改現有環境變數。

## 本版完成

- 學生可使用自訂代稱建立帳號，立即啟用並登入學生中心。
- 教師可申請帳號，狀態為待審核；管理員在站外確認教師身分後批准，才能登入教師中心。
- 管理員入口維持隱藏；透過 `/admin/login` 使用既有 V2.1 / V3.0 管理員帳號與密碼。環境變數 `ADMIN_USER_ID` 須是舊會員數字 ID。
- 學生、教師與管理員各有獨立路徑及後端權限檢查。即使新學生 ID 與舊管理員 ID 相同，也不是同一帳號。
- 管理員後台增加教育帳號數量、角色及狀態篩選、分頁、教師審核、停用／重新啟用、已停用或未通過審核帳號的確認刪除，以及原敏感詞庫及管理紀錄。
- 學生與教師可自行變更密碼，或輸入目前密碼及確認欄位永久刪除自己的教育帳號。
- 密碼使用 Werkzeug 雜湊。伺服器端登入工作階段最長八小時，登出、停用、改密碼與刪除會撤銷相關工作階段。表單有 CSRF 檢查、基本資料庫持久化頻率限制；管理操作不顯示密碼雜湊。
- 公開教育內容仍可匿名瀏覽。運作中的文化主題及原有官方資源連結保留，班級、任務、小紅花等仍是預留功能，將在 V3.2 開發。

## 更新前

1. 到現有 repository 記下 main 最新 commit SHA，選 Code > Download ZIP 備份舊程式。
2. 建議先備份 Neon（可用現有方案支援的備份或可還原方式）。本版只建立新的教育資料表與索引；不刪除舊資料、不改舊會員身分。
3. 不要刪除原本 repo、Render 服務、Neon 資料庫、render.yaml 或 .gitignore。

## GitHub 更新（Windows）

1. 解壓縮本 ZIP，打開資料夾，應直接看到 app.py、accounts.py、database.py 等檔案及 static、templates、tests、docs。
2. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main
3. 將 **解壓縮資料夾內的全部檔案與子資料夾** 拖入 GitHub 上傳區。
4. 確認 app.py、accounts.py、database.py 在 repository 根目錄；templates/auth.html、templates/account.html、static/style.css 在對應子目錄。
5. Commit message 填寫 `V3.1 Role-based authentication and account management`。提交至 main；有分支保護時應依規則建立 PR 並合併。
6. 本包不含 render.yaml、.env、正式連線字串、密碼、憑證及本機資料庫檔案。不要上傳這些私密值。

## Render 自動部署

既有 Web Service 保持以下設定：
- Build Command：`pip install -r requirements.txt`
- Start Command：`gunicorn --workers 1 app:app`
- Health Check：`/health`
- Environment 保留既有 `DATABASE_URL`、`SECRET_KEY`、`ADMIN_USER_ID`。
- Auto-Deploy 開啟時等待成功；未觸發時可在 Manual Deploy 選 Deploy latest commit。

V3.1 健康檢查會執行一次非破壞式資料表初始化。若 Neon 帳號沒有建表權限或連線失敗，健康檢查會失敗，請查看 Render Logs；不要因為錯誤而刪除舊 Neon 資料。

由於本版改用新的登入 Cookie 和伺服器端工作階段，所有 V3.0 登入狀態需要重新登入。原管理員密碼不變。

## 驗收（建議只使用測試帳號，不提供真實學生資料）

1. https://zaoqiao-community.onrender.com/health 應顯示 ok。
2. https://zaoqiao-community.onrender.com/login 選「我是學生」，建立不含姓名、學號或出生日期的自訂帳號。密碼至少 12 字元，請自行設定。
3. 學生登入後進入 https://zaoqiao-community.onrender.com/learning/student ，試著開啟 /learning/teacher 或 /admin，應顯示 403；登出。
4. 到 https://zaoqiao-community.onrender.com/register/teacher 建立測試教師帳號。審核前用正確帳密登入應顯示待審核，不能進入教師中心。
5. 到 https://zaoqiao-community.onrender.com/admin/login ，用既有管理員暱稱與密碼登入。後台待審核教師清單顯示測試教師名稱；測試環境由管理員確認測試用途後點「批准」。
6. 登出管理員，前往 https://zaoqiao-community.onrender.com/login/teacher ，使用測試教師帳號登入。教師中心可進入，學生中心及管理員後台不可進入。
7. 測試帳號設定可改密碼／刪除帳號。測試管理員停用後，該帳號應立即失去登入權限，重新啟用時須再登入。
8. 確認 V3.0 頁面 https://zaoqiao-community.onrender.com/info/culture 、/info/library 、/info/walk 可瀏覽；/forum 應仍顯示 410。

可使用不同瀏覽器或無痕視窗同時測試角色；同一個瀏覽器的同一網站分頁共享登入狀態。

## 本機測試（選用）

Python 3.11+，在解壓縮後資料夾執行：
```powershell
python -m pip install -r requirements.txt
python app.py
```
開啟 http://127.0.0.1:5000 。未配置 DATABASE_URL 時使用本機 SQLite。新本機資料庫無舊管理員；請透過測試程式建立臨時測試管理員，而不要在正式網站設定示範密碼。

```powershell
python -m unittest discover -s tests -v
```

測試可選擇設定 TEST_DATABASE_URL 指向**專用可丟棄的測試 PostgreSQL**，會建立並清理隔離測試 schema。切勿指向正式 Neon。未設定時只使用臨時 SQLite。

## 重要限制

- 本版是受監督的課程專題試用，不代表已完成正式校園身分驗證、未成年人資料保護或資安稽核；教師審核是管理員人工決定，不是自動驗證教師證件。
- 不要求真實姓名、學校、生日、電子郵件、電話、照片或證件；未成年使用者應在家長／教師協助下使用。沒有郵件重設密碼或 MFA。
- 頻率限制設在資料庫中，並使用 HMAC 雜湊識別值；反向代理若共用來源 IP，可能共同觸及網路限制，在大量教室同時使用前需要調校。
- V3.2 加入班級與作品資料前，需同步更新帳號刪除流程及外鍵政策。
- 不要將測試帳密、正式密碼、連線字串貼在 GitHub 或公開截圖。
- 這是 GitHub 更新包，尚未替你提交、部署或連線正式 Neon。
