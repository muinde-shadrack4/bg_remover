import os
import uuid
import time
import cgi
from http.server import SimpleHTTPRequestHandler
from http.cookies import SimpleCookie
from rembg import remove, new_session

from config import (
    BASE_DIR,
    STATIC_DIR,
    UPLOAD_DIR,
    RESULT_DIR,
    TRIAL_DURATION,
    PERMANENT_PREMIUM_KEY
)

# Force CPU (prevents CUDA crash)
SESSION = new_session("u2net", providers=["CPUExecutionProvider"])


class SecureBackgroundRemoverHandler(SimpleHTTPRequestHandler):

    def set_trial_cookie(self):
        c = SimpleCookie()
        c["trial_start"] = str(int(time.time()))
        c["trial_start"]["path"] = "/"
        c["trial_start"]["httponly"] = True
        c["trial_start"]["samesite"] = "Lax"
        self._trial_cookie = c

    def get_trial_time(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        if "trial_start" in cookie:
            try:
                return int(cookie["trial_start"].value)
            except:
                return None
        return None

    def has_access(self):
        if self.headers.get("X-Premium-Key") == PERMANENT_PREMIUM_KEY:
            return True, "premium"

        start = self.get_trial_time()
        if start is None:
            self.set_trial_cookie()
            return True, "trial"

        if time.time() - start < TRIAL_DURATION:
            return True, "trial"

        return False, "expired"

    # ---------------- GET ----------------
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self.serve_file("templates/index.html")

        if self.path == "/expired":
            return self.serve_file("templates/expired.html")

        if self.path.startswith("/static/"):
            return super().do_GET()

        if self.path.startswith("/results/"):
            filename = os.path.basename(self.path)
            filepath = os.path.join(RESULT_DIR, filename)

            if os.path.exists(filepath):
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header(
                    "Content-Disposition",
                    f'attachment; filename="{filename}"'
                )
                self.end_headers()
                with open(filepath, "rb") as f:
                    self.wfile.write(f.read())
                return

        self.send_response(404)
        self.end_headers()

    # ---------------- POST ----------------
    def do_POST(self):
        if self.path != "/upload":
            self.send_response(404)
            self.end_headers()
            return

        allowed, _ = self.has_access()
        if not allowed:
            self.send_response(303)
            self.send_header("Location", "/expired")
            self.end_headers()
            return

        try:
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    "REQUEST_METHOD": "POST",
                    "CONTENT_TYPE": self.headers.get("Content-Type"),
                },
            )

            if "file" not in form or not form["file"].file:
                raise ValueError("No file uploaded")

            filename = form["file"].filename.lower()
            if not filename.endswith((".png", ".jpg", ".jpeg", ".webp")):
                raise ValueError("Invalid file type")

            data = form["file"].file.read(30_000_000)
            if not data:
                raise ValueError("Empty file")

            output = remove(data, session=SESSION)

            uid = uuid.uuid4().hex[:12]
            result_name = f"pixelcut_{uid}.png"
            result_path = os.path.join(RESULT_DIR, result_name)

            with open(result_path, "wb") as f:
                f.write(output)

            # Cleanup old files
            files = sorted(
                [f for f in os.listdir(RESULT_DIR) if f.startswith("pixelcut_")],
                key=lambda x: os.path.getctime(os.path.join(RESULT_DIR, x))
            )
            for old in files[:-50]:
                os.remove(os.path.join(RESULT_DIR, old))

            days_left = max(
                0,
                (TRIAL_DURATION - (time.time() - (self.get_trial_time() or time.time()))) // 86400
            )

            html = f"""
            <html>
            <body style="background:#0f0f0f;color:white;font-family:sans-serif;text-align:center">
                <h2>Background Removed!</h2>
                <p>Trial days left: {days_left}</p>
                <img src="/static/results/{result_name}" style="max-width:90%;border-radius:16px">
                <br><br>
                <a href="/results/{result_name}" download>Download PNG</a><br><br>
                <a href="/">Remove Another</a>
            </body>
            </html>
            """

            self.send_response(200)
            if hasattr(self, "_trial_cookie"):
                self.send_header(
                    "Set-Cookie",
                    self._trial_cookie.output(header="", sep="")
                )
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode())

        except Exception as e:
            print("ERROR:", e)
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Bad request")

    # ---------------- FILE SERVER ----------------
    def serve_file(self, rel_path):
        base = os.path.realpath(BASE_DIR)
        full_path = os.path.realpath(os.path.join(base, rel_path))

        if not full_path.startswith(base) or not os.path.isfile(full_path):
            self.send_response(404)
            self.end_headers()
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        with open(full_path, "rb") as f:
            self.wfile.write(f.read())
