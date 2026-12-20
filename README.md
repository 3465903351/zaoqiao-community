# 走近造橋 V3.5｜客語故事與歌謠創作工作坊

本 ZIP 為 V3.4 → V3.5 完整覆蓋更新包。沿用原 GitHub repository、Render Web Service、Neon PostgreSQL 與既有角色登入、班級、小紅花、數位圖書館、日日學客及個人學習紀錄。

## 新功能
- 客語故事與歌謠：兩種文字創作模式，六種主題（造橋車站、酸柑茶、木炭窯、客家美食、校園生活、自由創作）及不同的寫作提示。
- 雙語編輯器：作品名稱、客語六腔選擇、華語構思／對照、客語文字、給老師的創作說明；即時字數、文字預覽。
- 詞彙工具：利用 V3.4 首批 23 組已核對詞彙，可切換六腔、篩選、插入客語漢字，提供原詞／發音來源及日日學客入口。
- 私人草稿：學生可任意新增、編輯、儲存、匯出 TXT 或刪除，每人最多 30 份。教師、其他學生、管理員無法透過網站讀取私人草稿。
- 教師從創作工作坊選班級、發布任務，學生選擇已保存的作品並繳交獨立文字副本；老師退回、給評語、核准及發放 1–5 朵小紅花，既有獎勵去重複機制保留。
- 班級作品展：學生自願同意、老師核准並手動選擇展出後，僅該班有效成員及教師能瀏覽。作品頁不展示作者帳號、私人創作說明或老師回饋。學生可以撤回同意，老師可以撤展。不同意展示不影響評閱獎勵。

**本版是文字創作工具。** 不含 AI 自動代寫、自由句子翻譯、錄音、合成語音、作曲、樂譜、圖片或音檔上傳功能，也不會自動判斷客語的語法或腔調正確性。學生應由教師指導使用，避免輸入真實姓名、電話、學號、地址、外部連結。

## GitHub 安裝（Windows）
1. 先完成 V3.4 驗收（docs/acceptance-v3.4.md），備份 main 和 Neon 資料庫，記下成功部署 commit。
2. 解壓本 ZIP。確認解壓後內層直接有 app.py、creative.py、language.py、database.py、library.py、templates/、static/、library_media/、tests/、docs/。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main
4. 拖入全部解壓縮後的**內層檔案與資料夾**，不要上傳 ZIP 或外層資料夾。確保 library_media/ 內含完整 10 張原版封面及 QR，尤其 library_media/468508-cover.webp 不在根目錄。
5. Commit message：`V3.5 Add creative writing and gallery`。
6. 選擇 **Commit directly to the main branch**（如有分支保護，按照規則建立 PR），點 Commit changes。
7. 本包不包含 .gitignore、render.yaml、.env、實際密鑰或本機資料庫；原有 Render/GitHub 設定檔請保留。封面與 QR 若未取得公開展示使用權，請在公開 repo 提交前移除相應媒體，不要把隱藏 UI 當作撤回檔案。

## Render
維持原設定：
- Build Command：`pip install -r requirements.txt`
- Start Command：`gunicorn --workers 1 app:app`
- Health Check Path：`/health`
- 保留 `DATABASE_URL`、`SECRET_KEY`、`ADMIN_USER_ID`。

前往 https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 查看新 commit 已成功部署。若未自動部署，Manual Deploy → Deploy latest commit。開啟 https://zaoqiao-community.onrender.com/health 應顯示 ok；首頁底部為 V3.5。
首次健康檢查以加法方式建立 edu_creative_drafts 與 edu_creative_submissions、索引，不修改或清除原有資料表。若失敗查 Render Logs；不要重建正式 DB 或刪除資料。回滾程式不會撤銷新資料表。
本封包未替你提交 GitHub、更新 Render 或連線正式 Neon。

## 使用方式
- 創作工作坊：https://zaoqiao-community.onrender.com/info/creative （或 /creative/）。
- 學生：登入 → 創作工作坊 → 選故事／歌謠 → 自訂標題、主題、腔調 → 寫華語及客語文字 → 儲存私人草稿 → 預覽、繼續編輯或匯出 TXT。沒有自動儲存；留意尚未儲存提醒。
- 教師：登入 → 創作工作坊 → 選自己的班級 → 相關教材預選創作工作坊 → 設定創作要求和獎勵 1–5 朵 → 發布。
- 學生：完成並儲存草稿 → 班級任務 → 選擇作品並提交。客語欄位須有內容（非語法檢定）；可選擇同意班級展示，預設不勾選。不勾選仍可得到同等獎勵。
- 教師：班級任務 → 看已繳交的固定副本 → 核准發花或留評語退回；退回後學生可修改草稿再繳。核准且學生同意後，教師可選擇展出。
- 班級作品展：在工作坊或班級頁進入。只有在班有效帳號與該班教師可看；教師可撤展，學生從工作坊的「我的創作繳交紀錄」撤回同意，已獲小紅花不因撤展被撤回。
- 修改或刪除私人草稿不改變既有繳交副本。學生帳號永久刪除會級聯刪除其草稿、繳交副本與個人學習紀錄。教師帳號刪除仍會依舊版規則連帶刪除班級任務等，因此試用中勿刪真實帳號。

## 檢查清單
- V3.4：docs/acceptance-v3.4.md
- V3.5：docs/acceptance-v3.5.md
- 開發說明及限制：docs/v3.5.md
- 測試報告：docs/v3.5-test-report.txt
- 過往版本文檔及 V3.4 README 保留於 docs/。

## 本機測試（選用）
```powershell
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -s tests -v
```
本機未設定 DATABASE_URL 使用 SQLite。測試專用 PostgreSQL 可設定 TEST_DATABASE_URL，請勿使用正式 Neon。
