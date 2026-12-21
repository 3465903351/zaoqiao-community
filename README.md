# 走近造橋 V3.7.1｜酸柑茶小師傅 · 2D 像素工坊

**這是 V3.7 的增量更新，不是全新安裝包。** 保留上一版所有既有檔案、資料庫、帳號、班級、數位圖書館、詞卡及音樂創作系統。本次只重製文化遊樂園的酸柑茶小師傅，其餘三款遊戲維持原樣。

## 更新方式（GitHub + Render）
1. 備份現有 GitHub main 的 commit，確認 V3.7 已正常部署。
2. 解壓縮 `zaoqiao-v3.7.1-pixel-tea-update.zip`，進入內層的 `zaoqiao-v3.7.1-pixel-tea-update` 資料夾。
3. 在 https://github.com/3465903351/zaoqiao-community/upload/main 選取內層全部檔案和資料夾並上傳。保留原目錄結構；不要刪除其他程式、資源或原有設定，也不要上傳 ZIP 本身。
4. Commit message: `V3.7.1 Rebuild pixel tea workshop`。選擇 Commit directly to main，按 Commit changes。若有分支保護，依規則建立 PR。
5. 在 https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 確認新 commit 自動部署成功；首頁底部顯示 V3.7.1。
6. 開啟 https://zaoqiao-community.onrender.com/games/tea 開始遊戲。如保留舊快取，按 Ctrl+F5。

不需要任何新 API 金鑰、Python 套件、資料庫變更或 Render 設定。保留原來的 DATABASE_URL、SECRET_KEY 與 ADMIN_USER_ID、build/start command。

## 遊戲內容
- HTML5 Canvas 原創像素工坊，11 個可操作原料與工具，六道工序。
- 電腦滑鼠與手機／平板觸控拖曳；也可點選道具後點工作檯或鍵盤操作。
- 選果、果蓋分離、取肉、加果肉與茶葉、攪拌、回填、綁繩、蒸製、壓製、乾燥。
- 工序進度、工具解鎖、友善錯誤提示、可重玩、可切換簡易音效。
- 舊版工序排序及知識問答仍在 `/games/tea?classic=1`。
- 動畫為教育示意，並非實作食譜；遊戲操作不會存檔、評測真人技能或自動發小紅花。

完整驗收清單：`docs/v3.7.1.md`。上版完整功能說明見 GitHub 原有的 `docs/v3.7.md`。
