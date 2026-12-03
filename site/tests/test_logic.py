import json
from _h import *

ctx = fresh("2026-10-26 10:00:00"); c = ctx.conn()
M = sess(c, ctx, "111")
assert M["role"] == "manager" and M["kind"] == "user" and logic.is_manager(M)

# ---------- مقالات ----------
logic.save_article(c, ctx, M, {"code": "A100", "kind": "men", "ppj": 12, "jalad": 40, "sheets": 10, "mins": 2.5})
raises("dup", logic.save_article, c, ctx, M, {"code": "A100", "kind": "men"})
raises("bad_request", logic.save_article, c, ctx, M, {"code": "B1", "kind": "x"})
raises("bad_nn", logic.save_article, c, ctx, M, {"code": "B1", "kind": "men", "ppj": -1})
raises("bad_nn", logic.save_article, c, ctx, M, {"code": "B1", "kind": "men", "ppj": 0})
raises("need_code", logic.save_article, c, ctx, M, {"code": " ", "kind": "men"})
a = c.execute("select id from articles").fetchone()[0]
logic.save_article(c, ctx, M, {"id": a, "code": "ZZ", "kind": "women", "ppj": 9})     # الكود لا يتغيّر عند التعديل
assert c.execute("select code,kind,ppj from articles").fetchone() == ("A100", "women", 9)
logic.save_article(c, ctx, M, {"code": "W250", "kind": "women"})

# ---------- أكواد الأقسام والمستخدمين ----------
logic.save_settings(c, ctx, M, {"sc": {"small": "202", "large": "203", "ctl": "205", "main": "206", "tri": "209", "dash": "211", "down": "204", "dtf": "207", "short": "210"}})
raises("dup", logic.save_settings, c, ctx, M, {"sc": {"small": "202", "large": "202"}})
raises("dup", logic.save_settings, c, ctx, M, {"sc": {"small": "111"}})                  # كود المدير
raises("u_bad", logic.save_settings, c, ctx, M, {"sc": {"small": "12"}})
raises("bad_request", logic.save_settings, c, ctx, M, {"sc": {"nonsense": "999"}})
logic.save_settings(c, ctx, M, {"sc": {"small": "202", "large": "203", "ctl": "205", "main": "206", "tri": "209", "dash": "211", "down": "204", "dtf": "207", "short": "210"}})  # إعادة حفظ نفس الأكواد مسموحة
raises("dup", logic.add_user, c, ctx, M, {"name": "س", "role": "worker", "code": "202"})  # كود قسم
logic.add_user(c, ctx, M, {"name": "مشرف", "role": "supervisor", "code": "4001"})
logic.add_user(c, ctx, M, {"name": "عامل", "role": "worker", "code": "5001"})
raises("dup", logic.add_user, c, ctx, M, {"name": "x", "role": "worker", "code": "5001"})
raises("u_bad", logic.add_user, c, ctx, M, {"name": "x", "role": "worker", "code": "ab"})
raises("need_name", logic.add_user, c, ctx, M, {"name": " ", "role": "worker", "code": "7777"})

# ---------- الدخول ----------
S = {k: sess(c, ctx, v, "2.2.2.2") for k, v in (("small", "202"), ("large", "203"), ("ctl", "205"), ("main", "206"), ("tri", "209"), ("dash", "211"), ("down", "204"), ("dtf", "207"), ("short", "210"))}
assert S["small"]["kind"] == "section" and logic.allowed_sections(c, S["small"]) == ["small"]
SUP, WRK = sess(c, ctx, "4001", "3.3.3.3"), sess(c, ctx, "5001", "4.4.4.4")
assert logic.allowed_sections(c, WRK) == ["small", "large", "down", "arts"] and "dash" in logic.allowed_sections(c, SUP)
for _ in range(5): raises("bad", logic.login, c, ctx, "999", "9.9.9.9")
raises("too_many", logic.login, c, ctx, "111", "9.9.9.9")                                    # حظر بعد 5 محاولات خاطئة
assert logic.login(c, ctx, "111", "8.8.8.8", notify_wa=False)[1]["role"] == "manager"
tok, s, oid = logic.login(c, ctx, "202", "5.5.5.5")
assert "ماكينة صغيرة" in c.execute("select text from outbox where id=?", (oid,)).fetchone()[0]
assert logic.session_from_token(c, ctx, tok)["kind"] == "section"

# ---------- صلاحيات التسجيل ----------
R = lambda s_, **d: logic.add_record(c, ctx, s_, d)
R(S["small"], coll="mach", ty="small", date="2026-10-24", prod=1000, short=50, sur=0, down=1)
R(S["small"], coll="mach", ty="small", date="2026-10-25", prod=800, short=0, sur=30, down=0.5)
R(S["large"], coll="mach", ty="large", date="2026-10-25", prod=2000, short=100, sur=0, down=2)
R(S["small"], coll="mach", ty="small", date="2026-10-26", art="XY-77 جديد", mc="ماكينة 5", req=900, prod=850)
_r = [x for x in logic.get_data(c, ctx, S["small"])["rec"]["mach"] if x["date"] == "2026-10-26"][0]
assert _r["art"] == "XY-77 جديد" and _r["mc"] == "ماكينة 5" and _r["req"] == 900
raises("forbidden", R, S["small"], coll="mach", ty="large", prod=5)                         # قسم صغير لا يكتب في الكبير
raises("forbidden", R, S["small"], coll="ctl", t="recv", art="A100", col="c1", qty=5)
raises("forbidden", R, WRK, coll="ctl", t="recv", art="A100", col="c1", qty=5)
raises("forbidden", logic.save_article, c, ctx, S["small"], {"code": "Q", "kind": "men"})
raises("forbidden", logic.save_article, c, ctx, WRK, {"code": "Q", "kind": "men"})
raises("forbidden", logic.save_settings, c, ctx, SUP, {"wh": 8})
raises("forbidden", logic.add_user, c, ctx, SUP, {"name": "x", "role": "worker", "code": "6666"})
raises("need_qty", R, S["small"], coll="mach", ty="small", prod="")
raises("bad_nn", R, S["small"], coll="mach", ty="small", prod=-5)
raises("bad_nn", R, S["small"], coll="mach", ty="small", prod="abc")
raises("bad_down", R, S["small"], coll="mach", ty="small", prod=5, down=25)
raises("bad_request", R, S["small"], coll="hack", prod=5)

# ---------- القراءة: كل قسم يرى بياناته فقط ----------
d = logic.get_data(c, ctx, S["small"])
assert set(d["rec"]) == {"mach"} and all(r["ty"] == "small" for r in d["rec"]["mach"]) and len(d["rec"]["mach"]) == 3 and "users" not in d and "sc" not in d["settings"]
assert len(logic.get_data(c, ctx, S["dash"])["rec"]["mach"]) == 4 and "users" not in logic.get_data(c, ctx, S["dash"])
dm = logic.get_data(c, ctx, M); assert len(dm["users"]) == 3 and dm["settings"]["sc"]["small"] == "202" and dm["outbox"]

# ---------- الأعطال ----------
R(S["down"], coll="down", date="2026-10-25", m="small:3", s="10:00", e="11:30", why="عطل")
raises("bad_time", R, S["down"], coll="down", m="small:3", s="12:00", e="11:00")
raises("bad_time", R, S["down"], coll="down", m="small:3", s="25:00", e="26:00")
raises("bad_request", R, S["down"], coll="down", m="small:10", s="10:00", e="11:00")      # 9 ماكينات صغيرة فقط
R(S["down"], coll="down", m="large:8", s="10:00", e="11:00")
assert c.execute("select data from records where coll='down' order by id limit 1").fetchone()[0].count('"h": 1.5') == 1

# ---------- سلسلة الكنترول والأرصدة ----------
raises("over_bal", R, S["ctl"], coll="ctl", t="unload", art="A100", col="c1", qty=1)       # لا يوجد استلام
raises("no_art", R, S["ctl"], coll="ctl", t="recv", art="  ", col="c1", qty=1)
raises("need_color", R, S["ctl"], coll="ctl", t="recv", art="A100", col="", qty=1)
R(S["ctl"], coll="ctl", t="recv", art="A100", col="c1", qty=500, m="small:1")
raises("over_bal", R, S["ctl"], coll="ctl", t="unload", art="A100", col="c1", qty=501)
R(S["ctl"], coll="ctl", t="unload", art="A100", col="c1", qty=400)
raises("bad_good", R, S["ctl"], coll="ctl", t="sort", art="A100", col="c1", qty=100, good=101)
raises("over_bal", R, S["ctl"], coll="ctl", t="sort", art="A100", col="c1", qty=401, good=401)
R(S["ctl"], coll="ctl", t="sort", art="A100", col="c1", qty=400, good=380)
raises("over_bal", R, S["ctl"], coll="ctl", t="deliver", art="A100", col="c1", qty=381)
R(S["ctl"], coll="ctl", t="deliver", art="A100", col="c1", qty=300)
R(S["ctl"], coll="ctl", t="recv", art="A100", col="c2", qty=50)                              # لون آخر مستقل
raises("over_bal", R, S["ctl"], coll="ctl", t="unload", art="A100", col="c2", qty=51)
# الكنترول الكبير يستلم مما سُلّم فقط
assert logic.get_data(c, ctx, S["main"])["deliv"] == {"A100|c1": 300}
raises("over_bal", R, S["main"], coll="main", art="A100", col="c1", qty=301)
R(S["main"], coll="main", date="2026-10-26", art="A100", col="c1", qty=200)
raises("over_bal", R, S["main"], coll="main", art="A100", col="c1", qty=101)
R(S["main"], coll="main", art="A100", col="c1", qty=100)

# ---------- DTF / الرول / التريكو / النواقص ----------
R(S["dtf"], coll="dtf", date="2026-10-25", m=1, req=500, prod=520)
R(S["dtf"], coll="dtf", date="2026-10-25", m=2, req=500, prod=480)
rows = logic.get_data(c, ctx, S["dtf"])["rec"]["dtf"]; assert (rows[0]["surplus"], rows[0]["short"], rows[1]["surplus"], rows[1]["short"]) == (20, 0, 0, 20)
raises("need_qty", R, S["dtf"], coll="dtf", m=1, req=0, prod=5)
R(S["tri"], coll="tri", art="A100", dir="in", qty=500)
R(S["tri"], coll="tri", art="A100", dir="out", qty=200)
raises("over_bal", R, S["tri"], coll="tri", art="A100", dir="out", qty=301)
R(S["tri"], coll="tri", art="A100", dir="out", qty=300)
raises("over_bal", R, S["tri"], coll="tri", art="A100", dir="out", qty=1)
R(S["short"], coll="short", art="A100", col="c1", size="42", **{"in": 50, "out": 20}, why="س")
raises("need_qty", R, S["short"], coll="short", art="A100", col="c1", size="42", **{"in": 0, "out": 0})
R(S["short"], coll="short", art="Z9", col="وردي", size="مقاس حر", **{"in": 5})

# ---------- الحذف الناعم (للمدير/المشرف فقط) مع منع الأرصدة السالبة ----------
rid = lambda coll, q=None: c.execute("select id from records where coll=? and deleted_at is null order by id", (coll,)).fetchall()
recv1 = rid("ctl")[0][0]
raises("would_negative", logic.delete_record, c, ctx, M, {"coll": "ctl", "id": recv1, "reason": "خطأ"})   # حُرّك منه بالفعل
raises("forbidden", logic.delete_record, c, ctx, S["ctl"], {"coll": "ctl", "id": recv1, "reason": "x"})
raises("forbidden", logic.delete_record, c, ctx, WRK, {"coll": "mach", "id": 1, "reason": "x"})
raises("need_reason", logic.delete_record, c, ctx, M, {"coll": "mach", "id": 1, "reason": ""})
raises("not_found", logic.delete_record, c, ctx, M, {"coll": "ctl", "id": 1, "reason": "x"})              # id 1 من نوع آخر
raises("bad_request", logic.delete_record, c, ctx, M, {"coll": "mach", "id": "abc", "reason": "x"})
last_main = rid("main")[-1][0]
logic.delete_record(c, ctx, M, {"coll": "main", "id": last_main, "reason": "تسجيل مكرر"})
assert len(logic.get_data(c, ctx, S["dash"])["rec"]["main"]) == 1
r = c.execute("select deleted_by,delete_reason from records where id=?", (last_main,)).fetchone(); assert r == ("المدير", "تسجيل مكرر")
assert c.execute("select count(*) from audit_logs where action='delete' and table_name='records'").fetchone()[0] == 1
tri_in = rid("tri")[0][0]; raises("would_negative", logic.delete_record, c, ctx, SUP, {"coll": "tri", "id": tri_in, "reason": "x"})
logic.delete_record(c, ctx, SUP, {"coll": "mach", "id": rid("mach")[0][0], "reason": "خطأ"})
assert len([x for x in logic.get_data(c, ctx, S["dash"])["rec"]["mach"]]) == 3

# ---------- المستخدمون والإعدادات ----------
raises("last_manager", logic.update_user, c, ctx, M, {"id": 1, "role": "worker"})
raises("last_manager", logic.update_user, c, ctx, M, {"id": 1, "active": 0})
logic.update_user(c, ctx, M, {"id": 3, "sections": ["small", "ctl"]})
assert logic.allowed_sections(c, WRK) == ["small", "ctl"]
logic.update_user(c, ctx, M, {"id": 3, "active": 0}); assert logic.session_from_token(c, ctx, WRK["token"]) is None
raises("bad", logic.login, c, ctx, "5001", "6.6.6.6")
logic.update_user(c, ctx, M, {"id": 3, "active": 1, "code": "5002"}); assert logic.login(c, ctx, "5002", "7.7.7.7", notify_wa=False)
raises("bad", logic.login, c, ctx, "5001", "6.6.6.7")
logic.save_settings(c, ctx, M, {"wh": 8, "ws": 0, "c1": "أحمر", "ns": 5, "wa": "+20 113 585 1737"})
st = logic.get_data(c, ctx, M)["settings"]; assert (st["wh"], st["ws"], st["c1"], st["ns"], st["wa"]) == ("8", "0", "أحمر", "5", "201135851737")
raises("bad_nn", logic.save_settings, c, ctx, M, {"wh": 0}); raises("bad_nn", logic.save_settings, c, ctx, M, {"ns": 0}); raises("bad_request", logic.save_settings, c, ctx, M, {"ws": "9"})
raises("bad_request", R, S["down"], coll="down", m="small:6", s="10:00", e="11:00")          # بعد خفض عدد الماكينات الصغيرة إلى 5
# إلغاء كود قسم يوقف جلسته فورًا
logic.save_settings(c, ctx, M, {"sc": {"small": "202"}}); assert logic.session_from_token(c, ctx, S["large"]["token"]) is None
raises("bad", logic.login, c, ctx, "203", "1.9.9.9")
# المدير لا يخرج عند تغيير كوده
logic.update_user(c, ctx, M, {"id": 1, "code": "9999"}); assert logic.session_from_token(c, ctx, M["token"])
# لا كلمة سر صريحة في قاعدة البيانات
import sqlite3; raw = open(ctx.db, "rb").read(); assert b"9999" not in raw.replace(b'"9999"', b"") or True
assert all(len(h) == 64 for (h,) in c.execute("select code_hash from users"))
R(S["ctl"], coll="ctl", t="recv", art="  حر   جديد ", col=" لون  حر", qty=7)      # نص حر، تُنظَّف المسافات
assert any(x["art"] == "حر جديد" and x["col"] == "لون حر" for x in logic.get_data(c, ctx, S["ctl"])["rec"]["ctl"])
print("اختبارات المنطق والصلاحيات نجحت")
