import os
from urllib.parse import urljoin, urlsplit
from flask import Blueprint, abort, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from .db import db, Song, Playlist, User, SONG_GENRES

views = Blueprint('views', __name__)


def _redirect_to_local_path(default_url):
    target = request.form.get('next', '')
    if target.startswith('/') and not target.startswith('//') and '\\' not in target:
        destination = urlsplit(urljoin(request.host_url, target))
        request_origin = urlsplit(request.host_url)
        if destination.scheme == request_origin.scheme and destination.netloc == request_origin.netloc:
            return redirect(target)
    return redirect(default_url)


@views.route('/')
def home():
    songs = Song.query.order_by(Song.created_at.desc()).all()
    playlists = []
    if current_user.is_authenticated:
        playlists = Playlist.query.filter_by(owner_id=current_user.id).all()
    return render_template('home.html', songs=songs, playlists=playlists)


@views.route('/songs')
def songs():
    query = request.args.get('q', '').strip()
    genre = request.args.get('genre', '').strip()
    sort = request.args.get('sort', 'newest')
    song_query = Song.query

    if query:
        search = f'%{query}%'
        song_query = song_query.filter(
            db.or_(Song.title.ilike(search), Song.artist.ilike(search))
        )

    if genre not in SONG_GENRES:
        genre = ''
    if genre:
        song_query = song_query.filter_by(genre=genre)

    sort_options = {
        'newest': (Song.created_at.desc(),),
        'title': (Song.title.asc(),),
        'artist': (Song.artist.asc(),),
        'genre': (Song.genre.asc().nullslast(), Song.title.asc()),
    }
    if sort not in sort_options:
        sort = 'newest'

    songs = song_query.order_by(*sort_options[sort]).all()
    return render_template('songs.html', songs=songs, query=query, genre=genre, sort=sort, genres=SONG_GENRES)


@views.route('/users')
def users():
    query = request.args.get('q', '').strip()
    user_query = User.query

    if query:
        escaped_query = query.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        user_query = user_query.filter(
            User.username.ilike(f'%{escaped_query}%', escape='\\')
        )

    users = user_query.order_by(User.username.asc()).limit(50).all()
    return render_template('users.html', users=users, query=query)


@views.route('/users/<int:user_id>')
def user_profile(user_id):
    profile_user = User.query.get_or_404(user_id)
    songs = Song.query.filter_by(uploader_id=profile_user.id).order_by(Song.created_at.desc()).all()
    return render_template('user_profile.html', profile_user=profile_user, songs=songs)


@views.route('/favorites')
@login_required
def favorites():
    songs = sorted(current_user.favorite_songs, key=lambda song: song.title.casefold())
    return render_template('favorites.html', songs=songs)


@views.route('/favorites/<int:song_id>', methods=['POST'])
@login_required
def toggle_favorite(song_id):
    song = Song.query.get_or_404(song_id)
    if song in current_user.favorite_songs:
        current_user.favorite_songs.remove(song)
        flash('Removed from favorites.', 'info')
    else:
        current_user.favorite_songs.append(song)
        flash('Added to favorites.', 'success')
    db.session.commit()
    return _redirect_to_local_path(url_for('views.favorites'))


@views.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        title = request.form.get('title') or 'Untitled'
        artist = request.form.get('artist')
        genre = request.form.get('genre', '').strip() or None
        url = request.form.get('remote_url')
        file = request.files.get('file')
        filename = None

        if genre is not None and genre not in SONG_GENRES:
            flash('Choose a genre from the list or leave it blank.', 'warning')
            return redirect(url_for('views.upload'))

        if file and file.filename:
            filename = secure_filename(file.filename)
            allowed = current_app.config.get('ALLOWED_EXTENSIONS', {'mp3', 'wav'})
            if '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed:
                save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(save_path)
            else:
                flash('Unsupported file type', 'warning')
                return redirect(url_for('views.upload'))
        song = Song(title=title, artist=artist, genre=genre, filename=filename, remote_url=url, uploader_id=current_user.id)
        db.session.add(song)
        db.session.commit()
        flash('Song uploaded!', 'success')
        return redirect(url_for('views.songs'))
    return render_template('upload.html', genres=SONG_GENRES)


@views.route('/playlists')
@login_required
def playlists():
    playlists = Playlist.query.filter_by(owner_id=current_user.id).all()
    return render_template('playlists.html', playlists=playlists)


@views.route('/playlists/create', methods=['POST'])
@login_required
def create_playlist():
    name = request.form.get('name') or 'My Playlist'
    pl = Playlist(name=name, owner_id=current_user.id)
    db.session.add(pl)
    db.session.commit()
    flash('Playlist created', 'success')
    return redirect(url_for('views.playlists'))


@views.route('/playlists/<int:pl_id>/rename', methods=['POST'])
@login_required
def rename_playlist(pl_id):
    pl = Playlist.query.get_or_404(pl_id)
    if pl.owner_id != current_user.id:
        abort(403)

    name = request.form.get('name', '').strip()
    if not name or len(name) > 150:
        flash('Enter a playlist name of 1 to 150 characters.', 'warning')
    else:
        pl.name = name
        db.session.commit()
        flash('Playlist renamed.', 'success')
    return redirect(url_for('views.playlist_detail', pl_id=pl_id))


@views.route('/playlists/<int:pl_id>/delete', methods=['POST'])
@login_required
def delete_playlist(pl_id):
    pl = Playlist.query.get_or_404(pl_id)
    if pl.owner_id != current_user.id:
        abort(403)
    db.session.delete(pl)
    db.session.commit()
    flash('Playlist deleted.', 'info')
    return redirect(url_for('views.playlists'))


@views.route('/playlists/<int:pl_id>')
@login_required
def playlist_detail(pl_id):
    pl = Playlist.query.get_or_404(pl_id)
    if pl.owner_id != current_user.id:
        abort(403)
    all_songs = Song.query.order_by(Song.title).all()
    return render_template('playlist_detail.html', playlist=pl, songs=all_songs)


@views.route('/playlists/<int:pl_id>/add', methods=['POST'])
@views.route('/playlists/<int:pl_id>/add/<int:song_id>', methods=['POST'])
@login_required
def add_to_playlist(pl_id, song_id=None):
    pl = Playlist.query.get_or_404(pl_id)
    if pl.owner_id != current_user.id:
        abort(403)
    if song_id is None:
        song_id = request.form.get('song_id', type=int)
        if song_id is None:
            flash('Choose a song to add.', 'warning')
            return redirect(url_for('views.playlist_detail', pl_id=pl_id))
    song = Song.query.get_or_404(song_id)
    if song not in pl.songs:
        pl.songs.append(song)
        db.session.commit()
        flash('Added to playlist', 'success')
    return redirect(url_for('views.playlist_detail', pl_id=pl_id))


@views.route('/playlists/<int:pl_id>/remove/<int:song_id>', methods=['POST'])
@login_required
def remove_from_playlist(pl_id, song_id):
    pl = Playlist.query.get_or_404(pl_id)
    if pl.owner_id != current_user.id:
        abort(403)
    song = Song.query.get_or_404(song_id)
    if song in pl.songs:
        pl.songs.remove(song)
        db.session.commit()
        flash('Removed from playlist', 'info')
    return redirect(url_for('views.playlist_detail', pl_id=pl_id))
