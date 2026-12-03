"""تشغيل كل الاختبارات: python3 tests/run_all.py"""
import importlib.util, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)); ok = True
tests = ["test_retention.py", "test_logic.py", "test_rstore.py", "test_http_persist.py"]
if importlib.util.find_spec("playwright") and importlib.util.find_spec("PIL"): tests += ["test_browser.py", "test_browser_rs.py"]
else: print("تخطي اختبار المتصفح (يحتاج: pip install playwright && playwright install chromium)")
for t in tests:
    r = subprocess.run([sys.executable, os.path.join(here, t)], capture_output=True, text=True, env=dict(os.environ, PYTHONUTF8="1"))
    last = (r.stdout.strip().splitlines() or ["(لا مخرجات)"])[-1]
    print(("نجح  " if r.returncode == 0 else "فشل  ") + t + " — " + last)
    if r.returncode: ok = False; print(r.stdout[-800:], r.stderr[-800:])
sys.exit(0 if ok else 1)
