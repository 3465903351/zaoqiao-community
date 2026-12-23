"""Portable SQLite/PostgreSQL access and additive schema migration."""
import sqlite3
import threading
from flask import current_app, g


def db():
    if 'db' not in g:
        url = current_app.config['DATABASE_URL']
        if url:
            import psycopg
            from psycopg.rows import dict_row
            g.db = psycopg.connect(url.replace('postgres://', 'postgresql://', 1),
                                   row_factory=dict_row, connect_timeout=10)
        else:
            g.db = sqlite3.connect(current_app.config['SQLITE_PATH'], timeout=10)
            g.db.row_factory = sqlite3.Row
            g.db.execute('PRAGMA foreign_keys=ON')
    return g.db


def q(sql, args=()):
    return db().execute(
        sql.replace('?', '%s') if current_app.config['DATABASE_URL'] else sql, args
    )


def configure_db(app):
    app.extensions['zaoqiao_schema'] = {'lock': threading.Lock(), 'ready': False}

    @app.teardown_appcontext
    def close(_error):
        connection = g.pop('db', None)
        if connection is not None:
            connection.close()


def ensure_schema():
    """Create only missing tables; no ALTER/DROP of existing data.
    One migration per process, with a transaction-level PostgreSQL lock
    to avoid parallel DDL across workers.
    """
    state = current_app.extensions['zaoqiao_schema']
    if state['ready']:
        return
    with state['lock']:
        if state['ready']:
            return
        pg = bool(current_app.config['DATABASE_URL'])
        pk = 'SERIAL PRIMARY KEY' if pg else 'INTEGER PRIMARY KEY AUTOINCREMENT'
        try:
            if pg:
                q('SELECT pg_advisory_xact_lock(33403100)')
            else:
                q('BEGIN IMMEDIATE')
            q(f'CREATE TABLE IF NOT EXISTS users(id {pk}, name VARCHAR(40) UNIQUE NOT NULL, password TEXT NOT NULL)')
            q('CREATE TABLE IF NOT EXISTS moderation_words(word TEXT PRIMARY KEY)')
            q(f'CREATE TABLE IF NOT EXISTS moderation_log(id {pk}, actor INTEGER, action TEXT NOT NULL, target TEXT NOT NULL, created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
            q('CREATE TABLE IF NOT EXISTS moderation_meta(key TEXT PRIMARY KEY)')
            if not q('SELECT key FROM moderation_meta WHERE key=?', ('seed_v21',)).fetchone():
                for word in ('去死吧', '你是垃圾', '測試違規詞'):
                    q('INSERT INTO moderation_words(word) VALUES(?) ON CONFLICT DO NOTHING', (word,))
                q('INSERT INTO moderation_meta(key) VALUES(?) ON CONFLICT DO NOTHING', ('seed_v21',))

            q(f"""CREATE TABLE IF NOT EXISTS education_accounts (
                id {pk},
                username VARCHAR(32) UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role VARCHAR(10) NOT NULL CHECK (role IN ('student','teacher')),
                status VARCHAR(12) NOT NULL CHECK (status IN ('active','pending','rejected','disabled')),
                auth_version INTEGER NOT NULL DEFAULT 0,
                created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            q("""CREATE TABLE IF NOT EXISTS education_sessions (
                token_hash VARCHAR(64) PRIMARY KEY,
                role VARCHAR(10) NOT NULL CHECK (role IN ('student','teacher','admin')),
                subject_id INTEGER NOT NULL,
                credential_tag VARCHAR(64) NOT NULL,
                expires_at BIGINT NOT NULL
            )""")
            q('CREATE INDEX IF NOT EXISTS education_sessions_subject_idx ON education_sessions(role, subject_id)')
            q('CREATE INDEX IF NOT EXISTS education_sessions_expiry_idx ON education_sessions(expires_at)')
            q("""CREATE TABLE IF NOT EXISTS education_auth_limits (
                throttle_key VARCHAR(64) NOT NULL,
                bucket BIGINT NOT NULL,
                attempts INTEGER NOT NULL,
                PRIMARY KEY (throttle_key, bucket)
            )""")
            q('CREATE INDEX IF NOT EXISTS education_auth_limits_bucket_idx ON education_auth_limits(bucket)')
            q('CREATE INDEX IF NOT EXISTS education_accounts_role_status_idx ON education_accounts(role, status)')
            # V3.8.3: explicit delegated authority, separate from learning roles.
            q("""CREATE TABLE IF NOT EXISTS edu_admin_grants (
                account_id INTEGER PRIMARY KEY REFERENCES education_accounts(id) ON DELETE CASCADE,
                grant_token VARCHAR(64) NOT NULL UNIQUE,
                granted_by INTEGER NOT NULL,
                granted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            # V3.2: classroom data is isolated from the legacy users/forum.
            q(f"""CREATE TABLE IF NOT EXISTS edu_classes (
                id {pk},
                owner_id INTEGER NOT NULL REFERENCES education_accounts(id) ON DELETE CASCADE,
                name VARCHAR(60) NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                invite_code VARCHAR(12) UNIQUE NOT NULL,
                join_open INTEGER NOT NULL DEFAULT 1 CHECK(join_open IN (0,1)),
                archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)),
                created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            q("""CREATE TABLE IF NOT EXISTS edu_members (
                class_id INTEGER NOT NULL REFERENCES edu_classes(id) ON DELETE CASCADE,
                student_id INTEGER NOT NULL REFERENCES education_accounts(id) ON DELETE CASCADE,
                state VARCHAR(10) NOT NULL CHECK(state IN ('active','left','removed')),
                joined TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(class_id,student_id)
            )""")
            q(f"""CREATE TABLE IF NOT EXISTS edu_tasks (
                id {pk},
                class_id INTEGER NOT NULL REFERENCES edu_classes(id) ON DELETE CASCADE,
                title VARCHAR(80) NOT NULL,
                instructions TEXT NOT NULL,
                resource_key VARCHAR(20) NOT NULL DEFAULT '',
                due_on VARCHAR(10),
                flower_value INTEGER NOT NULL CHECK(flower_value BETWEEN 1 AND 5),
                is_open INTEGER NOT NULL DEFAULT 1 CHECK(is_open IN (0,1)),
                created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(class_id,id)
            )""")
            q(f"""CREATE TABLE IF NOT EXISTS edu_submissions (
                id {pk},
                class_id INTEGER NOT NULL,
                task_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                body TEXT NOT NULL,
                status VARCHAR(10) NOT NULL CHECK(status IN ('pending','returned','approved')),
                feedback TEXT NOT NULL DEFAULT '',
                submitted TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reviewed TIMESTAMP,
                UNIQUE(task_id,student_id),
                UNIQUE(class_id,student_id,id),
                FOREIGN KEY(class_id,task_id) REFERENCES edu_tasks(class_id,id) ON DELETE CASCADE,
                FOREIGN KEY(class_id,student_id) REFERENCES edu_members(class_id,student_id) ON DELETE CASCADE
            )""")
            q(f"""CREATE TABLE IF NOT EXISTS edu_flowers (
                id {pk},
                class_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                submission_id INTEGER UNIQUE,
                kind VARCHAR(8) NOT NULL CHECK(kind IN ('task','manual')),
                amount INTEGER NOT NULL CHECK(amount BETWEEN 1 AND 5),
                reason VARCHAR(100) NOT NULL,
                request_key VARCHAR(64) UNIQUE,
                revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1)),
                created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CHECK((kind='task' AND submission_id IS NOT NULL AND request_key IS NULL AND revoked=0)
                    OR (kind='manual' AND submission_id IS NULL AND request_key IS NOT NULL)),
                FOREIGN KEY(class_id,student_id) REFERENCES edu_members(class_id,student_id) ON DELETE CASCADE,
                FOREIGN KEY(class_id,student_id,submission_id) REFERENCES edu_submissions(class_id,student_id,id) ON DELETE CASCADE
            )""")
            q('CREATE INDEX IF NOT EXISTS edu_classes_owner_idx ON edu_classes(owner_id)')
            q('CREATE INDEX IF NOT EXISTS edu_members_student_idx ON edu_members(student_id,state)')
            q('CREATE INDEX IF NOT EXISTS edu_tasks_class_idx ON edu_tasks(class_id)')
            q('CREATE INDEX IF NOT EXISTS edu_submissions_class_idx ON edu_submissions(class_id,status)')
            q('CREATE INDEX IF NOT EXISTS edu_submissions_student_idx ON edu_submissions(student_id)')
            q('CREATE INDEX IF NOT EXISTS edu_flowers_student_idx ON edu_flowers(student_id)')
            q('CREATE INDEX IF NOT EXISTS edu_flowers_class_idx ON edu_flowers(class_id,student_id)')
            # V3.3: additive catalogue and private student reading records.
            q(f"""CREATE TABLE IF NOT EXISTS edu_books (
                id {pk},
                seed_key VARCHAR(20) UNIQUE,
                title VARCHAR(100) NOT NULL,
                author VARCHAR(180) NOT NULL DEFAULT '',
                publisher VARCHAR(100) NOT NULL DEFAULT '',
                pub_year INTEGER,
                pages INTEGER,
                category VARCHAR(30) NOT NULL,
                age_group VARCHAR(30) NOT NULL,
                summary TEXT NOT NULL DEFAULT '',
                reading_prompt TEXT NOT NULL DEFAULT '',
                isbn VARCHAR(30) NOT NULL DEFAULT '',
                official_url TEXT NOT NULL,
                asset_key VARCHAR(20) NOT NULL DEFAULT '',
                cover_visible INTEGER NOT NULL DEFAULT 0 CHECK(cover_visible IN (0,1)),
                qr_visible INTEGER NOT NULL DEFAULT 0 CHECK(qr_visible IN (0,1)),
                preview_url TEXT NOT NULL DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
                created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            q("""CREATE TABLE IF NOT EXISTS edu_book_shelf (
                student_id INTEGER NOT NULL REFERENCES education_accounts(id) ON DELETE CASCADE,
                book_id INTEGER NOT NULL REFERENCES edu_books(id) ON DELETE CASCADE,
                favorite INTEGER NOT NULL DEFAULT 0 CHECK(favorite IN (0,1)),
                reading_state VARCHAR(10) NOT NULL DEFAULT 'unread'
                    CHECK(reading_state IN ('unread','reading','finished')),
                reflection TEXT NOT NULL DEFAULT '',
                updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(student_id,book_id)
            )""")
            q('CREATE INDEX IF NOT EXISTS edu_books_active_category_idx ON edu_books(active,category)')
            # V3.4: private per-dialect vocabulary progress and favorites.
            q("""CREATE TABLE IF NOT EXISTS edu_language_cards (
                student_id INTEGER NOT NULL REFERENCES education_accounts(id) ON DELETE CASCADE,
                term_id VARCHAR(40) NOT NULL,
                dialect VARCHAR(12) NOT NULL CHECK(dialect IN ('sixian','hailu','dapu','raoping','zhaoan','south')),
                favorite INTEGER NOT NULL DEFAULT 0 CHECK(favorite IN (0,1)),
                learning_state VARCHAR(10) NOT NULL DEFAULT 'new' CHECK(learning_state IN ('new','known','review')),
                attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts>=0),
                correct_count INTEGER NOT NULL DEFAULT 0 CHECK(correct_count>=0 AND correct_count<=attempts),
                updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(student_id,term_id,dialect)
            )""")
            # V3.5: personal drafts and immutable submitted work copies.
            q(f"""CREATE TABLE IF NOT EXISTS edu_creative_drafts (
                id {pk},
                student_id INTEGER NOT NULL REFERENCES education_accounts(id) ON DELETE CASCADE,
                title VARCHAR(60) NOT NULL,
                kind VARCHAR(10) NOT NULL CHECK(kind IN ('story','song')),
                topic VARCHAR(12) NOT NULL CHECK(topic IN ('station','tea','charcoal','food','school','free')),
                dialect VARCHAR(12) NOT NULL CHECK(dialect IN ('sixian','hailu','dapu','raoping','zhaoan','south')),
                zh_text VARCHAR(500) NOT NULL DEFAULT '',
                hak_text VARCHAR(700) NOT NULL DEFAULT '',
                notes VARCHAR(120) NOT NULL DEFAULT '',
                created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            q("""CREATE TABLE IF NOT EXISTS edu_creative_submissions (
                submission_id INTEGER PRIMARY KEY REFERENCES edu_submissions(id) ON DELETE CASCADE,
                title VARCHAR(60) NOT NULL,
                kind VARCHAR(10) NOT NULL CHECK(kind IN ('story','song')),
                topic VARCHAR(12) NOT NULL CHECK(topic IN ('station','tea','charcoal','food','school','free')),
                dialect VARCHAR(12) NOT NULL CHECK(dialect IN ('sixian','hailu','dapu','raoping','zhaoan','south')),
                zh_text VARCHAR(500) NOT NULL,
                hak_text VARCHAR(700) NOT NULL,
                notes VARCHAR(120) NOT NULL,
                consent INTEGER NOT NULL DEFAULT 0 CHECK(consent IN (0,1)),
                featured INTEGER NOT NULL DEFAULT 0 CHECK(featured IN (0,1)),
                CHECK(featured=0 OR consent=1)
            )""")
            q('CREATE INDEX IF NOT EXISTS edu_creative_drafts_student_idx ON edu_creative_drafts(student_id)')
            from library_catalog import seed_books
            seed_books(q)
            db().commit()
        except Exception:
            db().rollback()
            raise
        state['ready'] = True


# Kept for the V3.0 test/helper interface; schema creation is now unified.
init_admin_schema = ensure_schema
