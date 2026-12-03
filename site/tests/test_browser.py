"""اختبار المتصفح على الخادم الحقيقي: مدير + قسمان بأكواد مختلفة، وتأكد أن الإجمالي مشترك وأن كل قسم يرى قسمه فقط."""
import os, subprocess, sys, tempfile, time, http.client
from playwright.sync_api import sync_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D, PORT = tempfile.mkdtemp(), 8125
env = dict(os.environ, DATA_DIR=D, PORT=str(PORT), PYTHONUTF8="1", ADMIN_CODE="4321"); env.pop("SECRET_KEY", None)
p = subprocess.Popen([sys.executable, "server.py"], cwd=HERE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
for _ in range(50):
    try: http.client.HTTPConnection("localhost", PORT, timeout=1).request("GET", "/healthz"); break
    except OSError: time.sleep(0.2)
U = f"http://localhost:{PORT}/?code=1"; errs = []
def page(b):
    ctx = b.new_context(viewport={"width": 1000, "height": 900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and "status of 40" not in m.text and errs.append(m.text)); return pg
def login(pg, code):
    pg.goto(U); pg.fill("#code", code); pg.click("button[data-a=login]"); pg.wait_for_selector("header")
def save(pg): pg.click("section button[data-a$=save]"); pg.wait_for_timeout(400)
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = page(b); pg.goto(U); pg.fill("#code", "999"); pg.click("button[data-a=login]"); pg.wait_for_timeout(300)
        print("كود غلط:", pg.inner_text("#err")); assert "غير صحيح" in pg.inner_text("#err")
        login(pg, "4321"); print("المدير يرى:", pg.locator(".tile").count(), "بلاطة")
        assert pg.locator(".tile").count() == 14
        # أرتكل + أكواد الأقسام من الإعدادات
        pg.click("[data-v=arts]"); pg.fill("#f_code", "A100"); pg.fill("#f_ppj", "12"); pg.click("button[data-a=asave]"); pg.wait_for_selector("td:text('A100')")
        pg.click("[data-a=home]"); pg.click("[data-v=set]")
        for sec, code in (("small", "202"), ("large", "203"), ("dash", "211"), ("ctl", "205"), ("main", "206")): pg.fill(f"#sc_{sec}", code)
        pg.fill("#f_c1", "أحمر"); pg.click("button[data-a=setsave]"); pg.wait_for_selector(".err.ok"); print("إعدادات:", pg.inner_text("#err"))
        # قسم صغير من متصفح منفصل
        s1 = page(b); login(s1, "202"); print("قسم 202:", s1.locator("h2").inner_text(), "| بلاطات:", s1.locator(".tile").count()); assert s1.locator("h2").inner_text() == "ماكينة صغيرة" and s1.locator("[data-a=home]").count() == 0
        for prod, sh, su, dn in ((1000, 50, 0, 1), (800, 0, 30, 0.5)):
            s1.fill("#f_prod", str(prod)); s1.fill("#f_short", str(sh)); s1.fill("#f_sur", str(su)); s1.fill("#f_down", str(dn)); save(s1)
        # قسم كبير من متصفح ثالث
        s2 = page(b); login(s2, "203")
        s2.fill("#f_prod", "2000"); s2.fill("#f_short", "100"); save(s2)
        s2.fill("#f_prod", "-5"); save(s2); print("قيمة سالبة:", s2.inner_text("#err")); assert s2.inner_text("#err")
        # الإجمالي الأسبوعي في القسم الصغير (قسم 203 لا يظهر هنا)
        w = s1.locator("section").nth(1).inner_text().replace("\n", " | "); print("أسبوع الصغير:", w); assert "1800" in w and "50" in w and "30" in w and "1.5" in w and "2000" not in w
        # إعادة تحميل الصفحة: البيانات ما زالت موجودة
        s1.reload(); s1.wait_for_selector("header"); assert "1800" in s1.locator("section").nth(1).inner_text()
        # قسم الكنترول
        s3 = page(b); login(s3, "205")
        s3.select_option("#f_t", "recv"); s3.fill("#f_art", "A100"); s3.fill("#f_col", "أبيض"); s3.fill("#f_qty", "500"); save(s3)
        s3.select_option("#f_t", "unload"); s3.fill("#f_art", "A100"); s3.fill("#f_col", "أبيض"); s3.fill("#f_qty", "600"); save(s3); print("تفريغ أكثر من الرصيد:", s3.inner_text("#err")); assert "الرصيد" in s3.inner_text("#err")
        s3.fill("#f_art", "A100"); s3.fill("#f_col", "أبيض"); s3.fill("#f_qty", "400"); save(s3)
        print("جدول الكنترول:", s3.locator("section.sc").first.locator("tbody tr").first.inner_text().replace("\t", " ").replace("\n", " "))
        # قسم الكنترول لا يصل لبيانات الإنتاج عبر الـAPI
        r = s3.evaluate("fetch('/api/data').then(r=>r.json()).then(d=>Object.keys(d.rec).join(','))"); print("بيانات قسم الكنترول:", r); assert r == "ctl"
        # لوحة التحكم بكود 211 (قراءة فقط) تجمع كل الأقسام لكل قسم في بطاقة
        d = page(b); login(d, "211"); cards = d.locator(".cards section"); print("بطاقات اللوحة:", cards.count())
        t = d.locator(".cards").inner_text().replace("\n", " | "); print(t[:260]); assert "3800" not in t
        assert "1800" in cards.nth(0).inner_text() and "2000" in cards.nth(1).inner_text()   # الصغير والكبير منفصلان
        assert d.locator("button[data-a=del]").count() == 0
        # المدير: حذف ناعم بسبب، ثم تظهر النتيجة للجميع
        pg.click("[data-a=home]"); pg.click("[data-v=small]"); pg.once("dialog", lambda dl: dl.accept("تسجيل مكرر")); pg.locator("button[data-a=del]").first.click(); pg.wait_for_timeout(500)
        pg.reload(); pg.wait_for_selector("header"); w2 = pg.locator("section").nth(1).inner_text().replace("\n", " | "); print("بعد الحذف (والصفحة بقيت في القسم):", w2)
        assert pg.locator("h2").inner_text() == "ماكينة صغيرة" and "1000" in w2 and "1800" not in w2 and "30" not in w2.split("الزيادة")[1][:8]
        s1.reload(); s1.wait_for_selector("header"); assert "1000" in s1.locator("section").nth(1).inner_text()       # القسم يرى الحذف فورًا
        # خروج وعودة بكود المدير
        pg.click("[data-a=logout]"); pg.wait_for_selector("#code"); login(pg, "4321")
        b.close()
finally:
    p.terminate(); p.wait(); err = p.stderr.read().decode()
print("أخطاء المتصفح:", errs or "لا يوجد"); assert not errs and "Traceback" not in err, err
print("اختبار المتصفح نجح")
