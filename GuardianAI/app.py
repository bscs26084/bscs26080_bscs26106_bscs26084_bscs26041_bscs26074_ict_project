"""Local GuardianAI classroom prototype server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, unquote
from threading import Lock
from datetime import datetime, timezone
import argparse
import json
import time
import model
import email_oauth

ROOT = Path(__file__).resolve().parent
SNAPSHOT_DIR = ROOT / "Snapshots"
ESTIMATOR = None
REPORT = None
DETECTOR = None
DETECT_LOCK = Lock()
SNAPSHOT_LOCK = Lock()
SOS_LOCK = Lock()
LAST_SOS_EMAIL = 0.0
SOS_COOLDOWN_SECONDS = 30
AUTO_EMAIL_LOCK = Lock()
LAST_AUTO_EMAIL = 0.0
AUTO_EMAIL_COOLDOWN_SECONDS = 180


def decode_jpeg(data):
    """Validate and decode a bounded JPEG frame."""
    if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
        raise ValueError("The uploaded frame is not a valid JPEG image.")
    import cv2
    import numpy as np
    frame = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError("The JPEG image could not be decoded.")
    height, width = frame.shape[:2]
    if width < 64 or height < 64 or width > 1280 or height > 1280:
        raise ValueError("Image dimensions must be between 64 and 1280 pixels.")
    return frame


def detect_person(data):
    global DETECTOR
    with DETECT_LOCK:
        if DETECTOR is None:
            import cv2
            DETECTOR = cv2.HOGDescriptor()
            DETECTOR.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        frame = decode_jpeg(data)
        height, width = frame.shape[:2]
        if width < 64 or height < 128:
            return {"boxes": []}
        import cv2
        boxes, _ = DETECTOR.detectMultiScale(frame, winStride=(8, 8), padding=(8, 8), scale=1.05)
        return {"boxes": [[float(x / width), float(y / height), float(bw / width), float(bh / height)] for x, y, bw, bh in boxes]}


def save_snapshot(data):
    decode_jpeg(data)
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    with SNAPSHOT_LOCK:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%fZ")
        filename = f"{stamp}.jpg"
        counter = 1
        destination = SNAPSHOT_DIR / filename
        while destination.exists():
            filename = f"{stamp}_{counter:02d}.jpg"
            destination = SNAPSHOT_DIR / filename
            counter += 1
        with destination.open("xb") as image_file:
            image_file.write(data)
    return {"filename": filename}


def list_snapshots():
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(SNAPSHOT_DIR.glob("*.jpg"), key=lambda item: item.name, reverse=True)
    return {"count": len(files), "items": [{"name": item.name, "bytes": item.stat().st_size} for item in files[:12]]}


def send_sos():
    global LAST_SOS_EMAIL
    with SOS_LOCK:
        now = time.monotonic()
        remaining = SOS_COOLDOWN_SECONDS - (now - LAST_SOS_EMAIL) if LAST_SOS_EMAIL > 0 else 0
        if remaining > 0:
            raise RuntimeError(f"Please wait {int(remaining) + 1} seconds before sending another SOS email.")
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        result = email_oauth.send_sos_email(timestamp)
        LAST_SOS_EMAIL = now
        return result


def process_automatic_event(payload):
    """Classify a camera-observed demo boundary crossing; email only on opt-in urgent review."""
    global LAST_AUTO_EMAIL
    if not isinstance(payload, dict) or set(payload) != {"event", "send_email"}:
        raise ValueError("Expected event fields and send_email option.")
    if type(payload["send_email"]) is not bool:
        raise ValueError("send_email must be true or false.")
    result = model.predict(ESTIMATOR, payload["event"])
    email_result = {"attempted": False, "sent": False, "message": "Automatic email is off."}
    if result["decision"] == "urgent_review" and payload["send_email"]:
        with AUTO_EMAIL_LOCK:
            now = time.monotonic()
            remaining = AUTO_EMAIL_COOLDOWN_SECONDS - (now - LAST_AUTO_EMAIL) if LAST_AUTO_EMAIL > 0 else 0
            if remaining > 0:
                email_result = {"attempted": False, "sent": False,
                                "message": f"Email cooldown active; try again in {int(remaining) + 1} seconds."}
            else:
                timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                try:
                    sent = email_oauth.send_exit_review_email(timestamp, result["reason"])
                    LAST_AUTO_EMAIL = now
                    email_result = {"attempted": True, "sent": True,
                                    "message": f"Review notification sent to {sent['recipient']}."}
                except Exception as exc:
                    email_result = {"attempted": True, "sent": False,
                                    "message": f"Decision created; email failed: {str(exc)[:180]}"}
    return {"decision": result, "email": email_result}


class Handler(BaseHTTPRequestHandler):
    def send_content(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, data, status=200):
        self.send_content(json.dumps(data).encode("utf-8"), "application/json", status)

    def check_origin(self):
        origin = self.headers.get("Origin")
        if origin and origin != "http://" + self.headers.get("Host", ""):
            self.send_json({"error": "Cross-origin requests are not allowed."}, 403)
            return False
        return True

    def do_GET(self):
        path = urlparse(self.path).path
        assets = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/ui.js": ("ui.js", "application/javascript; charset=utf-8"),
        }
        if path in assets:
            name, content_type = assets[path]
            self.send_content((ROOT / "static" / name).read_bytes(), content_type)
        elif path == "/api/report":
            self.send_json(REPORT)
        elif path == "/api/email-status":
            self.send_json({
                "configured": (ROOT / "credentials.json").is_file() and (ROOT / "token.json").is_file(),
                "recipient": email_oauth.RECIPIENT or "Not configured",
            })
        elif path == "/api/snapshots":
            self.send_json(list_snapshots())
        elif path.startswith("/snapshots/"):
            filename = unquote(path.removeprefix("/snapshots/"))
            if not filename or Path(filename).name != filename or not filename.endswith(".jpg"):
                self.send_json({"error": "Not found"}, 404)
                return
            image_path = SNAPSHOT_DIR / filename
            if not image_path.is_file():
                self.send_json({"error": "Not found"}, 404)
                return
            self.send_content(image_path.read_bytes(), "image/jpeg")
        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        if not self.check_origin():
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValueError("Invalid payload size.")
            data = self.rfile.read(length)
            if path == "/api/predict":
                self.send_json(model.predict(ESTIMATOR, json.loads(data)))
            elif path == "/api/detect":
                self.send_json(detect_person(data))
            elif path == "/api/snapshot":
                if self.headers.get_content_type() != "image/jpeg":
                    raise ValueError("Snapshots must be sent as JPEG images.")
                self.send_json(save_snapshot(data))
            elif path == "/api/snapshots/clear":
                json.loads(data)
                SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
                deleted = 0
                with SNAPSHOT_LOCK:
                    for item in SNAPSHOT_DIR.glob("*.jpg"):
                        item.unlink(missing_ok=True)
                        deleted += 1
                self.send_json({"deleted": deleted})
            elif path == "/api/sos":
                json.loads(data)
                try:
                    self.send_json(send_sos())
                except RuntimeError as exc:
                    self.send_json({"sent": False, "message": str(exc)}, 503)
                except Exception as exc:
                    print("SOS email error:", type(exc).__name__, str(exc)[:250])
                    self.send_json({"sent": False, "message": str(exc)[:250]}, 502)
            elif path == "/api/automatic-event":
                payload = json.loads(data)
                self.send_json(process_automatic_event(payload))
            else:
                self.send_json({"error": "Not found"}, 404)
        except ImportError:
            self.send_json({"error": "Install the project requirements to enable this feature."}, 503)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self.send_json({"error": str(exc)}, 400)
        except Exception as exc:
            print("Request error:", type(exc).__name__, str(exc)[:250])
            self.send_json({"error": "Processing failed."}, 500)

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    ESTIMATOR, REPORT = model.train()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"GuardianAI is running at http://127.0.0.1:{args.port} (Ctrl+C to stop)", flush=True)
    print(f"Snapshots folder: {SNAPSHOT_DIR}", flush=True)
    print(f"OAuth client file present: {(ROOT / 'credentials.json').is_file()}", flush=True)
    print(f"SOS/Review email recipient configured: {bool(email_oauth.RECIPIENT)}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
