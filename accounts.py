"""Separate education accounts, protected legacy owner and delegated administrator authentication."""
import hashlib
import hmac
import re
import secrets
import time
from flask import current_app, g, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from database import db, q, ensure_schema

ROLE_LABELS = {'student': '學生', 'teacher': '教師', 'admin': '管理員'}
STATUS_LABELS = {'active': '啟用', 'pending': '待審核', 'rejected': '未通過', 'disabled': '停用'}
USERNAME = re.compile(r'[a-z][a-z0-9_]{3,31}\Z')
RESERVED = {'admin', 'administrator', 'root', 'system', 'moderator', '管理員'}
SESSION_SECONDS = 8 * 60 * 60
DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(24))


def normalize_username(value):
    return value.strip().lower()


def valid_username(value):
    return bool(USERNAME.fullmatch(value) and value not in RESERVED)


def valid_password(password):
    return 12 <= len(password) <= 128 and bool(password.strip())


def verify_password(stored_hash, password):
    """Unknown accounts execute a dummy hash check; reject malformed/long inputs."""
    if not (1 <= len(password) <= 128):
        return False
    try:
        result = check_password_hash(stored_hash or DUMMY_HASH, password)
    except (TypeError, ValueError):
        return False
    return bool(stored_hash and result)


def tag(value):
    key = current_app.config['SECRET_KEY']
    if isinstance(key, str):
        key = key.encode('utf-8')
    return hmac.new(key, value.encode('utf-8'), hashlib.sha256).hexdigest()


def hash_token(token):
    return hashlib.sha256(token.encode('ascii')).hexdigest()


def admin_id():
    value = str(current_app.config.get('ADMIN_USER_ID') or '')
    if value.isascii() and value.isdigit() and len(value) <= 9 and int(value) > 0:
        return int(value)
    return None


def active_admin_account(account_id):
    """A grant never changes the original education role. Only active accounts qualify."""
    return q("""SELECT e.id,e.username,e.password_hash,e.auth_version,e.role,g.grant_token
                FROM education_accounts e JOIN edu_admin_grants g ON g.account_id=e.id
                WHERE e.id=? AND e.status='active'""", (account_id,)).fetchone()


def admin_education_material(row):
    return 'delegated:' + education_material(row) + ':' + row['grant_token']


def is_super_admin():
    identity = load_user()
    return bool(identity and identity['role'] == 'admin' and identity.get('admin_level') == 'super')


def lock_education_account(account_id):
    """Serialize permission changes with account status changes and deletion."""
    if not current_app.config['DATABASE_URL'] and not db().in_transaction:
        q('BEGIN IMMEDIATE')
    suffix = ' FOR UPDATE' if current_app.config['DATABASE_URL'] else ''
    return q('SELECT id,username,role,status FROM education_accounts WHERE id=?' + suffix,
             (account_id,)).fetchone()


def has_admin_grant(account_id):
    return q('SELECT account_id FROM edu_admin_grants WHERE account_id=?', (account_id,)).fetchone() is not None


def change_admin_grant(account_id, username, action, actor_id):
    """Caller must have reauthenticated the configured legacy owner."""
    if not is_super_admin() or actor_id != admin_id():
        raise PermissionError('Only the configured owner can manage grants.')
    row = lock_education_account(account_id)
    if not row or row['username'] != username:
        db().rollback()
        return False
    if action == 'grant_admin':
        if row['status'] != 'active':
            db().rollback()
            return False
        changed = q("""INSERT INTO edu_admin_grants(account_id,grant_token,granted_by)
                       VALUES(?,?,?) ON CONFLICT(account_id) DO NOTHING RETURNING account_id""",
                    (account_id, secrets.token_hex(32), actor_id)).fetchone()
    elif action == 'revoke_admin':
        changed = q('DELETE FROM edu_admin_grants WHERE account_id=? RETURNING account_id',
                    (account_id,)).fetchone()
    else:
        db().rollback()
        return False
    if not changed:
        db().rollback()
        return False
    # Negative IDs are reserved for delegated admin sessions/audit actors.
    # The positive education ID and positive legacy admin ID may overlap.
    revoke_subject('admin', -account_id)
    q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',
      (actor_id, action, f"education#{account_id}:{username}"))
    db().commit()
    return True


def load_user():
    """On every authenticated request, verify role and status against the DB."""
    if 'identity' in g:
        return g.identity
    g.identity = None
    token = session.get('auth_token')
    if not isinstance(token, str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}', token):
        return None
    ensure_schema()
    row = q('SELECT role,subject_id,credential_tag,expires_at FROM education_sessions WHERE token_hash=?',
            (hash_token(token),)).fetchone()
    if row and row['expires_at'] > int(time.time()):
        role, subject = row['role'], row['subject_id']
        if role == 'admin' and subject == admin_id():
            user = q('SELECT id,name,password FROM users WHERE id=?', (subject,)).fetchone()
            if user and secrets.compare_digest(row['credential_tag'], tag('admin:' + user['password'])):
                g.identity = {'id': user['id'], 'username': user['name'], 'role': 'admin',
                              'admin_level': 'super'}
        elif role == 'admin' and subject < 0:
            user = active_admin_account(-subject)
            if user and secrets.compare_digest(row['credential_tag'], tag('admin:' + admin_education_material(user))):
                g.identity = {'id': subject, 'account_id': user['id'], 'username': user['username'],
                              'role': 'admin', 'admin_level': 'delegated'}
        elif role in ('student', 'teacher'):
            user = q('SELECT id,username,password_hash,role,status,auth_version FROM education_accounts WHERE id=?',
                     (subject,)).fetchone()
            if (user and user['role'] == role and user['status'] == 'active'
                    and secrets.compare_digest(row['credential_tag'], tag(role + ':' + education_material(user)))):
                g.identity = {'id': user['id'], 'username': user['username'], 'role': role}
    if not g.identity:
        session.pop('auth_token', None)
    return g.identity


def is_admin():
    user = load_user()
    return bool(user and user['role'] == 'admin')


def education_material(row):
    return row['password_hash'] + ':' + str(row['auth_version'])


def start_session(role, subject_id, credential_material):
    ensure_schema()
    previous = session.get('auth_token')
    if isinstance(previous, str) and re.fullmatch(r'[A-Za-z0-9_-]{43}', previous):
        q('DELETE FROM education_sessions WHERE token_hash=?', (hash_token(previous),))
    now = int(time.time())
    q('DELETE FROM education_sessions WHERE expires_at<=?', (now,))
    token = secrets.token_urlsafe(32)
    q('INSERT INTO education_sessions(token_hash,role,subject_id,credential_tag,expires_at) VALUES(?,?,?,?,?)',
      (hash_token(token), role, subject_id, tag(role + ':' + credential_material), now + SESSION_SECONDS))
    db().commit()
    session.clear()
    session.permanent = True
    session.update(auth_token=token, csrf=secrets.token_hex(32))
    g.pop('identity', None)


def end_session():
    token = session.get('auth_token')
    if isinstance(token, str) and re.fullmatch(r'[A-Za-z0-9_-]{43}', token):
        ensure_schema()
        q('DELETE FROM education_sessions WHERE token_hash=?', (hash_token(token),))
        db().commit()
    session.clear()
    g.pop('identity', None)


def revoke_subject(role, subject_id):
    q('DELETE FROM education_sessions WHERE role=? AND subject_id=?', (role, subject_id))


def consume_limit(scope, identifier=''):
    """Persistent fixed-window limits, no raw IP or username in throttle table.
    Do not trust client-provided X-Forwarded-For. Behind a shared proxy the
    network-wide cap may be shared; it is deliberately higher than account caps.
    """
    ensure_schema()
    now = int(time.time())
    bucket = now // 600
    network = request.remote_addr or 'unknown'
    keys = [(tag(scope + ':network:' + network), 120 if scope != 'register' else 80)]
    if identifier:
        keys.append((tag(scope + ':pair:' + network + ':' + identifier), 8))
        keys.append((tag(scope + ':account:' + identifier), 24))
    allowed = True
    for key, limit in keys:
        row = q("""INSERT INTO education_auth_limits(throttle_key,bucket,attempts)
                 VALUES(?,?,1)
                 ON CONFLICT(throttle_key,bucket) DO UPDATE SET attempts=education_auth_limits.attempts+1
                 RETURNING attempts""", (key, bucket)).fetchone()
        if row['attempts'] > limit:
            allowed = False
            break
    q('DELETE FROM education_auth_limits WHERE bucket<?', (bucket - 1,))
    db().commit()
    return allowed, max(1, (bucket+1)*600-now)


def create_account(role, username, password):
    if role not in ('student', 'teacher'):
        raise ValueError('Unknown education role')
    status = 'active' if role == 'student' else 'pending'
    result = q("""INSERT INTO education_accounts(username,password_hash,role,status)
                  VALUES(?,?,?,?) ON CONFLICT(username) DO NOTHING RETURNING id""",
               (username, generate_password_hash(password), role, status)).fetchone()
    db().commit()
    return result


def change_status(account_id, action, actor_id):
    """Atomic compare-and-update; only explicitly allowed transitions."""
    transitions = {
        'approve': (('pending', 'rejected'), 'active', 'teacher'),
        'reject': (('pending',), 'rejected', 'teacher'),
        'disable': (('active',), 'disabled', None),
        'enable': (('disabled',), 'active', None),
    }
    if action not in transitions:
        return False
    # Revoke management rights explicitly before changing a granted account.
    if not lock_education_account(account_id) or has_admin_grant(account_id):
        db().rollback()
        return False
    old_statuses, new_status, required_role = transitions[action]
    placeholders = ','.join('?' for _ in old_statuses)
    sql = ('UPDATE education_accounts SET status=?,auth_version=auth_version+1,updated=CURRENT_TIMESTAMP '
           f'WHERE id=? AND status IN ({placeholders})')
    args = (new_status, account_id, *old_statuses)
    if required_role:
        sql += ' AND role=?'
        args += (required_role,)
    row = q(sql + ' RETURNING role', args).fetchone()
    if not row:
        db().rollback()
        return False
    revoke_subject(row['role'], account_id)
    q('INSERT INTO moderation_log(actor,action,target) VALUES(?,?,?)',
      (actor_id, 'account_' + action, f"{row['role']}#{account_id}"))
    db().commit()
    return True
