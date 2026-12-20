"""Seed metadata from official Miaoli County Library HyRead book-detail pages.
No reading-session URL, credential, full PDF, or copyrighted book text is imported.
Short descriptions and age ranges are editorial recommendations for this project.
"""
CATEGORIES = ('兒童文學', '地方文化', '客語與母語', '食農與生活')
AGES = ('國小低年級', '國小中年級', '國小高年級', '國中', '跨年級共讀')
READING_STATES = {'unread': '尚未開始', 'reading': '閱讀中', 'finished': '已讀完（自行回報）'}
BOOKS = [
    ('468503','起腳花','張旭英、徐熏娸（文）；陳芊芊（圖）',2025,76,'兒童文學','國小中年級',
     '苗栗縣兒童文學創作集的圖文作品，可搭配本土語文課程與親子共讀。','分享你印象最深的一個畫面或想法。', '9786267434840'),
    ('468505','頭份土牛沒有牛','劉怡君（文）；蔡詠宇（圖）',2025,52,'地方文化','國小中年級',
     '透過小學生的好奇心和家人的故事，認識頭份舊地名與地方記憶。','找出一個苗栗舊地名，說說名字的由來。', '9786267434901'),
    ('468508','難忘鄉情','廖惠貞',2025,336,'客語與母語','國中',
     '以頭份田庄的日常人情為背景，透過客家語彙、俗諺與生活故事描寫對家鄉的情感。','找出三個客家詞語或諺語，寫下你理解的意思。', '9786267434895'),
    ('468521','書寫苗栗','郭桂玲',2025,300,'地方文化','國小高年級',
     '結合地方文字敘事與圖畫，探索苗栗的鐵道、城鎮、自然景觀和人文風貌。','挑選一處苗栗景點，說明它與地方生活的關連。', '9786267434857'),
    ('410340','家的香味（三語有聲書）','劉嘉琪（圖文）；凃宥榛（英譯）；彭金蘭（客譯）',2024,62,'食農與生活','國小低年級',
     '藉由家鄉植物紫蘇的故事，陪伴孩子認識環境變化、適應與成長，並連結客語及食農教育。','認識一種家鄉的植物或食物，寫出它與生活的關係。','9786267434406'),
]
def seed_books(q):
    if q("SELECT key FROM moderation_meta WHERE key='seed_v33_books'").fetchone():
        return
    for key,title,author,year,pages,category,age,summary,prompt,isbn in BOOKS:
        url=f'https://miaolilib.ebook.hyread.com.tw/bookDetail.jsp?id={key}'
        q("""INSERT INTO edu_books(seed_key,title,author,publisher,pub_year,pages,category,age_group,
                summary,reading_prompt,isbn,official_url,asset_key,cover_visible,qr_visible)
               VALUES(?,?,?,'苗栗縣政府',?,?,?,?,?,?,?,?,?,1,1)
               ON CONFLICT(seed_key) DO NOTHING""",
          (key,title,author,year,pages,category,age,summary,prompt,isbn,url,key))
    q("INSERT INTO moderation_meta(key) VALUES('seed_v33_books') ON CONFLICT DO NOTHING")
