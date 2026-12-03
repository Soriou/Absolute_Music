# A³ music

A small Flask music website for browsing and playing songs.

## Features

- User registration and login
- Upload MP3/WAV songs or add remote song URLs
- Optional song genres, with genre filtering and sorting
- Search songs and artists; sort the library by newest, title, artist, or genre
- Search the member directory and view public member profiles
- Create playlists, add/remove songs, rename playlists, and delete playlists
- Save songs to personal favorites
- Play songs and playlists, including shuffle, repeat, next/previous, and an upcoming queue
- Responsive dark-themed interface for desktop and mobile

## Requirements

- Python
- MySQL Server
- The project files on your computer

The app requires a MySQL connection URL in `DATABASE_URL`. Install and start
MySQL Server before running the app.

## First-time MySQL setup

### macOS

If MySQL was installed with Homebrew, start its service:

```bash
brew services start mysql
```

Connect as the MySQL administrator:

```bash
mysql -u root -p
```

Enter the root password when prompted. At the `mysql>` prompt, create the
project database and its local app user. Replace `change_this_password` with
your own password:

```sql
CREATE DATABASE music_platform
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'music_user'@'127.0.0.1' IDENTIFIED BY 'change_this_password';
GRANT ALL PRIVILEGES ON music_platform.* TO 'music_user'@'127.0.0.1';
EXIT;
```

If a new MySQL installation has no root password yet, connect with
`mysql -u root` instead. Set a root password at the MySQL prompt before
creating the app database:

```sql
ALTER USER 'root'@'localhost' IDENTIFIED BY 'choose_a_root_password';
```

### Windows

1. Install MySQL Server if it is not already installed.
2. Open **Services** from the Start menu. Find the MySQL service (often named
   `MySQL80`) and start it if it is stopped.
3. Open **MySQL 8.0 Command Line Client** from the Start menu and enter the
   MySQL root password.
4. At the `mysql>` prompt, create the database and app user. Replace
   `change_this_password` with your own password:

```sql
CREATE DATABASE music_platform
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'music_user'@'127.0.0.1' IDENTIFIED BY 'change_this_password';
GRANT ALL PRIVILEGES ON music_platform.* TO 'music_user'@'127.0.0.1';
EXIT;
```

If `mysql` is installed on your `PATH`, you can open a terminal and connect
with `mysql -u root -p` instead.

## Run on macOS

Open Terminal and change to the project folder (replace the example path with
the folder where you saved the project):

```bash
cd /path/to/Music-final-project-Peak
```

Create and activate a Python virtual environment, then install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Set the connection URL in this same Terminal window. Use the app-user password
you chose above:

```bash
export DATABASE_URL='mysql+pymysql://music_user:change_this_password@127.0.0.1:3306/music_platform?charset=utf8mb4'
```

Start the app:

```bash
python main.py
```

## Run on Windows

Open PowerShell and change to the project folder. Replace the example path
with the folder where you saved the project:

```powershell
cd "C:\Users\YourName\Desktop\Music-final-project-Peak"
```

Create and activate a Python virtual environment, then install dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set the connection URL in this same PowerShell window. Use the app-user
password you chose above:

```powershell
$env:DATABASE_URL = 'mysql+pymysql://music_user:change_this_password@127.0.0.1:3306/music_platform?charset=utf8mb4'
```

Start the app:

```powershell
python main.py
```

### Windows Command Prompt alternative

Use these commands instead of the PowerShell commands above:

```bat
cd C:\path\to\Music-final-project-Peak
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
set "DATABASE_URL=mysql+pymysql://music_user:change_this_password@127.0.0.1:3306/music_platform?charset=utf8mb4"
python main.py
```

In all cases, open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your
browser. Stop the app with Ctrl+C. Keep MySQL running while using the site.
The app creates its tables and adds sample songs when needed, but the
`music_platform` database must already exist.

Set `DATABASE_URL` again whenever you open a new terminal. If your database
password includes URL-special characters such as `@`, `#`, or `/`, URL-encode
them in the connection URL. Do not commit real database credentials.

## Migrate existing SQLite data (optional)

If you have data in the old root-level `music.db`, migrate it before the
first time you start the app against MySQL. First complete the setup above,
including installing dependencies and setting `DATABASE_URL`, then run:

```bash
python scripts/migrate_sqlite_to_mysql.py
```

The migration copies users, songs, playlists, favorites, and playlist-song
associations while preserving IDs. It requires an empty MySQL database and
does not modify the SQLite source file. To use a different SQLite file:

```bash
python scripts/migrate_sqlite_to_mysql.py --source path/to/music.db
```

Do not start the app against the new MySQL database before migrating: the
app may seed sample songs on first startup.

## Troubleshooting

- **`ERROR 2002` / cannot connect to MySQL:** the MySQL server may not be
  running. On Homebrew macOS installs, run `brew services start mysql`. On
  Windows, start the MySQL service in **Services**.
- If MySQL still cannot start, check its error log. Do not delete or
  reinitialize the MySQL data directory if it may contain databases you need.
- If the app says `DATABASE_URL is required`, set it in the same terminal
  window from which you run `python main.py`.

## Optional launchers

The launchers also require MySQL to be running and `DATABASE_URL` to be set:

```bash
# macOS/Linux
python3 setup_and_run.py
python3 start.py

# Windows PowerShell
py setup_and_run.py
py start.py
```

`start.py` also accepts `--host`, `--port`, and `--no-debug`. For example:

```bash
python start.py --port 5001 --no-debug
```

For IDLE or another GUI Python client, use the launcher without Flask's
debug/reloader:

```bash
python run_no_debug.py
```

## Developer scripts

- `scripts/add_songs.py` adds built-in or custom songs. By default, it makes
  a `mysqldump` backup first; the MySQL client tools must be on `PATH`.
  Pass `--no-backup` to skip the backup:

  ```bash
  python scripts/add_songs.py --defaults
  python scripts/add_songs.py --title "My Song" --artist "Me" --genre "Electronic" --remote_url "https://example.com/song.mp3"
  ```

- `scripts/inspect_db.py` prints a database summary:

  ```bash
  python scripts/inspect_db.py --songs 10
  ```

- Uploaded song files are stored in `website/static/songs/`.
- The app uses MySQL; `music.db` is only an optional source for the one-time
  migration.
- For production, configure a strong `SECRET_KEY` and secure the MySQL server.
- `website/models.py` is unused; models are defined in `website/db.py`.
- `website/auth.py` is a compatibility shim; auth routes are in
  `website/auth_routes.py`.
