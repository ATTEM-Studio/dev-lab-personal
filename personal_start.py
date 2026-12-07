"""Start DEV LAB on loopback only; optionally open the personal workspace."""
import argparse
import webbrowser
from threading import Thread
from wsgiref.simple_server import make_server

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    from server import application
    try:
        with make_server("127.0.0.1", args.port, application) as http:
            url=f"http://127.0.0.1:{http.server_port}/personal"
            print(f"DEV LAB Personal: {url}", flush=True)
            if not args.no_browser:
                Thread(target=webbrowser.open, args=(url,), daemon=True).start()
            try:
                http.serve_forever()
            except KeyboardInterrupt:
                pass
    except OSError as exc:
        parser.exit(1, f"Could not start DEV LAB. Try --port 8001. ({exc})\n")

if __name__ == "__main__": main()
