"""Add songs to the app database in an idempotent way.

Usage examples:
    # Add default sample songs
    python scripts/add_songs.py --defaults

    # Add a single song
    python scripts/add_songs.py --title "My Song" --artist "Me" --remote_url "https://..."

    # Add defaults without creating a backup
    python scripts/add_songs.py --defaults --no-backup
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy.engine import make_url

from website import create_app
from website.db import db, Song, SONG_GENRES

DEFAULT_SAMPLES = [
    {
        'title': 'SoundHelix Song 1',
        'artist': 'SoundHelix',
        'genre': 'Electronic',
        'remote_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3',
    },
    {
        'title': 'SoundHelix Song 2',
        'artist': 'SoundHelix',
        'genre': 'Electronic',
        'remote_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3',
    },
    {
        'title': 'Acoustic Breeze',
        'artist': 'Bensound',
        'genre': 'Folk',
        'remote_url': 'https://www.bensound.com/bensound-music/bensound-acousticbreeze.mp3',
    },
]

app = create_app()


def backup_db():
    dump_tool = shutil.which('mysqldump')
    if not dump_tool:
        raise RuntimeError(
            'mysqldump was not found. Add the MySQL client tools to PATH or use --no-backup.'
        )

    url = make_url(os.environ['DATABASE_URL'])
    backup_path = Path(__file__).resolve().parent.parent / (
        f'music-platform-{datetime.now():%Y%m%d-%H%M%S-%f}.sql'
    )

    def option_value(value):
        value = str(value)
        if '\n' in value or '\r' in value:
            raise ValueError('MySQL connection options cannot contain newlines.')
        return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'

    with tempfile.NamedTemporaryFile(
        mode='w',
        encoding='utf-8',
        prefix='music-mysql-',
        suffix='.cnf',
        delete=False,
    ) as credentials:
        credentials.write('[client]\n')
        for key, value in (
            ('host', url.host),
            ('port', url.port),
            ('user', url.username),
            ('password', url.password),
        ):
            if value is not None:
                credentials.write(f'{key}={option_value(value)}\n')
        credentials_path = Path(credentials.name)

    try:
        os.chmod(credentials_path, 0o600)
        subprocess.run(
            [
                dump_tool,
                f'--defaults-extra-file={credentials_path}',
                '--single-transaction',
                '--default-character-set=utf8mb4',
                f'--result-file={backup_path}',
                url.database,
            ],
            check=True,
        )
    except (subprocess.CalledProcessError, OSError):
        backup_path.unlink(missing_ok=True)
        raise
    finally:
        credentials_path.unlink(missing_ok=True)

    print(f'Backed up MySQL database to {backup_path}')


def add_song(title, artist=None, filename=None, remote_url=None, genre=None):
    with app.app_context():
        # Ensure tables exist
        db.create_all()
        # Simple uniqueness check: title + artist combination
        q = Song.query.filter_by(title=title)
        if artist is not None:
            q = q.filter_by(artist=artist)
        if q.first():
            print(f"Skipping existing song: {title} ({artist})")
            return False
        s = Song(title=title, artist=artist, genre=genre, filename=filename, remote_url=remote_url)
        db.session.add(s)
        db.session.commit()
        print(f"Added song: {title} ({artist})")
        return True


def main():
    parser = argparse.ArgumentParser(description='Add songs to the music app database (idempotent).')
    parser.add_argument('--defaults', action='store_true', help='Add default sample songs')
    parser.add_argument('--title', help='Title of the song to add')
    parser.add_argument('--artist', help='Artist name')
    parser.add_argument('--genre', choices=SONG_GENRES, help='Song genre')
    parser.add_argument('--filename', help='Local filename under website/static/songs/')
    parser.add_argument('--remote_url', help='Remote URL to the audio file')
    parser.add_argument('--no-backup', action='store_true', help="Don't back up the existing DB before modifying")
    args = parser.parse_args()

    if not args.no_backup:
        backup_db()

    added = 0
    if args.defaults:
        for s in DEFAULT_SAMPLES:
            if add_song(
                s['title'],
                artist=s.get('artist'),
                filename=s.get('filename'),
                remote_url=s.get('remote_url'),
                genre=s.get('genre')
            ):
                added += 1

    if args.title:
        if add_song(args.title, artist=args.artist, filename=args.filename, remote_url=args.remote_url, genre=args.genre):
            added += 1

    if added == 0:
        print("No new songs were added.")
    else:
        print(f"Added {added} new song(s).")


if __name__ == '__main__':
    main()
