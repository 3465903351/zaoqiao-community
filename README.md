# 走近造橋 V3.7｜四款文化遊戲

以 V3.6 完整系統為基礎新增「客家小廚神」與「客語配對王」，保留既有酸柑茶、木炭窯、角色登入、班級與小紅花、電子圖書館、506 張既有詞卡、客語官方音檔、創作工作坊及音樂生成。無全新 AI API、資料庫、依賴套件或 Render 環境變數。

## 本次新功能

| 遊戲 | 內容 | 評分 |
|---|---|---|
| 客家小廚神 | 客家小炒、豬籠粄（菜包）及粄條三道料理訂單，從市場選食材後回答文化題，可返回修改、重玩 | 8 項食材選擇與 3 題文化問答，共 11 項 |
| 客語配對王 | 六種腔調、15 個詞卡主題或全部主題、4／6／8 組難度、文字或聽音模式，隨機不重複配卡、可解除與重配 | 一張華語卡對應一張客語卡，依正確配對數計分 |
| 教師班級教材 | 可選「遊戲：客家小廚神」「遊戲：客語配對王」及原有遊戲 | 教師批閱學生心得後發放小紅花；不會自動發花 |

音檔沿用既有 V3.5.1 教育部客語辭典已對應的音檔網址，按使用者選擇播放，非自動錄音或評測。遇到外部音檔播放失敗可查看文字提示或改文字模式。部分腔調或單一主題可用詞彙數不足時提示變更設定，不混用不同腔調或猜測詞音。詞彙來源連結保留，無新詞庫杜撰。

## GitHub、Render 部署

1. 備份目前 GitHub main 與 Neon，記錄成功部署的 commit。
2. 解壓 ZIP，選取**內層**全部檔案、子資料夾，保留結構，勿上傳 ZIP 或外層資料夾。完整運作所需檔案共 100 個；未重複收錄 V3.0–V3.5 舊測試報告共 6 份，它們不影響網站執行，已存在 GitHub 的檔案會保持原狀。
3. 前往 https://github.com/3465903351/zaoqiao-community/upload/main ；上傳後確認 games.py、app.py、classroom.py、templates/games.html、static/main.js、static/style.css、hakka_deck.json 及 library_media/ 等。
4. Commit message：`V3.7 Add Hakka food and matching games`。選 Commit directly to main，按 Commit changes；若有分支保護依其規則建立 PR。
5. 保留 .gitignore、render.yaml、原有 DATABASE_URL、SECRET_KEY、ADMIN_USER_ID 等設定。本次不增加資料庫結構或外部套件。原 Render build `pip install -r requirements.txt`，start `gunicorn --workers 1 app:app`、Health Check Path `/health`。
6. 在 https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 確認最新 commit 部署成功，/health 正常、首頁底部 V3.7。必要時 Ctrl+F5。
7. 進入 https://zaoqiao-community.onrender.com/info/games 選新版遊戲。
   - 新遊戲：https://zaoqiao-community.onrender.com/games/cooking
   - 新遊戲：https://zaoqiao-community.onrender.com/games/hakka

## 注意事項
- 料理遊戲是代表性飲食文化與食材選擇的模擬，不是完整食譜；不同家庭的作法有差異，不指導學生實際操作刀具或火源。
- 聽音配對只檢查選擇正確性，提供文字提示，並非發音測驗；分數不會存檔、寫入排行榜或自動交換獎勵。
- 四款遊戲均使用 HTML5；訪客、教師、學生可試用。新遊戲即使停用 JavaScript 仍可用原生 HTML 表單完成。
- V3.8 360°/AR 等待實景素材；V3.5.2 AI 全文翻譯及 V3.5.3 AI 發音評測仍暫緩。後續 V4.0 集中深化功能、美術、教育評估。
- 尚未實際部署至正式 Render 或真實學校驗收。完整測試、文化資料來源與驗收步驟見 docs/v3.7.md；V3.6 原 README 見 docs/v3.6-readme.md。
