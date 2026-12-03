"""Copy the project's SQLite data into an empty MySQL database.

Configure DATABASE_URL before running this script. It does not start the app
or seed sample songs, so it can be run before the first MySQL app startup.
"""
import argparse
import os
import sqlite3
import sys
from pathlib import Path

from sqlalchemy import MetaData, Table, create_engine, func, inspect, select
from sqlalchemy.engine import URL, make_url

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from website.db import db


DEFAULT_SOURCE = PROJECT_ROOT / 'music.db'
TABLE_ORDER = ('user', 'song', 'playlist', 'playlist_songs', 'user_favorites')
REQUIRED_SOURCE_TABLES = {'user', 'song', 'playlist'}


def migrate(source_path, target_url):
    source_path = Path(source_path).expanduser().resolve()
    if not source_path.is_file():
        raise FileNotFoundError(f'SQLite source database not found: {source_path}')

    url = make_url(target_url)
    if url.drivername != 'mysql+pymysql' or not url.database:
        raise ValueError('DATABASE_URL must use mysql+pymysql and specify a database name.')

    source_uri = source_path.as_uri() + '?mode=ro'
    with sqlite3.connect(source_uri, uri=True) as source_connection:
        source_tables = {
            row[0]
            for row in source_connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    missing = REQUIRED_SOURCE_TABLES - source_tables
    if missing:
        raise ValueError(f'SQLite source is missing required tables: {", ".join(sorted(missing))}')

    target_engine = create_engine(url, pool_pre_ping=True)
    try:
        target_inspector = inspect(target_engine)
        existing_tables = set(target_inspector.get_table_names())
        expected_tables = set(db.metadata.tables)
        unexpected = existing_tables - expected_tables
        if unexpected:
            raise RuntimeError(
                'Target database contains tables not used by this app: '
                + ', '.join(sorted(unexpected))
            )

        for table_name in existing_tables:
            table = db.metadata.tables[table_name]
            actual_columns = {
                column['name'] for column in target_inspector.get_columns(table_name)
            }
            expected_columns = {column.name for column in table.columns}
            if actual_columns != expected_columns:
                raise RuntimeError(
                    f'Target table {table_name} does not match the current app schema.'
                )
            with target_engine.connect() as target_connection:
                row_count = target_connection.execute(
                    select(func.count()).select_from(table)
                ).scalar_one()
            if row_count:
                raise RuntimeError(
                    f'Target database is not empty ({table_name} contains {row_count} rows).'
                )

        db.metadata.create_all(target_engine)

        source_metadata = MetaData()
        source_engine = create_engine(
            URL.create(
                'sqlite',
                database=f'file:{source_path.as_posix()}',
                query={'mode': 'ro', 'uri': 'true'},
            )
        )
        try:
            with source_engine.connect() as source_connection, target_engine.begin() as target_connection:
                copied = {}
                for table_name in TABLE_ORDER:
                    if table_name not in source_tables:
                        continue
                    source_table = source_metadata.tables.get(table_name)
                    if source_table is None:
                        source_table = Table(table_name, source_metadata, autoload_with=source_engine)

                    target_table = db.metadata.tables[table_name]
                    target_columns = {column.name for column in target_table.columns}
                    common_columns = [
                        column.name for column in source_table.columns
                        if column.name in target_columns
                    ]
                    rows = [
                        {name: row[name] for name in common_columns}
                        for row in source_connection.execute(select(source_table)).mappings()
                    ]
                    if rows:
                        target_connection.execute(
                            target_table.insert(),
                            rows,
                        )
                    copied[table_name] = len(rows)
        finally:
            source_engine.dispose()

        for table_name in TABLE_ORDER:
            if table_name in copied:
                print(f'{table_name}: {copied[table_name]} row(s)')
        print('SQLite data migration complete.')
    finally:
        target_engine.dispose()


def main():
    parser = argparse.ArgumentParser(description='Migrate music.db data to MySQL.')
    parser.add_argument(
        '--source',
        type=Path,
        default=DEFAULT_SOURCE,
        help=f'SQLite database file (default: {DEFAULT_SOURCE})',
    )
    args = parser.parse_args()

    target_url = os.environ.get('DATABASE_URL')
    if not target_url:
        parser.error('Set DATABASE_URL to a mysql+pymysql:// connection URL first.')
    migrate(args.source, target_url)


if __name__ == '__main__':
    main()
