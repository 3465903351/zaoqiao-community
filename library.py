"""V3.3 public book catalogue, private reading journal and administrator curation."""
import re
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from accounts import load_user, admin_id
from database import db, q, ensure_schema
from classroom import require_role, write_start, lock_suffix, text_field, int_field
from library_catalog import CATEGORIES, AGES, READING_STATES

bp = Blueprint('library', __name__, url_prefix='/library')
KNOWN_ASSETS = {'468503','468505','468508','468521','410340'}
# Narrow catalogue allowlist. No arbitrary third-party iframes or server fetching.
HYREAD_HOSTS = {'miaolilib.ebook.hyread.com.tw','zaociao.ebook.hyread.com.tw'}
PUBLIC_HOSTS = {'lib.miaoli.gov.tw','webws.miaoli.gov.tw','webc.hakka.gov.tw',
                'cloud.hakka.gov.tw','hac.gov.taipei'}
PDF_HOSTS = {'lib.miaoli.gov.tw','webws.miaoli.gov.tw','webc.hakka.gov.tw','hac.gov.taipei'}


def safe_url(value, pdf=False):
    """Trusted HTTPS catalogue link or an explicitly authorised public PDF only."""
    if not value or len(value)>1200 or any(ord(c)<=32 for c in value) or '\\' in value:
        raise ValueError('請填寫有效 HTTPS 網址，不可含空白或控制字元。')
    try:
        u=urlsplit(value)
        if u.scheme!='https' or u.username is not None or u.password is not None or u.port is not None or u.fragment:
            raise ValueError
        host=u.hostname
        if not host or u.netloc.lower()!=host:
            raise ValueError
    except ValueError:
        raise ValueError('請使用官方 HTTPS 網址，不可包含登入資訊、連接埠或片段。')
    if pdf:
        if host not in PDF_HOSTS or not u.path.lower().endswith('.pdf') or u.query:
            raise ValueError('站內預覽僅接受允許來源的公開 HTTPS PDF 直接連結（.pdf，無參數）。')
    elif host in HYREAD_HOSTS:
        params=parse_qs(u.query,keep_blank_values=True)
        if u.path!='/bookDetail.jsp' or set(params)!={'id'} or len(params['id'])!=1 or not re.fullmatch(r'[0-9]{1,12}',params['id'][0]):
            raise ValueError('HyRead 請貼 bookDetail.jsp?id=書籍編號 的介紹頁，而非試閱或登入網址。')
    elif host not in PUBLIC_HOSTS or not u.path or u.path=='/':
        raise ValueError('目前僅接受苗栗縣立／造橋鄉立 HyRead 與指定政府出版品來源。')
    return value


def book_row(book_id, only_active=True, mutate=False):
    if mutate:
        write_start()
    row=q('SELECT * FROM edu_books WHERE id=?'+(' AND active=1' if only_active else '')+lock_suffix(mutate),
          (book_id,)).fetchone()
    if not row:
        abort(404)
    return row


def media_context():
    root=Path(current_app.root_path)/'library_media'
    return dict(categories=CATEGORIES, ages=AGES, reading_states=READING_STATES, known_assets=KNOWN_ASSETS,
                available_covers={key for key in KNOWN_ASSETS if (root/(key+'-cover.webp')).is_file()},
                available_qrs={key for key in KNOWN_ASSETS if (root/(key+'-qr.webp')).is_file()})


@bp.get('/')
def catalogue():
    ensure_schema()
    category=request.args.get('category','')
    age=request.args.get('age','')
    search=request.args.get('q','').strip()[:100]
    if category and category not in CATEGORIES or age and age not in AGES:
        abort(400)
    filters=['active=1']
    params=[]
    if category:
        filters.append('category=?'); params.append(category)
    if age:
        filters.append('age_group=?'); params.append(age)
    if search:
        # Literal query rather than wildcard patterns.
        escaped=search.lower().replace('!','!!').replace('%','!%').replace('_','!_')
        pattern='%'+escaped+'%'
        filters.append("(LOWER(title) LIKE ? ESCAPE '!' OR LOWER(author) LIKE ? ESCAPE '!' OR LOWER(summary) LIKE ? ESCAPE '!')")
        params.extend([pattern]*3)
    books=q('SELECT * FROM edu_books WHERE '+' AND '.join(filters)+' ORDER BY id',tuple(params)).fetchall()
    identity=load_user(); favorites=set()
    if identity and identity['role']=='student':
        favorites={r['book_id'] for r in q('SELECT book_id FROM edu_book_shelf WHERE student_id=? AND favorite=1',(identity['id'],))}
    return render_template('library_catalog.html',books=books,favorites=favorites,search=search,
                           selected_category=category,selected_age=age,**media_context())


@bp.get('/media/<int:book_id>/<kind>.webp')
def media(book_id,kind):
    ensure_schema()
    if kind not in ('cover','qr'):
        abort(404)
    book=book_row(book_id)
    if book['asset_key'] not in KNOWN_ASSETS or not book[kind+'_visible']:
        abort(404)
    return send_from_directory(Path(current_app.root_path)/'library_media',
        book['asset_key']+'-'+kind+'.webp',mimetype='image/webp',max_age=0)


@bp.get('/book/<int:book_id>')
def detail(book_id):
    ensure_schema()
    book=book_row(book_id)
    identity=load_user(); record=None; classes=[]
    if identity and identity['role']=='student':
        record=q('SELECT * FROM edu_book_shelf WHERE student_id=? AND book_id=?',(identity['id'],book_id)).fetchone()
    elif identity and identity['role']=='teacher':
        classes=q('SELECT id,name FROM edu_classes WHERE owner_id=? AND archived=0 ORDER BY id DESC',(identity['id'],)).fetchall()
    return render_template('library_detail.html', book=book, record=record, classes=classes, **media_context())


@bp.get('/mine')
def mine():
    identity=require_role('student')
    records=q("""SELECT b.*,s.favorite,s.reading_state,s.reflection,s.updated AS journal_updated
        FROM edu_book_shelf s JOIN edu_books b ON b.id=s.book_id WHERE s.student_id=?
        ORDER BY s.updated DESC,b.id DESC""",(identity['id'],)).fetchall()
    return render_template('library_mine.html',records=records,**media_context())


@bp.post('/book/<int:book_id>/favorite')
def favorite(book_id):
    identity=require_role('student')
    book_row(book_id,mutate=True)
    desired=request.form.get('favorite','')
    if desired not in ('0','1'):
        abort(400)
    q("""INSERT INTO edu_book_shelf(student_id,book_id,favorite) VALUES(?,?,?)
        ON CONFLICT(student_id,book_id) DO UPDATE SET favorite=excluded.favorite,updated=CURRENT_TIMESTAMP""",
      (identity['id'],book_id,int(desired)))
    # Avoid empty records after removing a pure favourite.
    q("DELETE FROM edu_book_shelf WHERE student_id=? AND book_id=? AND favorite=0 AND reading_state='unread' AND reflection=''",
      (identity['id'],book_id))
    db().commit()
    flash('已加入我的收藏。' if desired=='1' else '已取消收藏。')
    return redirect(url_for('library.detail',book_id=book_id))


@bp.post('/book/<int:book_id>/journal')
def journal(book_id):
    identity=require_role('student')
    book_row(book_id,mutate=True)
    state=request.form.get('reading_state','')
    if state not in READING_STATES:
        abort(400)
    try:
        reflection=text_field('reflection',1500,False)
    except ValueError as e:
        db().rollback(); flash(str(e))
        return redirect(url_for('library.detail',book_id=book_id))
    q("""INSERT INTO edu_book_shelf(student_id,book_id,reading_state,reflection) VALUES(?,?,?,?)
        ON CONFLICT(student_id,book_id) DO UPDATE SET reading_state=excluded.reading_state,
        reflection=excluded.reflection,updated=CURRENT_TIMESTAMP""",
      (identity['id'],book_id,state,reflection))
    db().commit()
    flash('閱讀紀錄已儲存。這是你的私人心得，不會自動發放小紅花或交給老師。')
    return redirect(url_for('library.detail',book_id=book_id))


@bp.post('/book/<int:book_id>/forget')
def forget(book_id):
    identity=require_role('student')
    if request.form.get('confirm')!='yes':
        abort(400)
    book_row(book_id,only_active=False,mutate=True)
    q('DELETE FROM edu_book_shelf WHERE student_id=? AND book_id=?',(identity['id'],book_id))
    db().commit(); flash('你的這本書的收藏及私人閱讀紀錄已刪除。班級繳交不受影響。')
    return redirect(url_for('library.mine'))


@bp.get('/admin')
def admin_books():
    require_role('admin')
    books=q('SELECT * FROM edu_books ORDER BY active DESC,id').fetchall()
    return render_template('library_admin.html', books=books, **media_context())


def opt_num(name, low, high):
    return int_field(name,low,high) if request.form.get(name,'').strip() else None


def book_fields(existing=None):
    title=text_field('title',100)
    author=text_field('author',180,False)
    publisher=text_field('publisher',100,False)
    year=opt_num('pub_year',1500,2100)
    pages=opt_num('pages',1,100000)
    category=request.form.get('category','')
    age=request.form.get('age_group','')
    if category not in CATEGORIES or age not in AGES:
        raise ValueError('請選擇有效的書籍分類及建議年級。')
    summary=text_field('summary',1200,False)
    prompt=text_field('reading_prompt',300,False)
    isbn=request.form.get('isbn','').strip()
    if not re.fullmatch(r'[0-9Xx-]{0,30}',isbn):
        raise ValueError('ISBN 僅限數字、X 及連字號。')
    official=safe_url(request.form.get('official_url','').strip())
    preview=request.form.get('preview_url','').strip()
    if preview:
        if request.form.get('preview_authorized')!='yes':
            raise ValueError('請先確認 PDF 的站內公開展示權限。')
        preview=safe_url(preview,pdf=True)
    asset=existing['asset_key'] if existing else ''
    # Assets refer to the original seeded book only. If its official catalogue
    # URL changes, turn off its supplied QR to avoid mismatched borrowing.
    cover=int(bool(asset in KNOWN_ASSETS and request.form.get('cover_visible')=='yes'))
    qr=int(bool(asset in KNOWN_ASSETS and request.form.get('qr_visible')=='yes' and official==
                f'https://miaolilib.ebook.hyread.com.tw/bookDetail.jsp?id={asset}'))
    return (title,author,publisher,year,pages,category,age,summary,prompt,isbn,official,preview,cover,qr)


@bp.post('/admin/create')
def admin_create():
    identity=require_role('admin')
    write_start()
    # All administrators share the same catalogue creation lock.
    owner = q('SELECT id FROM users WHERE id=?'+lock_suffix(True),(admin_id(),)).fetchone()
    if not owner:
        db().rollback()
        abort(403)
    try:
        fields=book_fields()
        if q('SELECT COUNT(*) AS n FROM edu_books').fetchone()['n']>=300:
            raise ValueError('課程試用館藏上限為 300 本（含下架書籍）。')
    except ValueError as e:
        db().rollback(); flash(str(e)); return redirect(url_for('library.admin_books'))
    row=q("""INSERT INTO edu_books(title,author,publisher,pub_year,pages,category,age_group,summary,
        reading_prompt,isbn,official_url,preview_url,cover_visible,qr_visible) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        RETURNING id""",fields).fetchone()
    q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',(identity['id'],'book_create',f"book:{row['id']}"))
    db().commit(); flash('書籍已新增。')
    return redirect(url_for('library.admin_books'))


@bp.route('/admin/book/<int:book_id>',methods=['GET','POST'])
def admin_edit(book_id):
    identity=require_role('admin')
    book=book_row(book_id,only_active=False,mutate=request.method=='POST')
    if request.method=='POST':
        try:
            fields=book_fields(book)
        except ValueError as e:
            db().rollback(); flash(str(e)); return redirect(url_for('library.admin_edit',book_id=book_id))
        q("""UPDATE edu_books SET title=?,author=?,publisher=?,pub_year=?,pages=?,category=?,age_group=?,
            summary=?,reading_prompt=?,isbn=?,official_url=?,preview_url=?,cover_visible=?,qr_visible=?,
            updated=CURRENT_TIMESTAMP WHERE id=?""",fields+(book_id,))
        q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',(identity['id'],'book_edit',f'book:{book_id}'))
        db().commit(); flash('書籍資料已更新。')
        return redirect(url_for('library.admin_books'))
    return render_template('library_edit.html',book=book,**media_context())


@bp.post('/admin/book/<int:book_id>/state')
def admin_state(book_id):
    identity=require_role('admin')
    book_row(book_id,only_active=False,mutate=True)
    action=request.form.get('action','')
    if action not in ('archive','restore'):
        abort(400)
    q('UPDATE edu_books SET active=?,updated=CURRENT_TIMESTAMP WHERE id=?',
      (0 if action=='archive' else 1,book_id))
    q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',(identity['id'],'book_'+action,f'book:{book_id}'))
    db().commit(); flash('已下架書籍。私人閱讀紀錄及既有任務保留。' if action=='archive' else '書籍已重新上架。')
    return redirect(url_for('library.admin_books'))
