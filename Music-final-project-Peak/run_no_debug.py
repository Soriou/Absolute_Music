"""IDLE-friendly launcher: starts the Flask app with debug and reloader disabled.

Run with:
    python run_no_debug.py

Or from IDLE shell:
    import run_no_debug
    run_no_debug.run()
"""
from website import create_app

app = create_app()


def run(host: str = '127.0.0.1', port: int = 5000):
    """Start app with debug=False and no reloader for compatibility with GUI tools."""
    print(f"Starting Flask app (debug off, no reloader) at http://{host}:{port}")
    app.run(host=host, port=port, debug=False, use_reloader=False)


if __name__ == '__main__':
    run()
