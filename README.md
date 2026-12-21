# 走近造橋 V3.7.4｜客語配對王 · 記憶翻牌

本 ZIP 是 **V3.7.3 的增量更新**，共 14 個檔案。先確認 V3.7.3 已部署；本更新保留所有原有資料庫、帳號、班級、數位圖書館、詞卡、創作、360 預留介面與另外三款遊戲。

## GitHub / Render 更新

1. 記錄 V3.7.3 已成功部署的 GitHub commit。
2. 下載並解壓縮 ZIP，將全部 14 個檔案按照原有資料夾結構上傳到 https://github.com/3465903351/zaoqiao-community/upload/main 。不要上傳 ZIP 本身或外層資料夾，也不要刪除舊有其他檔案。
3. Commit message：`V3.7.4 Rebuild Hakka memory matching game`。選擇 Commit directly to the main branch（如有分支保護，依規定建立 PR），點選 Commit changes。
4. 到 https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 檢查自動部署成功。
5. 開啟 https://zaoqiao-community.onrender.com/games/hakka ，確認預設 6 張蓋牌和頁尾 V3.7.4；必要時按 Ctrl+F5 重新整理。

不需 API 金鑰、新套件、資料表變更或 Render 環境變數。

## 遊戲
- 預設入門 6 張（3 對），初級 12 張（6 對）、進階 18 張（9 對）、高手 24 張（12 對）。
- 六種客語腔調、詞彙主題，按開始新局抽取可用且不同的詞彙、洗牌。
- 一組一張華語、一張客語（客語字詞及拼音）；配對成功保持翻開，配錯兩張約 1.15 秒自動蓋回。
- 配對數、回合數、正確率與用時即時統計。不限時，從第一次翻牌開始計時。
- 支援手機觸控與鍵盤；具有官方音檔對應的客語牌可播放發音。
- 完成後列出本輪詞彙與原詞卡連結；按再挑戰一局重新抽牌。
- 舊版文字與聽音配對仍可使用：`/games/hakka?classic=1`。
- 音檔依賴官方外部網站；沒有對應音檔或暫時載入失敗，不影響文字配對。
- 不保存分數、用時或排行榜，不會自動發放小紅花。

詳細驗收：`docs/v3.7.4.md`。
