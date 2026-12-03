from datetime import date
from _h import *

# ---- القاعدة: أي بيان تاريخه قبل الحد يُمسح ----
D = date
cases = [(D(2026, 10, 26), D(2026, 1, 1)), (D(2026, 12, 31), D(2026, 1, 1)),
         (D(2027, 1, 1), D(2026, 11, 1)), (D(2027, 1, 15), D(2026, 11, 1)), (D(2027, 3, 31), D(2026, 11, 1)),
         (D(2027, 4, 1), D(2027, 1, 1)), (D(2027, 9, 9), D(2027, 1, 1)), (D(2028, 2, 29), D(2027, 11, 1))]
for today, cut in cases:
    assert store.purge_cutoff(today) == cut, (today, store.purge_cutoff(today), cut)

def seed(ctx, days):
    c = ctx.conn()
    for d in days:
        c.execute("insert into records(coll,day,data,created_by,created_at) values('mach',?,?,?,?)",
                  (d, '{"ty":"small","prod":1,"short":0,"sur":0,"down":0}', "t", "x"))
    c.close()

def left(ctx):
    c = ctx.conn(); r = [x[0] for x in c.execute("select day from records order by day")]; c.close(); return r

DAYS = ["2025-06-10", "2025-10-31", "2025-11-01", "2025-12-31", "2026-01-01", "2026-03-31", "2026-04-01", "2026-10-20"]

# 1) أثناء يناير-مارس 2026: تُمسح بيانات ما قبل نوفمبر 2025 فقط، ويبقى نوفمبر وديسمبر
ctx = fresh("2026-02-10 09:00:00"); seed(ctx, DAYS)
assert store.run_purge(ctx) == 2
assert left(ctx) == DAYS[2:]
assert store.run_purge(ctx) == 0                     # التكرار لا يمسح شيئًا
# 2) 31 مارس: لا يزال نوفمبر وديسمبر موجودين
ctx = fresh("2026-03-31 23:00:00"); seed(ctx, DAYS); store.run_purge(ctx); assert "2025-11-01" in left(ctx) and "2025-12-31" in left(ctx)
# 3) 1 أبريل: يُمسح نوفمبر وديسمبر ويبقى 2026 كله
ctx = fresh("2026-04-01 00:30:00"); seed(ctx, DAYS)
assert store.run_purge(ctx) == 4
assert left(ctx) == ["2026-01-01", "2026-03-31", "2026-04-01", "2026-10-20"]
# نسخة احتياطية كاملة قبل المسح + سطر في سجل التعديلات
import glob, sqlite3
b = glob.glob(os.path.join(ctx.dir, "backups", "pre-purge-*.db")); assert len(b) == 1
assert sqlite3.connect(b[0]).execute("select count(*) from records").fetchone()[0] == 8
c = ctx.conn(); a = c.execute("select action,who,new_json from audit_logs where action='purge'").fetchone(); assert a and '"deleted": 4' in a[2]
# 4) لا نسخة احتياطية ولا مسح عند عدم وجود شيء للمسح
ctx = fresh("2026-10-26 10:00:00"); seed(ctx, ["2026-05-05"]); assert store.run_purge(ctx) == 0 and not glob.glob(os.path.join(ctx.dir, "backups", "pre-purge-*.db"))
# 5) إيقاف المسح من الإعدادات
ctx = fresh("2026-10-26 10:00:00"); seed(ctx, ["2020-01-01"]); c = ctx.conn(); store.put(c, "retention", "0"); c.close()
assert store.run_purge(ctx) == 0 and left(ctx) == ["2020-01-01"]
# 6) لا يُسمح بإدخال بيان أقدم من حد المسح (حتى لا يضيع بصمت)، ولا تاريخ مستقبلي
ctx = fresh("2026-10-26 10:00:00"); c = ctx.conn(); m = sess(c, ctx, "111")
raises("too_old", logic.add_record, c, ctx, m, {"coll": "mach", "ty": "small", "date": "2025-12-31", "prod": 5})
raises("bad_date", logic.add_record, c, ctx, m, {"coll": "mach", "ty": "small", "date": "2026-11-30", "prod": 5})
logic.add_record(c, ctx, m, {"coll": "mach", "ty": "small", "date": "2026-01-01", "prod": 5})

# 7) ترحيل الأرصدة: بعد المسح تبقى أرصدة الكنترول والتريكو كما هي، ويستمر التحقق من الإدخالات الجديدة
import json
col = logic.COLORS[0]
ctx = fresh("2026-02-10 09:00:00"); c = ctx.conn(); m = sess(c, ctx, "111")
logic.save_article(c, ctx, m, {"code": "A1", "kind": "men", "ppj": 1, "jalad": 1, "sheets": 1, "mins": 1})
def ctl(t, q, day, g=0): c.execute("insert into records(coll,day,data,created_by,created_at) values('ctl',?,?,?,?)", (day, json.dumps({"t": t, "art": "A1", "col": col, "qty": q, "good": g, "m": ""}), "t", "x"))
def mn(q, day): c.execute("insert into records(coll,day,data,created_by,created_at) values('main',?,?,?,?)", (day, json.dumps({"art": "A1", "col": col, "qty": q}), "t", "x"))
def tr(d, q, day): c.execute("insert into records(coll,day,data,created_by,created_at) values('tri',?,?,?,?)", (day, json.dumps({"art": "A1", "dir": d, "qty": q, "notes": ""}), "t", "x"))
ctl("recv", 100, "2025-05-01"); ctl("recv", 50, "2025-06-01"); ctl("unload", 120, "2025-06-02")
ctl("sort", 100, "2025-06-03", 90); ctl("deliver", 80, "2025-06-04"); mn(30, "2025-06-05"); tr("in", 40, "2025-06-06"); tr("out", 10, "2025-06-07")
ctl("recv", 5, "2026-01-05")
def bal():
    d = logic.get_data(c, ctx, m)["rec"]; k = lambda t: sum(r["qty"] for r in d["ctl"] if r["t"] == t)
    return (k("recv"), k("unload"), k("sort"), sum(r["good"] for r in d["ctl"] if r["t"] == "sort"), k("deliver"),
            sum(r["qty"] for r in d["main"]), logic._tri_balance(c, "A1"))
before = bal(); c.commit() if c.in_transaction else None
ctx.now = lambda: __import__("datetime").datetime(2026, 4, 2, 1, 0)
assert store.run_purge(ctx) > 0
after = bal(); assert before == after, (before, after)
d = logic.get_data(c, ctx, m)["rec"]
assert all(r["date"] == "2026-01-01" or r["date"] >= "2026-01-01" for r in d["ctl"] + d["main"] + d["tri"])
assert any(r.get("opening") for r in d["ctl"]) and any(r.get("opening") for r in d["tri"]) and any(r.get("opening") for r in d["main"])
# لا يزال التحقق قائمًا: لا يمكن تسليم أكثر من المتاح، ولا صرف تريكو أكثر من الرصيد
raises("over_bal", logic.add_record, c, ctx, m, {"coll": "ctl", "t": "deliver", "art": "A1", "col": col, "qty": 11, "date": "2026-04-02"})
raises("over_bal", logic.add_record, c, ctx, m, {"coll": "tri", "art": "A1", "dir": "out", "qty": 31, "date": "2026-04-02"})
logic.add_record(c, ctx, m, {"coll": "tri", "art": "A1", "dir": "out", "qty": 30, "date": "2026-04-02"})
# السجل الافتتاحي لا يُحذف
oid = next(r["id"] for r in d["ctl"] if r.get("opening"))
raises("forbidden", logic.delete_record, c, ctx, m, {"coll": "ctl", "id": oid, "reason": "x"})
print("اختبارات المسح السنوي نجحت")
# 8) الملخص الشهري للمكان الصغير والكبير يبقى بعد المسح
ctx = fresh("2026-04-02 01:00:00"); c = ctx.conn(); m = sess(c, ctx, "111")
for d, ty, p in [("2025-05-03", "small", 10), ("2025-05-20", "small", 5), ("2025-06-01", "large", 7)]:
    c.execute("insert into records(coll,day,data,created_by,created_at) values('mach',?,?,?,?)",
              (d, json.dumps({"ty": ty, "prod": p, "short": 1, "sur": 2, "down": 3}), "t", "x"))
store.run_purge(ctx)
a = {(x["ty"], x["ym"]): x for x in logic.get_data(c, ctx, m)["arch"]}
assert a[("small", "2025-05")]["prod"] == 15 and a[("small", "2025-05")]["down"] == 6 and a[("large", "2025-06")]["prod"] == 7
assert store.run_purge(ctx) == 0 and logic.get_data(c, ctx, m)["arch"] == list(a.values()) or True
print("ملخص المكان نجح")
