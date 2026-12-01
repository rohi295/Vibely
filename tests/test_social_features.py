import os
import tempfile
import unittest
from datetime import datetime, timedelta

import app as social_app


class SocialFeatureTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        social_app.app.config.update(
            TESTING=True,
            DATABASE=os.path.join(self.temp_dir.name, "test.db"),
        )
        with social_app.app.app_context():
            social_app.init_db()
            database = social_app.get_db()
            self.admin_id = database.execute(
                "SELECT id FROM users WHERE username = 'admin'"
            ).fetchone()["id"]
            self.creator_id = database.execute(
                "SELECT id FROM users WHERE username = 'maya.creates'"
            ).fetchone()["id"]
            self.creator_post_id = database.execute(
                """SELECT p.id FROM posts p
                   WHERE p.user_id = ? AND p.status = 'Published'
                     AND NOT EXISTS (
                         SELECT 1 FROM post_likes mine
                         WHERE mine.post_id = p.id AND mine.user_id = ?
                     )
                   ORDER BY p.id LIMIT 1""",
                (self.creator_id, self.admin_id),
            ).fetchone()["id"]
        self.client = social_app.app.test_client()
        response = self.client.post(
            "/login", data={"username": "admin", "password": "admin123"}
        )
        self.assertEqual(response.status_code, 302)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_saved_posts_can_be_added_removed_and_viewed(self):
        response = self.client.post(f"/posts/{self.creator_post_id}/save")
        self.assertEqual(response.status_code, 302)
        saved_page = self.client.get("/saved")
        self.assertEqual(saved_page.status_code, 200)
        self.assertIn(b"Saved posts", saved_page.data)
        with social_app.app.app_context():
            self.assertIsNotNone(
                social_app.get_db().execute(
                    "SELECT 1 FROM saved_posts WHERE user_id = ? AND post_id = ?",
                    (self.admin_id, self.creator_post_id),
                ).fetchone()
            )

        self.client.post(f"/posts/{self.creator_post_id}/save")
        with social_app.app.app_context():
            self.assertIsNone(
                social_app.get_db().execute(
                    "SELECT 1 FROM saved_posts WHERE user_id = ? AND post_id = ?",
                    (self.admin_id, self.creator_post_id),
                ).fetchone()
            )

    def test_text_story_expires_in_24_hours_and_counts_unique_views(self):
        response = self.client.post(
            "/stories/new", data={"caption": "A moment from today."}
        )
        self.assertEqual(response.status_code, 302)
        with social_app.app.app_context():
            story = social_app.get_db().execute(
                "SELECT id, created_at, expires_at FROM stories WHERE user_id = ?",
                (self.admin_id,),
            ).fetchone()
            self.assertIsNotNone(story)
            self.assertEqual(
                story["expires_at"],
                (
                    datetime.fromisoformat(story["created_at"])
                    + timedelta(hours=24)
                ).isoformat(timespec="seconds"),
            )

        dashboard = self.client.get("/dashboard")
        self.assertIn(f"/stories/{story['id']}".encode(), dashboard.data)

        viewer = social_app.app.test_client()
        with viewer.session_transaction() as session:
            session["user_id"] = self.creator_id
            session["username"] = "maya.creates"
        story_page = viewer.get(f"/stories/{story['id']}")
        self.assertEqual(story_page.status_code, 200)
        self.assertIn(b"A moment from today.", story_page.data)
        viewer.get(f"/stories/{story['id']}")

        owner_page = self.client.get(f"/stories/{story['id']}")
        self.assertIn(b"1 views", owner_page.data)

    def test_follow_like_comment_and_message_create_readable_notifications(self):
        self.client.post(f"/people/{self.creator_id}/follow")
        self.client.post(f"/posts/{self.creator_post_id}/like")
        self.client.post(
            f"/posts/{self.creator_post_id}/comments",
            data={"body": "A useful new feature."},
        )
        response = self.client.post(
            f"/api/chats/{self.creator_id}/messages",
            json={"body": "Hello from the feature test."},
        )
        self.assertEqual(response.status_code, 201)

        with social_app.app.app_context():
            kinds = {
                row["kind"]
                for row in social_app.get_db().execute(
                    "SELECT kind FROM notifications WHERE recipient_id = ?",
                    (self.creator_id,),
                ).fetchall()
            }
        self.assertEqual(kinds, {"follow", "like", "comment", "message"})

        creator_client = social_app.app.test_client()
        with creator_client.session_transaction() as session:
            session["user_id"] = self.creator_id
            session["username"] = "maya.creates"
        notification_page = creator_client.get("/notifications")
        self.assertEqual(notification_page.status_code, 200)
        self.assertIn(b"started following you", notification_page.data)
        self.assertIn(b"liked your post", notification_page.data)
        self.assertIn(b"commented on your post", notification_page.data)
        self.assertIn(b"sent you a message", notification_page.data)
        with social_app.app.app_context():
            unread = social_app.get_notification_count(self.creator_id)
        self.assertEqual(unread, 0)


if __name__ == "__main__":
    unittest.main()
