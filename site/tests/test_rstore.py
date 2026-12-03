"""اختبارات قسم مخزن الرول: الأرتيكلات، الصور، الكميات المتراكمة، التعديل والإلغاء بسجل، الصلاحيات."""
import base64, os, sys
from _h import *
import logic, rstore, store

def X(err_, _R, f, s, **d): raises(err_, f, c, ctx, s, d)

JPG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0" + b"x" * 500).decode()
ctx = fresh("2026-11-26 10:00:00"); c = ctx.conn()
M = sess(c, ctx, "111")
logic.add_user(c, ctx, M, {"name": "مشرف", "code": "222", "role": "supervisor"})
logic.add_user(c, ctx, M, {"name": "عامل", "code": "333", "role": "worker"})
logic.add_user(c, ctx, M, {"name": "كنترول", "code": "444", "role": "control"})
logic.save_settings(c, ctx, M, {"sc": {"rstore": "555"}})
SUP, WRK, CTL = sess(c, ctx, "222"), sess(c, ctx, "333"), sess(c, ctx, "444")
STORE = sess(c, ctx, "555")
def R(f, s, **d): return f(c, ctx, s, d)

# الصلاحيات: العامل والكنترول لا يرون القسم، وكود القسم يفتحه وحده
assert "rstore" in logic.allowed_sections(c, M) and "rstore" in logic.allowed_sections(c, SUP)
assert "rstore" not in logic.allowed_sections(c, WRK) and "rstore" not in logic.allowed_sections(c, CTL)
assert logic.allowed_sections(c, STORE) == ["rstore"]
X("forbidden", R, rstore.save_item, WRK, kind="tricot", name="x", code="1")
X("forbidden", R, rstore.add_move, CTL, item=1, qty=5)

# إنشاء أرتيكل بصورة
a = R(rstore.save_item, STORE, kind="tricot", name="تريكو أبيض", code=" 100 ", image=JPG, hash="ffff0000ffff0000")["id"]
b = R(rstore.save_item, STORE, kind="shirab", name="شراب رياضي", code="200")["id"]
X("dup", R, rstore.save_item, STORE, kind="shirab", name="تكرار", code="100")
X("need_name", R, rstore.save_item, STORE, kind="tricot", name="", code="9")
X("need_code", R, rstore.save_item, STORE, kind="tricot", name="س", code=" ")
X("bad_request", R, rstore.save_item, STORE, kind="other", name="س", code="9")
X("bad_image", R, rstore.save_item, STORE, kind="tricot", name="س", code="9", image="data:image/png;base64,AAAA")
X("bad_image", R, rstore.save_item, STORE, kind="tricot", name="س", code="9", image="data:image/jpeg;base64," + base64.b64encode(b"not a jpeg").decode())
X("bad_image", R, rstore.save_item, STORE, kind="tricot", name="س", code="9", image="data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"x" * 800_000).decode())
X("bad_image", R, rstore.save_item, STORE, kind="tricot", name="س", code="9", hash="zz")
assert len(os.listdir(rstore.img_dir(ctx))) == 1                     # الصور المرفوضة لم تُحفظ
item = [x for x in rstore.data(c)["items"] if x["id"] == a][0]
assert item["code"] == "100" and item["image"].endswith(".jpg") and rstore.read_image(ctx, item["image"]).startswith(b"\xff\xd8\xff")
assert rstore.read_image(ctx, "../../etc/passwd") is None

# كميات متراكمة بنفس الأرتيكل: 500 + 300 + 200 = 1000 وكل عملية محفوظة
m1 = R(rstore.add_move, STORE, item=a, qty=500, date="2026-11-20")["id"]
m2 = R(rstore.add_move, STORE, item=a, qty="300", date="2026-11-22")["id"]
m3 = R(rstore.add_move, STORE, item=a, qty=200)["id"]
def tot(i): return sum(m["qty"] for m in rstore.data(c)["moves"] if m["item"] == i and not m["cancelled"])
assert tot(a) == 1000 and len([m for m in rstore.data(c)["moves"] if m["item"] == a]) == 3
for bad in (0, -5, "", "abc", 1.5, 10**9):
    X("need_qty", R, rstore.add_move, STORE, item=a, qty=bad)
X("not_found", R, rstore.add_move, STORE, item=999, qty=1)
X("bad_date", R, rstore.add_move, STORE, item=a, qty=1, date="2030-01-01")

# القسم لا يعدّل ولا يلغي ولا يحذف، المشرف والمدير فقط وبسبب
X("forbidden", R, rstore.update_move, STORE, id=m1, qty=400, reason="x")
X("forbidden", R, rstore.cancel_move, STORE, id=m1, reason="x")
X("forbidden", R, rstore.delete_item, STORE, id=a, reason="x")
X("forbidden", R, rstore.save_item, STORE, id=a, kind="tricot", name="جديد", code="100")
X("need_reason", R, rstore.update_move, SUP, id=m1, qty=400, reason="")
R(rstore.update_move, SUP, id=m1, qty=400, reason="خطأ في العد")
assert tot(a) == 900
R(rstore.cancel_move, SUP, id=m2, reason="تكرار")
assert tot(a) == 600
X("not_found", R, rstore.cancel_move, SUP, id=m2, reason="مرة ثانية")
X("not_found", R, rstore.update_move, SUP, id=m2, qty=1, reason="ملغاة")
mv = {m["id"]: m for m in rstore.data(c)["moves"]}
assert mv[m2]["cancelled"] and mv[m2]["reason"] == "تكرار" and mv[m1]["edited"] and mv[m1]["qty"] == 400   # السجل واضح
logs = [r for r in c.execute("select action,old_json,new_json,reason from audit_logs where table_name='rs_moves' order by id")]
assert any(l[0] == "update" and '"qty": 500' in l[1] and '"qty": 400' in l[2] and l[3] == "خطأ في العد" for l in logs)

# تعديل الأرتيكل: تغيير الاسم والصورة، والصورة القديمة تُحذف
old = item["image"]
R(rstore.save_item, SUP, id=a, kind="tricot", name="تريكو أبيض ناعم", code="100", image=JPG, hash="0000ffff0000ffff")
new = [x for x in rstore.data(c)["items"] if x["id"] == a][0]
assert new["name"] == "تريكو أبيض ناعم" and new["image"] != old and not os.path.exists(os.path.join(rstore.img_dir(ctx), old))
assert tot(a) == 600
X("dup", R, rstore.save_item, SUP, id=b, kind="shirab", name="ش", code="100")

# الحذف يخفي الأرتيكل وعملياته من العرض، ويبقى السجل، ويمكن إعادة استعمال الكود
X("need_reason", R, rstore.delete_item, SUP, id=a, reason="")
R(rstore.delete_item, SUP, id=a, reason="أرتيكل خاطئ")
d = rstore.data(c); assert [x["id"] for x in d["items"]] == [b] and not any(m["item"] == a for m in d["moves"])
assert c.execute("select count(*) from rs_moves where item_id=?", (a,)).fetchone()[0] == 3
R(rstore.save_item, STORE, kind="tricot", name="جديد", code="100")
# البيانات تظهر فقط لمن يملك الصلاحية
assert "rs" not in logic.get_data(c, ctx, WRK)
# المسح السنوي لا يمس المخزن
ctx.now = lambda: __import__("datetime").datetime(2028, 6, 1); store.run_purge(ctx)
assert tot(b) == 0 and len(rstore.data(c)["items"]) == 2 and c.execute("select count(*) from rs_moves").fetchone()[0] == 3
print("اختبارات مخزن الرول نجحت")
