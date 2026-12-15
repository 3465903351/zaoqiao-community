# 走近造橋｜地方公益共創平台
學生專題，非官方網站。以公益論壇為核心，不含金流。

## 本機執行
Python 3.11+：`python -m pip install -r requirements.txt`，再執行 `python app.py`，開啟 http://127.0.0.1:5000 。本機使用 SQLite。

## GitHub / Render
解壓縮後將本資料夾內所有檔案（包含 .gitignore）上傳至 repository 根目錄。Render 選 New > Blueprint，連結 GitHub repository，確認 render.yaml 的方案與費用後部署。免費 PostgreSQL 可能到期或不可用，請確認當前方案；若需長期營運，選擇持久資料庫並備份。不可將正式資料庫密碼提交 GitHub。部署後測試 /health 及雙帳號發文留言。

## 限制
本版為 MVP。未完成正式管理後台、限流、帳號復原、語音、嵌入式 GIS、實景照片及影音；檢舉僅寫入資料庫。正式公開招募前須補足管理流程及安全審查。內容源於課程簡報及兩份 Gemini 企劃，未獨立查證。無假會員或假活動。插圖為自行製作 SVG。採直接 SQL 與 Flask session，非原先規劃的 SQLAlchemy / Flask-Login / Flask-WTF。
