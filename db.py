import  sqlite3
import time


class Database:
    def __init__(self, db_file):
        self.conn = sqlite3.connect(db_file)
        self.cur = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        with self.conn:
            self.cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    referrer_id INTEGER,
                    discount_balance INTEGER NOT NULL DEFAULT 0,
                    free_visit INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL
                )
            """)

            self.cur.execute("""
                CREATE TABLE IF NOT EXISTS visits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'requested',
                    requested_at INTEGER NOT NULL,
                    approved_at INTEGER,
                    approved_by INTEGER,
                    used_discount INTEGER NOT NULL DEFAULT 0,
                    used_free_visit INTEGER NOT NULL DEFAULT 0
                )
            """)

            self.cur.execute("""
                CREATE TABLE IF NOT EXISTS referral_rewards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    referrer_id INTEGER NOT NULL,
                    referred_id INTEGER NOT NULL,
                    type TEXT NOT NULL,
                    amount INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL,
                    UNIQUE(referrer_id, referred_id, type)
                )
            """)

    def user_exists(self, user_id):
        with self.conn:
            result = self.cur.execute(
                "SELECT 1 FROM users WHERE user_id = ?",
                (user_id,)
            ).fetchone()
            return result is not None

    def add_user(self, user_id, referrer_id=None):
        with self.conn:
            if referrer_id is not None:
                self.cur.execute(
                    "INSERT INTO users (user_id, referrer_id, created_at) VALUES (?, ?, ?)",
                    (user_id, referrer_id, int(time.time())))
            else:
                self.cur.execute(
                     "INSERT INTO users (user_id, created_at) VALUES (?, ?)",
                    (user_id, int(time.time()))
                )

    def get_user(self, user_id):
        with self.conn:
            return  self.cur.execute(
                "SELECT user_id, referrer_id, discount_balance, free_visit FROM users WHERE user_id = ?",
                (user_id,)
            ).fetchone()

    def get_referrer_id(self, user_id):
        with self.conn:
            result = self.cur.execute(
                "SELECT referrer_id FROM users WHERE user_id = ?",
                (user_id,)
            ).fetchone()
            return result[0] if result else None

    def get_discount_balance(self, user_id):
        with self.conn:
            result = self.cur.execute(
                "SELECT discount_balance FROM users WHERE user_id = ?",
            (user_id,)
            ).fetchone()
            return result[0] if result else 0

    def has_free_visit(self, user_id):
        with self.conn:
            result = self.cur.execute(
                "SELECT free_visit FROM users WHERE user_id = ?",
                (user_id,)
            ).fetchone()
            return bool(result and result[0] == 1)

    def add_discount(self, user_id, amount):
        with self.conn:
            self.cur.execute(
                "UPDATE users SET discount_balance = discount_balance + ? WHERE user_id = ?",
                (amount, user_id)
            )

    def spend_discount(self, user_id, amount):
        with self.conn:
            self.cur.execute(
                "UPDATE users SET discount_balance = MAX(discount_balance - ?, 0) WHERE user_id = ?",
                (amount, user_id,)
            )

    def grant_free_visit(self, user_id):
        with self.conn:
            self.cur.execute(
                "UPDATE users SET free_visit = 1 WHERE user_id = ?",
                (user_id,)
            )

    def spend_free_visit(self, user_id):
        with self.conn:
            self.cur.execute(
                "UPDATE users SET free_visit = 0 WHERE user_id = ?",
                (user_id,)
            )


    #
    def count_referrers(self, user_id):
        with self.conn:
            return self.cur.execute(
                "SELECT COUNT(user_id) as count FROM users WHERE referrer_id = ?",
                (user_id,)
            ).fetchone()[0]

    def count_registered_referrals(self, user_id):
        with self.conn:
            result = self.cur.execute(
                "SELECT COUNT(*) FROM users WHERE referrer_id = ?",
                (user_id,)
            ).fetchone()
            return result[0]

    def count_confirmed_referrals(self, user_id):
        with self.conn:
            result = self.cur.execute("""
                SELECT COUNT(DISTINCT v.user_id)
                FROM visits v
                JOIN users u ON u.user_id = v.user_id
                WHERE u.referrer_id = ?
                  AND v.status = 'approved'
            """, (user_id,)).fetchone()
            return result[0]

    def has_active_visit_request(self, user_id):
        with self.conn:
            result = self.cur.execute(
                "SELECT 1 FROM visits WHERE user_id = ? AND status = 'requested'",
                (user_id,)
            ).fetchone()
            return result is not None

    def create_visit_request(self, user_id):
        with self.conn:
            self.cur.execute(
                "INSERT INTO visits (user_id, status, requested_at) VALUES (?, 'requested', ?)",
                (user_id, int(time.time()))
            )

    def get_last_requested_visit_id(self, user_id):
        with self.conn:
            result = self.cur.execute("""
                SELECT id
                FROM visits
                WHERE user_id = ? AND status = 'requested'
                ORDER BY id DESC
                LIMIT 1
            """, (user_id,)).fetchone()
            return result[0] if result else None

    def get_visit(self, visit_id):
        with self.conn:
            return self.cur.execute("""
                SELECT id, user_id, status, requested_at, approved_at, approved_by,
                       used_discount, used_free_visit
                FROM visits
                WHERE id = ?
            """, (visit_id,)).fetchone()

    def approve_visit(self, visit_id, admin_id):
        with self.conn:
            self.cur.execute("""
                UPDATE visits
                SET status = 'approved',
                    approved_at = ?,
                    approved_by = ?
                WHERE id = ? AND status = 'requested'
            """, (int(time.time()), admin_id, visit_id))

    def reject_visit(self, visit_id, admin_id):
        with self.conn:
            self.cur.execute("""
                UPDATE visits
                SET status = 'rejected',
                    approved_at = ?,
                    approved_by = ?
                WHERE id = ? AND status = 'requested'
            """, (int(time.time()), admin_id, visit_id))

    def reward_exists(self, referrer_id, referred_id, reward_type):
        with self.conn:
            result = self.cur.execute("""
                SELECT 1
                FROM referral_rewards
                WHERE referrer_id = ? AND referred_id = ? AND type = ?
            """, (referrer_id, referred_id, reward_type)).fetchone()
            return result is not None

    def add_reward(self, referrer_id, referred_id, reward_type, amount):
        with self.conn:
            self.cur.execute("""
                INSERT INTO referral_rewards (referrer_id, referred_id, type, amount, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (referrer_id, referred_id, reward_type, amount, int(time.time())))