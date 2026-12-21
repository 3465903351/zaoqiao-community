# 走近造橋 V3.5.4｜音樂創作工作坊

在 V3.5.1 完整系統上新增不需 API 的音樂創作實驗版。保留所有舊資料、506 張詞卡、六腔官方音源、電子圖書館、角色登入、班級、小紅花和文字作品流程。V3.5.2、V3.5.3 暫緩。

## 新功能
- 主題、關鍵詞、5 種風格、6 種情緒、60–160 BPM、30／60／90 秒長度。
- 最多五種合成樂器音色及打擊伴奏；原創的短音階級進片段訓練小型一階 Markov 轉移模型，搭配調性、節奏、和弦規則逐次產生旋律。
- 瀏覽器生成 WAV 並試聽；匯出 WAV、標準 MIDI 和歌詞／和弦 TXT。不需要外網音樂服務。
- 根據創作元素組合華語歌詞靈感，可修改並自行填入客語歌詞；不是語言模型翻譯。
- 學生可明確儲存歌詞到原私人歌謠草稿（30 份上限），依原流程繳交老師。訪客與教師可試用音樂生成；音樂檔只下載至裝置，不上傳或保存於資料庫。

## 安裝（GitHub + Render）
1. 先備份 GitHub main 及 Neon，記下 V3.5.1 的成功部署 commit。完成先前版本驗收。
2. 解壓縮本 ZIP，選取內部全部文件及子資料夾（不是 ZIP 或外層資料夾）。
3. 開啟 https://github.com/3465903351/zaoqiao-community/upload/main ，上傳全部，檢查 app.py、music.py、music_engine.py、static/music.js、templates/music.html、hakka_deck.json 和既有 library_media/ 等。
4. Commit message：`V3.5.4 Add music creation studio`。Commit directly to main（有分支保護時依其規則建立 PR） → Commit changes。
5. 不含 .gitignore、render.yaml、.env、密鑰、本機資料庫；原設定請保留。既有公開圖書館素材如未獲展示授權，請先確認。
6. Render 保留原 build `pip install -r requirements.txt`、start `gunicorn --workers 1 app:app`、Health Check Path `/health` 及既有環境變數 DATABASE_URL、SECRET_KEY、ADMIN_USER_ID 等。不需要新增變數或申請 API。
7. 在 Render dashboard 看到最新 commit 綠色成功後，開啟 /health，檢查首頁底部 V3.5.4。必要時 Ctrl+F5。
8. 進入 https://zaoqiao-community.onrender.com/creative/music/ （部署成功後才會存在），依 docs/acceptance-v3.5.4.md 驗收。

## 使用流程
首頁 → 創作工作坊 → 音樂創作工作坊。輸入「造橋的茶香」，元素「酸柑茶、車站、山林」，選風格、情緒、速度及樂器，按生成旋律與伴奏。結果出現在表單下方，可播放、下載 WAV、MIDI 或 TXT。再次生成會取得新旋律，已輸入歌詞不會被替換；明確按重新產生華語歌詞靈感時會詢問是否替換。學生可將歌詞儲存至私人草稿，音樂檔仍須自行下載。按重新產生歌詞或儲存草稿前先下載希望保留的音樂。

## 限制
沒有商用 AI 音樂模型、人聲演唱、自動編唱、客語完整句子翻譯或發音評分；不是傳統客家音樂資料集。歌詞未逐字和旋律對齊。WAV 為單聲道 22.05 kHz 16-bit 合成音色；MIDI 播放音色依播放器而異。長度依完整 4/4 小節四捨五入。瀏覽器需 JavaScript、足夠記憶體及 WAV 播放支援；不支援可匯出 MIDI。音樂設定與歌詞不會連到第三方 AI，但生成時會傳至本站 Flask，請勿輸入個資。音樂及和弦不會存入舊歌謠草稿，教師仍審閱文字副本。未在真實 Render 或瀏覽器進行部署、播放驗收。

舊版本說明位於 docs/；V3.5.1 原 README 見 docs/v3.5.1-readme.md。
