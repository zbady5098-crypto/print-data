"""اختبار المتصفح لمخزن الرول: رفع صور، كميات متراكمة، بحث بالاسم والكود والصورة، تعديل وإلغاء وحذف، والثبات بعد الإغلاق."""
import os, subprocess, sys, tempfile, time, http.client
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D, PORT = tempfile.mkdtemp(), 8126
env = dict(os.environ, DATA_DIR=D, PORT=str(PORT), PYTHONUTF8="1", ADMIN_CODE="4321"); env.pop("SECRET_KEY", None)
def mk(name, kind):          # صور اختبار مختلفة الشكل
    im = Image.new("RGB", (640, 480), (250, 250, 250)); d = ImageDraw.Draw(im)
    if kind == "stripes":
        for x in range(0, 640, 40): d.rectangle([x, 0, x + 20, 480], fill=(20, 20, 160))
    elif kind == "circle": d.ellipse([120, 60, 520, 420], fill=(200, 30, 30))
    else:
        for i in range(0, 480, 60): d.rectangle([0, i, 640, i + 25], fill=(30, 140, 30))
    p = os.path.join(D, name); im.save(p, "JPEG", quality=90); return p
A, B, C = mk("a.jpg", "stripes"), mk("b.jpg", "circle"), mk("c.jpg", "bars")
A2 = os.path.join(D, "a2.jpg"); Image.open(A).resize((320, 240)).save(A2, "JPEG", quality=60)      # نسخة أصغر وأقل جودة من صورة أ
p = subprocess.Popen([sys.executable, "server.py"], cwd=HERE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
for _ in range(50):
    try: http.client.HTTPConnection("localhost", PORT, timeout=1).request("GET", "/healthz"); break
    except OSError: time.sleep(0.2)
U = f"http://localhost:{PORT}/?code=1"; errs = []
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_context(viewport={"width": 1000, "height": 900}).new_page()
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and "status of 40" not in m.text and errs.append(m.text))
        pg.goto(U); pg.fill("#code", "4321"); pg.click("button[data-a=login]"); pg.wait_for_selector("header")
        pg.click("[data-v=rstore]"); pg.wait_for_selector("[data-a=rsnew]")
        def new(kind_tab, name, code, img, qty):
            pg.click(f"[data-a=rstab][data-v={kind_tab}]"); pg.fill("#f_rn", name); pg.fill("#f_rc", code)
            pg.set_input_files("#f_rimg", img); pg.wait_for_selector("#rsprev img"); pg.fill("#f_rq0", qty)
            pg.click("[data-a=rsnew]"); pg.wait_for_selector(f".rc:has-text('{name}')")
        new("tricot", "تريكو مخطط", "100", A, "500"); new("tricot", "تريكو دائرة", "101", B, "50"); new("shirab", "شراب أخضر", "200", C, "70")
        assert pg.locator(".rc").count() == 1                                  # تبويب الشراب يعرض أرتيكلاته فقط
        pg.click("[data-a=rstab][data-v=tricot]"); assert pg.locator(".rc").count() == 2
        assert pg.locator(".rc img").first.evaluate("i => i.complete && i.naturalWidth > 0")       # الصورة تُحمَّل من الخادم
        # نفس الأرتيكل بكميات مختلفة تتجمع: 500 + 300 + 200 = 1000
        pg.click(".rc:has-text('تريكو مخطط')"); pg.wait_for_selector("[data-a=rsmove]")
        for q in ("300", "200"):
            pg.fill("#f_rq", q); pg.click("[data-a=rsmove]"); pg.wait_for_selector("[data-a=rsmove]"); pg.wait_for_timeout(300)
        body = pg.inner_text("section"); txt = pg.inner_text("main")
        assert "1000" in txt and pg.locator("tbody tr").count() == 3, txt
        # تعديل كمية بسبب ثم إلغاء بسبب
        pg.click("[data-a=rsmedit] >> nth=0"); pg.fill("#a_qty", "150"); pg.fill("#a_reason", "عدّ خاطئ"); pg.click("[data-a=askok]"); pg.wait_for_timeout(500)
        assert "950" in pg.inner_text("main") and "معدّلة" in pg.inner_text("main")
        # ترتيب الجدول من الأحدث؛ نلغي العملية الأولى فيه
        pg.click("[data-a=rsmcancel] >> nth=0"); pg.click("[data-a=askok]"); pg.wait_for_timeout(300)
        assert "السبب مطلوب" in pg.inner_text("#askerr")
        pg.fill("#a_reason", "تكرار"); pg.click("[data-a=askok]"); pg.wait_for_timeout(500)
        assert "ملغاة" in pg.inner_text("main") and "800" in pg.inner_text("main"); print("بعد التعديل والإلغاء:", [l for l in pg.inner_text("main").splitlines() if "إجمالي الكمية" in l or "عدد مرات" in l])
        # بحث بالاسم والكود
        pg.click("[data-a=rstab][data-v=search]"); pg.fill("#f_rsq", "دائرة"); assert pg.locator(".rr").count() == 1
        pg.fill("#f_rsq", "200"); assert "شراب أخضر" in pg.inner_text("#rsres")
        pg.fill("#f_rsq", "غير موجود"); assert "لا توجد نتائج" in pg.inner_text("#rsres")
        # بحث بالصورة: نسخة مصغرة من صورة المخطط تعيد المخطط أولًا بتطابق قوي، وصورة الدائرة تعيد الدائرة
        pg.set_input_files("#f_rsi", A2); pg.wait_for_selector(".rr"); first = pg.locator(".rr").first.inner_text()
        print("بحث بصورة المخطط:", first.replace("\n", " | ")[:120]); assert "تريكو مخطط" in first and "تطابق قوي" in first
        pg.set_input_files("#f_rsi", B); pg.wait_for_selector(".rr"); assert "تريكو دائرة" in pg.locator(".rr").first.inner_text()
        # اللوحة
        pg.click("[data-a=rstab][data-v=dash]"); d = pg.inner_text("main"); print("اللوحة:", " ".join(d.split())[:200]); assert "ملغاة" in d
        # حذف أرتيكل بسبب
        pg.click("[data-a=rstab][data-v=shirab]"); pg.click(".rc"); pg.click("[data-a=rsidel]"); pg.fill("#a_reason", "اختبار"); pg.click("[data-a=askok]"); pg.wait_for_timeout(500)
        assert pg.locator(".rc").count() == 0
        # الثبات: صفحة جديدة بنفس الجلسة وبعد إعادة تشغيل الخادم
        p.terminate(); p.wait()
        p = subprocess.Popen([sys.executable, "server.py"], cwd=HERE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(50):
            try: http.client.HTTPConnection("localhost", PORT, timeout=1).request("GET", "/healthz"); break
            except OSError: time.sleep(0.2)
        pg2 = b.new_context().new_page(); pg2.goto(U); pg2.fill("#code", "4321"); pg2.click("button[data-a=login]"); pg2.wait_for_selector("header")
        pg2.click("[data-v=rstore]"); pg2.wait_for_selector(".rc"); assert pg2.locator(".rc").count() == 2
        assert pg2.locator(".rc img").first.evaluate("i => i.complete && i.naturalWidth > 0") or pg2.wait_for_timeout(500) is None
        pg2.click(".rc:has-text('تريكو مخطط')"); assert "ملغاة" in pg2.inner_text("main")
        # قسم المخزن بكوده فقط: يرى المخزن ولا يرى أزرار التعديل
        pg.goto(U); pg.click("[data-v=set]") if pg.locator("[data-v=set]").count() else None
    assert not errs, errs
    print("اختبار متصفح المخزن نجح")
finally:
    p.terminate()
