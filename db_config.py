"""PostgreSQL leaderboard, password hashing with PBKDF2 and safe parameterized SQL."""
import os
import hashlib
import hmac
import secrets


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError('Password must contain at least 8 characters')
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 220_000)
    return f'pbkdf2_sha256$220000${salt.hex()}${derived.hex()}'


def check_password(password: str, stored: str) -> bool:
    try:
        algorithm, count, salt, hashed = stored.split('$')
        if algorithm != 'pbkdf2_sha256':
            return False
        candidate = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), int(count))
        return hmac.compare_digest(candidate, bytes.fromhex(hashed))
    except (ValueError, TypeError):
        return False


class DatabaseManager:
    def __init__(self):
        import psycopg2
        self.psycopg2 = psycopg2
        self.settings = dict(
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', '5433')),
            dbname=os.getenv('DB_NAME', 'maze_game'),
            user=os.getenv('DB_USER', 'maze_user'),
            password=os.getenv('DB_PASSWORD', ''),
            connect_timeout=3,
        )
        self.ensure_schema()

    def connection(self):
        return self.psycopg2.connect(**self.settings)

    def ensure_schema(self):
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute('''CREATE TABLE IF NOT EXISTS users (
                id BIGSERIAL PRIMARY KEY, username VARCHAR(40) UNIQUE NOT NULL,
                password_hash TEXT NOT NULL)''')
            cur.execute('''CREATE TABLE IF NOT EXISTS game_results (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                steps INTEGER NOT NULL CHECK (steps >= 0),
                min_steps INTEGER NOT NULL CHECK (min_steps >= 0),
                walls_added INTEGER NOT NULL CHECK (walls_added >= 0),
                played_at TIMESTAMPTZ NOT NULL DEFAULT NOW())''')

    def register(self, username: str, password: str):
        if not (3 <= len(username.strip()) <= 40) or not username.replace('_', '').isalnum():
            raise ValueError('Username: 3–40 letters, numbers or underscores')
        with self.connection() as conn, conn.cursor() as cur:
            try:
                cur.execute('INSERT INTO users (username, password_hash) VALUES (%s, %s) RETURNING id',
                            (username, hash_password(password)))
                return cur.fetchone()[0]
            except self.psycopg2.errors.UniqueViolation as exc:
                raise ValueError('Username is already taken') from exc

    def login(self, username: str, password: str):
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute('SELECT id, password_hash FROM users WHERE username = %s', (username,))
            row = cur.fetchone()
        return row[0] if row and check_password(password, row[1]) else None

    def save_result(self, user_id, steps, min_steps, walls_added):
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute('''INSERT INTO game_results (user_id, steps, min_steps, walls_added)
                           VALUES (%s, %s, %s, %s)''', (user_id, steps, min_steps, walls_added))

    def leaderboard(self, limit=10):
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute('''SELECT u.username, MIN(r.steps) AS best_steps
                           FROM game_results r JOIN users u ON u.id = r.user_id
                           GROUP BY u.id, u.username ORDER BY best_steps ASC LIMIT %s''', (limit,))
            return cur.fetchall()
