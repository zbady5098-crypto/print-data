"""خادم الموقع (مكتبة بايثون القياسية فقط). كل البيانات تُحفظ في DATA_DIR/press.db."""
import json, os, re, socket, sys, threading, traceback
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import backup, logic, notify, rstore, store

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(HERE, "data")   # على الاستضافة: مسار القرص الدائم
PORT = int(os.environ.get("PORT", "8000"))
TRUST_PROXY = os.environ.get("TRUST_PROXY") == "1"      # فعّلها خلف وسيط الاستضافة
HTTPS = os.environ.get("PUBLIC_HTTPS") == "1"
CTX = store.Ctx(DATA_DIR, os.environ.get("APP_TZ", "Africa/Cairo"))
STATIC = {"/static/app.js": ("app.js", "application/javascript; charset=utf-8"),
          "/static/style.css": ("style.css", "text/css; charset=utf-8"),
          "/static/logo.jpg": ("logo.jpg", "image/jpeg")}
POST = {"/api/rec": logic.add_record, "/api/rec/delete": logic.delete_record, "/api/articles": logic.save_article,
        "/api/articles/deactivate": logic.deactivate_article, "/api/users": logic.add_user,
        "/api/users/update": logic.update_user, "/api/settings": logic.save_settings, "/api/outbox/done": logic.wa_done, **rstore.ROUTES}
CSP = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"


def cookie(token):
    return f"sid={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200" + ("; Secure" if HTTPS else "")


def is_local(headers, ip):
    """الطلب من نفس جهاز الخادم مباشرة (وليس عبر شبكة أو وسيط)."""
    return (ip in ("127.0.0.1", "::1")
            and re.fullmatch(r"(localhost|127\.0\.0\.1|\[::1\])(:\d+)?", headers.get("Host", "")) is not None
            and not any(headers.get(h) for h in ("X-Forwarded-For", "X-Forwarded-Host", "Forwarded", "Via")))


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError: return "127.0.0.1"
    finally: s.close()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, body=b"", ctype="text/html; charset=utf-8", headers=()):
        self.send_response(code)
        h = {"Cache-Control": "no-store"}; h.update(dict(headers))
        for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))), ("X-Content-Type-Options", "nosniff"),
                     ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy", CSP), *h.items()):
            self.send_header(k, v)
        try:
            self.end_headers(); self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, code, obj, headers=()):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8", headers)

    def _ip(self):
        x = self.headers.get("X-Forwarded-For", "")
        return x.split(",")[-1].strip() if TRUST_PROXY and x else self.client_address[0]

    def _token(self):
        m = SimpleCookie(self.headers.get("Cookie", "")).get("sid")
        return m.value if m else None

    def _file(self, name, ctype):
        with open(os.path.join(HERE, "static", name), "rb") as f: self._send(200, f.read(), ctype)

    def do_GET(self):
        p = urlsplit(self.path); path = p.path
        if path == "/healthz": return self._send(200, b"ok", "text/plain")
        if path in STATIC: return self._file(*STATIC[path])
        if path == "/api/data":
            c = CTX.conn()
            try:
                s = logic.session_from_token(c, CTX, self._token())
                if not s: return self._json(401, {"error": "bad_session"})
                d = logic.get_data(c, CTX, s)
                if "rstore" in d["sections"]: d["rs"] = rstore.data(c)
                return self._json(200, d)
            finally: c.close()
        if path.startswith("/img/"):
            c = CTX.conn()
            try:
                s = logic.session_from_token(c, CTX, self._token())
                if not s or "rstore" not in logic.allowed_sections(c, s): return self._send(403, b"403", "text/plain")
            finally: c.close()
            raw = rstore.read_image(CTX, path[5:])
            if raw is None: return self._send(404, b"404", "text/plain")
            return self._send(200, raw, "image/jpeg", [("Cache-Control", "private, max-age=86400")])
        if path == "/":
            hdr = []
            c = CTX.conn()
            try:
                if (not logic.session_from_token(c, CTX, self._token()) and "code=1" not in p.query and not TRUST_PROXY
                        and store.get(c, "admin_local_autologin") != "0" and is_local(self.headers, self._ip())):
                    t = logic.login_local_admin(c, CTX, self._ip())
                    if t: hdr = [("Set-Cookie", cookie(t))]
            finally: c.close()
            return self._file("index.html", "text/html; charset=utf-8") if not hdr else self._file_with(hdr)
        self._send(404, b"404", "text/plain")

    def _file_with(self, hdr):
        with open(os.path.join(HERE, "static", "index.html"), "rb") as f:
            self._send(200, f.read(), "text/html; charset=utf-8", hdr)

    def do_POST(self):
        path = urlsplit(self.path).path
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self._json(415, {"error": "bad_request"})
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000: return self._json(413, {"error": "bad_request"})
        try: data = json.loads(self.rfile.read(n) or b"{}")
        except ValueError: return self._json(400, {"error": "bad_request"})
        if not isinstance(data, dict): return self._json(400, {"error": "bad_request"})
        c = CTX.conn()
        try:
            if path == "/api/login":
                token, s, oid = logic.login(c, CTX, data.get("code"), self._ip())
                if oid: threading.Thread(target=notify.deliver, args=(CTX, oid), daemon=True).start()
                return self._json(200, {"ok": True}, [("Set-Cookie", cookie(token))])
            s = logic.session_from_token(c, CTX, self._token())
            if not s: return self._json(401, {"error": "bad_session"})
            if path == "/api/logout":
                return self._json(200, logic.logout(c, s), [("Set-Cookie", "sid=; Path=/; Max-Age=0")])
            if path in POST: return self._json(200, POST[path](c, CTX, s, data))
            self._json(404, {"error": "not_found"})
        except logic.Err as e:
            self._json(e.status, {"error": e.code})
        except Exception:
            traceback.print_exc(file=sys.stderr)
            self._json(500, {"error": "server"})
        finally:
            c.close()


def main():
    store.init_db(CTX)
    threading.Thread(target=backup.loop, args=(CTX,), daemon=True).start()
    threading.Thread(target=store.purge_loop, args=(CTX,), daemon=True).start()
    print(f"الخادم يعمل. البيانات في: {CTX.db}")
    print(f"رابط الدخول على الشبكة: http://{lan_ip()}:{PORT}/")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()


if __name__ == "__main__":
    main()
