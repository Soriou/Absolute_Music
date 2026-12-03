from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from sqlalchemy import inspect, text

db = SQLAlchemy()
SONG_GENRES = (
    'Alternative',
    'Blues',
    'Classical',
    'Country',
    'Electronic',
    'Folk',
    'Hip-Hop',
    'Jazz',
    'Metal',
    'Pop',
    'R&B',
    'Rock',
    'Soundtrack',
    'Other',
)

# Association table for playlists and songs
playlist_songs = db.Table(
    'playlist_songs',
    db.Column('playlist_id', db.Integer, db.ForeignKey('playlist.id'), primary_key=True),
    db.Column('song_id', db.Integer, db.ForeignKey('song.id'), primary_key=True)
)

user_favorites = db.Table(
    'user_favorites',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('song_id', db.Integer, db.ForeignKey('song.id'), primary_key=True)
)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    songs = db.relationship('Song', backref='uploader', lazy=True)
    playlists = db.relationship('Playlist', backref='owner', lazy=True)
    favorite_songs = db.relationship(
        'Song',
        secondary=user_favorites,
        lazy='select',
        backref=db.backref('favorited_by', lazy='select')
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Song(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    artist = db.Column(db.String(200), nullable=True)
    genre = db.Column(db.String(40), nullable=True)
    filename = db.Column(db.String(300), nullable=True)  # stored in static/songs/
    remote_url = db.Column(db.String(500), nullable=True)  # optional remote URL
    uploader_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Playlist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    songs = db.relationship('Song', secondary=playlist_songs, lazy='subquery', backref=db.backref('playlists', lazy=True))


def seed_if_empty(app):
    with app.app_context():
        db.create_all()
        song_columns = {column['name'] for column in inspect(db.engine).get_columns(Song.__tablename__)}
        if 'genre' not in song_columns:
            # create_all does not add columns to existing tables.
            with db.engine.begin() as connection:
                connection.execute(text('ALTER TABLE song ADD COLUMN genre VARCHAR(40)'))

        if Song.query.count() == 0:
            samples = [
                {
                    'title': 'SoundHelix Song 1',
                    'artist': 'SoundHelix',
                    'genre': 'Electronic',
                    'remote_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3'
                },
                {
                    'title': 'SoundHelix Song 2',
                    'artist': 'SoundHelix',
                    'genre': 'Electronic',
                    'remote_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3'
                },
                {
                    'title': 'Acoustic Breeze',
                    'artist': 'Bensound',
                    'genre': 'Folk',
                    'remote_url': 'https://www.bensound.com/bensound-music/bensound-acousticbreeze.mp3'
                }
            ]
            for s in samples:
                song = Song(
                    title=s['title'],
                    artist=s.get('artist'),
                    genre=s.get('genre'),
                    remote_url=s.get('remote_url')
                )
                db.session.add(song)
            db.session.commit()
