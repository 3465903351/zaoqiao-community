# 走近造橋 V3.4｜日日學客：三語查詞、六腔詞卡與小測驗

既有 V3.3 → V3.4 完整覆蓋更新包。沿用同一 GitHub repo、Render Web Service、Neon PostgreSQL 及既有帳號、班級、小紅花、館藏、閱讀紀錄。

## 新功能
- 日常華語、客語、臺語詞彙的雙向查詢（可選來源與結果語言）。目前首批 **23 組教學詞彙**，每組對應客語六腔的讀音及一種臺語臺羅拼音。
- 四縣、海陸、大埔、饒平、詔安、南四縣可切換及同頁對照；查不到的詞句提示未收錄，不猜測。
- 4 個主題：飲食與生活、自然與環境、地方與文化、校園與學習。
- 互動翻卡、學生私人收藏、已熟悉／待複習自評、各腔答題次數與答對次數、清除個人詞卡紀錄。
- 客語拼音辨義小測驗，內建答案提示及即時回饋，訪客和教師可試用；學生登入才記錄練習。
- 教師可從日日學客指派自己班級的語言任務（既有任務表單預選日日學客）；教師核准作業才獲得小紅花，不因翻卡或測驗直接獎勵。
- 逐詞官方辭典與原音入口；不使用合成華語假冒客語／臺語音讀。

**本版為精確查詞 MVP，而非不限字數的 AI 翻譯器。** 尚無通用語句翻譯、語音合成、錄音辨識或完整辭典 API。擴充詞庫只需增加 `language_data.py` 中有正確來源的資料；正式教學建議另請母語教師校閱異讀及詞義。詳見 `docs/v3.4.md`。

## GitHub 上傳（Windows）
1. 備份現有 main 與 Neon；記下 V3.3 成功部署 commit。不必重設現有環境變數。
2. 解壓縮 ZIP。確認內層直接包含 `app.py`、`language.py`、`language_data.py`、`library.py`、`library_media/`、`templates/`、`static/`、`tests/`、`docs/`。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main
4. 拖入全部解壓縮後的**內層檔案及資料夾**，不是 ZIP 或外層資料夾。檢查 10 張 WebP 均在 `library_media/` 內，尤其 `library_media/468508-cover.webp`。不要將此圖放在 repo 根目錄。
5. Commit message：`V3.4 Add language lookup and flashcards`。
6. 選 **Commit directly to the main branch**（若有分支保護，依規則建立 PR），點 Commit changes。
7. 本包不包含 .env、實際連線資訊、.gitignore、render.yaml 或本機 DB。保留原 GitHub 的 render.yaml、.gitignore。

## Render
維持原 Build `pip install -r requirements.txt`，Start `gunicorn --workers 1 app:app`，Health `/health`，環境變數 DATABASE_URL、SECRET_KEY、ADMIN_USER_ID 不變。
- Render 部署：https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0
- 看到新 commit 成功後：https://zaoqiao-community.onrender.com/health 應顯示 ok；首頁底部應顯示 V3.4。
- 自動新增 `edu_language_cards` 資料表，只增加資料結構，不清空 V3.3 表或現有帳號、閱讀紀錄等。若失敗查 Logs，不要重建 DB。可 rollback 上個成功 commit，但新增表不會因此刪除。
- 本封包未替你提交 GitHub、部署 Render 或連線正式 Neon。

## 使用路徑
- 日日學客：https://zaoqiao-community.onrender.com/info/hakka（也可 /language/）
- 互動詞卡：/language/cards
- 私人詞卡：/language/mine（學生登入）
- 小測驗：/language/quiz
- 教師：登入後前往日日學客，選自己的班級，填任務名稱、說明與獎勵 1–5 朵。學生由班級頁繳交教師指定的練習成果。
- 數位圖書館、班級管理、角色登入、管理後台均保留。V3.3 測試見 docs/acceptance-v3.3.md，V3.4 見 docs/acceptance-v3.4.md。
- AR、創作工作坊與文化遊樂園仍按既有開發計畫預留；本次不新增這些功能。

## 來源及隱私
客語讀音據哈客網路學院（客家委員會）整理的教育部臺灣客語辭典詞條；臺語據教育部臺灣台語常用詞辭典。每詞有來源連結。首批詞庫只使用獨立的詞目與語音標記，不整庫重新散布、不複製定義、例句、圖檔或音檔。調值數字不是調類序號；音讀可能有不同腔調或異讀。詳見 docs/v3.4.md。
詞卡進度只供登入學生本人查看／清除，教師只能看班級主動繳交的作業。測驗屬自主練習非防作弊考試。請勿輸入姓名、學號、電話等個人資訊。
V3.3 館藏封面與 QR 仍是使用者提供資料，公開 GitHub 之前請確認權利；如不適合公開，移除對應媒體檔而非只隱藏頁面。五本仍不含可嵌入的授權全文 PDF，借閱走官方平台。

## 本機測試（選用）
```powershell
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -s tests -v
```
本機未設定 DATABASE_URL 使用 SQLite。若以 TEST_DATABASE_URL 測 PostgreSQL，請僅使用可拋棄的測試庫，不要指向正式 Neon。
