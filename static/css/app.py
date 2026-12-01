import csv
import io
import json
import os
import sqlite3
import uuid
from datetime import date, datetime, timedelta
from functools import wraps
from urllib.parse import urlsplit

from flask import (
    Flask,
    Response,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "local-dashboard-change-this-before-deploying"
)
app.config["DATABASE"] = os.path.join(app.root_path, "instance", "dashboard.db")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
ALLOWED_IMAGE_TYPES = {
    "image/jpeg": {"jpg", "jpeg"},
    "image/png": {"png"},
    "image/gif": {"gif"},
    "image/webp": {"webp"},
}
ALLOWED_VIDEO_TYPES = {
    "video/mp4": {"mp4"},
    "video/webm": {"webm"},
}
CALL_SIGNAL_KINDS = {"offer", "answer", "ice", "end", "reject"}

PLATFORMS = ("Instagram", "Facebook", "LinkedIn", "X", "TikTok", "YouTube")
POST_STATUSES = ("Published", "Scheduled", "Draft")
DEMO_POSTS = (
    ("A week of small wins ✨", "Instagram", "Published", 1240, 86, 42, 6),
    ("What we learned building in public", "LinkedIn", "Published", 876, 104, 57, 3),
    ("Behind the scenes of our new launch", "Facebook", "Published", 692, 72, 31, 1),
    ("A fresh idea for your next campaign", "X", "Draft", 0, 0, 0, 0),
    ("Creator toolkit: five ideas to try", "TikTok", "Scheduled", 0, 0, 0, -1),
)
DEMO_CREATORS = (
    (
        "maya.creates",
        "Maya Chen",
        "maya@example.test",
        "Designing little moments of joy. Creative director & weekend photographer.",
        "photo",
        "A slow morning, a good book, and nowhere else to be.",
        "https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=1000&q=85",
    ),
    (
        "leo.outdoors",
        "Leo Rivera",
        "leo@example.test",
        "Outside whenever I can be. Trails, tiny cafes, and the long way home.",
        "reel",
        "A quiet trail is always worth the early alarm.",
        "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4",
    ),
    (
        "nia.eats",
        "Nia Patel",
        "nia@example.test",
        "Home cook, recipe tinkerer, and enthusiastic taste tester.",
        "photo",
        "Sunday table: something fresh, something warm, everybody welcome.",
        "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=1000&q=85",
    ),
    (
        "theo.makes",
        "Theo Brooks",
        "theo@example.test",
        "Making useful things by hand and sharing the messy middle.",
        "reel",
        "A tiny look at what I have been making this week.",
        "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4",
    ),
    (
        "ava.onfilm",
        "Ava Morgan",
        "ava@example.test",
        "Collecting colors, corners, and little everyday stories.",
        "photo",
        "Late afternoon light makes the ordinary feel new.",
        "https://images.unsplash.com/photo-1470252649378-9c29740c9fa8?auto=format&fit=crop&w=1000&q=85",
    ),
)
DEMO_AVATARS = (
    "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=128&h=128&q=80",
    "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=128&h=128&q=80",
    "https://images.unsplash.com/photo-1531123897727-8f129e1688ce?auto=format&fit=crop&w=128&h=128&q=80",
    "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=128&h=128&q=80",
    "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?auto=format&fit=crop&w=128&h=128&q=80",
)
DEMO_PHOTOS = (
    "https://images.unsplash.com/photo-1470252649378-9c29740c9fa8?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1501785888041-af3ef285b470?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1470770841072-f978cf4d019e?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1490750967868-88aa4486c946?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1490730141103-6cac27aaab94?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1472214103451-9374bd1c798e?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1518837695005-2083093ee35b?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1517841905240-472988babdf9?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1490645935967-10de6ba17061?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1513364776144-60967b0f800f?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1494438639946-1ebd1d20bf85?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1500534623283-312aade485b7?auto=format&fit=crop&w=1000&q=85",
    "https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=1000&q=85",
)
DEMO_VIDEOS = (
    "https://media.w3.org/2010/05/sintel/trailer.mp4",
    "https://media.w3.org/2010/05/bunny/trailer.mp4",
)
DEMO_CAPTIONS = (
    "A little reminder to slow down and notice the good stuff.",
    "Saving this moment for a day that needs a little color.",
    "A new perspective can turn an ordinary day into a story.",
    "Made time for the things that make me feel most like me.",
    "A few favorite details from the week. What caught your eye?",
    "Fresh inspiration, shared with the people who get it.",
    "Collecting small moments and keeping the best ones close.",
    "Taking the scenic route, as usual. Where should I go next?",
    "A little progress is still progress. Keep making things.",
    "Good light, good company, and nowhere else to be.",
)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    database = g.pop("db", None)
    if database is not None:
        database.close()


def init_db():
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    database = get_db()
    database.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            platform TEXT NOT NULL,
            status TEXT NOT NULL,
            likes INTEGER NOT NULL DEFAULT 0,
            comments INTEGER NOT NULL DEFAULT 0,
            shares INTEGER NOT NULL DEFAULT 0,
            published_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS follows (
            follower_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            followed_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            PRIMARY KEY (follower_id, followed_id),
            CHECK (follower_id != followed_id)
        );
        CREATE TABLE IF NOT EXISTS post_likes (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            PRIMARY KEY (user_id, post_id)
        );
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS app_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL,
            read_at TEXT,
            CHECK (sender_id != recipient_id)
        );
        CREATE INDEX IF NOT EXISTS messages_pair_idx
            ON messages(sender_id, recipient_id, id);
        CREATE TABLE IF NOT EXISTS call_signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT NOT NULL,
            sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL,
            payload TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS call_signals_pair_idx
            ON call_signals(recipient_id, sender_id, id);
        CREATE TABLE IF NOT EXISTS saved_posts (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            PRIMARY KEY (user_id, post_id)
        );
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            actor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL,
            post_id INTEGER REFERENCES posts(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            read_at TEXT
        );
        CREATE INDEX IF NOT EXISTS notifications_inbox_idx
            ON notifications(recipient_id, read_at, id DESC);
        CREATE TABLE IF NOT EXISTS stories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            caption TEXT NOT NULL DEFAULT '',
            media_type TEXT NOT NULL DEFAULT 'text',
            media_url TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            CHECK (media_type IN ('text', 'photo'))
        );
        CREATE INDEX IF NOT EXISTS stories_expiry_idx
            ON stories(expires_at, user_id, id DESC);
        CREATE TABLE IF NOT EXISTS story_views (
            story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
            viewer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            viewed_at TEXT NOT NULL,
            PRIMARY KEY (story_id, viewer_id)
        );
        """
    )
    for table, columns in {
        "users": (
            ("bio", "TEXT NOT NULL DEFAULT ''"),
            ("avatar_url", "TEXT NOT NULL DEFAULT ''"),
        ),
        "posts": (
            ("caption", "TEXT NOT NULL DEFAULT ''"),
            ("media_type", "TEXT NOT NULL DEFAULT 'text'"),
            ("media_url", "TEXT NOT NULL DEFAULT ''"),
        ),
    }.items():
        existing = {
            row["name"] for row in database.execute(f"PRAGMA table_info({table})")
        }
        for column, definition in columns:
            if column not in existing:
                database.execute(
                    f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
                )
    admin = database.execute(
        "SELECT id FROM users WHERE username = ?", ("admin",)
    ).fetchone()
    if admin is None:
        cursor = database.execute(
            """INSERT INTO users (username, name, email, password_hash, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                "admin",
                "Administrator",
                "admin@gmail.com",
                generate_password_hash("admin123"),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        admin_id = cursor.lastrowid
        today = date.today()
        for title, platform, status, likes, comments, shares, days_ago in DEMO_POSTS:
            published_at = (today - timedelta(days=days_ago)).isoformat()
            database.execute(
                """INSERT INTO posts
                   (user_id, title, platform, status, likes, comments, shares, published_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    admin_id,
                    title,
                    platform,
                    status,
                    likes,
                    comments,
                    shares,
                    published_at,
                ),
            )
    for index, creator in enumerate(DEMO_CREATORS):
        username, name, email, bio, media_type, caption, media_url = creator
        database.execute(
            """INSERT OR IGNORE INTO users
               (username, name, email, password_hash, created_at, bio, avatar_url)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                username,
                name,
                email,
                generate_password_hash(os.urandom(24).hex()),
                datetime.now().isoformat(timespec="seconds"),
                bio,
                DEMO_AVATARS[index],
            ),
        )
        creator_user = database.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()
        if creator_user:
            post_count = database.execute(
                "SELECT COUNT(*) AS count FROM posts WHERE user_id = ?",
                (creator_user["id"],),
            ).fetchone()["count"]
            if not post_count:
                database.execute(
                    """INSERT INTO posts
                       (user_id, title, caption, platform, status, likes, comments,
                        shares, published_at, media_type, media_url)
                       VALUES (?, ?, ?, ?, 'Published', ?, ?, ?, ?, ?, ?)""",
                    (
                        creator_user["id"],
                        caption[:80],
                        caption,
                        "Instagram",
                        124 + index * 47,
                        13 + index * 8,
                        5 + index * 3,
                        (date.today() - timedelta(days=index)).isoformat(),
                        media_type,
                        media_url,
                    ),
                )
    admin_id = database.execute(
        "SELECT id FROM users WHERE username = 'admin'"
    ).fetchone()["id"]
    creators = database.execute(
        "SELECT id FROM users WHERE username IN (?, ?, ?, ?, ?)",
        tuple(creator[0] for creator in DEMO_CREATORS),
    ).fetchall()
    creator_ids = [creator["id"] for creator in creators]
    feed_seed = database.execute(
        "SELECT 1 FROM app_meta WHERE key = 'community-feed-100-v1'"
    ).fetchone()
    if not feed_seed and creator_ids:
        published_count = database.execute(
            "SELECT COUNT(*) AS count FROM posts WHERE status = 'Published'"
        ).fetchone()["count"]
        missing_posts = max(0, 100 - published_count)
        today = date.today()
        for index in range(missing_posts):
            is_video = index % 5 == 0
            topic = index + 1
            caption = DEMO_CAPTIONS[index % len(DEMO_CAPTIONS)]
            media_type = "reel" if is_video else "photo"
            media_url = (
                DEMO_VIDEOS[(index // 5) % len(DEMO_VIDEOS)]
                if is_video
                else DEMO_PHOTOS[index % len(DEMO_PHOTOS)]
            )
            database.execute(
                """INSERT INTO posts
                   (user_id, title, caption, platform, status, likes, comments,
                    shares, published_at, media_type, media_url)
                   VALUES (?, ?, ?, ?, 'Published', ?, ?, ?, ?, ?, ?)""",
                (
                    creator_ids[index % len(creator_ids)],
                    f"Community moment #{topic:03d}",
                    caption,
                    PLATFORMS[index % len(PLATFORMS)],
                    35 + (index * 37) % 1800,
                    4 + (index * 11) % 90,
                    2 + (index * 7) % 45,
                    (today - timedelta(days=index // 2)).isoformat(),
                    media_type,
                    media_url,
                ),
            )
        database.execute(
            "INSERT INTO app_meta (key, value) VALUES ('community-feed-100-v1', '1')"
        )
    for index, creator in enumerate(creators):
        sample_post = database.execute(
            "SELECT id FROM posts WHERE user_id = ? ORDER BY id LIMIT 1",
            (creator["id"],),
        ).fetchone()
        if sample_post:
            database.execute(
                """INSERT OR IGNORE INTO post_likes (user_id, post_id, created_at)
                   VALUES (?, ?, ?)""",
                (admin_id, sample_post["id"], datetime.now().isoformat(timespec="seconds")),
            )
            has_comment = database.execute(
                "SELECT 1 FROM comments WHERE post_id = ?", (sample_post["id"],)
            ).fetchone()
            if not has_comment:
                database.execute(
                    """INSERT INTO comments (user_id, post_id, body, created_at)
                       VALUES (?, ?, ?, ?)""",
                    (
                        admin_id,
                        sample_post["id"],
                        "This is lovely. Thanks for sharing!",
                        datetime.now().isoformat(timespec="seconds"),
                    ),
                )
        if len(creator_ids) > 1:
            next_creator = creator_ids[(index + 1) % len(creator_ids)]
            database.execute(
                """INSERT OR IGNORE INTO follows (follower_id, followed_id, created_at)
                   VALUES (?, ?, ?)""",
                (creator["id"], next_creator, datetime.now().isoformat(timespec="seconds")),
            )
    if creator_ids:
        admin_post = database.execute(
            "SELECT id FROM posts WHERE user_id = ? ORDER BY id LIMIT 1",
            (admin_id,),
        ).fetchone()
        if admin_post and not database.execute(
            "SELECT 1 FROM comments WHERE post_id = ?", (admin_post["id"],)
        ).fetchone():
            database.execute(
                """INSERT INTO comments (user_id, post_id, body, created_at)
                   VALUES (?, ?, ?, ?)""",
                (
                    creator_ids[0],
                    admin_post["id"],
                    "Love this idea!",
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
    seeded_follow_migration = database.execute(
        "SELECT 1 FROM app_meta WHERE key = 'community-follow-recommendations'"
    ).fetchone()
    if not seeded_follow_migration:
        database.executemany(
            "DELETE FROM follows WHERE follower_id = ? AND followed_id = ?",
            ((admin_id, creator_id) for creator_id in creator_ids),
        )
        database.execute(
            "INSERT INTO app_meta (key, value) VALUES ('community-follow-recommendations', '1')"
        )
    database.execute(
        """UPDATE posts SET media_type = 'photo',
                  media_url = CASE
                    WHEN title LIKE 'Python Tutorial%' THEN ?
                    WHEN title LIKE 'Flask Dashboard%' THEN ?
                    WHEN title LIKE 'Data Analytics%' THEN ?
                    ELSE media_url
                  END
           WHERE user_id = ? AND media_url = ''""",
        (
            DEMO_CREATORS[0][6],
            DEMO_CREATORS[2][6],
            DEMO_CREATORS[4][6],
            admin_id,
        ),
    )
    database.commit()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(**kwargs)

    return wrapped_view


def get_user():
    return get_db().execute(
        """SELECT id, username, name, email, created_at, bio, avatar_url
           FROM users WHERE id = ?""",
        (session["user_id"],),
    ).fetchone()


def get_posts(user_id, search="", platform=""):
    query = "SELECT * FROM posts WHERE user_id = ?"
    parameters = [user_id]
    if search:
        query += " AND (title LIKE ? OR platform LIKE ?)"
        parameters.extend((f"%{search}%", f"%{search}%"))
    if platform in PLATFORMS:
        query += " AND platform = ?"
        parameters.append(platform)
    query += " ORDER BY published_at DESC, id DESC"
    return get_db().execute(query, parameters).fetchall()


def get_stats(user_id):
    stats = get_db().execute(
        """SELECT COUNT(*) AS posts,
                  COALESCE(SUM(likes), 0) AS likes,
                  COALESCE(SUM(comments), 0) AS comments,
                  COALESCE(SUM(shares), 0) AS shares,
                  COALESCE(SUM(CASE WHEN status = 'Scheduled' THEN 1 ELSE 0 END), 0)
                      AS scheduled
           FROM posts WHERE user_id = ?""",
        (user_id,),
    ).fetchone()
    return {
        "followers": get_db().execute(
            "SELECT COUNT(*) AS count FROM follows WHERE followed_id = ?",
            (user_id,),
        ).fetchone()["count"],
        "following": get_db().execute(
            "SELECT COUNT(*) AS count FROM follows WHERE follower_id = ?",
            (user_id,),
        ).fetchone()["count"],
        "posts": stats["posts"],
        "likes": stats["likes"],
        "comments": stats["comments"],
        "shares": stats["shares"],
        "scheduled": stats["scheduled"],
        "engagement": (
            f"{(stats['likes'] + stats['comments'] + stats['shares']) / stats['posts']:.1f}"
            if stats["posts"]
            else "0.0"
        ),
    }


def get_social_posts(
    user_id, following_only=False, reels_only=False, search="", saved_only=False
):
    clauses = ["p.status = 'Published'"]
    parameters = []
    if following_only:
        clauses.append("(p.user_id = ? OR EXISTS (SELECT 1 FROM follows f WHERE f.follower_id = ? AND f.followed_id = p.user_id))")
        parameters.extend((user_id, user_id))
    if reels_only:
        clauses.append("p.media_type = 'reel'")
    if saved_only:
        clauses.append(
            "EXISTS (SELECT 1 FROM saved_posts saved_filter "
            "WHERE saved_filter.post_id = p.id AND saved_filter.user_id = ?)"
        )
        parameters.append(user_id)
    if search:
        clauses.append("(p.title LIKE ? OR p.caption LIKE ? OR u.username LIKE ? OR u.name LIKE ?)")
        search_pattern = f"%{search}%"
        parameters.extend((search_pattern,) * 4)
    rows = get_db().execute(
        f"""SELECT p.*, u.username, u.name AS author_name, u.avatar_url,
                   (SELECT COUNT(*) FROM post_likes pl WHERE pl.post_id = p.id) AS like_count,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count,
                   EXISTS (SELECT 1 FROM post_likes mine
                           WHERE mine.post_id = p.id AND mine.user_id = ?) AS liked,
                   EXISTS (SELECT 1 FROM saved_posts saved
                           WHERE saved.post_id = p.id AND saved.user_id = ?) AS saved
            FROM posts p JOIN users u ON u.id = p.user_id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.published_at DESC, p.id DESC""",
        [user_id, user_id, *parameters],
    ).fetchall()
    return rows


def get_people(current_user_id, search=""):
    query = """SELECT u.id, u.username, u.name, u.bio, u.avatar_url,
                      (SELECT COUNT(*) FROM follows f WHERE f.followed_id = u.id)
                          AS follower_count,
                      EXISTS (SELECT 1 FROM follows mine
                              WHERE mine.follower_id = ? AND mine.followed_id = u.id)
                          AS following
               FROM users u WHERE u.id != ?"""
    parameters = [current_user_id, current_user_id]
    if search:
        query += " AND (u.username LIKE ? OR u.name LIKE ? OR u.bio LIKE ?)"
        pattern = f"%{search}%"
        parameters.extend((pattern, pattern, pattern))
    query += " ORDER BY following DESC, follower_count DESC, u.name COLLATE NOCASE"
    return get_db().execute(query, parameters).fetchall()


def get_comments(post_id):
    return get_db().execute(
        """SELECT c.*, u.username, u.name AS author_name, u.avatar_url
           FROM comments c JOIN users u ON u.id = c.user_id
           WHERE c.post_id = ? ORDER BY c.id DESC LIMIT 3""",
        (post_id,),
    ).fetchall()


def attach_comment_previews(posts):
    results = []
    for row in posts:
        post = dict(row)
        post["comments_preview"] = get_comments(post["id"])
        results.append(post)
    return results


def create_notification(recipient_id, actor_id, kind, post_id=None):
    if recipient_id == actor_id:
        return
    get_db().execute(
        """INSERT INTO notifications
           (recipient_id, actor_id, kind, post_id, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (
            recipient_id,
            actor_id,
            kind,
            post_id,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )


def get_notification_count(user_id):
    return get_db().execute(
        "SELECT COUNT(*) AS count FROM notifications WHERE recipient_id = ? AND read_at IS NULL",
        (user_id,),
    ).fetchone()["count"]


def get_active_stories(user_id):
    now = datetime.now().isoformat(timespec="seconds")
    return get_db().execute(
        """SELECT s.id, s.user_id, s.caption, s.media_type, s.media_url,
                  s.created_at, u.username, u.name, u.avatar_url,
                  (SELECT COUNT(*) FROM story_views v WHERE v.story_id = s.id)
                      AS view_count
           FROM stories s JOIN users u ON u.id = s.user_id
           WHERE s.expires_at > ?
             AND (s.user_id = ? OR EXISTS (
                 SELECT 1 FROM follows f
                 WHERE f.follower_id = ? AND f.followed_id = s.user_id
             ))
             AND NOT EXISTS (
                 SELECT 1 FROM stories newer
                 WHERE newer.user_id = s.user_id
                   AND newer.expires_at > ?
                   AND (newer.created_at > s.created_at
                        OR (newer.created_at = s.created_at AND newer.id > s.id))
             )
           ORDER BY CASE WHEN s.user_id = ? THEN 0 ELSE 1 END,
                    s.created_at DESC, s.id DESC""",
        (now, user_id, user_id, now, user_id),
    ).fetchall()


def is_safe_media_url(value):
    if not value:
        return True
    parsed = urlsplit(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def save_uploaded_image(upload):
    original_name = secure_filename(upload.filename or "")
    extension = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
    allowed_extensions = ALLOWED_IMAGE_TYPES.get(upload.mimetype, set())
    if extension not in ALLOWED_IMAGE_EXTENSIONS or extension not in allowed_extensions:
        raise ValueError("Choose a JPG, PNG, GIF, or WEBP image.")

    content = upload.stream.read(8 * 1024 * 1024 + 1)
    if len(content) > 8 * 1024 * 1024:
        raise ValueError("Images must be smaller than 8 MB.")
    signatures = {
        "jpg": content.startswith(b"\xff\xd8\xff"),
        "jpeg": content.startswith(b"\xff\xd8\xff"),
        "png": content.startswith(b"\x89PNG\r\n\x1a\n"),
        "gif": content.startswith((b"GIF87a", b"GIF89a")),
        "webp": content.startswith(b"RIFF") and content[8:12] == b"WEBP",
    }
    if not signatures.get(extension, False):
        raise ValueError("That file does not appear to be a valid image.")

    filename = f"{uuid.uuid4().hex}.{extension}"
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    upload.stream.seek(0)
    upload.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
    return url_for("static", filename=f"uploads/{filename}")


def save_uploaded_video(upload):
    original_name = secure_filename(upload.filename or "")
    extension = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
    allowed_extensions = ALLOWED_VIDEO_TYPES.get(upload.mimetype, set())
    if extension not in allowed_extensions:
        raise ValueError("Choose an MP4 or WebM video.")

    content = upload.stream.read(8 * 1024 * 1024 + 1)
    if len(content) > 8 * 1024 * 1024:
        raise ValueError("Videos must be smaller than 8 MB.")
    if extension == "mp4" and (len(content) < 12 or content[4:8] != b"ftyp"):
        raise ValueError("That file does not appear to be a valid MP4 video.")
    if extension == "webm" and not content.startswith(b"\x1a\x45\xdf\xa3"):
        raise ValueError("That file does not appear to be a valid WebM video.")

    filename = f"{uuid.uuid4().hex}.{extension}"
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    upload.stream.seek(0)
    upload.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
    return url_for("static", filename=f"uploads/{filename}")


def get_chat_contacts(current_user_id, search=""):
    query = """SELECT u.id, u.username, u.name, u.avatar_url,
                      (SELECT m.body FROM messages m
                       WHERE (m.sender_id = ? AND m.recipient_id = u.id)
                          OR (m.sender_id = u.id AND m.recipient_id = ?)
                       ORDER BY m.id DESC LIMIT 1) AS last_message,
                      (SELECT m.created_at FROM messages m
                       WHERE (m.sender_id = ? AND m.recipient_id = u.id)
                          OR (m.sender_id = u.id AND m.recipient_id = ?)
                       ORDER BY m.id DESC LIMIT 1) AS last_at,
                      (SELECT COUNT(*) FROM messages unread
                       WHERE unread.sender_id = u.id AND unread.recipient_id = ?
                         AND unread.read_at IS NULL) AS unread_count
               FROM users u WHERE u.id != ?"""
    parameters = [current_user_id] * 6
    if search:
        query += " AND (u.name LIKE ? OR u.username LIKE ?)"
        pattern = f"%{search}%"
        parameters.extend((pattern, pattern))
    query += """ ORDER BY CASE WHEN last_at IS NULL THEN 1 ELSE 0 END,
                 last_at DESC, u.name COLLATE NOCASE"""
    return get_db().execute(query, parameters).fetchall()


def get_chat_messages(current_user_id, other_user_id, after_id=0):
    return get_db().execute(
        """SELECT m.id, m.sender_id, m.recipient_id, m.body, m.created_at,
                  u.name AS sender_name, u.username AS sender_username
           FROM messages m JOIN users u ON u.id = m.sender_id
           WHERE ((m.sender_id = ? AND m.recipient_id = ?)
                  OR (m.sender_id = ? AND m.recipient_id = ?))
             AND m.id > ?
           ORDER BY m.id ASC LIMIT 200""",
        (
            current_user_id,
            other_user_id,
            other_user_id,
            current_user_id,
            after_id,
        ),
    ).fetchall()


def is_safe_media_path(value):
    if not value.startswith("/static/uploads/"):
        return False
    filename = value.removeprefix("/static/uploads/")
    if "/" in filename or "\\" in filename:
        return False
    stem, separator, extension = filename.rpartition(".")
    return bool(separator and stem.isalnum() and extension.lower() in ALLOWED_IMAGE_EXTENSIONS)


def is_allowed_profile_image(value):
    return is_safe_media_url(value) or is_safe_media_path(value)


def safe_return_url(endpoint):
    referrer = request.referrer
    if referrer:
        parsed = urlsplit(referrer)
        if parsed.scheme == request.scheme and parsed.netloc == request.host:
            return referrer
    return url_for(endpoint)


def api_request_is_same_origin():
    origin = request.headers.get("Origin")
    if not origin:
        return True
    parsed = urlsplit(origin)
    return parsed.scheme == request.scheme and parsed.netloc == request.host


def platform_metrics(user_id):
    rows = get_db().execute(
        """SELECT platform, COUNT(*) AS posts, SUM(likes) AS likes,
                  SUM(comments) AS comments, SUM(shares) AS shares
           FROM posts WHERE user_id = ? GROUP BY platform ORDER BY likes DESC""",
        (user_id,),
    ).fetchall()
    return rows


@app.route("/")
def home():
    return redirect(url_for("dashboard" if "user_id" in session else "login"))


@app.route("/login", methods=("GET", "POST"))
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Welcome back. You're signed in.", "success")
            return redirect(url_for("dashboard"))
        flash("That username and password don't match.", "danger")
    return render_template("login.html")


@app.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not username:
            flash("Please complete every field.", "warning")
        elif len(username) > 40 or len(name) > 100 or len(email) > 254:
            flash("One or more fields are too long.", "warning")
        elif len(password) < 8:
            flash("Choose a password with at least 8 characters.", "warning")
        elif password != confirm_password:
            flash("Your passwords don't match.", "warning")
        else:
            try:
                database = get_db()
                database.execute(
                    """INSERT INTO users
                       (username, name, email, password_hash, created_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (
                        username,
                        name,
                        email,
                        generate_password_hash(password),
                        datetime.now().isoformat(timespec="seconds"),
                    ),
                )
                database.commit()
            except sqlite3.IntegrityError:
                flash("That username or email is already registered.", "warning")
            else:
                flash("Your account is ready. Sign in to continue.", "success")
                return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/dashboard")
@login_required
def dashboard():
    user = get_user()
    feed_mode = request.args.get("feed", "all")
    following_only = feed_mode == "following"
    posts = attach_comment_previews(
        get_social_posts(user["id"], following_only=following_only)
    )
    people = get_people(user["id"])[:4]
    return render_template(
        "dashboard.html",
        user=user,
        stats=get_stats(user["id"]),
        posts=posts,
        people=people,
        stories=get_active_stories(user["id"]),
        feed_mode=feed_mode,
        active_page="dashboard",
    )


@app.route("/explore")
@login_required
def explore():
    user = get_user()
    search = request.args.get("q", "").strip()[:100]
    posts = attach_comment_previews(get_social_posts(user["id"], search=search))
    return render_template(
        "explore.html",
        user=user,
        posts=posts,
        people=get_people(user["id"], search=search)[:8],
        search=search,
        active_page="explore",
    )


@app.route("/reels")
@login_required
def reels():
    user = get_user()
    posts = attach_comment_previews(
        get_social_posts(user["id"], reels_only=True)
    )
    return render_template(
        "reels.html", user=user, posts=posts, active_page="reels"
    )


@app.route("/stories/new", methods=("GET", "POST"))
@login_required
def create_story():
    if request.method == "POST":
        caption = request.form.get("caption", "").strip()
        image_upload = request.files.get("image_file")
        has_image_upload = bool(image_upload and image_upload.filename)
        if len(caption) > 280:
            flash("Story text must be 280 characters or fewer.", "warning")
        elif not caption and not has_image_upload:
            flash("Add a short story or choose a photo.", "warning")
        else:
            try:
                media_url = save_uploaded_image(image_upload) if has_image_upload else ""
            except ValueError as error:
                flash(str(error), "warning")
            else:
                created_at = datetime.now()
                database = get_db()
                database.execute(
                    """INSERT INTO stories
                       (user_id, caption, media_type, media_url, created_at, expires_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        session["user_id"],
                        caption,
                        "photo" if has_image_upload else "text",
                        media_url,
                        created_at.isoformat(timespec="seconds"),
                        (created_at + timedelta(hours=24)).isoformat(timespec="seconds"),
                    ),
                )
                database.execute(
                    "DELETE FROM stories WHERE expires_at < ?",
                    ((created_at - timedelta(days=7)).isoformat(timespec="seconds"),),
                )
                database.commit()
                flash("Your story is live for 24 hours.", "success")
                return redirect(url_for("dashboard"))
    return render_template(
        "story_create.html", user=get_user(), active_page="dashboard"
    )


@app.route("/stories/<int:story_id>")
@login_required
def view_story(story_id):
    now = datetime.now().isoformat(timespec="seconds")
    story = get_db().execute(
        """SELECT s.*, u.username, u.name, u.avatar_url
           FROM stories s JOIN users u ON u.id = s.user_id
           WHERE s.id = ? AND s.expires_at > ?""",
        (story_id, now),
    ).fetchone()
    if story is None:
        return render_template("404.html", user=get_user()), 404
    viewer_id = session["user_id"]
    database = get_db()
    if story["user_id"] != viewer_id:
        database.execute(
            """INSERT OR IGNORE INTO story_views (story_id, viewer_id, viewed_at)
               VALUES (?, ?, ?)""",
            (story_id, viewer_id, now),
        )
        database.commit()
    view_count = database.execute(
        "SELECT COUNT(*) AS count FROM story_views WHERE story_id = ?",
        (story_id,),
    ).fetchone()["count"]
    return render_template(
        "story_view.html",
        user=get_user(),
        story=story,
        view_count=view_count,
        active_page="dashboard",
    )


@app.route("/saved")
@login_required
def saved_posts():
    user = get_user()
    posts = attach_comment_previews(
        get_social_posts(user["id"], saved_only=True)
    )
    return render_template(
        "saved.html", user=user, posts=posts, active_page="saved"
    )


@app.route("/notifications")
@login_required
def notifications():
    user = get_user()
    database = get_db()
    rows = database.execute(
        """SELECT n.id, n.kind, n.post_id, n.created_at, n.read_at,
                  actor.id AS actor_id, actor.username, actor.name AS actor_name,
                  actor.avatar_url
           FROM notifications n
           JOIN users actor ON actor.id = n.actor_id
           WHERE n.recipient_id = ?
           ORDER BY n.id DESC LIMIT 100""",
        (user["id"],),
    ).fetchall()
    notifications_list = []
    for row in rows:
        notification = dict(row)
        if row["kind"] == "follow":
            notification["text"] = "started following you."
            notification["href"] = url_for(
                "public_profile", username=row["username"]
            )
        elif row["kind"] == "message":
            notification["text"] = "sent you a message."
            notification["href"] = url_for(
                "conversation", other_user_id=row["actor_id"]
            )
        else:
            notification["text"] = (
                "liked your post." if row["kind"] == "like"
                else "commented on your post."
            )
            notification["href"] = (
                f"{url_for('dashboard')}#post-{row['post_id']}"
                if row["post_id"] else url_for("dashboard")
            )
        notifications_list.append(notification)
    database.execute(
        """UPDATE notifications SET read_at = ?
           WHERE recipient_id = ? AND read_at IS NULL""",
        (datetime.now().isoformat(timespec="seconds"), user["id"]),
    )
    database.commit()
    return render_template(
        "notifications.html",
        user=user,
        notifications=notifications_list,
        active_page="notifications",
    )


@app.route("/people")
@login_required
def people():
    user = get_user()
    search = request.args.get("q", "").strip()[:100]
    return render_template(
        "people.html",
        user=user,
        people=get_people(user["id"], search),
        search=search,
        active_page="people",
    )


@app.route("/people/<username>")
@login_required
def public_profile(username):
    user = get_user()
    profile_user = get_db().execute(
        """SELECT u.id, u.username, u.name, u.bio, u.avatar_url,
                  (SELECT COUNT(*) FROM follows f WHERE f.followed_id = u.id)
                      AS follower_count,
                  (SELECT COUNT(*) FROM follows f WHERE f.follower_id = u.id)
                      AS following_count,
                  EXISTS (SELECT 1 FROM follows mine
                          WHERE mine.follower_id = ? AND mine.followed_id = u.id)
                      AS following
           FROM users u WHERE u.username = ?""",
        (user["id"], username),
    ).fetchone()
    if profile_user is None:
        return render_template("404.html", user=user), 404
    posts = get_db().execute(
        """SELECT p.*,
                  (SELECT COUNT(*) FROM post_likes pl WHERE pl.post_id = p.id)
                      AS like_count
           FROM posts p WHERE p.user_id = ? AND p.status = 'Published'
           ORDER BY p.published_at DESC, p.id DESC""",
        (profile_user["id"],),
    ).fetchall()
    return render_template(
        "public_profile.html",
        user=user,
        profile_user=profile_user,
        posts=posts,
        active_page="people",
    )


@app.post("/people/<int:user_id>/follow")
@login_required
def toggle_follow(user_id):
    database = get_db()
    current_user_id = session["user_id"]
    if user_id == current_user_id:
        flash("You can't follow your own account.", "warning")
        return redirect(safe_return_url("people"))
    target = database.execute(
        "SELECT id FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if target is None:
        return render_template("404.html", user=get_user()), 404
    existing = database.execute(
        "SELECT 1 FROM follows WHERE follower_id = ? AND followed_id = ?",
        (current_user_id, user_id),
    ).fetchone()
    if existing:
        database.execute(
            "DELETE FROM follows WHERE follower_id = ? AND followed_id = ?",
            (current_user_id, user_id),
        )
        database.execute(
            """DELETE FROM notifications
               WHERE recipient_id = ? AND actor_id = ? AND kind = 'follow'""",
            (user_id, current_user_id),
        )
    else:
        database.execute(
            "INSERT INTO follows (follower_id, followed_id, created_at) VALUES (?, ?, ?)",
            (current_user_id, user_id, datetime.now().isoformat(timespec="seconds")),
        )
        create_notification(user_id, current_user_id, "follow")
    database.commit()
    return redirect(safe_return_url("people"))


@app.post("/posts/<int:post_id>/like")
@login_required
def toggle_like(post_id):
    database = get_db()
    post = database.execute(
        "SELECT id, user_id FROM posts WHERE id = ? AND status = 'Published'",
        (post_id,),
    ).fetchone()
    if post is None:
        return render_template("404.html", user=get_user()), 404
    liked = database.execute(
        "SELECT 1 FROM post_likes WHERE user_id = ? AND post_id = ?",
        (session["user_id"], post_id),
    ).fetchone()
    if liked:
        database.execute(
            "DELETE FROM post_likes WHERE user_id = ? AND post_id = ?",
            (session["user_id"], post_id),
        )
        database.execute(
            """DELETE FROM notifications
               WHERE recipient_id = ? AND actor_id = ?
                 AND kind = 'like' AND post_id = ?""",
            (post["user_id"], session["user_id"], post_id),
        )
    else:
        database.execute(
            "INSERT INTO post_likes (user_id, post_id, created_at) VALUES (?, ?, ?)",
            (session["user_id"], post_id, datetime.now().isoformat(timespec="seconds")),
        )
        create_notification(
            post["user_id"], session["user_id"], "like", post_id
        )
    database.commit()
    return redirect(safe_return_url("dashboard"))


@app.post("/posts/<int:post_id>/comments")
@login_required
def add_comment(post_id):
    body = request.form.get("body", "").strip()
    post = get_db().execute(
        "SELECT id, user_id FROM posts WHERE id = ? AND status = 'Published'",
        (post_id,),
    ).fetchone()
    if post is None:
        return render_template("404.html", user=get_user()), 404
    if not body or len(body) > 500:
        flash("Comments must be between 1 and 500 characters.", "warning")
        return redirect(safe_return_url("dashboard"))
    database = get_db()
    database.execute(
        "INSERT INTO comments (user_id, post_id, body, created_at) VALUES (?, ?, ?, ?)",
        (
            session["user_id"],
            post_id,
            body,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    create_notification(
        post["user_id"], session["user_id"], "comment", post_id
    )
    database.commit()
    return redirect(safe_return_url("dashboard"))


@app.post("/posts/<int:post_id>/save")
@login_required
def toggle_save(post_id):
    database = get_db()
    user_id = session["user_id"]
    post = database.execute(
        "SELECT id FROM posts WHERE id = ? AND status = 'Published'",
        (post_id,),
    ).fetchone()
    if post is None:
        return render_template("404.html", user=get_user()), 404
    saved = database.execute(
        "SELECT 1 FROM saved_posts WHERE user_id = ? AND post_id = ?",
        (user_id, post_id),
    ).fetchone()
    if saved:
        database.execute(
            "DELETE FROM saved_posts WHERE user_id = ? AND post_id = ?",
            (user_id, post_id),
        )
        flash("Post removed from your saved collection.", "info")
    else:
        database.execute(
            """INSERT INTO saved_posts (user_id, post_id, created_at)
               VALUES (?, ?, ?)""",
            (user_id, post_id, datetime.now().isoformat(timespec="seconds")),
        )
        flash("Post saved for later.", "success")
    database.commit()
    return redirect(safe_return_url("saved_posts"))


@app.context_processor
def shared_navigation_data():
    if "user_id" not in session:
        return {"unread_message_count": 0, "unread_notification_count": 0}
    count = get_db().execute(
        "SELECT COUNT(*) AS count FROM messages WHERE recipient_id = ? AND read_at IS NULL",
        (session["user_id"],),
    ).fetchone()["count"]
    return {
        "unread_message_count": count,
        "unread_notification_count": get_notification_count(session["user_id"]),
    }


@app.route("/messages")
@login_required
def messages():
    user = get_user()
    search = request.args.get("q", "").strip()[:100]
    return render_template(
        "messages.html",
        user=user,
        contacts=get_chat_contacts(user["id"], search),
        search=search,
        active_page="messages",
    )


@app.route("/messages/<int:other_user_id>")
@login_required
def conversation(other_user_id):
    user = get_user()
    if other_user_id == user["id"]:
        return redirect(url_for("messages"))
    contact = get_db().execute(
        "SELECT id, username, name, bio, avatar_url FROM users WHERE id = ?",
        (other_user_id,),
    ).fetchone()
    if contact is None:
        return render_template("404.html", user=user), 404
    database = get_db()
    database.execute(
        """UPDATE messages SET read_at = ?
           WHERE sender_id = ? AND recipient_id = ? AND read_at IS NULL""",
        (datetime.now().isoformat(timespec="seconds"), other_user_id, user["id"]),
    )
    database.commit()
    initial_messages = get_chat_messages(user["id"], other_user_id)
    latest_message_id = initial_messages[-1]["id"] if initial_messages else 0
    return render_template(
        "messages.html",
        user=user,
        contacts=get_chat_contacts(user["id"]),
        contact=contact,
        chat_messages=initial_messages,
        message_cursor=latest_message_id,
        active_page="messages",
    )


@app.get("/api/chats/<int:other_user_id>/messages")
@login_required
def poll_messages(other_user_id):
    current_user_id = session["user_id"]
    if other_user_id == current_user_id:
        return jsonify(error="A conversation needs another person."), 400
    if not get_db().execute(
        "SELECT 1 FROM users WHERE id = ?", (other_user_id,)
    ).fetchone():
        return jsonify(error="Person not found."), 404
    try:
        after_id = max(0, int(request.args.get("after", "0")))
    except ValueError:
        return jsonify(error="Invalid message cursor."), 400
    database = get_db()
    database.execute(
        """UPDATE messages SET read_at = ?
           WHERE sender_id = ? AND recipient_id = ? AND read_at IS NULL""",
        (datetime.now().isoformat(timespec="seconds"), other_user_id, current_user_id),
    )
    database.commit()
    rows = get_chat_messages(current_user_id, other_user_id, after_id)
    return jsonify(
        messages=[
            {
                "id": row["id"],
                "sender_id": row["sender_id"],
                "body": row["body"],
                "created_at": row["created_at"],
                "sender_name": row["sender_name"],
                "sender_username": row["sender_username"],
            }
            for row in rows
        ]
    )


@app.post("/api/chats/<int:other_user_id>/messages")
@login_required
def send_message(other_user_id):
    if not api_request_is_same_origin():
        return jsonify(error="Cross-origin requests are not allowed."), 403
    current_user_id = session["user_id"]
    if other_user_id == current_user_id:
        return jsonify(error="You can't message yourself."), 400
    if not get_db().execute(
        "SELECT 1 FROM users WHERE id = ?", (other_user_id,)
    ).fetchone():
        return jsonify(error="Person not found."), 404
    data = request.get_json(silent=True)
    raw_body = data.get("body") if isinstance(data, dict) else None
    body = raw_body.strip() if isinstance(raw_body, str) else ""
    if not body or len(body) > 2000:
        return jsonify(error="Messages must be between 1 and 2,000 characters."), 400
    database = get_db()
    cursor = database.execute(
        """INSERT INTO messages (sender_id, recipient_id, body, created_at)
           VALUES (?, ?, ?, ?)""",
        (
            current_user_id,
            other_user_id,
            body,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    create_notification(other_user_id, current_user_id, "message")
    database.commit()
    row = database.execute(
        """SELECT m.id, m.sender_id, m.body, m.created_at,
                  u.name AS sender_name, u.username AS sender_username
           FROM messages m JOIN users u ON u.id = m.sender_id WHERE m.id = ?""",
        (cursor.lastrowid,),
    ).fetchone()
    return jsonify(
        message={
            "id": row["id"],
            "sender_id": row["sender_id"],
            "body": row["body"],
            "created_at": row["created_at"],
            "sender_name": row["sender_name"],
            "sender_username": row["sender_username"],
        }
    ), 201


@app.route("/api/chats/<int:other_user_id>/signals", methods=("GET", "POST"))
@login_required
def call_signals(other_user_id):
    current_user_id = session["user_id"]
    if other_user_id == current_user_id:
        return jsonify(error="A call needs another person."), 400
    if not get_db().execute(
        "SELECT 1 FROM users WHERE id = ?", (other_user_id,)
    ).fetchone():
        return jsonify(error="Person not found."), 404
    database = get_db()
    cutoff = (datetime.now() - timedelta(seconds=90)).isoformat(timespec="seconds")
    if request.method == "GET":
        try:
            after_id = max(0, int(request.args.get("after", "0")))
        except ValueError:
            return jsonify(error="Invalid signal cursor."), 400
        rows = database.execute(
            """SELECT id, call_id, sender_id, kind, payload, created_at
               FROM call_signals
               WHERE recipient_id = ? AND sender_id = ? AND id > ?
                 AND created_at >= ?
               ORDER BY id ASC LIMIT 100""",
            (current_user_id, other_user_id, after_id, cutoff),
        ).fetchall()
        return jsonify(
            signals=[
                {
                    "id": row["id"],
                    "call_id": row["call_id"],
                    "sender_id": row["sender_id"],
                    "kind": row["kind"],
                    "payload": json.loads(row["payload"]),
                    "created_at": row["created_at"],
                }
                for row in rows
            ]
        )

    if not api_request_is_same_origin():
        return jsonify(error="Cross-origin requests are not allowed."), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Invalid call signal."), 400
    kind = data.get("kind")
    call_id = data.get("call_id")
    payload = data.get("payload", {})
    if not isinstance(kind, str) or kind not in CALL_SIGNAL_KINDS or not isinstance(call_id, str):
        return jsonify(error="Invalid call signal."), 400
    try:
        call_id = uuid.UUID(hex=call_id).hex
    except ValueError:
        return jsonify(error="Invalid call identifier."), 400
    if not isinstance(payload, dict) or len(json.dumps(payload)) > 20000:
        return jsonify(error="Call signal is too large."), 400
    if kind in {"offer", "answer"}:
        description_type = payload.get("type")
        sdp = payload.get("sdp")
        if (
            not isinstance(description_type, str)
            or description_type not in {"offer", "answer"}
            or not isinstance(sdp, str)
            or len(sdp) > 16000
            or (kind == "offer" and payload.get("mode") not in ("audio", "video"))
        ):
            return jsonify(error="Invalid call description."), 400
    if kind == "ice" and (
        not isinstance(payload.get("candidate"), dict)
        or not isinstance(payload["candidate"].get("candidate"), str)
    ):
        return jsonify(error="Invalid network candidate."), 400

    database.execute(
        "DELETE FROM call_signals WHERE created_at < ?",
        ((datetime.now() - timedelta(days=1)).isoformat(timespec="seconds"),),
    )
    database.execute(
        """INSERT INTO call_signals
           (call_id, sender_id, recipient_id, kind, payload, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            call_id,
            current_user_id,
            other_user_id,
            kind,
            json.dumps(payload),
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    database.commit()
    return jsonify(ok=True), 201


@app.route("/analytics")
@login_required
def analytics():
    user = get_user()
    performance = platform_metrics(user["id"])
    return render_template(
        "analytics.html",
        user=user,
        stats=get_stats(user["id"]),
        performance=performance,
        platform_labels=[row["platform"] for row in performance],
        platform_values=[
            row["likes"] + row["comments"] + row["shares"] for row in performance
        ],
        trend_labels=[
            (date.today() - timedelta(days=offset)).strftime("%b %d")
            for offset in range(6, -1, -1)
        ],
        trend_values=[980, 1120, 1050, 1360, 1480, 1420, 1680],
        active_page="analytics",
    )


@app.route("/posts", methods=("GET", "POST"))
@login_required
def posts():
    user = get_user()
    database = get_db()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        caption = request.form.get("caption", "").strip()
        platform = request.form.get("platform", "")
        status = request.form.get("status", "Published")
        media_type = request.form.get("media_type", "text")
        media_url = request.form.get("media_url", "").strip()
        image_upload = request.files.get("image_file")
        video_upload = request.files.get("video_file")
        has_image_upload = bool(image_upload and image_upload.filename)
        has_video_upload = bool(video_upload and video_upload.filename)
        if not title or len(title) > 180 or len(caption) > 2000:
            flash("Add a title (up to 180 characters) and a caption under 2,000 characters.", "warning")
        elif platform not in PLATFORMS or status not in POST_STATUSES:
            flash("Choose a valid platform and post status.", "warning")
        elif media_type not in ("text", "photo", "reel"):
            flash("Choose a valid post format.", "warning")
        elif has_image_upload and has_video_upload:
            flash("Choose either an image or a video upload, not both.", "warning")
        elif has_image_upload and media_type != "photo":
            flash("Choose Photo format to upload an image.", "warning")
        elif has_video_upload and media_type != "reel":
            flash("Choose Reel / short video format to upload a video.", "warning")
        elif (has_image_upload or has_video_upload) and media_url:
            flash("Choose an upload or a media link, not both.", "warning")
        elif media_type == "photo" and not has_image_upload and not media_url:
            flash("Upload an image or add an HTTPS photo link.", "warning")
        elif media_type == "reel" and not has_video_upload and not media_url:
            flash("Upload a video or add an HTTPS video link for your reel.", "warning")
        elif len(media_url) > 1000 or (
            media_url and not is_safe_media_url(media_url)
        ):
            flash("Media links must be valid HTTPS URLs.", "warning")
        else:
            try:
                if has_image_upload:
                    media_url = save_uploaded_image(image_upload)
                elif has_video_upload:
                    media_url = save_uploaded_video(video_upload)
                database.execute(
                    """INSERT INTO posts
                       (user_id, title, caption, platform, status, published_at,
                        media_type, media_url)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        user["id"],
                        title,
                        caption,
                        platform,
                        status,
                        date.today().isoformat(),
                        media_type,
                        media_url,
                    ),
                )
                database.commit()
            except ValueError as error:
                flash(str(error), "warning")
            else:
                flash("Your post was added.", "success")
                return redirect(url_for("posts"))

    search = request.args.get("q", "").strip()[:100]
    selected_platform = request.args.get("platform", "")
    post_rows = get_posts(user["id"], search, selected_platform)
    return render_template(
        "posts.html",
        user=user,
        posts=post_rows,
        platforms=PLATFORMS,
        statuses=POST_STATUSES,
        search=search,
        selected_platform=selected_platform,
        active_page="posts",
    )


@app.post("/posts/<int:post_id>/delete")
@login_required
def delete_post(post_id):
    database = get_db()
    result = database.execute(
        "DELETE FROM posts WHERE id = ? AND user_id = ?",
        (post_id, session["user_id"]),
    )
    database.commit()
    if result.rowcount:
        flash("The post was deleted.", "success")
    else:
        flash("That post could not be found.", "warning")
    return redirect(url_for("posts"))


@app.route("/posts/export")
@login_required
def export_posts():
    posts_to_export = get_posts(session["user_id"])
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("Title", "Platform", "Status", "Likes", "Comments", "Shares", "Date"))
    for post in posts_to_export:
        writer.writerow(
            (
                post["title"],
                post["platform"],
                post["status"],
                post["likes"],
                post["comments"],
                post["shares"],
                post["published_at"],
            )
        )
    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=social-posts.csv"},
    )


@app.route("/profile", methods=("GET", "POST"))
@login_required
def profile():
    database = get_db()
    user = get_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        bio = request.form.get("bio", "").strip()
        avatar_url = request.form.get("avatar_url", "").strip()
        avatar_upload = request.files.get("avatar_file")
        has_avatar_upload = bool(avatar_upload and avatar_upload.filename)
        remove_avatar = request.form.get("remove_avatar") == "1"
        if not name or not email or len(name) > 100 or len(email) > 254 or len(bio) > 280:
            flash("Enter a valid name, email, and bio (up to 280 characters).", "warning")
        elif has_avatar_upload and (avatar_url != user["avatar_url"] or remove_avatar):
            flash("Choose an uploaded image or a profile photo link, not both.", "warning")
        elif len(avatar_url) > 1000 or (
            avatar_url and not is_allowed_profile_image(avatar_url)
        ):
            flash("Profile photo links must be valid HTTPS URLs or your uploaded image.", "warning")
        else:
            try:
                if has_avatar_upload:
                    avatar_url = save_uploaded_image(avatar_upload)
                elif not avatar_url and not remove_avatar and is_safe_media_path(user["avatar_url"]):
                    avatar_url = user["avatar_url"]
                if remove_avatar:
                    avatar_url = ""
                database.execute(
                    """UPDATE users SET name = ?, email = ?, bio = ?, avatar_url = ?
                       WHERE id = ?""",
                    (name, email, bio, avatar_url, user["id"]),
                )
                database.commit()
            except sqlite3.IntegrityError:
                flash("That email address is already in use.", "warning")
            else:
                flash("Your profile was updated.", "success")
                return redirect(url_for("profile"))
    return render_template(
        "profile.html",
        user=get_user(),
        stats=get_stats(user["id"]),
        active_page="profile",
    )


@app.post("/logout")
def logout():
    session.clear()
    flash("You've been signed out.", "info")
    return redirect(url_for("login"))


@app.errorhandler(RequestEntityTooLarge)
def request_too_large(_error):
    return "This upload is too large. Request uploads must be smaller than 10 MB.", 413


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
