"""Inspect the application database and print a short summary.

Usage:
    python scripts/inspect_db.py --songs 10
"""
import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from website import create_app
from website.db import db, Song, User, Playlist

app = create_app()


def summary(limit=10):
    with app.app_context():
        db.create_all()
        ucount = User.query.count()
        scount = Song.query.count()
        pcount = Playlist.query.count()

        print(f"Users: {ucount}")
        print(f"Songs: {scount}")
        print(f"Playlists: {pcount}\n")

        print(f"First {limit} songs:")
        for s in Song.query.order_by(Song.created_at.desc()).limit(limit).all():
            print(f"  id={s.id} title={s.title!r} artist={s.artist!r} filename={s.filename!r} url={s.remote_url!r} uploader={s.uploader_id}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Inspect the music app database')
    parser.add_argument('--songs', type=int, default=10, help='How many songs to print')
    args = parser.parse_args()
    summary(limit=args.songs)
