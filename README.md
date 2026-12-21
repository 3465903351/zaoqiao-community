# 走近造橋 V3.7.2｜木炭窯小職人 · 2D 像素工坊

**這是 V3.7.1 的增量更新，不是全新安裝包。** 需先部署 V3.7.1（酸柑茶小師傅）。本版保留原有帳號、班級、數位圖書館、詞卡、創作系統及其他三款遊戲，僅更新木炭窯小職人與文化遊樂園入口資訊。

## GitHub / Render 更新流程

1. 確認現行版本為 V3.7.1，備份或記錄 GitHub main 最新成功部署的 commit。
2. 下載並解壓縮本 ZIP 至資料夾，確認共 15 個檔案。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main ，上傳解壓縮後的全部檔案和目錄內容，保留 static、templates、tests、docs 原有結構。不要上傳 ZIP 本身、外層資料夾，或刪除原本的程式／設定。
4. Commit message： `V3.7.2 Rebuild pixel charcoal workshop`。選擇 Commit directly to the main branch（若有分支保護，按其規定建立 PR），按 Commit changes。
5. 到 https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 確認自動部署成功，首頁底部顯示 V3.7.2。
6. 開啟 https://zaoqiao-community.onrender.com/games/charcoal 進行測試；若仍出現舊畫面，可按 Ctrl+F5 重新整理。

本次不需要 API 金鑰、新套件、資料庫欄位或 Render 環境變數調整。

## 功能
- 原創 2D 像素山林炭窯，六道簡化工序、10 次互動操作。
- 滑鼠／觸控拖曳道具，亦可先點選道具再點窯場，或用鍵盤操作。
- 道具解鎖、提示、錯誤回饋、工序進度、動畫、音效開關及重新開始。
- 完成後可重玩，或進入保留的五題文化複習測驗：`/games/charcoal?classic=1`。
- 遊戲是職人技藝的概念示意，非實際燒窯指南。學習進度不會永久保存，不自動發小紅花。
- 詳細驗收方式請參閱 `docs/v3.7.2.md`。

## 上一版
酸柑茶像素工坊仍在 `/games/tea`，其說明見 `docs/v3.7.1.md`。
