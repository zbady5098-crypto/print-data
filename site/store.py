"""قاعدة البيانات والإعدادات والمسح السنوي. كل شيء يُحفظ في ملف واحد press.db داخل مجلد DATA_DIR."""
import glob, hashlib, hmac, json, os, secrets, shutil, sqlite3, time
from datetime import date, datetime, timedelta

FMT = "%Y-%m-%d %H:%M:%S"

SCHEMA = """
CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN('manager','supervisor','control','worker')),
 code_hash TEXT UNIQUE NOT NULL, sections TEXT, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE sessions(token TEXT PRIMARY KEY, kind TEXT NOT NULL, ref TEXT NOT NULL, name TEXT NOT NULL,
 role TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE login_events(id INTEGER PRIMARY KEY, at TEXT NOT NULL, ip TEXT, success INTEGER NOT NULL, who TEXT);
CREATE TABLE outbox(id INTEGER PRIMARY KEY, at TEXT NOT NULL, to_number TEXT NOT NULL, text TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending', error TEXT);
CREATE TABLE articles(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN('men','women','girls')), ppj REAL, jalad REAL, sheets REAL, mins REAL,
 notes TEXT, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE records(id INTEGER PRIMARY KEY, coll TEXT NOT NULL, day TEXT NOT NULL, data TEXT NOT NULL,
 created_by TEXT NOT NULL, created_at TEXT NOT NULL, deleted_at TEXT, deleted_by TEXT, delete_reason TEXT);
CREATE INDEX records_idx ON records(coll, day);
CREATE TABLE audit_logs(id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, action TEXT NOT NULL,
 table_name TEXT NOT NULL, row_id INTEGER, old_json TEXT, new_json TEXT, reason TEXT);
"""

DEFAULTS = {"wh": "9", "ws": "6", "c1": "", "c2": "", "c3": "", "ns": "9", "nl": "8",
            "wa": "201135851737", "sc": "{}", "retention": "1", "wa_provider": "none", "wa_apikey": "",
            "admin_local_autologin": "1"}


def _tz(name):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        return None


class Ctx:
    def __init__(self, data_dir, tz="Africa/Cairo"):
        os.makedirs(data_dir, exist_ok=True)
        self.dir, self.db, self.tz = data_dir, os.path.join(data_dir, "press.db"), _tz(tz)
        self.secret = _load_secret(data_dir)

    def now(self):                       # بدون معلومات المنطقة الزمنية، بتوقيت المنطقة المضبوطة
        n = datetime.now(self.tz) if self.tz else datetime.now()
        return n.replace(tzinfo=None)

    def today(self): return self.now().date()
    def stamp(self): return self.now().strftime(FMT)

    def conn(self):
        c = sqlite3.connect(self.db, timeout=15, isolation_level=None)
        c.execute("PRAGMA foreign_keys=ON")
        return c


def _load_secret(d):
    env = os.environ.get("SECRET_KEY")
    if env: return env.encode()
    p = os.path.join(d, "secret.key")
    if not os.path.exists(p):
        with open(p, "w") as f: f.write(secrets.token_hex(32))
        try: os.chmod(p, 0o600)
        except OSError: pass
    return open(p).read().strip().encode()


def get(c, k, default=None):
    r = c.execute("select value from settings where key=?", (k,)).fetchone()
    return r[0] if r else DEFAULTS.get(k, default)


def put(c, k, v):
    c.execute("insert into settings values(?,?) on conflict(key) do update set value=excluded.value", (k, str(v)))


def hcode(ctx, code):
    return hmac.new(ctx.secret, str(code).encode(), hashlib.sha256).hexdigest()


def audit(c, ctx, who, action, table, row_id=None, old=None, new=None, reason=None):
    j = lambda x: json.dumps(x, ensure_ascii=False) if x is not None else None
    c.execute("insert into audit_logs(at,who,action,table_name,row_id,old_json,new_json,reason) values(?,?,?,?,?,?,?,?)",
              (ctx.stamp(), who, action, table, row_id, j(old), j(new), reason))


ARCH = """CREATE TABLE IF NOT EXISTS mach_archive(ty TEXT NOT NULL, ym TEXT NOT NULL, prod REAL NOT NULL DEFAULT 0,
 short REAL NOT NULL DEFAULT 0, sur REAL NOT NULL DEFAULT 0, down REAL NOT NULL DEFAULT 0, PRIMARY KEY(ty, ym))"""


RS_SCHEMA = """
CREATE TABLE IF NOT EXISTS rs_items(id INTEGER PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN('tricot','shirab')),
 name TEXT NOT NULL, code TEXT NOT NULL, image TEXT, hash TEXT, created_at TEXT NOT NULL, created_by TEXT NOT NULL,
 deleted_at TEXT, deleted_by TEXT, delete_reason TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS rs_items_code ON rs_items(code) WHERE deleted_at IS NULL;
CREATE TABLE IF NOT EXISTS rs_moves(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES rs_items(id),
 day TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty>0), note TEXT, created_by TEXT NOT NULL, created_at TEXT NOT NULL,
 edited_at TEXT, edited_by TEXT, cancelled_at TEXT, cancelled_by TEXT, cancel_reason TEXT);
CREATE INDEX IF NOT EXISTS rs_moves_item ON rs_moves(item_id);
"""


def init_db(ctx):
    c = ctx.conn()
    c.execute(ARCH)
    c.executescript(RS_SCHEMA)
    if not c.execute("select 1 from sqlite_master where name='settings'").fetchone():
        c.executescript(SCHEMA)
        for k, v in DEFAULTS.items(): put(c, k, v)
    if not c.execute("select 1 from users where role='manager' and active=1").fetchone():
        code = os.environ.get("ADMIN_CODE", "2960")
        c.execute("insert into users(name,role,code_hash,active,created_at) values(?,?,?,1,?)",
                  ("المدير", "manager", hcode(ctx, code), ctx.stamp()))
        if "ADMIN_CODE" not in os.environ:
            print("تنبيه: كود المدير الافتراضي 2960. غيّره من شاشة المستخدمين أو عيّن ADMIN_CODE قبل أول تشغيل.")
    c.close()


# ---------- المسح السنوي ----------
def purge_cutoff(today):
    """كل سنة: بيانات السنة القديمة تُمسح ما عدا آخر شهرين (نوفمبر وديسمبر)،
    وهذان الشهران يُمسحان بعد انتهاء أول 3 شهور (يناير-مارس) من السنة الجديدة.
    أي بيان تاريخه قبل هذا الحد يُمسح."""
    return date(today.year, 1, 1) if today.month >= 4 else date(today.year - 1, 11, 1)


def retention_on(c):
    return get(c, "retention") != "0"


def pre_purge_backup(ctx, keep=2):
    d = os.path.join(ctx.dir, "backups"); os.makedirs(d, exist_ok=True)
    out = os.path.join(d, "pre-purge-" + ctx.now().strftime("%Y%m%d-%H%M%S") + ".db")
    src, dst = ctx.conn(), sqlite3.connect(out)
    try: src.backup(dst)
    finally: dst.close(); src.close()
    for old in sorted(glob.glob(os.path.join(d, "pre-purge-*.db")))[:-keep]: os.remove(old)
    return out


def _carry_balances(c, ctx, cut):
    """الكنترولات والتريكو أرصدة تمتد عبر السنوات: تُجمَّع حركاتها القديمة في سجل افتتاحي واحد لكل نوع (لكل أرتكل ولون)
    تاريخه يوم القطع، فتبقى الأرصدة كما هي بالضبط بعد مسح الحركات القديمة. يرجع عدد السجلات الافتتاحية."""
    ctl, main, tri = {}, {}, {}
    for coll, data in c.execute("select coll,data from records where coll in('ctl','main','tri') and day<? and deleted_at is null", (cut,)):
        r = json.loads(data)
        if coll == "ctl":
            z = ctl.setdefault((r["art"], r["col"], r["t"]), [0, 0]); z[0] += r["qty"]; z[1] += r.get("good", 0)
        elif coll == "main":
            main[(r["art"], r["col"])] = main.get((r["art"], r["col"]), 0) + r["qty"]
        else:
            tri[(r["art"], r["dir"])] = tri.get((r["art"], r["dir"]), 0) + r["qty"]
    n = 0
    def ins(coll, data):
        nonlocal n
        c.execute("insert into records(coll,day,data,created_by,created_at) values(?,?,?,?,?)",
                  (coll, cut, json.dumps({**data, "opening": True}, ensure_ascii=False), "النظام (ترحيل الرصيد)", ctx.stamp())); n += 1
    for (art, col, t), (q, g) in ctl.items():
        if q: ins("ctl", {"t": t, "art": art, "col": col, "qty": q, "good": g if t == "sort" else 0, "m": ""})
    for (art, col), q in main.items():
        if q: ins("main", {"art": art, "col": col, "qty": q})
    for (art, d), q in tri.items():
        if q: ins("tri", {"art": art, "dir": d, "qty": q, "notes": "رصيد مرحّل"})
    return n


def _archive_mach(c, cut):
    """ملخص شهري للمكان الصغير والكبير يبقى بعد مسح التفاصيل اليومية (لا يُمسح أبدًا)."""
    agg = {}
    for (data, day) in c.execute("select data,day from records where coll='mach' and day<? and deleted_at is null", (cut,)):
        r = json.loads(data); z = agg.setdefault((r["ty"], day[:7]), [0, 0, 0, 0])
        for i, k in enumerate(("prod", "short", "sur", "down")): z[i] += r.get(k, 0)
    for (ty, ym), z in agg.items():
        c.execute("insert into mach_archive(ty,ym,prod,short,sur,down) values(?,?,?,?,?,?) on conflict(ty,ym) do update set "
                  "prod=prod+excluded.prod, short=short+excluded.short, sur=sur+excluded.sur, down=down+excluded.down", (ty, ym, *z))
    return len(agg)


def run_purge(ctx):
    """يرجع عدد السجلات التي مُسحت. تُؤخذ نسخة احتياطية كاملة قبل أي مسح."""
    c = ctx.conn()
    try:
        if not retention_on(c): return 0
        cut = purge_cutoff(ctx.today()).isoformat()
        n = c.execute("select count(*) from records where day<?", (cut,)).fetchone()[0]
        if n:
            pre_purge_backup(ctx)
            c.execute("BEGIN IMMEDIATE")
            carried = _carry_balances(c, ctx, cut)
            _archive_mach(c, cut)
            c.execute("delete from records where day<?", (cut,))
            audit(c, ctx, "النظام", "purge", "records", None, None, {"deleted": n, "before": cut, "opening_records": carried}, "المسح السنوي")
            c.execute("COMMIT")
        old = (ctx.now() - timedelta(days=180)).strftime(FMT)
        c.execute("delete from login_events where at<?", (old,))
        c.execute("delete from sessions where created_at<?", ((ctx.now() - timedelta(days=2)).strftime(FMT),))
        c.execute("delete from outbox where at<?", ((ctx.now() - timedelta(days=90)).strftime(FMT),))
        return n
    finally:
        c.close()


def purge_loop(ctx, hours=12):
    while True:
        try:
            n = run_purge(ctx)
            if n: print(f"المسح السنوي: تم مسح {n} سجل")
        except Exception as e:
            print("تعذر المسح السنوي:", e)
        time.sleep(hours * 3600)
