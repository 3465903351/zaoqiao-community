import os, sqlite3, secrets
from moderation import matches, normalize
from flask import Flask, render_template, request, redirect, url_for, session, abort, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
app=Flask(__name__)
app.secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=bool(os.environ.get('RENDER')))
CATS=['社會工作交流','社區營造','青年返鄉','地方創生','高齡照護','文化傳承','志工與合作','綜合討論']
URL=os.environ.get('DATABASE_URL')
def db():
 if 'db' not in g:
  if URL:
   import psycopg
   from psycopg.rows import dict_row
   g.db=psycopg.connect(URL.replace('postgres://','postgresql://',1),row_factory=dict_row)
  else:
   g.db=sqlite3.connect(os.environ.get('SQLITE_PATH','community.db')); g.db.row_factory=sqlite3.Row; g.db.execute('PRAGMA foreign_keys=ON')
 return g.db
def q(sql,args=()): return db().execute(sql.replace('?','%s') if URL else sql,args)
@app.teardown_appcontext
def close(e):
 if 'db' in g: g.db.close()
def init():
 pk='SERIAL PRIMARY KEY' if URL else 'INTEGER PRIMARY KEY AUTOINCREMENT'
 for s in [f'CREATE TABLE IF NOT EXISTS users(id {pk}, name VARCHAR(40) UNIQUE NOT NULL, password TEXT NOT NULL)',f'CREATE TABLE IF NOT EXISTS posts(id {pk}, author INTEGER REFERENCES users(id), category TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)',f'CREATE TABLE IF NOT EXISTS comments(id {pk}, post INTEGER REFERENCES posts(id) ON DELETE CASCADE, author INTEGER REFERENCES users(id), body TEXT NOT NULL, created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)', 'CREATE TABLE IF NOT EXISTS saves(uid INTEGER REFERENCES users(id), post INTEGER REFERENCES posts(id) ON DELETE CASCADE, PRIMARY KEY(uid,post))',f'CREATE TABLE IF NOT EXISTS reports(id {pk}, post INTEGER REFERENCES posts(id) ON DELETE CASCADE, uid INTEGER REFERENCES users(id), reason TEXT NOT NULL)']: q(s)
 q('CREATE TABLE IF NOT EXISTS moderation_words(word TEXT PRIMARY KEY)')
 q(f'CREATE TABLE IF NOT EXISTS moderation_log(id {pk}, actor INTEGER, action TEXT NOT NULL, target TEXT NOT NULL, created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
 q('CREATE TABLE IF NOT EXISTS moderation_meta(key TEXT PRIMARY KEY)')
 if not q('SELECT key FROM moderation_meta WHERE key=?',('seed_v21',)).fetchone():
  for word in ('去死吧','你是垃圾','測試違規詞'): q('INSERT INTO moderation_words(word) VALUES(?) ON CONFLICT DO NOTHING',(word,))
  q('INSERT INTO moderation_meta(key) VALUES(?) ON CONFLICT DO NOTHING',('seed_v21',))
 db().commit()
with app.app_context(): init()
@app.before_request
def protect():
 if 'csrf' not in session: session['csrf']=secrets.token_hex(32)
 if request.method=='POST' and not secrets.compare_digest(request.form.get('csrf',''),session['csrf']): abort(400)
@app.context_processor
def ctx(): return dict(cats=CATS,uid=session.get('uid'),username=session.get('name'),csrf=session['csrf'],is_admin=is_admin())
def require():
 if not session.get('uid'): abort(403)
 return session['uid']
def posts():
 cat=request.args.get('cat',''); term=request.args.get('q','').strip()[:100]
 return q('SELECT p.*,u.name FROM posts p JOIN users u ON p.author=u.id WHERE (? = \'\' OR category=?) AND (title LIKE ? OR body LIKE ?) ORDER BY p.id DESC LIMIT 100',(cat,cat,'%'+term+'%','%'+term+'%')).fetchall()
@app.get('/')
def home(): return render_template('home.html',posts=posts()[:5])
@app.get('/forum')
def forum(): return render_template('forum.html',posts=posts())
@app.route('/<any(login,register):mode>',methods=['GET','POST'])
def auth(mode):
 if request.method=='POST':
  name=request.form.get('name','').strip(); pw=request.form.get('password','')
  if mode=='register':
   if not 2<=len(name)<=40 or not 8<=len(pw)<=128 or not request.form.get('agree'): flash('請確認暱稱、密碼長度與社群守則。')
   elif q('SELECT id FROM users WHERE name=?',(name,)).fetchone(): flash('暱稱已使用。')
   else:
    try: q('INSERT INTO users(name,password) VALUES(?,?)',(name,generate_password_hash(pw))); db().commit(); return redirect(url_for('auth',mode='login'))
    except Exception: db().rollback(); flash('註冊失敗，請重試。')
  else:
   u=q('SELECT * FROM users WHERE name=?',(name,)).fetchone()
   if u and check_password_hash(u['password'],pw): session.clear(); session.update(uid=u['id'],name=u['name']); return redirect(url_for('forum'))
   flash('帳號或密碼錯誤。')
 return render_template('auth.html',mode=mode)
@app.post('/logout')
def logout(): session.clear(); return redirect('/')
def getpost(i):
 p=q('SELECT p.*,u.name FROM posts p JOIN users u ON p.author=u.id WHERE p.id=?',(i,)).fetchone()
 if not p: abort(404)
 return p
@app.route('/new',methods=['GET','POST'])
@app.route('/post/<int:i>/edit',methods=['GET','POST'])
def edit(i=None):
 uid=require(); p=getpost(i) if i else None
 if p and p['author']!=uid: abort(403)
 if request.method=='POST':
  title=request.form.get('title','').strip(); body=request.form.get('body','').strip(); cat=request.form.get('category','')
  if not 1<=len(title)<=120 or not 1<=len(body)<=10000 or cat not in CATS: flash('請確認分類與文章長度。')
  elif violations(title+' '+body): flash('內容含禁止詞或疑似個資，請修改後再發布。'); p=dict(title=title,body=body,category=cat,id=i)
  else:
   if i: q('UPDATE posts SET title=?,body=?,category=? WHERE id=?',(title,body,cat,i))
   else: q('INSERT INTO posts(author,title,body,category) VALUES(?,?,?,?)',(uid,title,body,cat))
   db().commit(); return redirect(url_for('forum'))
 return render_template('edit.html',p=p)
@app.get('/post/<int:i>')
def detail(i): return render_template('detail.html',p=getpost(i),comments=q('SELECT c.*,u.name FROM comments c JOIN users u ON c.author=u.id WHERE post=? ORDER BY c.id',(i,)).fetchall())
@app.post('/post/<int:i>/<any(comment,delete,save,report):action>')
def action(i,action):
 uid=require(); p=getpost(i)
 if action=='delete':
  if p['author']!=uid: abort(403)
  q('DELETE FROM posts WHERE id=?',(i,)); db().commit(); return redirect(url_for('forum'))
 if action=='save':
  if q('SELECT uid FROM saves WHERE uid=? AND post=?',(uid,i)).fetchone(): q('DELETE FROM saves WHERE uid=? AND post=?',(uid,i)); flash('已取消收藏')
  else: q('INSERT INTO saves VALUES(?,?)',(uid,i)); flash('已收藏')
 else:
  body=request.form.get('body','').strip()
  if not 1<=len(body)<=2000: abort(400)
  if action=='comment' and violations(body): flash('留言含禁止詞或疑似個資，請修改後再發布。'); return redirect(url_for('detail',i=i))
  if action=='comment': q('INSERT INTO comments(post,author,body) VALUES(?,?,?)',(i,uid,body))
  else: q('INSERT INTO reports(post,uid,reason) VALUES(?,?,?)',(i,uid,body)); flash('已記錄檢舉，待管理者處理。')
 db().commit(); return redirect(url_for('detail',i=i))
@app.get('/profile')
def profile():
 uid=require(); return render_template('profile.html',mine=q('SELECT * FROM posts WHERE author=? ORDER BY id DESC',(uid,)).fetchall(),saved=q('SELECT p.* FROM posts p JOIN saves s ON p.id=s.post WHERE s.uid=?',(uid,)).fetchall())
from content import PAGES
@app.get('/info/<key>')
def info(key):
 if key not in PAGES: abort(404)
 return render_template('info.html',page=PAGES[key],key=key)
@app.get('/health')
def health(): q('SELECT 1'); return 'ok'
def is_admin():
 uid=session.get('uid')
 return bool(uid and str(uid)==os.environ.get('ADMIN_USER_ID','') and q('SELECT id FROM users WHERE id=?',(uid,)).fetchone())
def violations(text):
 return matches(text,[r['word'] for r in q('SELECT word FROM moderation_words ORDER BY word').fetchall()])
@app.route('/admin',methods=['GET','POST'])
def admin():
 if not is_admin(): abort(403)
 result=None
 if request.method=='POST':
  action=request.form.get('action',''); target=request.form.get('target','').strip()
  if action=='test':
   result=violations(request.form.get('sample','')[:10000])
  elif action in ('add_word','delete_word'):
   if not 1<=len(target)<=80 or not normalize(target): abort(400)
   if action=='add_word': q('INSERT INTO moderation_words(word) VALUES(?) ON CONFLICT DO NOTHING',(target,))
   else: q('DELETE FROM moderation_words WHERE word=?',(target,))
  elif action in ('delete_post','delete_comment','dismiss_report'):
   if not target.isascii() or not target.isdigit() or len(target)>9: abort(400)
   table={'delete_post':'posts','delete_comment':'comments','dismiss_report':'reports'}[action]
   q('DELETE FROM '+table+' WHERE id=?',(int(target),))
  else: abort(400)
  if action!='test':
   q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',(session['uid'],action,target)); db().commit(); flash('管理操作已完成。'); return redirect(url_for('admin'))
 return render_template('admin.html',result=result,words=q('SELECT word FROM moderation_words ORDER BY word').fetchall(),articles=q('SELECT p.*,u.name FROM posts p JOIN users u ON p.author=u.id ORDER BY p.id DESC LIMIT 100').fetchall(),comments=q('SELECT c.*,u.name FROM comments c JOIN users u ON c.author=u.id ORDER BY c.id DESC LIMIT 100').fetchall(),reports=q('SELECT r.*,p.title FROM reports r JOIN posts p ON r.post=p.id ORDER BY r.id DESC LIMIT 100').fetchall(),logs=q('SELECT * FROM moderation_log ORDER BY id DESC LIMIT 100').fetchall(),counts={t:q('SELECT COUNT(*) AS n FROM '+t).fetchone()['n'] for t in ('users','posts','comments','reports')})
if __name__=='__main__': app.run()
