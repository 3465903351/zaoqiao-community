# 走近造橋 V3.5.1｜日日學客詞卡與官方音源

V3.5.1 完整覆蓋更新包。沿用 V3.5 的學生、教師、管理員、班級、小紅花、數位圖書館、創作工作坊及學習資料。**本版不需要任何 API 或新的 Render 環境變數。**

## 新功能
- 506 張詞卡：保留原 23 張三語入門詞卡，新增 483 張認證基礎級華客詞卡；共 492 種不同華語顯示詞義（不同課程卡可能重疊）。
- 15 類主題；六腔獨立查詢，支援華語／客語漢字／拼音搜尋及 24 張一頁分頁。可篩選原三語入門、認證基礎級、已有音源、收藏／熟悉／待複習。
- 1,566 筆詞卡×腔調的官方 MP3 對應，可在翻卡、詞彙查詢及答題回饋頁播放。瀏覽器按需載入教育部辭典原始音源；未打包大量音檔，沒有額外 API、沒有內建錄音。僅代表來源檔名已對應；抽查 17 筆 HTTP 音檔，實際瀏覽器播放器與全部音檔須上線驗收。
- 新詞卡保留原基礎級標音（調型）或與辭典一致的調值，清楚標明。南四縣需有辭典對應才收錄；缺失不推測。新增資料沒有臺語翻譯，原三語入門仍可查詢。
- 新詞卡收藏、熟悉、待複習、測驗按腔調保存至既有 edu_language_cards；無資料表重建；原有 23 筆 ID 不變。
- 小測驗支援主題與詞庫選擇；避免相同顯示詞義、相同客語文字或同標音成為干擾答案。測驗不自動發放小紅花。

## 安裝（Windows）
1. 備份原 GitHub main 與 Neon，記下 V3.5 成功部署 commit。先完成 docs/acceptance-v3.5.md。
2. 解壓 ZIP，確認 app.py、language.py、language_data.py、hakka_deck.json、templates/、static/、library_media/、docs/、tests/、tools/ 位於同一層。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main
4. 上傳解壓後的內層所有文件與子資料夾（不是 ZIP 或外層資料夾）；library_media/ 保留 10 張原有圖片，468508-cover.webp 仍放在 library_media/。未獲准公開展示的封面或 QR 不應提交公開 repo。
5. Commit message：`V3.5.1 Expand Hakka flashcards and audio`。
6. Commit directly to the main branch（如有分支保護依其規則建立 PR）→ Commit changes。
7. 本包不含 .gitignore、render.yaml、.env、密鑰、本機資料庫；原設定檔請保留。

Render 維持原建置命令 `pip install -r requirements.txt`、啟動命令 `gunicorn --workers 1 app:app`，Health Check Path `/health`，保留 DATABASE_URL、SECRET_KEY、ADMIN_USER_ID 等原環境變數。
到 https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 確認最新 commit 綠色成功。若未部署，Manual Deploy → Deploy latest commit。/health 應顯示 ok，首頁底部 V3.5.1。

## 使用
首頁 https://zaoqiao-community.onrender.com/ → 日日學客 → 互動詞卡（/language/cards）。
切換腔調與主題 → 選認證基礎級、只看有官方音源 → 套用 → 翻開答案 → 按播放器。需要網路；網站不代管教育部音源，故外部來源失效時須前往官方辭典。
學生登入可收藏／標記／測驗，於「我的詞卡」篩選及清除個人紀錄。教師仍能指派日日學客班級任務；V3.5 創作工具仍使用原 23 組便捷詞彙，完整擴充詞庫可從日日學客查詢。

## 限制及版本計畫
- 不含 AI 自由句子翻譯、錄音辨識、發音評測或自動作曲。V3.5.2 翻譯／V3.5.3 語音辨識需要官方 API 核准與手冊。請參考 docs/hakka-api-application.md。
- 音源播放不等於 AI 語音合成；未找到可對應音源就顯示官方查詢入口。詞卡與音檔出處、授權及重建方法：docs/hakka-deck-source.md。資料經程序匹配，尚未由專業客語教師逐筆審訂。
- 上線驗收：docs/acceptance-v3.5.1.md。歷史 V3.5 說明保留 docs/v3.5-readme.md；完整測試報告 docs/v3.5.1-test-report.txt。
- 未替使用者提交 GitHub、部署 Render 或連線正式 Neon。更新前備份資料庫，不應刪除舊資料。
