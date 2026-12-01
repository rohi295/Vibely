# VibeVy — Social Community

A responsive Flask community app with a 100-post sample feed, photo and video posts, creator discovery, messaging, and engagement analytics.

## Features

- Personal accounts with securely hashed passwords and persistent SQLite storage.
- Community feed with photo posts, video reels, likes, and comments.
- Creator discovery, public profiles, follower counts, and follow/unfollow.
- Explore gallery and a dedicated reels viewer.
- Private one-to-one messages with unread counts and near-real-time inbox updates.
- In-app notifications for new follows, post likes/comments, and direct messages.
- Save and remove community posts from a personal saved-post collection.
- Create text or photo stories that expire after 24 hours, with unique view counts.
- Browser-to-browser voice/video calls with in-app call invitations.
- Upload JPG, PNG, GIF, or WEBP photos for posts and profile pictures (up to 8 MB).
- Upload MP4 or WebM videos (up to 8 MB) for reels, or use HTTPS media links. Video players include audio controls and play only when started by the viewer.
- The community feed is initialized with at least 100 published sample posts, using varied photos and sample clips. The Sintel and Big Buck Bunny clips are from the Blender Foundation and are available under CC BY 3.0.
- Search, filter, and delete your posts; export your content library as CSV.
- Analytics breakdown, editable profiles, and a persistent light/dark theme toggle.
- Responsive layouts for desktop and mobile.

Accounts, posts, likes, follows, comments, messages, saved posts, stories, story views, and notifications are stored in `instance/dashboard.db`. Uploaded images and videos are stored in `static/uploads/`. The sample feed includes creator profiles and media. The app does not connect to Instagram, Facebook, or other social networks.

Voice and video calls use browser WebRTC with SQLite-backed signaling and a public STUN server. Both people need to be online in the same conversation and grant microphone/camera permission. Calls require HTTPS (localhost is allowed); some networks block direct peer connections, in which case a separately configured TURN relay is needed. This local demo does not include a TURN service or encrypted-at-rest message storage.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The demo workspace is available with username `admin` and password `admin123`.

The database and demo account are initialized automatically on first run. Set a unique `SECRET_KEY` environment variable before deploying beyond a local development machine. Bootstrap and Chart.js are loaded from their public CDNs.

## Sample video credits

- *Sintel* by the Blender Foundation, from the [Durian Open Movie project](https://durian.blender.org/), licensed under [Creative Commons Attribution 3.0](https://creativecommons.org/licenses/by/3.0/).
- *Big Buck Bunny* by the Blender Foundation, from the [Big Buck Bunny project](https://peach.blender.org/), licensed under [Creative Commons Attribution 3.0](https://creativecommons.org/licenses/by/3.0/).
