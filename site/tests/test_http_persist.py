"""اختبار الثبات عبر HTTP: تسجيل بيانات ثم إيقاف الخادم بالكامل وتشغيله من جديد والتأكد أن كل شيء موجود."""
import http.client, json, os, subprocess, sys, tempfile, time
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D, PORT = tempfile.mkdtemp(), 8124
env = dict(os.environ, DATA_DIR=D, PORT=str(PORT), PYTHONUTF8="1", ADMIN_CODE="4321")
env.pop("SECRET_KEY", None)

def start():
    p = subprocess.Popen([sys.executable, "server.py"], cwd=HERE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for _ in range(50):
        try: http.client.HTTPConnection("localhost", PORT, timeout=1).request("GET", "/healthz"); return p
        except OSError: time.sleep(0.2)
    raise SystemExit("الخادم لم يبدأ")

def call(method, path, body=None, cookie=None, host="192.168.1.5:8124"):
    c = http.client.HTTPConnection("localhost", PORT, timeout=5)
    h = {"Host": host, "Content-Type": "application/json"}
    if cookie: h["Cookie"] = cookie
    c.request(method, path, json.dumps(body) if body is not None else None, h)
    r = c.getresponse(); b = r.read()
    return r.status, (json.loads(b) if b[:1] in (b"{", b"[") else b), r.getheader("Set-Cookie"), r

def login(code):
    st, b, ck, _ = call("POST", "/api/login", {"code": code}); assert st == 200, (st, b); return ck.split(";")[0]

p = start()
assert call("GET", "/api/data")[0] == 401
assert call("POST", "/api/login", {"code": "111"})[0] == 401                  # كود المدير الافتراضي لا يعمل مع ADMIN_CODE
mg = login("4321")
assert call("POST", "/api/articles", {"code": "A100", "kind": "men", "ppj": 12}, mg)[0] == 200
assert call("POST", "/api/settings", {"sc": {"small": "202"}, "c1": "أحمر"}, mg)[0] == 200
sm = login("202")
assert call("POST", "/api/rec", {"coll": "mach", "ty": "small", "prod": 1000, "short": 50, "sur": 0, "down": 1}, sm)[0] == 200
assert call("POST", "/api/rec", {"coll": "ctl", "t": "recv", "art": "A100", "col": "c1", "qty": 5}, sm)[0] == 403
assert call("POST", "/api/settings", {"wh": 5}, sm)[0] == 403
st, b, _, r = call("GET", "/api/data", cookie=sm); assert st == 200 and len(b["rec"]["mach"]) == 1
for h in ("Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options"): assert r.getheader(h), h
assert call("POST", "/api/rec", None, sm)[0] in (200, 400)                    # لا انهيار مع جسم فارغ
# JSON فاسد وحجم زائد
c = http.client.HTTPConnection("localhost", PORT); c.request("POST", "/api/login", "{bad", {"Content-Type": "application/json"}); assert c.getresponse().status == 400
p.terminate(); p.wait()                                                       # إغلاق الموقع بالكامل
p = start()                                                                    # فتحه من جديد
st, b, _, _ = call("GET", "/api/data", cookie=sm)                              # حتى الجلسة تبقى
assert st == 200 and b["rec"]["mach"][0]["prod"] == 1000 and b["articles"][0]["code"] == "A100"
mg = login("4321"); d = call("GET", "/api/data", cookie=mg)[1]; assert d["settings"]["c1"] == "أحمر" and d["settings"]["sc"] == {"small": "202"}
assert login("202")
assert os.path.exists(os.path.join(D, "backups")) and os.listdir(os.path.join(D, "backups"))
p.terminate(); p.wait(); err = p.stderr.read().decode()
assert "Traceback" not in err, err
print("اختبار الثبات نجح: البيانات والجلسات والإعدادات موجودة بعد إغلاق الموقع وفتحه من جديد")
