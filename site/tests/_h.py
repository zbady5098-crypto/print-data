import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import logic, store

def fresh(today=None):
    """سياق جديد بقاعدة مؤقتة. today اختياري لمحاكاة تاريخ معيّن."""
    os.environ.pop("SECRET_KEY", None)
    ctx = store.Ctx(tempfile.mkdtemp(), "Africa/Cairo")
    if today:
        from datetime import datetime
        ctx.now = lambda: datetime.fromisoformat(today)
    os.environ["ADMIN_CODE"] = "111"
    store.init_db(ctx)
    return ctx

def sess(c, ctx, code, ip="1.1.1.1"):
    token, s, _ = logic.login(c, ctx, code, ip, notify_wa=False)
    return s

def raises(code, f, *a, **kw):
    try: f(*a, **kw)
    except logic.Err as e: assert e.code == code, (code, e.code); return True
    raise AssertionError(f"لم يحدث الخطأ المتوقع {code}")
