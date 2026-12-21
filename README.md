# 走近造橋 V3.6｜文化遊樂園

以 V3.5.4 完整系統為基礎，開放兩款不需 Flash 外掛、不需 API 的 HTML5 文化遊戲。保留學生、教師、管理員、班級與小紅花、電子圖書館、506 張詞卡、官方音源、創作工作坊與音樂生成。

## 本版新功能

| 遊戲 | 玩法 | 成果 |
|---|---|---|
| 酸柑茶小師傅 | 六張打亂的工序卡點擊排序，可移除、重排、重新挑戰；另有三題文化小測驗 | 9 個評分項目，回傳答對數、百分比分數與逐項解說 |
| 木炭窯小職人 | 五站情境探險，選擇答案、上一站／下一站，認識相思木、傳統炭窯、炭化、職人安全及文化保存 | 5 個評分項目，回傳解說與重玩 |
| 班級教材 | 教師建立一般文字學習任務時可以選文化遊樂園、個別遊戲 | 學生遊玩後繳交心得；教師審核發花 |

- 可訪客遊玩。登入學生及教師均能遊玩。無玩家公開排行榜、分數紀錄或自動小紅花。
- 伺服器驗證提交的答案並評分；不接受偽造選項、重複工序或缺漏答案。
- 桌面、手機皆以 HTML 表單運作；JavaScript 加強點擊排序和分站導覽。未啟用 JavaScript 時可用原生選單／單選題完成遊戲。
- 以簡化教學情境呈現，遊戲不是食品製作配方或實際操作炭窯的指導，不能模仿火源及高溫操作。關卡底部附文化來源連結。

## GitHub、Render 上傳方式

1. 備份 GitHub main 與 Neon，記下 V3.5.4 成功部署 commit。
2. 解壓此 ZIP，選取**內層全部檔案與資料夾**，不是 ZIP 或最外層資料夾。共有 100 個檔案；為符合單次 GitHub 網頁上傳限制，未重新包含 4 個 V3.0–V3.3 舊測試報告（舊 repo 如有會保留）；原有程式、媒體及其他文件完整。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main ，上傳全部。檢查 games.py、templates/games.html、static/main.js、static/style.css、app.py、classroom.py、hakka_deck.json、library_media/ 等。
4. Commit message：`V3.6 Add culture learning games`。Commit directly to main → Commit changes。若分支受保護依其規則建立 PR。
5. 保留既有 .gitignore、render.yaml、資料庫及環境變數。維持 Render build `pip install -r requirements.txt`、start `gunicorn --workers 1 app:app`、Health Check Path `/health`、DATABASE_URL、SECRET_KEY、ADMIN_USER_ID 等。本版不須新增設定、依賴或資料表。
6. Render dashboard https://dashboard.render.com/web/srv-dcgf330473hc73a3t5l0 最新 commit 綠色成功後，開啟 /health，首頁底部應顯示 V3.6。必要時 Ctrl+F5。
7. 進入 https://zaoqiao-community.onrender.com/info/games （正式部署完成後才會顯示新版），選擇遊戲驗收。

## 後續版本

V3.7：客家小廚神、客語配對王。V3.8：取得實地環景照片後製作 360° 地方走讀。V3.5.2 及 V3.5.3 的全文翻譯、語音評測維持暫緩。遊戲內容、動畫及美術可待所有基礎模組完成後整體精進。本版沒有真實現場影像，圖示及背景為教學示意。

完整驗收與技術說明見 docs/v3.6.md。V3.5.4 音樂創作原說明見 docs/v3.5.4-readme.md。
