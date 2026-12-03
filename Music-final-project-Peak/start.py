import sys

try:
    from website import create_app
except ModuleNotFoundError as e:
    print("Missing dependencies: try running './setup_and_run.sh' (macOS/Linux), 'setup_and_run.bat' (Windows), or run 'python setup_and_run.py' to create a venv and install requirements; or install requirements manually with 'pip install -r requirements.txt'")
    raise

app = create_app()

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Start the dev server with optional host/port')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to (default: 0.0.0.0 for LAN access)')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to (default: 5000)')
    parser.add_argument('--no-debug', dest='debug', action='store_false', help='Disable debug mode (enabled by default)')
    parser.set_defaults(debug=True)
    args = parser.parse_args()

    host = args.host
    port = args.port
    debug = args.debug

    # If running inside IDLE (python's bundled GUI), disable Flask's debug/reloader for compatibility
    try:
        if 'idlelib' in sys.modules:
            print("Detected IDLE environment; disabling Flask debug/reloader for compatibility")
            debug = False
    except Exception:
        pass

    print(f"Starting development server at http://{host}:{port} (debug={'on' if debug else 'off'})")
    # use_reloader only when debug is on to avoid spawning child processes (which breaks in some GUIs)
    app.run(host=host, port=port, debug=debug, use_reloader=bool(debug))
