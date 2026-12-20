# 走近造橋 V3.0｜鄉土文化數位教育平台

本次為 V3.0 架構更新包，供已部署的 `3465903351/zaoqiao-community` 使用。以原 V1、V2.1、V2.2 的程式為基礎，不需新建 Render 服務或 Neon 資料庫。網站為公益學生專題，非政府或學校官方網站。

## 這次完成

- 改造首頁、導覽與響應式版面、大字及深色切換。
- 「認識造橋」六項文化主題初稿及課堂提問。
- 「我是學生／我是老師」身分選擇及學習中心預留頁。
- 日日學客、數位圖書館、創作工作坊、文化遊樂園、360° 地方走讀、班級與小紅花的獨立頁面。
- 正式辭典入口與造橋鄉立圖書館 HyRead 入口。
- 舊論壇、發文、留言、收藏、檢舉、資源中心、活動與舊註冊網址停用（HTTP 410）；舊 AR 模型的既知資源路徑封鎖（HTTP 404）。
- 管理員既有帳號登入、管理員 ID 權限驗證、敏感詞測試及詞庫管理保留；舊論壇文章管理及刪除停用。
- 不刪除既有 PostgreSQL/SQLite 資料表或歷史紀錄。僅在管理員登入/使用時，對原有會員與詞庫等資料表執行必要的 CREATE TABLE IF NOT EXISTS 及既有種子詞初始化。

## GitHub 更新方式（Windows，不用 Git 指令）

1. **先備份**：到原 repository 記下目前 main 最新 commit SHA；使用 Code > Download ZIP 保留舊程式。正式資料庫建議先做備份。若倉庫已有其他自行修改的程式，先比較相同檔名再覆蓋。
2. 將本 ZIP 解壓縮。打開解壓縮資料夾，應直接看到 app.py、content.py、moderation.py、requirements.txt、README.md、static、templates、docs、tests。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main
4. 拖曳 **資料夾裡面的檔案及子資料夾** 到 GitHub 上傳區。不要拖整個 ZIP，也不要將最外層解壓縮資料夾上傳成 repository 內額外一層。
5. 先確認 GitHub 顯示 app.py、templates/base.html、static/style.css 等正確根目錄路徑，再填寫 commit message：`V3.0 Education platform foundation`。若允許，提交到 main；若分支保護要求 PR，建立分支再合併到 main。
6. 不需要移除原本的 render.yaml、.gitignore 或其他部署設定。此更新包刻意不包含 render.yaml，避免把外部 Neon 連線設定改回 Render 內建資料庫。也不包含 .env、帳密、SQLite 檔案。
7. GitHub 網頁上傳會保留未覆蓋的舊檔案；V3.0 app.py 已停用其路由。可日後依 docs/v3.0.md 清理已知舊版靜態檔及模板；不要刪除整個 static 或 templates 目錄。

## Render 更新

- 保留現有 zaoqiao-community Web Service，原 repo 與 main 分支。
- 原 build command：`pip install -r requirements.txt`
- 原 start command：`gunicorn --workers 1 app:app`
- 原 health check：`/health`
- Environment 保留現有的 `DATABASE_URL`（Neon 完整連線字串）、`SECRET_KEY`、`ADMIN_USER_ID`（既有管理員數字會員編號，非密碼或帳號名稱）。不要將實際值提交 GitHub 或傳公開截圖。
- Auto-Deploy 開啟時等待新版部署。如未觸發，從原服務的 Manual Deploy 選 Deploy latest commit。無需 Blueprints 重建服務，也不需新增資料庫。
- 若部署失敗，先在 Logs 檢查錯誤。未驗證前不要刪除舊部署或 Neon。

## 部署後驗收

- https://zaoqiao-community.onrender.com/ ：應看到教育平台首頁及 V3.0。
- https://zaoqiao-community.onrender.com/info/culture ：六項文化主題。
- https://zaoqiao-community.onrender.com/info/library ：HyRead 官方連結。
- https://zaoqiao-community.onrender.com/login ：學生／教師預留入口。
- https://zaoqiao-community.onrender.com/info/walk ：只有全景導覽預留，沒有舊模型。
- https://zaoqiao-community.onrender.com/forum ：應顯示功能已退役（410）。
- https://zaoqiao-community.onrender.com/health ：顯示 ok。
- https://zaoqiao-community.onrender.com/admin/login ：以既有管理員暱稱和密碼登入；需保留 ADMIN_USER_ID。一般會員登入應失敗。管理員密碼不得填在 Environment 的 ADMIN_USER_ID。

## 本機測試（選用）

Python 3.11 或更新版本，在解壓縮後的目錄執行：

```powershell
python -m pip install -r requirements.txt
python app.py
```

開啟 http://127.0.0.1:5000 。未設定 DATABASE_URL 時使用本機 SQLite。首次本機使用沒有既有管理員，不開放註冊；管理員測試使用單元測試中的臨時資料庫。
 
```powershell
python -m unittest discover -s tests -v
```

## 未完成／限制

V3.0 是架構版，而非完整教育應用程式。學生、教師登入註冊和權限在 V3.1；班級及小紅花在 V3.2；教材與書籍預覽在 V3.3；翻譯詞卡在 V3.4；創作在 V3.5；遊戲在 V3.6–V3.7；實地全景在 V3.8。當前沒有學生資料蒐集、遊戲分數、創作上傳、真實 AR 或電子書內嵌功能。正式提供給未成年人前應先完成帳號與教師審核、存取限制、資料保護、管理員登入限流及進一步安全測試。

以先前交付的三個程式 ZIP 為基準測試，未直接修改或檢查目前 GitHub 最新提交，也未連線正式 Neon 或 Render。SQLite 路由、既有資料保留、權限、敏感詞測試已通過；正式部署與手機實機介面需由使用者驗收。
