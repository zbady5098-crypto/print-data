import glob, os, sqlite3, time
from datetime import datetime


def backup(ctx, keep=14):
    """نسخة احتياطية متسقة في مجلد backups بجوار القاعدة، مع الاحتفاظ بآخر keep نسخة."""
    d = os.path.join(ctx.dir, "backups"); os.makedirs(d, exist_ok=True)
    out = os.path.join(d, "press-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".db")
    src, dst = ctx.conn(), sqlite3.connect(out)
    try: src.backup(dst)
    finally: dst.close(); src.close()
    for old in sorted(glob.glob(os.path.join(d, "press-*.db")))[:-keep]: os.remove(old)
    return out


def loop(ctx, hours=6):
    while True:
        try: backup(ctx)
        except Exception as e: print("تعذر النسخ الاحتياطي:", e)
        time.sleep(hours * 3600)
