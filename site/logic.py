"""منطق النظام: الدخول بالكود، الصلاحيات، التحقق من البيانات، الأرصدة، الحذف الناعم، وسجل التعديلات."""
import hmac, json, re, secrets
from contextlib import contextmanager
from datetime import date, datetime, timedelta

import notify, store

SECTIONS = ["dash", "arts", "small", "large", "down", "ctl", "main", "dtf", "roll", "tri", "short", "rstore"]
SEC_AR = {"dash": "لوحة التحكم", "arts": "بيانات الأرتكلات", "small": "ماكينة صغيرة", "large": "ماكينة كبيرة",
          "down": "الأعطال", "ctl": "كنترول الماكينات", "main": "الكنترول الكبير", "dtf": "DTF", "roll": "الرول",
          "tri": "كنترول التريكو", "short": "بيانات النواقص", "rstore": "مخزن الرول"}
ROLES = ("manager", "supervisor", "control", "worker")
ALLOW = {"supervisor": list(SECTIONS), "control": ["arts", "ctl", "main", "tri"], "worker": ["small", "large", "down", "arts"]}
COLLS = ("mach", "down", "ctl", "main", "dtf", "roll", "tri", "short")
COLL_OF = {"small": "mach", "large": "mach", "down": "down", "ctl": "ctl", "main": "main", "dtf": "dtf",
           "roll": "roll", "tri": "tri", "short": "short"}
COLORS = ("c1", "c2", "c3")
SIZES = {str(s) for s in (*range(42, 47), *range(38, 43), *range(32, 37))}
MAX_FAILS, WINDOW_MIN, SESSION_H = 5, 10, 12
HHMM = re.compile(r"([01]\d|2[0-3]):[0-5]\d")


class Err(Exception):
    def __init__(self, code, status=400):
        super().__init__(code); self.code, self.status = code, status


@contextmanager
def tx(c):
    c.execute("BEGIN IMMEDIATE")
    try:
        yield
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK"); raise


# ---------- أدوات التحقق ----------
def _num(d, k, default=0, req=False, pos=False, mx=1e9):
    v = d.get(k)
    if v is None or v == "":
        if req: raise Err("need_qty")
        return default
    try: v = float(v)
    except (TypeError, ValueError): raise Err("bad_nn")
    if v != v or v < 0 or v > mx: raise Err("bad_nn")
    if pos and v <= 0: raise Err("need_qty")
    return int(v) if v == int(v) else round(v, 3)


def _int(v):
    try: return int(v)
    except (TypeError, ValueError): raise Err("bad_request")


def _txt(d, k, n=200): return str(d.get(k) or "").strip()[:n]
def _mins(x): return int(x[:2]) * 60 + int(x[3:])


def valid_code(code):
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{3,12}", code): raise Err("u_bad")
    return code


def sc_map(c):
    try: return json.loads(store.get(c, "sc") or "{}")
    except ValueError: return {}


def user_code_taken(c, ctx, code, ignore_user=None):
    r = c.execute("select id from users where code_hash=?", (store.hcode(ctx, code),)).fetchone()
    return bool(r) and r[0] != ignore_user


def code_taken(c, ctx, code, ignore_user=None):
    """الكود مستخدم لمستخدم آخر أو لقسم."""
    return user_code_taken(c, ctx, code, ignore_user) or any(v and hmac.compare_digest(v, code) for v in sc_map(c).values())


# ---------- الدخول والجلسات ----------
def login(c, ctx, code, ip, notify_wa=True):
    now = ctx.now(); at = now.strftime(store.FMT)
    since = (now - timedelta(minutes=WINDOW_MIN)).strftime(store.FMT)
    if c.execute("select count(*) from login_events where success=0 and ip=? and at>=?", (ip, since)).fetchone()[0] >= MAX_FAILS:
        raise Err("too_many", 429)
    code = str(code or "").strip(); found = None
    if re.fullmatch(r"\d{1,12}", code):
        r = c.execute("select id,name,role from users where code_hash=? and active=1", (store.hcode(ctx, code),)).fetchone()
        if r: found = ("user", str(r[0]), r[1], r[2])
        else:
            for k, v in sc_map(c).items():
                if v and k in SEC_AR and hmac.compare_digest(v, code):
                    found = ("section", k, SEC_AR[k], "section"); break
    c.execute("insert into login_events(at,ip,success,who) values(?,?,?,?)", (at, ip, 1 if found else 0, found[2] if found else None))
    if not found: raise Err("bad", 401)
    token = secrets.token_urlsafe(32)
    c.execute("insert into sessions values(?,?,?,?,?,?)", (token, found[0], found[1], found[2], found[3], at))
    oid = None
    if notify_wa:
        label = f"قسم {found[2]}" if found[0] == "section" else found[2]
        oid = notify.queue(c, ctx, f"تسجيل دخول: {label} - {at}")
    return token, {"token": token, "kind": found[0], "ref": found[1], "name": found[2], "role": found[3]}, oid


def login_local_admin(c, ctx, ip):
    r = c.execute("select id,name from users where role='manager' and active=1 order by id limit 1").fetchone()
    if not r: return None
    token, at = secrets.token_urlsafe(32), ctx.stamp()
    c.execute("insert into login_events(at,ip,success,who) values(?,?,1,?)", (at, ip, r[1]))
    c.execute("insert into sessions values(?,?,?,?,?,?)", (token, "user", str(r[0]), r[1], "manager", at))
    return token


def session_from_token(c, ctx, token):
    if not token: return None
    r = c.execute("select kind,ref,name,role,created_at from sessions where token=?", (token,)).fetchone()
    if not r: return None
    if ctx.now() - datetime.strptime(r[4], store.FMT) > timedelta(hours=SESSION_H):
        c.execute("delete from sessions where token=?", (token,)); return None
    kind, ref, name, role = r[:4]
    if kind == "user":
        u = c.execute("select name,role,active from users where id=?", (int(ref),)).fetchone()
        if not u or not u[2]: return None
        name, role = u[0], u[1]
    elif not sc_map(c).get(ref): return None
    return {"token": token, "kind": kind, "ref": ref, "name": name, "role": role}


def logout(c, s):
    c.execute("delete from sessions where token=?", (s["token"],))
    return {"ok": True}


def allowed_sections(c, s):
    if s["kind"] == "section": return [s["ref"]]
    if s["role"] == "manager": return SECTIONS + ["users", "set"]
    u = c.execute("select sections from users where id=?", (int(s["ref"]),)).fetchone()
    base = json.loads(u[0]) if u and u[0] is not None else ALLOW[s["role"]]
    return [x for x in base if x in SECTIONS]


def is_manager(s): return s["kind"] == "user" and s["role"] == "manager"
def is_editor(s): return s["kind"] == "user" and s["role"] in ("manager", "supervisor")
def who(s): return s["name"] if s["kind"] == "user" else f"قسم {s['name']}"


def _need_mgr(s):
    if not is_manager(s): raise Err("forbidden", 403)


# ---------- قراءة البيانات ----------
def get_data(c, ctx, s):
    allowed = allowed_sections(c, s)
    full = "dash" in allowed
    colls = set(COLLS) if full else {COLL_OF[x] for x in allowed if x in COLL_OF}
    rec = {}
    for coll in colls:
        rows = []
        for rid, day, data in c.execute("select id,day,data from records where coll=? and deleted_at is null order by day,id", (coll,)):
            r = json.loads(data)
            if coll == "mach" and not full and r.get("ty") not in allowed: continue
            rows.append({"id": rid, "date": day, **r})
        rec[coll] = rows
    st = {k: store.get(c, k) for k in ("wh", "ws", "c1", "c2", "c3", "ns", "nl")}
    out = {"me": {"name": s["name"], "role": s["role"], "kind": s["kind"], "editor": is_editor(s)},
           "sections": allowed, "rec": rec, "today": ctx.today().isoformat(),
           "articles": [{"id": i, "code": a, "kind": k, "ppj": p, "jalad": j, "sheets": sh, "mins": m, "notes": n, "active": ac}
                        for i, a, k, p, j, sh, m, n, ac in c.execute("select id,code,kind,ppj,jalad,sheets,mins,notes,active from articles order by code")]}
    out["arch"] = [{"ty": ty, "ym": ym, "prod": p, "short": s_, "sur": su, "down": d_}
                   for ty, ym, p, s_, su, d_ in c.execute("select ty,ym,prod,short,sur,down from mach_archive order by ym desc")
                   if full or ty in allowed]
    if "main" in allowed or full:
        dv = {}
        for (data,) in c.execute("select data from records where coll='ctl' and deleted_at is null"):
            r = json.loads(data)
            if r["t"] == "deliver": dv[f"{r['art']}|{r['col']}"] = dv.get(f"{r['art']}|{r['col']}", 0) + r["qty"]
        out["deliv"] = dv
    if is_manager(s):
        st.update({"wa": store.get(c, "wa"), "sc": sc_map(c), "retention": store.get(c, "retention")})
        out["users"] = [{"id": i, "name": n, "role": r, "sections": json.loads(sec) if sec is not None else None, "active": a}
                        for i, n, r, sec, a in c.execute("select id,name,role,sections,active from users order by id")]
        out["outbox"] = [{"id": i, "text": t, "link": notify.wa_link(num, t)}
                         for i, num, t in c.execute("select id,to_number,text from outbox where status='pending' order by id desc limit 30")]
    out["settings"] = st
    return out


# ---------- الأرصدة ----------
def _chain_ok(c, art, col, add=None, exclude=None):
    """سلسلة الكنترول: استلام ← تفريغ ← فرز ← تسليم ← الكنترول الكبير. يجب ألا يصبح أي رصيد سالبًا."""
    R = U = SI = SG = D = M = 0
    rows = [(rid, coll, json.loads(data)) for rid, coll, data in
            c.execute("select id,coll,data from records where coll in('ctl','main') and deleted_at is null")]
    items = [(coll, r) for rid, coll, r in rows if rid != exclude and r.get("art") == art and r.get("col") == col]
    if add: items.append(add)
    for coll, r in items:
        if coll == "main": M += r["qty"]
        elif r["t"] == "recv": R += r["qty"]
        elif r["t"] == "unload": U += r["qty"]
        elif r["t"] == "sort": SI += r["qty"]; SG += r["good"]
        elif r["t"] == "deliver": D += r["qty"]
    e = 1e-9
    return R - U >= -e and U - SI >= -e and SG - D >= -e and D - M >= -e


def _tri_balance(c, art, exclude=None):
    b = 0
    for rid, data in c.execute("select id,data from records where coll='tri' and deleted_at is null"):
        r = json.loads(data)
        if rid != exclude and r["art"] == art: b += r["qty"] if r["dir"] == "in" else -r["qty"]
    return b


def _art(c, d):
    code = " ".join(str(d.get("art") or "").split())[:60]      # نص حر: بدون تكرار مسافات
    if not code: raise Err("no_art")
    return code


def _col(d):
    col = " ".join(str(d.get("col") or "").split())[:60]
    if not col: raise Err("need_color")
    return col


def _machine(c, d, key="m"):
    mt = re.fullmatch(r"(small|large):(\d{1,2})", str(d.get(key) or ""))
    if not mt: raise Err("bad_request")
    lim = int(store.get(c, "ns" if mt[1] == "small" else "nl"))
    if not 1 <= int(mt[2]) <= lim: raise Err("bad_request")
    return mt[0]


def validate(c, coll, d):
    if coll == "mach":
        if d.get("ty") not in ("small", "large"): raise Err("bad_request")
        out = {"ty": d["ty"], "art": _txt(d, "art", 60), "mc": _txt(d, "mc", 60), "req": _num(d, "req"), "prod": _num(d, "prod", req=True), "short": _num(d, "short"), "sur": _num(d, "sur"), "down": _num(d, "down")}
        if out["down"] > 24: raise Err("bad_down")
        return out
    if coll == "down":
        m = _machine(c, d); s_, e_ = str(d.get("s") or ""), str(d.get("e") or "")
        if not (HHMM.fullmatch(s_) and HHMM.fullmatch(e_)) or _mins(e_) <= _mins(s_): raise Err("bad_time")
        return {"m": m, "s": s_, "e": e_, "h": round((_mins(e_) - _mins(s_)) / 60, 4), "why": _txt(d, "why")}
    if coll == "ctl":
        t = d.get("t")
        if t not in ("recv", "unload", "sort", "deliver"): raise Err("bad_request")
        art, col, qty = _art(c, d), _col(d), _num(d, "qty", req=True, pos=True)
        good = 0
        if t == "sort":
            good = _num(d, "good")
            if good > qty: raise Err("bad_good")
        m = _machine(c, d) if t == "recv" and d.get("m") else ""
        out = {"t": t, "art": art, "col": col, "qty": qty, "good": good, "m": m}
        if not _chain_ok(c, art, col, add=("ctl", out)): raise Err("over_bal")
        return out
    if coll == "main":
        out = {"art": _art(c, d), "col": _col(d), "qty": _num(d, "qty", req=True, pos=True)}
        if not _chain_ok(c, out["art"], out["col"], add=("main", out)): raise Err("over_bal")
        return out
    if coll in ("dtf", "roll"):
        m, req, prod = _num(d, "m", req=True, pos=True, mx=99), _num(d, "req", req=True, pos=True), _num(d, "prod")
        return {"m": m, "req": req, "prod": prod, "surplus": max(prod - req, 0), "short": max(req - prod, 0), "notes": _txt(d, "notes")}
    if coll == "tri":
        art, dr, qty = _art(c, d), d.get("dir"), _num(d, "qty", req=True, pos=True)
        if dr not in ("in", "out"): raise Err("bad_request")
        if dr == "out" and qty > _tri_balance(c, art): raise Err("over_bal")
        return {"art": art, "dir": dr, "qty": qty, "notes": _txt(d, "notes")}
    if coll == "short":
        size = " ".join(str(d.get("size") or "").split())[:60]
        qi, qo = _num(d, "in"), _num(d, "out")
        if qi <= 0 and qo <= 0: raise Err("need_qty")
        return {"art": _art(c, d), "col": _col(d), "size": size, "in": qi, "out": qo, "why": _txt(d, "why"), "notes": _txt(d, "notes")}
    raise Err("bad_request")


def _day(ctx, c, v):
    if v in (None, ""): return ctx.today().isoformat()
    try: dd = date.fromisoformat(str(v))
    except ValueError: raise Err("bad_date")
    today = ctx.today()
    if dd > today + timedelta(days=1): raise Err("bad_date")
    if store.retention_on(c) and dd < store.purge_cutoff(today): raise Err("too_old")
    return dd.isoformat()


# ---------- تسجيل البيانات ----------
def add_record(c, ctx, s, d):
    coll = d.get("coll")
    if coll not in COLLS: raise Err("bad_request")
    sec = d.get("ty") if coll == "mach" else coll
    if sec not in allowed_sections(c, s): raise Err("forbidden", 403)
    day = _day(ctx, c, d.get("date"))
    with tx(c):
        data = validate(c, coll, d)
        rid = c.execute("insert into records(coll,day,data,created_by,created_at) values(?,?,?,?,?)",
                        (coll, day, json.dumps(data, ensure_ascii=False), who(s), ctx.stamp())).lastrowid
        store.audit(c, ctx, who(s), "create", "records", rid, None, {"coll": coll, "day": day, **data})
    return {"id": rid}


def delete_record(c, ctx, s, d):
    if not is_editor(s): raise Err("forbidden", 403)
    reason = _txt(d, "reason")
    if not reason: raise Err("need_reason")
    try: rid = int(d.get("id"))
    except (TypeError, ValueError): raise Err("bad_request")
    with tx(c):
        r = c.execute("select coll,day,data from records where id=? and deleted_at is null", (rid,)).fetchone()
        if not r or r[0] != d.get("coll"): raise Err("not_found", 404)
        data = json.loads(r[2])
        if data.get("opening"): raise Err("forbidden", 403)          # رصيد مرحّل من السنة السابقة
        sec = data.get("ty") if r[0] == "mach" else r[0]
        if sec not in allowed_sections(c, s): raise Err("forbidden", 403)
        if r[0] in ("ctl", "main") and not _chain_ok(c, data["art"], data["col"], exclude=rid): raise Err("would_negative")
        if r[0] == "tri" and _tri_balance(c, data["art"], exclude=rid) < 0: raise Err("would_negative")
        c.execute("update records set deleted_at=?, deleted_by=?, delete_reason=? where id=?", (ctx.stamp(), who(s), reason, rid))
        store.audit(c, ctx, who(s), "delete", "records", rid, {"coll": r[0], "day": r[1], **data}, None, reason)
    return {"ok": True}


# ---------- الأرتكلات ----------
def save_article(c, ctx, s, d):
    if not is_editor(s): raise Err("forbidden", 403)
    if d.get("kind") not in ("men", "women", "girls"): raise Err("bad_request")
    vals = {k: (_num(d, k) or None) if d.get(k) not in (None, "") else None for k in ("ppj", "jalad", "sheets", "mins")}
    for k, v in vals.items():
        if d.get(k) not in (None, "") and not v: raise Err("bad_nn")
    notes = _txt(d, "notes")
    with tx(c):
        if d.get("id"):
            aid = _int(d["id"])
            old = c.execute("select code,kind,ppj,jalad,sheets,mins,notes from articles where id=?", (aid,)).fetchone()
            if not old: raise Err("not_found", 404)
            c.execute("update articles set kind=?,ppj=?,jalad=?,sheets=?,mins=?,notes=? where id=?",
                      (d["kind"], vals["ppj"], vals["jalad"], vals["sheets"], vals["mins"], notes, aid))
            store.audit(c, ctx, who(s), "update", "articles", aid, list(old), {**vals, "kind": d["kind"], "notes": notes})
            return {"id": aid}
        code = _txt(d, "code", 40)
        if not code: raise Err("need_code")
        if c.execute("select 1 from articles where code=?", (code,)).fetchone(): raise Err("dup")
        aid = c.execute("insert into articles(code,kind,ppj,jalad,sheets,mins,notes) values(?,?,?,?,?,?,?)",
                        (code, d["kind"], vals["ppj"], vals["jalad"], vals["sheets"], vals["mins"], notes)).lastrowid
        store.audit(c, ctx, who(s), "create", "articles", aid, None, {"code": code, **vals})
        return {"id": aid}


def deactivate_article(c, ctx, s, d):
    if not is_editor(s): raise Err("forbidden", 403)
    reason = _txt(d, "reason")
    if not reason: raise Err("need_reason")
    with tx(c):
        old = c.execute("select code from articles where id=? and active=1", (_int(d.get("id")),)).fetchone()
        if not old: raise Err("not_found", 404)
        c.execute("update articles set active=0 where id=?", (_int(d["id"]),))
        store.audit(c, ctx, who(s), "delete", "articles", _int(d["id"]), {"code": old[0]}, None, reason)
    return {"ok": True}


# ---------- المستخدمون والإعدادات ----------
def _sections_list(v):
    if v is None: return None
    if not isinstance(v, list): raise Err("bad_request")
    return json.dumps([x for x in v if x in SECTIONS])


def add_user(c, ctx, s, d):
    _need_mgr(s)
    name = _txt(d, "name", 60)
    if not name: raise Err("need_name")
    if d.get("role") not in ROLES: raise Err("bad_request")
    code, secs = valid_code(d.get("code")), _sections_list(d.get("sections"))
    with tx(c):
        if code_taken(c, ctx, code): raise Err("dup")
        uid = c.execute("insert into users(name,role,code_hash,sections,active,created_at) values(?,?,?,?,1,?)",
                        (name, d["role"], store.hcode(ctx, code), secs, ctx.stamp())).lastrowid
        store.audit(c, ctx, who(s), "create", "users", uid, None, {"name": name, "role": d["role"]})
    return {"id": uid}


def update_user(c, ctx, s, d):
    _need_mgr(s)
    with tx(c):
        u = c.execute("select id,name,role,active,sections from users where id=?", (_int(d.get("id")),)).fetchone()
        if not u: raise Err("not_found", 404)
        role = d.get("role", u[2]); active = int(d["active"]) if "active" in d else u[3]
        if role not in ROLES or active not in (0, 1): raise Err("bad_request")
        if u[2] == "manager" and u[3] == 1 and (role != "manager" or active == 0):
            if c.execute("select count(*) from users where role='manager' and active=1 and id<>?", (u[0],)).fetchone()[0] == 0:
                raise Err("last_manager")
        if str(u[0]) == s["ref"] and active == 0: raise Err("u_self")
        secs = _sections_list(d["sections"]) if "sections" in d else u[4]
        c.execute("update users set role=?,active=?,sections=? where id=?", (role, active, secs, u[0]))
        if d.get("code"):
            code = valid_code(d["code"])
            if code_taken(c, ctx, code, ignore_user=u[0]): raise Err("dup")
            c.execute("update users set code_hash=? where id=?", (store.hcode(ctx, code), u[0]))
        if d.get("code") or active == 0:
            c.execute("delete from sessions where kind='user' and ref=? and token<>?", (str(u[0]), s["token"]))
        store.audit(c, ctx, who(s), "update", "users", u[0], {"role": u[2], "active": u[3]},
                    {"role": role, "active": active, "code_changed": bool(d.get("code"))})
    return {"ok": True}


def save_settings(c, ctx, s, d):
    _need_mgr(s)
    new = {}
    if "wh" in d:
        wh = _num(d, "wh", req=True, mx=24)
        if wh < 1: raise Err("bad_nn")
        new["wh"] = wh
    if "ws" in d:
        if str(d["ws"]) not in list("0123456"): raise Err("bad_request")
        new["ws"] = int(d["ws"])
    for k in ("c1", "c2", "c3"):
        if k in d: new[k] = _txt(d, k, 30)
    for k in ("ns", "nl"):
        if k in d:
            n = _num(d, k, req=True, mx=50)
            if n < 1 or n != int(n): raise Err("bad_nn")
            new[k] = int(n)
    if "wa" in d:
        wa = re.sub(r"\D", "", str(d["wa"] or ""))
        if wa and not 8 <= len(wa) <= 15: raise Err("bad_nn")
        new["wa"] = wa
    if "retention" in d: new["retention"] = "0" if str(d["retention"]) in ("0", "false", "False") else "1"
    with tx(c):
        if "sc" in d:
            if not isinstance(d["sc"], dict): raise Err("bad_request")
            sc = {}
            for k, v in d["sc"].items():
                v = str(v or "").strip()
                if not v: continue
                if k not in SEC_AR: raise Err("bad_request")
                v = valid_code(v)
                if v in sc.values() or user_code_taken(c, ctx, v): raise Err("dup")
                sc[k] = v
            c.execute("delete from sessions where kind='section'")
            new["sc"] = json.dumps(sc)
        for k, v in new.items(): store.put(c, k, v)
        store.audit(c, ctx, who(s), "update", "settings", None, None, {k: ("***" if k == "sc" else v) for k, v in new.items()})
    return {"ok": True}


def wa_done(c, ctx, s, d):
    _need_mgr(s)
    c.execute("update outbox set status='sent' where id=?", (_int(d.get("id")),))
    return {"ok": True}
