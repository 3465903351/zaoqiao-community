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
            db().commit()
        except Exception:
            db().rollback()
            raise
        state['ready'] = True


# Kept for the V3.0 test/helper interface; schema creation is now unified.
init_admin_schema = ensure_schema
