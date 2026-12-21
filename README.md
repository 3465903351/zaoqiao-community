# 走近造橋 V3.7.3｜我是小廚神 · 2D 像素餐館

**此 ZIP 是 V3.7.2 的增量更新包，不是新安裝包。** 已部署 V3.7.2 後方可直接更新。不移除原有帳號、班級、圖書館、詞卡、創作、地方走讀與其他三款遊戲。

## GitHub / Render 更新流程

1. 確認上一版是 V3.7.2，記錄 GitHub main 最新成功部署的 commit。
2. 解壓縮本 ZIP，確認共 16 個檔案。上傳全部檔案與資料夾內容，保留 docs、static、templates、tests 結構，不要上傳 ZIP 本身或額外的外層資料夾。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main
4. Commit message：`V3.7.3 Rebuild pixel restaurant game`。選擇 Commit directly to the main branch（若有分支保護，依規定建立 PR），按 Commit changes。
5. 到 https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 檢查自動部署成功。
6. 進入 https://zaoqiao-community.onrender.com/games/cooking 測試，首頁頁尾應顯示 V3.7.3。必要時按 Ctrl+F5 重整。

本版不需 API 金鑰、不需新增依賴、不需調整資料庫欄位或 Render 環境變數。

## 遊戲玩法
- 顧客排隊，每次顯示一張當前訂單，另預覽兩位等待顧客。
- 客家草粿（艾草粄）、炒粄條、閩南風味滷肉飯及蚵仔煎，16 種食材，4 種烹調工具。
- 拖曳食材至備料區，依訂單選擇工具，觀看烹調動畫，將料理拖至出餐口。可用手機觸控、先選食材再點區域或鍵盤操作。
- 練習模式 4 張訂單、不限時；尖峰挑戰 6 張隨機排列訂單、每位等待 50 秒（動畫期間與頁面隱藏時暫停）。
- 正確出餐、連續出餐、時間獎勵；錯誤提示不消耗食材；顧客超時離開。
- 保留舊版配料與測驗：`/games/cooking?classic=1`。
- 原創像素圖形；料理流程是教育性模擬，非完整食譜。不同飲食文化也有交融。
- 成績存於本頁，重整或重玩即重置；不會自動發小紅花或儲存排行榜。

完整功能及驗收方式：`docs/v3.7.3.md`。
