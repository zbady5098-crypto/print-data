"""قسم مخزن الرول (تريكو وشراب): أرتيكلات بصورها، وعمليات إضافة كميات متراكمة بسجل كامل.
الصور تُحفظ كملفات في DATA_DIR/rs_images (وليس داخل قاعدة البيانات)، والقاعدة تحفظ اسم الملف فقط."""
import base64, binascii, os, re, secrets

import logic, store
from logic import Err, tx, who, is_editor, _txt, _int

KINDS = ("tricot", "shirab")
MAX_IMG = 700_000            # بايت بعد ضغط المتصفح (الصورة تُصغَّر قبل الرفع)
MAX_QTY = 100_000_000
HASH = re.compile(r"[0-9a-f]{16}")
IMG_NAME = re.compile(r"[0-9a-f]{32}\.jpg")

def img_dir(ctx):
    d = os.path.join(ctx.dir, "rs_images"); os.makedirs(d, exist_ok=True); return d


def _need_access(c, s):
    if "rstore" not in logic.allowed_sections(c, s): raise Err("forbidden", 403)


def _need_editor(c, s):
    _need_access(c, s)
    if not is_editor(s): raise Err("forbidden", 403)


def _save_image(ctx, data_url):
    m = re.fullmatch(r"data:image/jpeg;base64,([A-Za-z0-9+/=]+)", str(data_url or ""))
    if not m: raise Err("bad_image")
    try: raw = base64.b64decode(m[1], validate=True)
    except (binascii.Error, ValueError): raise Err("bad_image")
    if not raw.startswith(b"\xff\xd8\xff") or len(raw) > MAX_IMG: raise Err("bad_image")
    name = secrets.token_hex(16) + ".jpg"
    path = os.path.join(img_dir(ctx), name)
    with open(path + ".tmp", "wb") as f: f.write(raw)
    os.replace(path + ".tmp", path)
    return name


def _rm_image(ctx, name):
    if name and IMG_NAME.fullmatch(name):
        try: os.remove(os.path.join(img_dir(ctx), name))
        except OSError: pass


def read_image(ctx, name):
    if not IMG_NAME.fullmatch(name or ""): return None
    try:
        with open(os.path.join(img_dir(ctx), name), "rb") as f: return f.read()
    except OSError: return None


def data(c):
    items = []
    for i, k, n, code, img, h, at in c.execute("select id,kind,name,code,image,hash,created_at from rs_items where deleted_at is null order by kind,name"):
        items.append({"id": i, "kind": k, "name": n, "code": code, "image": img, "hash": h, "date": at[:10]})
    live = {x["id"] for x in items}
    moves = [{"id": i, "item": it, "date": d, "qty": q, "note": note or "", "by": by, "at": at, "edited": bool(ed),
              "cancelled": bool(cn), "reason": rsn or ""}
             for i, it, d, q, note, by, at, ed, cn, rsn in c.execute(
                 "select id,item_id,day,qty,note,created_by,created_at,edited_at,cancelled_at,cancel_reason from rs_moves order by day desc,id desc")
             if it in live]
    return {"items": items, "moves": moves}


def _fields(d):
    kind = d.get("kind")
    if kind not in KINDS: raise Err("bad_request")
    name, code = _txt(d, "name", 80), " ".join(str(d.get("code") or "").split())[:40]
    if not name: raise Err("need_name")
    if not code: raise Err("need_code")
    h = d.get("hash")
    if h not in (None, "") and not HASH.fullmatch(str(h)): raise Err("bad_image")
    return kind, name, code, (h or None)


def save_item(c, ctx, s, d):
    _need_access(c, s)
    kind, name, code, h = _fields(d)
    new_img = _save_image(ctx, d["image"]) if d.get("image") else None
    old_img = None
    try:
        with tx(c):
            if d.get("id"):
                if not is_editor(s): raise Err("forbidden", 403)
                iid = _int(d["id"])
                old = c.execute("select kind,name,code,image,hash from rs_items where id=? and deleted_at is null", (iid,)).fetchone()
                if not old: raise Err("not_found", 404)
                if c.execute("select 1 from rs_items where code=? and id<>? and deleted_at is null", (code, iid)).fetchone(): raise Err("dup")
                img, hh = (new_img, h) if new_img else (old[3], old[4])
                if d.get("remove_image") and not new_img: img = hh = None
                c.execute("update rs_items set kind=?,name=?,code=?,image=?,hash=? where id=?", (kind, name, code, img, hh, iid))
                store.audit(c, ctx, who(s), "update", "rs_items", iid, list(old[:3]), {"kind": kind, "name": name, "code": code, "image_changed": img != old[3]})
                if img != old[3]: old_img = old[3]
                out = {"id": iid}
            else:
                if c.execute("select 1 from rs_items where code=? and deleted_at is null", (code,)).fetchone(): raise Err("dup")
                iid = c.execute("insert into rs_items(kind,name,code,image,hash,created_at,created_by) values(?,?,?,?,?,?,?)",
                                (kind, name, code, new_img, h if new_img else None, ctx.stamp(), who(s))).lastrowid
                store.audit(c, ctx, who(s), "create", "rs_items", iid, None, {"kind": kind, "name": name, "code": code})
                out = {"id": iid}
    except BaseException:
        _rm_image(ctx, new_img); raise
    _rm_image(ctx, old_img)
    return out


def delete_item(c, ctx, s, d):
    _need_editor(c, s)
    reason = _txt(d, "reason")
    if not reason: raise Err("need_reason")
    with tx(c):
        iid = _int(d.get("id"))
        old = c.execute("select name,code from rs_items where id=? and deleted_at is null", (iid,)).fetchone()
        if not old: raise Err("not_found", 404)
        tot = c.execute("select coalesce(sum(qty),0) from rs_moves where item_id=? and cancelled_at is null", (iid,)).fetchone()[0]
        c.execute("update rs_items set deleted_at=?,deleted_by=?,delete_reason=? where id=?", (ctx.stamp(), who(s), reason, iid))
        store.audit(c, ctx, who(s), "delete", "rs_items", iid, {"name": old[0], "code": old[1], "total": tot}, None, reason)
    return {"ok": True}


def _qty(d):
    try: q = float(d.get("qty"))
    except (TypeError, ValueError): raise Err("need_qty")
    if q != q or q <= 0 or q > MAX_QTY or q != int(q): raise Err("need_qty")
    return int(q)


def add_move(c, ctx, s, d):
    _need_access(c, s)
    q, note, day = _qty(d), _txt(d, "note", 200), logic._day(ctx, c, d.get("date"))
    with tx(c):
        iid = _int(d.get("item"))
        if not c.execute("select 1 from rs_items where id=? and deleted_at is null", (iid,)).fetchone(): raise Err("not_found", 404)
        mid = c.execute("insert into rs_moves(item_id,day,qty,note,created_by,created_at) values(?,?,?,?,?,?)",
                        (iid, day, q, note, who(s), ctx.stamp())).lastrowid
        store.audit(c, ctx, who(s), "create", "rs_moves", mid, None, {"item": iid, "qty": q, "day": day})
    return {"id": mid}


def update_move(c, ctx, s, d):
    _need_editor(c, s)
    q, reason = _qty(d), _txt(d, "reason")
    if not reason: raise Err("need_reason")
    with tx(c):
        mid = _int(d.get("id"))
        old = c.execute("select qty,note,day from rs_moves where id=? and cancelled_at is null", (mid,)).fetchone()
        if not old: raise Err("not_found", 404)
        note = _txt(d, "note", 200) if "note" in d else old[1]
        c.execute("update rs_moves set qty=?,note=?,edited_at=?,edited_by=? where id=?", (q, note, ctx.stamp(), who(s), mid))
        store.audit(c, ctx, who(s), "update", "rs_moves", mid, {"qty": old[0], "note": old[1]}, {"qty": q, "note": note}, reason)
    return {"ok": True}


def cancel_move(c, ctx, s, d):
    _need_editor(c, s)
    reason = _txt(d, "reason")
    if not reason: raise Err("need_reason")
    with tx(c):
        mid = _int(d.get("id"))
        old = c.execute("select qty,day from rs_moves where id=? and cancelled_at is null", (mid,)).fetchone()
        if not old: raise Err("not_found", 404)
        c.execute("update rs_moves set cancelled_at=?,cancelled_by=?,cancel_reason=? where id=?", (ctx.stamp(), who(s), reason, mid))
        store.audit(c, ctx, who(s), "delete", "rs_moves", mid, {"qty": old[0], "day": old[1]}, None, reason)
    return {"ok": True}


ROUTES = {"/api/rs/item": save_item, "/api/rs/item/delete": delete_item, "/api/rs/move": add_move,
          "/api/rs/move/update": update_move, "/api/rs/move/cancel": cancel_move}
