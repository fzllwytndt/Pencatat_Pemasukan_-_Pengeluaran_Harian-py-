"""
run_server.py

Start server using waitress (production-like) if available, otherwise fall back to Flask's built-in server.
"""
import os
import time
import threading
import urllib.request
import webbrowser
try:
    from app import create_app
except Exception:
    # In case the import itself fails, raise to show the traceback
    raise

USE_WAITRESS = True
HOST = os.environ.get('HOST', '127.0.0.1')
PORT = int(os.environ.get('PORT', 1998))
AUTO_OPEN = os.environ.get('AUTO_OPEN_BROWSER', '0') in ('1','true','True')


def _poll_until_ready(url, timeout=10.0, interval=0.2):
    """Poll `url` until it responds or timeout. Returns True if ready."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if resp.status in (200, 301, 302, 403):
                    return True
        except Exception:
            pass
        time.sleep(interval)
    return False


def main():
    start = time.time()
    print('Initializing application...')
    app = create_app()
    print(f'Application initialized in {time.time()-start:.2f}s')

    url = f'http://{HOST}:{PORT}/'

    if USE_WAITRESS:
        try:
            from waitress import serve

            def _serve():
                serve(app, host=HOST, port=PORT)

            print(f"Starting waitress on {url} (serving in background thread)")
            t = threading.Thread(target=_serve, daemon=True)
            t.start()

            ready = _poll_until_ready(url, timeout=8.0)
            if ready:
                print(f'Server is ready at {url}')
                if AUTO_OPEN:
                    try:
                        webbrowser.open(url)
                    except Exception:
                        pass
                # join the thread to keep process alive
                t.join()
            else:
                print('Server did not respond within timeout; it may still be starting. Check logs or try opening the URL manually.')
                t.join()

        except Exception as e:
            print('Waitress not available or failed to start, falling back to Flask dev server:', e)
            app.run(debug=False, host=HOST, port=PORT)
    else:
        app.run(debug=False, host=HOST, port=PORT)


if __name__ == '__main__':
    main()
