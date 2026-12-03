"use strict";
/* طباعة ديجتال - الواجهة. كل البيانات تأتي من الخادم وتُحفظ في قاعدة البيانات. */
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
let L = "ar"; try { L = localStorage.getItem("lang") || "ar"; } catch (e) {}
let M = null, V = "home", EDIT = null, MWD = "", DK = "week", DD = "", DE = "";

const NAV = {dash: "لوحة التحكم|Dashboard", arts: "بيانات الأرتكلات|Article Data", small: "ماكينة صغيرة|Small machine", large: "ماكينة كبيرة|Large machine",
  down: "الأعطال|Downtime", ctl: "كنترول الماكينات|Machine Control", main: "الكنترول الكبير|Main Control", dtf: "DTF|DTF", roll: "الرول|Roll", rstore: "مخزن الرول|Roll Warehouse",
  tri: "كنترول التريكو|Tricot Control", short: "بيانات النواقص|Shortages", users: "المستخدمون والصلاحيات|Users & Permissions", set: "الإعدادات|Settings"};
const ALLOW = {supervisor: ["dash", "arts", "small", "large", "down", "ctl", "main", "dtf", "roll", "tri", "short", "rstore"], control: ["arts", "ctl", "main", "tri"], worker: ["small", "large", "down", "arts"]};
const SECS = ["dash", "arts", "small", "large", "down", "ctl", "main", "dtf", "roll", "tri", "short", "rstore"];
const ROLES = ["manager", "supervisor", "control", "worker"], COL = ["c1", "c2", "c3"];
const SZK = {men: [42, 43, 44, 45, 46], women: [38, 39, 40, 41, 42], girls: [32, 33, 34, 35, 36]};
const SZ_ALL = [32, 33, 34, 35, 36, 38, 39, 40, 41, 42, 43, 44, 45, 46];

const TX = {title: "طباعة ديجتال|Digital Printing", ph: "ادخل الكود الخاص بك|Enter your code", enter: "دخول|Sign in", hello: "مرحبًا|Welcome", logout: "خروج|Log out",
  lang: "English|العربية", back: "رجوع|Back", save: "حفظ|Save", cancel: "إلغاء|Cancel", edit: "تعديل|Edit", remove: "إيقاف|Deactivate", del: "حذف|Delete", enable: "تفعيل|Enable",
  reason: "سبب الإيقاف؟|Reason for deactivating?", reason_del: "سبب الحذف؟|Reason for deleting?", empty: "لا توجد بيانات بعد|No data yet", ro: "عرض فقط: التعديل للمدير والمشرف.|View only: editing is for managers and supervisors.",
  bad: "الكود غير صحيح|Incorrect code", too_many: "محاولات كثيرة خاطئة، حاول بعد 10 دقائق|Too many wrong attempts. Try again in 10 minutes.", conn: "تعذر الاتصال بالخادم|Cannot reach the server",
  server: "حدث خطأ في الخادم|Server error", forbidden: "ليس لديك صلاحية|You do not have permission", need_qty: "أدخل الكمية (أكبر من صفر)|Enter the quantity (greater than zero)",
  bad_nn: "القيم يجب أن تكون أرقامًا صحيحة وغير سالبة|Values must be valid non-negative numbers", bad_down: "ساعات الأعطال لا تزيد عن 24|Downtime cannot exceed 24 hours",
  bad_time: "وقت النهاية يجب أن يكون بعد البداية|End time must be after start time", bad_good: "السليم أكبر من الداخل للفرز|Good quantity exceeds sorting input",
  over_bal: "الكمية أكبر من الرصيد المتاح|Quantity exceeds the available balance", would_negative: "لا يمكن الحذف: سيصبح رصيد لاحق سالبًا|Cannot delete: a later balance would go negative",
  no_art: "اكتب الأرتكل|Enter the article", dup: "هذا الكود أو الرقم مستخدم|This code or number is already used",
  u_bad: "الكود يجب أن يكون أرقامًا (3 على الأقل)|Code must be digits (3 or more)", last_manager: "لا يمكن إيقاف أو تغيير دور آخر مدير نشط|Cannot deactivate or demote the last active manager",
  u_self: "لا يمكنك إيقاف حسابك|You cannot deactivate your own account", bad_date: "تاريخ غير صحيح|Invalid date",
  too_old: "التاريخ أقدم من فترة الاحتفاظ بالبيانات|Date is older than the data retention period", bad_request: "بيانات غير صحيحة|Invalid data",
  need_reason: "السبب مطلوب|A reason is required", need_code: "رقم الأرتكل مطلوب|Article number is required", need_name: "الاسم مطلوب|Name is required", not_found: "غير موجود|Not found",
  date: "التاريخ|Date", machine: "الماكينة|Machine", art: "الأرتكل|Article", color: "اللون|Color", qty: "الكمية|Quantity", notes: "ملاحظات|Notes", why: "السبب|Reason",
  start: "البداية|Start", end: "النهاية|End", hours: "المدة (ساعة)|Hours", sm: "صغيرة|Small", lg: "كبيرة|Large",
  tot_req: "الإنتاج المطلوب|Required production", tot_prod: "إجمالي الإنتاج|Total output", tot_short: "إجمالي العجز|Total shortfall", tot_sur: "إجمالي الزيادة|Total surplus", tot_down: "إجمالي ساعات الأعطال|Total downtime hours",
  week_tot: "إجمالي الأسبوع|Weekly total", down_s: "ساعات أعطال الصغيرة|Small downtime hours", down_l: "ساعات أعطال الكبيرة|Large downtime hours",
  stage: "المرحلة|Stage", recv: "استلام من الماكينات|Receive from machines", unload: "تفريغ|Unload", sort: "فرز|Sort", deliver: "تسليم للكنترول الكبير|Deliver to main control",
  good_s: "السليم بعد الفرز|Good after sorting", good: "السليم|Good", wu: "بانتظار التفريغ|Awaiting unload", ws: "بانتظار الفرز|Awaiting sorting", wd: "بانتظار التسليم|Awaiting delivery",
  received: "المستلم|Received", unloaded: "المفرغ|Unloaded", delivered: "المسلّم|Delivered", pend: "بانتظار الاستلام|Pending receipt",
  req: "المطلوب|Required", prod: "الإنتاج|Output", surplus: "الزيادة|Surplus", short: "العجز|Shortfall", dir: "الحركة|Movement", in: "داخل|In", out: "خارج|Out", bal: "الرصيد|Balance",
  size: "المقاس|Size", day: "اليوم|Day", week: "الأسبوع|Week", month: "الشهر|Month", custom: "فترة مخصصة|Custom range", from: "من|From", to: "إلى|To", none: "—|—",
  code: "رقم الأرتكل|Article No.", kind: "النوع|Type", men: "رجالي|Men", women: "حريمي|Women", girls: "بناتي|Girls", ppj: "عدد القطع في الجلدة|Pieces per jalda",
  jalad: "عدد الجلد المطلوب|Jalad required", sheets: "عدد الشيتات/الرميات|Sheets / throws", mins: "زمن الشيت (دقيقة)|Sheet time (min)", sizes: "المقاسات|Sizes",
  link_title: "رابط دخول العمال|Worker login link", copy: "نسخ|Copy", copied: "تم النسخ|Copied", share: "إرسال عبر واتساب|Share via WhatsApp", opening: "رصيد مرحّل|Carried balance", mach_f: "الماكينة|Machine", rs_tricot: "التريكو|Tricot", rs_shirab: "الشراب|Socks", rs_search: "البحث|Search", rs_dash: "لوحة المخزن|Warehouse dashboard", rs_name: "اسم الأرتيكل|Article name", rs_code: "كود الأرتيكل|Article code", rs_img: "صورة الأرتيكل|Article photo", rs_noimg: "بدون صورة|No photo", rs_qty0: "الكمية (اختياري)|Quantity (optional)", rs_add: "إضافة أرتيكل|Add article", rs_total: "إجمالي الكمية|Total quantity", rs_times: "عدد مرات التسجيل|Times recorded", rs_regdate: "تاريخ تسجيل الأرتيكل|Registered on", rs_addqty: "إضافة كمية|Add quantity", rs_note: "ملاحظة|Note", rs_hist: "سجل العمليات|Operations log", rs_edit_item: "تعديل الأرتيكل|Edit article", rs_del_item: "حذف الأرتيكل|Delete article", rs_cancel: "إلغاء العملية|Cancel entry", rs_cancelled: "ملغاة|Cancelled", rs_edited: "معدّلة|Edited", rs_active: "سارية|Active", rs_status: "الحالة|Status", rs_reason: "السبب|Reason", rs_ok: "تأكيد|Confirm", rs_close: "إغلاق|Close", rs_by: "سُجّلت بواسطة|Recorded by", rs_kind: "القسم|Section", rs_del_ask: "حذف الأرتيكل (تُخفى عملياته ويبقى السجل). اكتب سبب الحذف|Delete article (its entries are hidden, history is kept). Enter the reason", rs_cancel_ask: "إلغاء عملية إضافة الكمية. اكتب السبب|Cancel this quantity entry. Enter the reason", rs_edit_ask: "تعديل كمية العملية. اكتب السبب|Edit this entry's quantity. Enter the reason", rs_rm_img: "حذف الصورة الحالية|Remove current photo", rs_keep_img: "اتركها فارغة للإبقاء على الصورة الحالية|Leave empty to keep the current photo", rs_s_text: "ابحث بالاسم أو الكود|Search by name or code", rs_s_img: "ابحث بصورة الأرتيكل|Search by article photo", rs_s_note: "البحث بالصورة يقارن الشكل العام للصورة بصور الأرتيكلات المسجلة، وأدق نتيجة تكون بصورة قريبة من صورة الأرتيكل المسجلة (نفس الزاوية والإضاءة). هو ليس تعرّفًا ذكيًا على الأشياء.|Photo search compares the overall look of the photo with the registered photos; it works best with a photo close to the registered one (same angle and light). It is not AI object recognition.", rs_strong: "تطابق قوي|Strong match", rs_sim: "تشابه|Similar", rs_weak: "تشابه ضعيف|Weak similarity", rs_weak_note: "لا يوجد تطابق قوي. دي أقرب النتائج فقط.|No strong match. These are the closest only.", rs_none: "لا توجد نتائج|No results", rs_c_tricot: "عدد أرتيكلات التريكو|Tricot articles", rs_c_shirab: "عدد أرتيكلات الشراب|Socks articles", rs_q_tricot: "كمية التريكو|Tricot quantity", rs_q_shirab: "كمية الشراب|Socks quantity", rs_q_all: "إجمالي الكميات المسجلة|All recorded quantities", rs_n_moves: "عدد عمليات الإضافة|Quantity entries", rs_log: "التعديلات والإلغاءات|Edits and cancellations", rs_empty: "لا توجد أرتيكلات بعد|No articles yet", bad_image: "الصورة غير صالحة|Invalid image", rs_similar: "نسبة التشابه|Similarity", need_color: "اكتب اللون|Enter the color", arch_t: "ملخص شهري للسنوات السابقة|Monthly summary of past years", month: "الشهر|Month", wa_pending: "رسائل واتساب بانتظار الإرسال|WhatsApp messages waiting to be sent",
  u_name: "الاسم|Name", u_code: "الكود (3 أرقام على الأقل)|Code (3+ digits)", role: "الدور|Role", r_manager: "المدير|Manager", r_supervisor: "المشرف|Supervisor",
  r_control: "موظف الكنترول|Control staff", r_worker: "عامل|Worker", add: "إضافة|Add", newcode: "تغيير الكود|Change code", active: "نشط|Active", secs: "الأقسام|Sections",
  secnote: "المدير يفتح كل الأقسام|Managers can open every section", reset_def: "الافتراضي|Default", saved: "تم الحفظ|Saved",
  set_wh: "ساعات العمل اليومية|Daily work hours", set_ws: "أول يوم في الأسبوع|First day of the week", set_c1: "اسم اللون 1|Color 1 name", set_c2: "اسم اللون 2|Color 2 name",
  set_c3: "اسم اللون 3|Color 3 name", set_ns: "عدد الماكينات الصغيرة|Small machines", set_nl: "عدد الماكينات الكبيرة|Large machines", set_wa: "رقم واتساب المدير (إشعار الدخول)|Admin WhatsApp number (login alerts)",
  sec_h: "أكواد الأقسام: كل كود يفتح قسمه فقط (اتركه فارغًا لإيقاف الدخول بكود هذا القسم)|Section codes: each opens only its section (leave empty to disable)",
  set_ret: "المسح السنوي للبيانات|Yearly data purge", ret_note: "تُمسح بيانات السنة القديمة، وآخر شهرين (نوفمبر وديسمبر) يبقيان حتى نهاية مارس ثم يُمسحان.|Old-year data is purged; the last two months (Nov-Dec) are kept until the end of March, then purged.",
  c1: "لون 1|Color 1", c2: "لون 2|Color 2", c3: "لون 3|Color 3", d0: "الأحد|Sunday", d1: "الاثنين|Monday", d2: "الثلاثاء|Tuesday", d3: "الأربعاء|Wednesday", d4: "الخميس|Thursday", d5: "الجمعة|Friday", d6: "السبت|Saturday"};
const t = k => { if (M && /^c[123]$/.test(k) && M.settings[k]) return M.settings[k]; const v = TX[k]; return v ? v.split("|")[L === "ar" ? 0 : 1] : k; };
const nm = v => NAV[v].split("|")[L === "ar" ? 0 : 1];

// ---------- أدوات ----------
const fmt = n => Number.isInteger(+n) ? String(+n) : String(+(+n).toFixed(2));
const sum = (a, f) => a.reduce((s, x) => s + (+f(x) || 0), 0);
const recent = a => [...(a || [])].reverse().slice(0, 300);
const iso = d => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
function range(k, d, e) {
  if (k === "day") return [d, d];
  if (k === "custom") return d <= (e || d) ? [d, e || d] : [e, d];
  const x = new Date(d + "T00:00:00");
  if (k === "week") { const s = new Date(x); s.setDate(x.getDate() - ((x.getDay() - (+M.settings.ws) + 7) % 7)); const f = new Date(s); f.setDate(s.getDate() + 6); return [iso(s), iso(f)]; }
  return [iso(new Date(x.getFullYear(), x.getMonth(), 1)), iso(new Date(x.getFullYear(), x.getMonth() + 1, 0))];
}
const opt = (a, cur) => a.map(([v, l]) => `<option value="${esc(v)}"${String(v) === String(cur) ? " selected" : ""}>${esc(l)}</option>`).join("");
const lab = (k, h) => `<label>${t(k)}${h}</label>`;
const inp = (id, ty = "text", x = "") => `<input id="f_${id}" type="${ty}" ${x}>`;
const sel = (id, a, cur) => `<select id="f_${id}">${opt(a, cur)}</select>`;
const val = id => $("f_" + id).value;
const N = 'min="0" step="any" inputmode="decimal"';
const colOpts = () => COL.map(c => [c, t(c)]);
const artOpts = () => M.articles.filter(a => a.active).map(a => [a.code, a.code]);
const mlab = m => { const [a, b] = m.split(":"); return t(a === "small" ? "sm" : "lg") + " " + b; };
const kv = (k, v) => `<div class="kv"><span>${t(k)}</span><b>${typeof v === "number" ? fmt(v) : esc(v)}</b></div>`;
const frm = (h, act, arg = "") => `<section><div class="fg">${h}</div><button data-a="${act}" data-v="${esc(arg)}">${t("save")}</button><div id="err" class="err" role="alert"></div></section>`;
function tbl(cols, rows, del) {
  const d = del && M.me.editor, h = cols.map(c => `<th>${t(c)}</th>`).join("") + (d ? "<th></th>" : "");
  const b = rows.map((r, i) => `<tr>${r.map(v => `<td>${esc(v)}</td>`).join("")}${d ? `<td>${del.skip && del.skip[i] ? "" : `<button class="alt" data-a="del" data-v="${del.coll}:${del.ids[i]}">${t("del")}</button>`}</td>` : ""}</tr>`).join("");
  return `<section class="sc"><table><thead><tr>${h}</tr></thead><tbody>${b || `<tr><td colspan="${cols.length}" class="hint">${t("empty")}</td></tr>`}</tbody></table></section>`;
}
const weekBox = (inner, r0, r1) => `<section><div class="ctl"><b>${t("week_tot")}</b><input type="date" value="${MWD || M.today}" data-ch="mwd"><span class="hint">${r0} → ${r1}</span></div>${inner}</section>`;

async function api(url, body) {
  let r;
  try { r = await fetch(url, body === undefined ? {} : {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); }
  catch (e) { throw {error: "conn"}; }
  let d = {}; try { d = await r.json(); } catch (e) {}
  if (r.status === 401 && d.error === "bad_session") { M = null; render(); throw {error: "bad_session"}; }
  if (!r.ok) throw d.error ? d : {error: "server"};
  return d;
}
async function reload() { M = await api("/api/data"); if (!M.sections.includes(V) && V !== "home") V = M.sections.length === 1 ? M.sections[0] : "home"; render(); }
const msg = (k, ok) => { const e = $("err"); if (e) { e.className = ok ? "err ok" : "err"; e.textContent = t(k); } else alert(t(k)); };
const run = async f => { try { await f(); } catch (e) { if (!e || e.error === "bad_session") return; msg(e.error || "server"); } };

// ---------- العرض ----------
function render() {
  const h = document.documentElement; h.lang = L; h.dir = L === "ar" ? "rtl" : "ltr"; document.title = t("title");
  $("app").innerHTML = !M ? loginV() : header() + (V === "home" ? homeV() : scr());
  after();
}
const header = () => `<header><img src="/static/logo.jpg" alt="Milano"><span>${t("hello")} ${esc(M.me.name)}</span><button class="alt" data-a="lang">${t("lang")}</button><button data-a="logout">${t("logout")}</button></header>`;
const loginV = () => `<button class="alt fl" data-a="lang">${t("lang")}</button><main class="card"><img class="lg" src="/static/logo.jpg" alt="Milano"><h1>${t("title")}</h1>
<input id="code" type="password" inputmode="numeric" autocomplete="off" placeholder="${t("ph")}" data-enter="login"><button data-a="login">${t("enter")}</button><div id="err" class="err" role="alert"></div></main>`;

function homeV() {
  let x = "";
  if (M.me.kind === "user" && M.me.role === "manager") {
    const url = location.origin + "/";
    x += `<section><h3>${t("link_title")}</h3><input class="copy" id="lk" readonly value="${esc(url)}"><button data-a="copy">${t("copy")}</button> <a class="btn alt" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(url)}">${t("share")}</a></section>`;
    if ((M.outbox || []).length) x += `<section class="wa"><h3>${t("wa_pending")}</h3>${M.outbox.map(o => `<a href="${esc(o.link)}" target="_blank" rel="noopener" data-a="wadone" data-v="${o.id}">${esc(o.text)}</a>`).join("")}</section>`;
  }
  return `<main class="wrap">${x}<div class="g">${M.sections.map(v => `<button class="tile" data-a="go" data-v="${v}">${nm(v)}</button>`).join("")}</div></main>`;
}
function scr() {
  const f = {arts: artsV, small: () => mV("small"), large: () => mV("large"), down: downV, ctl: ctlV, main: mainV, dtf: () => simV("dtf"), roll: () => simV("roll"), tri: triV, short: shortV, rstore: rsV, dash: dashV, users: usersV, set: setV}[V];
  return `<main class="wrap">${M.sections.length > 1 ? `<p><button class="alt" data-a="home">${t("back")}</button></p>` : ""}<h2>${nm(V)}</h2>${f ? f() : ""}</main>`;
}
function after() {
  document.querySelectorAll('input[type=date][id^="f_"]').forEach(i => { if (!i.value && M) i.value = M.today; });
  if ($("f_t")) C.cs();
  if (V === "arts" && M) { C.akind(); const a = M.articles.find(x => x.id === EDIT); if (a && $("f_code")) { $("f_code").value = a.code; $("f_code").disabled = true; $("f_kind").value = a.kind; ["ppj", "jalad", "sheets", "mins", "notes"].forEach(k => $("f_" + k).value = a[k] ?? ""); C.akind(); } }
}

function artsV() {
  const ed = M.me.editor;
  const form = ed ? `<section><div class="fg">${lab("code", inp("code", "text", 'maxlength="40"')) + lab("kind", sel("kind", ["men", "women", "girls"].map(k => [k, t(k)]))) + lab("ppj", inp("ppj", "number", N)) + lab("jalad", inp("jalad", "number", N)) + lab("sheets", inp("sheets", "number", N)) + lab("mins", inp("mins", "number", N)) + lab("notes", inp("notes", "text", 'maxlength="200"'))}</div><p>${t("sizes")}: <b id="szl"></b></p><button data-a="asave">${t("save")}</button><div id="err" class="err" role="alert"></div></section>` : `<p class="hint">${t("ro")}</p>`;
  const rows = M.articles.filter(a => a.active).map(a => `<tr><td>${esc(a.code)}</td><td>${t(a.kind)}</td><td>${a.ppj ?? ""}</td><td>${a.jalad ?? ""}</td><td>${a.sheets ?? ""}</td><td>${a.mins ?? ""}</td><td>${esc(a.notes)}</td>${ed ? `<td><button data-a="aedit" data-v="${a.id}">${t("edit")}</button> <button class="alt" data-a="adeact" data-v="${a.id}">${t("remove")}</button></td>` : ""}</tr>`).join("");
  return `${form}<section class="sc"><table><thead><tr>${["code", "kind", "ppj", "jalad", "sheets", "mins", "notes"].map(k => `<th>${t(k)}</th>`).join("")}${ed ? "<th></th>" : ""}</tr></thead><tbody>${rows}</tbody></table></section>`;
}

function mV(ty) {
  const [a, b] = range("week", MWD || M.today), r = (M.rec.mach || []).filter(x => x.ty === ty && x.date >= a && x.date <= b), tot = k => sum(r, x => x[k]), rr = recent(r);
  return frm(lab("date", inp("date", "date")) + lab("art", inp("art", "text", 'maxlength="60"')) + lab("mach_f", inp("mc", "text", 'maxlength="60"')) + lab("tot_req", inp("req", "number", N)) + lab("tot_prod", inp("prod", "number", N)) + lab("tot_short", inp("short", "number", N)) + lab("tot_sur", inp("sur", "number", N)) + lab("tot_down", inp("down", "number", N + ' max="24"')), "msave", ty)
    + weekBox(kv("tot_req", tot("req")) + kv("tot_prod", tot("prod")) + kv("tot_short", tot("short")) + kv("tot_sur", tot("sur")) + kv("tot_down", tot("down")), a, b)
    + tbl(["date", "art", "mach_f", "tot_req", "tot_prod", "tot_short", "tot_sur", "tot_down"], rr.map(x => [x.date, x.art || "", x.mc || "", x.req || 0, x.prod, x.short, x.sur, x.down]), {coll: "mach", ids: rr.map(x => x.id)})
    + archBox(ty);
}
function archBox(ty) {
  const a = (M.arch || []).filter(x => x.ty === ty);
  return a.length ? `<h3>${t("arch_t")}</h3>` + tbl(["month", "tot_prod", "tot_short", "tot_sur", "tot_down"], a.map(x => [x.ym, x.prod, x.short, x.sur, x.down])) : "";
}
function downV() {
  const ms = [["small", +M.settings.ns], ["large", +M.settings.nl]].flatMap(([ty, n]) => Array.from({length: n}, (_, i) => [ty + ":" + (i + 1), t(ty === "small" ? "sm" : "lg") + " " + (i + 1)])), rr = recent(M.rec.down);
  return frm(lab("date", inp("date", "date")) + lab("machine", sel("m", ms)) + lab("start", inp("s", "time")) + lab("end", inp("e", "time")) + lab("why", inp("why", "text", 'maxlength="200"')), "dsave")
    + tbl(["date", "machine", "start", "end", "hours", "why"], rr.map(x => [x.date, mlab(x.m), x.s, x.e, fmt(x.h), x.why]), {coll: "down", ids: rr.map(x => x.id)});
}
function cbal(a, c) {
  const rows = (M.rec.ctl || []).filter(r => r.art === a && r.col === c), f = (ty, k) => sum(rows.filter(r => r.t === ty), r => r[k]);
  const R = f("recv", "qty"), U = f("unload", "qty"), SI = f("sort", "qty"), SG = f("sort", "good"), D = f("deliver", "qty");
  return {R, U, SG, D, wu: R - U, ws: U - SI, wd: SG - D};
}
function ctlV() {
  const ctl = M.rec.ctl || [], pairs = [...new Set(ctl.map(r => r.art + "|" + r.col))].map(k => k.split("|")), rr = recent(ctl);
  const ms = [["", t("none")], ...Array.from({length: +M.settings.ns}, (_, i) => ["small:" + (i + 1), t("sm") + " " + (i + 1)]), ...Array.from({length: +M.settings.nl}, (_, i) => ["large:" + (i + 1), t("lg") + " " + (i + 1)])];
  return frm(lab("stage", `<select id="f_t" data-ch="cs">${opt(["recv", "unload", "sort", "deliver"].map(v => [v, t(v)]))}</select>`) + lab("date", inp("date", "date")) + lab("art", inp("art", "text", 'maxlength="60"')) + lab("color", inp("col", "text", 'maxlength="60"'))
      + `<span id="w_m">${lab("machine", sel("m", ms))}</span>` + lab("qty", inp("qty", "number", N)) + `<span id="w_g">${lab("good_s", inp("good", "number", N))}</span>`, "csave")
    + tbl(["art", "color", "received", "unloaded", "good_s", "delivered", "wu", "ws", "wd"], pairs.map(([a, c]) => { const b = cbal(a, c); return [a, t(c), b.R, b.U, b.SG, b.D, b.wu, b.ws, b.wd]; }))
    + tbl(["date", "stage", "art", "color", "qty", "good_s", "machine"], rr.map(r => [r.date, t(r.t), r.art, t(r.col), r.qty, r.t === "sort" ? r.good : "", r.opening ? t("opening") : (r.m ? mlab(r.m) : "")]), {coll: "ctl", ids: rr.map(r => r.id), skip: rr.map(r => r.opening)});
}
function mainV() {
  const main = M.rec.main || [], keys = Object.keys(M.deliv || {}), rr = recent(main);
  return frm(lab("date", inp("date", "date")) + lab("art", inp("art", "text", 'maxlength="60"')) + lab("color", inp("col", "text", 'maxlength="60"')) + lab("qty", inp("qty", "number", N)), "nsave")
    + tbl(["art", "color", "delivered", "received", "pend"], keys.map(k => { const [a, c] = k.split("|"), d = M.deliv[k], r = sum(main.filter(x => x.art === a && x.col === c), x => x.qty); return [a, t(c), d, r, d - r]; }))
    + tbl(["date", "art", "color", "qty"], rr.map(r => [r.date, r.art, t(r.col) + (r.opening ? " — " + t("opening") : ""), r.qty]), {coll: "main", ids: rr.map(r => r.id), skip: rr.map(r => r.opening)});
}
function simV(coll) {
  const [a, b] = range("week", MWD || M.today), r = (M.rec[coll] || []).filter(x => x.date >= a && x.date <= b), tot = k => sum(r, x => x[k]), rr = recent(r);
  const ms = [...new Set(r.map(x => x.m))].sort((p, q) => p - q);
  return frm(lab("date", inp("date", "date")) + lab("machine", inp("m", "number", 'min="1" max="99" step="1" inputmode="numeric"')) + lab("req", inp("req", "number", N)) + lab("prod", inp("prod", "number", N)) + lab("notes", inp("notes", "text", 'maxlength="200"')), "gsave", coll)
    + weekBox(kv("req", tot("req")) + kv("prod", tot("prod")) + kv("surplus", tot("surplus")) + kv("short", tot("short")), a, b)
    + tbl(["machine", "req", "prod", "surplus", "short"], ms.map(m => { const z = r.filter(x => x.m === m); return [m, sum(z, x => x.req), sum(z, x => x.prod), sum(z, x => x.surplus), sum(z, x => x.short)]; }))
    + tbl(["date", "machine", "req", "prod", "surplus", "short", "notes"], rr.map(x => [x.date, x.m, x.req, x.prod, x.surplus, x.short, x.notes]), {coll, ids: rr.map(x => x.id)});
}
const triBal = a => sum((M.rec.tri || []).filter(r => r.art === a), r => r.dir === "in" ? r.qty : -r.qty);
function triV() {
  const tri = M.rec.tri || [], arts = [...new Set(tri.map(r => r.art))], rr = recent(tri);
  return frm(lab("date", inp("date", "date")) + lab("art", inp("art", "text", 'maxlength="60"')) + lab("dir", sel("dir", [["in", t("in")], ["out", t("out")]])) + lab("qty", inp("qty", "number", N)) + lab("notes", inp("notes", "text", 'maxlength="200"')), "tsave")
    + tbl(["art", "in", "out", "bal"], arts.map(a => [a, sum(tri.filter(r => r.art === a && r.dir === "in"), r => r.qty), sum(tri.filter(r => r.art === a && r.dir === "out"), r => r.qty), triBal(a)]))
    + tbl(["date", "art", "dir", "qty", "notes"], rr.map(r => [r.date, r.art, t(r.dir), r.qty, r.notes]), {coll: "tri", ids: rr.map(r => r.id), skip: rr.map(r => r.opening)});
}
function shortV() {
  const [a, b] = range("week", MWD || M.today), r = (M.rec.short || []).filter(x => x.date >= a && x.date <= b), i = sum(r, x => x.in), o = sum(r, x => x.out), rr = recent(r);
  return frm(lab("date", inp("date", "date")) + lab("art", inp("art", "text", 'maxlength="60"')) + lab("color", inp("col", "text", 'maxlength="60"')) + lab("size", inp("size", "text", 'maxlength="60"')) + lab("in", inp("in", "number", N)) + lab("out", inp("out", "number", N)) + lab("why", inp("why", "text", 'maxlength="200"')) + lab("notes", inp("notes", "text", 'maxlength="200"')), "ssave")
    + weekBox(kv("in", i) + kv("out", o) + kv("bal", i - o), a, b)
    + tbl(["date", "art", "color", "size", "in", "out", "why", "notes"], rr.map(x => [x.date, x.art, t(x.col), x.size, x.in, x.out, x.why, x.notes]), {coll: "short", ids: rr.map(x => x.id)});
}
function dashV() {
  const d = DD || M.today, [s, e] = range(DK, d, DE), R = M.rec;
  // إجمالي الفترة لا يشمل الأرصدة المرحّلة من السنة السابقة، أما الأرصدة التراكمية فتشملها
  const P = r => r.date >= s && r.date <= e && !r.opening, U = r => r.date <= e;
  const card = (v, b) => `<section><h3>${nm(v)}</h3>${b}</section>`;
  const mach = ty => { const r = R.mach.filter(x => x.ty === ty && P(x)); return card(ty, kv("tot_req", sum(r, x => x.req || 0)) + kv("tot_prod", sum(r, x => x.prod)) + kv("tot_short", sum(r, x => x.short)) + kv("tot_sur", sum(r, x => x.sur)) + kv("tot_down", sum(r, x => x.down))); };
  const T = (ty, k, f) => sum(R.ctl.filter(r => r.t === ty && f(r)), r => r[k]);
  const sim = c => { const r = R[c].filter(P); return card(c, kv("req", sum(r, x => x.req)) + kv("prod", sum(r, x => x.prod)) + kv("surplus", sum(r, x => x.surplus)) + kv("short", sum(r, x => x.short))); };
  const ti = f => sum(R.tri.filter(r => r.dir === "in" && f(r)), r => r.qty), to = f => sum(R.tri.filter(r => r.dir === "out" && f(r)), r => r.qty);
  const si = sum(R.short.filter(P), r => r.in), so = sum(R.short.filter(P), r => r.out);
  const dn = ty => sum(R.down.filter(r => r.m.startsWith(ty) && P(r)), r => r.h);
  const delivTill = T("deliver", "qty", U);
  const ctrls = `<div class="ctl"><select data-ch="dk">${opt(["day", "week", "month", "custom"].map(k => [k, t(k)]), DK)}</select><input type="date" value="${d}" data-ch="dd">${DK === "custom" ? `<input type="date" value="${DE || d}" data-ch="de">` : ""}<span class="hint">${s} → ${e}</span></div>`;
  return ctrls + `<div class="cards">` + mach("small") + mach("large")
    + card("down", kv("down_s", dn("small")) + kv("down_l", dn("large")))
    + card("ctl", kv("received", T("recv", "qty", P)) + kv("unloaded", T("unload", "qty", P)) + kv("good_s", T("sort", "good", P)) + kv("delivered", T("deliver", "qty", P)) + kv("wu", T("recv", "qty", U) - T("unload", "qty", U)) + kv("ws", T("unload", "qty", U) - T("sort", "qty", U)) + kv("wd", T("sort", "good", U) - delivTill))
    + card("main", kv("received", sum(R.main.filter(P), r => r.qty)) + kv("pend", delivTill - sum(R.main.filter(U), r => r.qty)))
    + sim("dtf") + sim("roll") + card("tri", kv("in", ti(P)) + kv("out", to(P)) + kv("bal", ti(U) - to(U))) + card("short", kv("in", si) + kv("out", so) + kv("bal", si - so)) + `</div>`;
}
function usersV() {
  const rows = M.users.map(u => `<tr><td>${esc(u.name)}</td><td><select data-ch="urole" data-v="${u.id}">${opt(ROLES.map(r => [r, t("r_" + r)]), u.role)}</select></td><td>${u.active ? "✓" : "—"}</td>
<td><input id="rc_${u.id}" type="password" inputmode="numeric" autocomplete="off" placeholder="${t("u_code")}"> <button data-a="ucode" data-v="${u.id}">${t("newcode")}</button> <button data-a="usec" data-v="${u.id}">${t("secs")}</button> <button class="alt" data-a="utog" data-v="${u.id}">${t(u.active ? "remove" : "enable")}</button></td></tr>`).join("");
  return frm(lab("u_name", inp("n", "text", 'maxlength="60"')) + lab("u_code", inp("c", "password", 'inputmode="numeric" autocomplete="off"')) + lab("role", sel("r", ROLES.map(r => [r, t("r_" + r)]), "worker")), "uadd")
    + `<section class="sc"><table><thead><tr><th>${t("u_name")}</th><th>${t("role")}</th><th>${t("active")}</th><th></th></tr></thead><tbody>${rows}</tbody></table></section>
<dialog id="sd"><h3 id="sdn"></h3><div id="sdb"></div><p><button data-a="usecsave">${t("save")}</button> <button class="alt" data-a="usecreset">${t("reset_def")}</button> <button class="alt" data-a="usecclose">${t("cancel")}</button></p></dialog>`;
}
function setV() {
  const S = M.settings, days = [0, 1, 2, 3, 4, 5, 6].map(i => [i, t("d" + i)]);
  const codes = SECS.map(v => `<label>${nm(v)}<input id="sc_${v}" type="text" inputmode="numeric" autocomplete="off" value="${esc((S.sc || {})[v] || "")}"></label>`).join("");
  return frm(lab("set_wh", inp("wh", "number", `value="${esc(S.wh)}" min="1" max="24" step="any"`)) + lab("set_ws", sel("ws", days, S.ws)) + ["c1", "c2", "c3"].map(c => lab("set_" + c, inp(c, "text", `value="${esc(S[c])}" maxlength="30" placeholder="${esc(TX[c].split("|")[L === "ar" ? 0 : 1])}"`))).join("")
      + lab("set_ns", inp("ns", "number", `value="${esc(S.ns)}" min="1" max="50" step="1"`)) + lab("set_nl", inp("nl", "number", `value="${esc(S.nl)}" min="1" max="50" step="1"`)) + lab("set_wa", inp("wa", "text", `value="${esc(S.wa)}" inputmode="tel"`))
      + `<label class="ck"><input id="f_ret" type="checkbox"${S.retention !== "0" ? " checked" : ""}>${t("set_ret")}</label>`, "setsave")
    .replace("</div><button", `</div><p class="hint">${t("ret_note")}</p><h3>${t("sec_h")}</h3><div class="fg">${codes}</div><button`);
}


// ---------- مخزن الرول ----------
let RT = "tricot", RSEL = null, REDIT = null, RIMG = null, RSQ = "", RSH = null, ASK = null;
const imgSrc = n => n ? (String(n).startsWith("data:") ? n : "/img/" + n) : "";
const rsItems = () => (M.rs && M.rs.items) || [], rsMoves = () => (M.rs && M.rs.moves) || [];
const rsStat = id => { const m = rsMoves().filter(x => x.item === id && !x.cancelled); return {total: sum(m, x => x.qty), n: m.length}; };
const normT = s => String(s || "").toLowerCase().replace(/[ً-ْـ]/g, "").replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي").trim();
const ham = (a, b) => { let n = 0; for (let i = 0; i < 16; i++) n += [0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4][parseInt(a[i], 16) ^ parseInt(b[i], 16)]; return n; };
function dhash(cv) {
  const c = document.createElement("canvas"); c.width = 9; c.height = 8; const x = c.getContext("2d"); x.drawImage(cv, 0, 0, 9, 8);
  const p = x.getImageData(0, 0, 9, 8).data, g = i => .299 * p[i] + .587 * p[i + 1] + .114 * p[i + 2]; let bits = "";
  for (let r = 0; r < 8; r++) for (let k = 0; k < 8; k++) bits += g((r * 9 + k) * 4) > g((r * 9 + k + 1) * 4) ? "1" : "0";
  let h = ""; for (let i = 0; i < 64; i += 4) h += parseInt(bits.slice(i, i + 4), 2).toString(16); return h;
}
function prep(file) {   // تصغير الصورة قبل الرفع (حتى 800 بكسل) وحساب بصمتها البصرية
  return new Promise((res, rej) => {
    const fr = new FileReader(); fr.onerror = () => rej({error: "bad_image"});
    fr.onload = () => { const im = new Image(); im.onerror = () => rej({error: "bad_image"});
      im.onload = () => { const k = Math.min(1, 800 / Math.max(im.width, im.height)), c = document.createElement("canvas");
        c.width = Math.max(1, Math.round(im.width * k)); c.height = Math.max(1, Math.round(im.height * k));
        const x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(im, 0, 0, c.width, c.height);
        let d = c.toDataURL("image/jpeg", .8); if (d.length > 850000) d = c.toDataURL("image/jpeg", .5);
        d.length > 900000 ? rej({error: "bad_image"}) : res({data: d, hash: dhash(c)}); };
      im.src = fr.result; };
    fr.readAsDataURL(file); });
}
const rsCard = it => { const s = rsStat(it.id);
  return `<button class="rc" data-a="rsopen" data-v="${it.id}"><span class="ri">${it.image ? `<img src="${esc(imgSrc(it.image))}" alt="${esc(it.name)}" loading="lazy">` : t("rs_noimg")}</span><b>${esc(it.name)}</b><span class="hint">${esc(it.code)}</span><span>${t("rs_total")}: <b>${fmt(s.total)}</b></span><span class="hint">${t("rs_times")}: ${s.n}</span></button>`; };
const askDlg = () => `<dialog id="ask"><h3 id="askt"></h3><div id="askb"></div><div id="askerr" class="err" role="alert"></div><p><button data-a="askok">${t("rs_ok")}</button> <button class="alt" data-a="askno">${t("rs_close")}</button></p></dialog>`;
function ask(o) { ASK = o; $("askt").textContent = o.title; $("askerr").textContent = "";
  $("askb").innerHTML = o.fields.map(f => `<label>${t(f.label)}<input id="a_${f.id}" type="${f.type || "text"}" value="${esc(f.value ?? "")}" ${f.attr || ""}></label>`).join(""); $("ask").showModal(); }
const QA = 'min="1" step="1" inputmode="numeric"';
function rsV() {
  const tabs = ["tricot", "shirab", "search", "dash"].map(k => `<button class="${RT === k && !RSEL ? "" : "alt"}" data-a="rstab" data-v="${k}">${t("rs_" + k)}</button>`).join(" ");
  return `<p class="tabs">${tabs}</p>${RSEL ? rsDetail() : RT === "search" ? rsSearch() : RT === "dash" ? rsDash() : rsList(RT)}${askDlg()}`;
}
function rsList(k) {
  const its = rsItems().filter(i => i.kind === k);
  return `<section><h3>${t("rs_add")} — ${t("rs_" + k)}</h3><div class="fg">${lab("rs_name", inp("rn", "text", 'maxlength="80"')) + lab("rs_code", inp("rc", "text", 'maxlength="40"')) + lab("rs_qty0", inp("rq0", "number", QA)) + lab("rs_img", '<input id="f_rimg" type="file" accept="image/*" data-ch="rsimg">')}</div><div id="rsprev"></div><button data-a="rsnew" data-v="${k}">${t("save")}</button><div id="err" class="err" role="alert"></div></section>`
    + (its.length ? `<div class="rg">${its.map(rsCard).join("")}</div>` : `<p class="hint">${t("rs_empty")}</p>`);
}
function rsDetail() {
  const it = rsItems().find(i => i.id === RSEL); if (!it) { RSEL = null; return ""; }
  const ms = rsMoves().filter(m => m.item === it.id), s = rsStat(it.id), ed = M.me.editor;
  const head = `<section><p><button class="alt" data-a="rsback">${t("back")}</button></p>${it.image ? `<img class="rbig" src="${esc(imgSrc(it.image))}" alt="${esc(it.name)}">` : ""}<h3>${esc(it.name)}</h3>${kv("rs_kind", t("rs_" + it.kind))}${kv("rs_code", it.code)}${kv("rs_regdate", it.date)}${kv("rs_total", s.total)}${kv("rs_times", s.n)}${ed ? `<p><button data-a="rsiedit" data-v="${it.id}">${t("rs_edit_item")}</button> <button class="alt" data-a="rsidel" data-v="${it.id}">${t("rs_del_item")}</button></p>` : ""}</section>`;
  const eform = ed && REDIT === it.id ? `<section><h3>${t("rs_edit_item")}</h3><div class="fg">${lab("rs_kind", sel("rk", ["tricot", "shirab"].map(k => [k, t("rs_" + k)]), it.kind)) + lab("rs_name", inp("rn", "text", `maxlength="80" value="${esc(it.name)}"`)) + lab("rs_code", inp("rc", "text", `maxlength="40" value="${esc(it.code)}"`)) + lab("rs_img", '<input id="f_rimg" type="file" accept="image/*" data-ch="rsimg">')}</div><div id="rsprev" class="hint">${t("rs_keep_img")}</div>${it.image ? `<label class="ck"><input id="f_rrm" type="checkbox">${t("rs_rm_img")}</label><br>` : ""}<button data-a="rsisave" data-v="${it.id}">${t("save")}</button> <button class="alt" data-a="rsicancel">${t("rs_close")}</button><div id="err" class="err" role="alert"></div></section>` : "";
  const add = `<section><h3>${t("rs_addqty")}</h3><div class="fg">${lab("date", inp("date", "date")) + lab("qty", inp("rq", "number", QA)) + lab("rs_note", inp("rno", "text", 'maxlength="200"'))}</div><button data-a="rsmove" data-v="${it.id}">${t("save")}</button>${eform ? "" : '<div id="err" class="err" role="alert"></div>'}</section>`;
  const rows = ms.map(m => `<tr><td>${m.date}</td><td>${m.cancelled ? `<s>${fmt(m.qty)}</s>` : fmt(m.qty)}</td><td>${esc(m.note)}</td><td>${esc(m.by)}</td><td>${m.cancelled ? t("rs_cancelled") + " — " + esc(m.reason) : m.edited ? t("rs_edited") : t("rs_active")}</td>${ed ? `<td>${m.cancelled ? "" : `<button data-a="rsmedit" data-v="${m.id}">${t("edit")}</button> <button class="alt" data-a="rsmcancel" data-v="${m.id}">${t("rs_cancel")}</button>`}</td>` : ""}</tr>`).join("");
  return head + eform + add + `<section class="sc"><h3>${t("rs_hist")}</h3><table><thead><tr><th>${t("date")}</th><th>${t("qty")}</th><th>${t("rs_note")}</th><th>${t("rs_by")}</th><th>${t("rs_status")}</th>${ed ? "<th></th>" : ""}</tr></thead><tbody>${rows || `<tr><td colspan="6" class="hint">${t("empty")}</td></tr>`}</tbody></table></section>`;
}
function rsDash() {
  const its = rsItems(), kind = {}; its.forEach(i => kind[i.id] = i.kind);
  const mv = rsMoves().filter(m => !m.cancelled), q = k => sum(mv.filter(m => kind[m.item] === k), m => m.qty), name = id => (its.find(i => i.id === id) || {}).name || "";
  const log = rsMoves().filter(m => m.cancelled || m.edited).slice(0, 50).map(m => `<tr><td>${m.date}</td><td>${esc(name(m.item))}</td><td>${fmt(m.qty)}</td><td>${m.cancelled ? t("rs_cancelled") + " — " + esc(m.reason) : t("rs_edited")}</td></tr>`).join("");
  return `<div class="cards"><section><h3>${t("rs_tricot")}</h3>${kv("rs_c_tricot", its.filter(i => i.kind === "tricot").length)}${kv("rs_q_tricot", q("tricot"))}</section><section><h3>${t("rs_shirab")}</h3>${kv("rs_c_shirab", its.filter(i => i.kind === "shirab").length)}${kv("rs_q_shirab", q("shirab"))}</section><section><h3>${t("rs_dash")}</h3>${kv("rs_q_all", q("tricot") + q("shirab"))}${kv("rs_n_moves", mv.length)}</section></div>`
    + `<section class="sc"><h3>${t("rs_log")}</h3><table><thead><tr><th>${t("date")}</th><th>${t("art")}</th><th>${t("qty")}</th><th>${t("rs_status")}</th></tr></thead><tbody>${log || `<tr><td colspan="4" class="hint">${t("empty")}</td></tr>`}</tbody></table></section>`;
}
const rsSearch = () => `<section><div class="fg">${lab("rs_s_text", `<input id="f_rsq" type="search" autocomplete="off" data-in="rsq" value="${esc(RSQ)}">`) + lab("rs_s_img", '<input id="f_rsi" type="file" accept="image/*" data-ch="rssimg">')}</div><p class="hint">${t("rs_s_note")}</p><div id="err" class="err" role="alert"></div></section><div id="rsres">${rsResults()}</div>`;
function rsResult(it, extra) {
  const s = rsStat(it.id), ms = rsMoves().filter(m => m.item === it.id && !m.cancelled);
  return `<section class="rr"><button class="rc" data-a="rsopen" data-v="${it.id}"><span class="ri">${it.image ? `<img src="${esc(imgSrc(it.image))}" alt="${esc(it.name)}" loading="lazy">` : t("rs_noimg")}</span><b>${esc(it.name)}</b><span class="hint">${esc(it.code)} — ${t("rs_" + it.kind)}</span>${extra || ""}</button><div>${kv("rs_total", s.total)}${kv("rs_times", s.n)}${ms.map(m => `<div class="kv"><span>${m.date}</span><b>${fmt(m.qty)}</b></div>`).join("")}</div></section>`;
}
function rsResults() {
  const its = rsItems();
  if (RSH) {
    const r = its.filter(i => i.hash).map(i => ({i, d: ham(RSH, i.hash)})).sort((a, b) => a.d - b.d);
    const good = r.filter(x => x.d <= 18).slice(0, 8), show = good.length ? good : r.slice(0, 3);
    if (!show.length) return `<p class="hint">${t("rs_none")}</p>`;
    return (good.length ? "" : `<p class="hint">${t("rs_weak_note")}</p>`) + show.map(({i, d}) => rsResult(i, `<span>${t("rs_similar")}: <b>${Math.round((64 - d) / 64 * 100)}%</b> — ${d <= 10 ? t("rs_strong") : d <= 18 ? t("rs_sim") : t("rs_weak")}</span>`)).join("");
  }
  const q = normT(RSQ); if (!q) return "";
  const r = its.filter(i => normT(i.name).includes(q) || normT(i.code).includes(q));
  return r.length ? r.map(i => rsResult(i)).join("") : `<p class="hint">${t("rs_none")}</p>`;
}

// ---------- الأحداث ----------
const A = {}, C = {};
document.addEventListener("click", e => { const b = e.target.closest("[data-a]"); if (b && A[b.dataset.a]) A[b.dataset.a](b.dataset.v, b); });
document.addEventListener("change", e => { const b = e.target.closest("[data-ch]"); if (b && C[b.dataset.ch]) C[b.dataset.ch](b.dataset.v, b); });
document.addEventListener("input", e => { const b = e.target.closest("[data-in]"); if (b && C[b.dataset.in]) C[b.dataset.in](b.dataset.v, b); });
document.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.dataset && e.target.dataset.enter) A[e.target.dataset.enter](); });

A.lang = () => { L = L === "ar" ? "en" : "ar"; try { localStorage.setItem("lang", L); } catch (e) {} render(); };
A.login = () => run(async () => { await api("/api/login", {code: $("code").value}); M = await api("/api/data"); V = M.sections.length === 1 ? M.sections[0] : "home"; pin(V); render(); });
A.logout = () => run(async () => { await api("/api/logout", {}); location.href = "/?code=1"; });
const pin = v => { try { history.replaceState(null, "", location.pathname + location.search + (v === "home" ? "" : "#" + v)); } catch (e) {} };
A.go = v => run(async () => { V = v; EDIT = null; pin(v); await reload(); });
A.home = () => { V = "home"; EDIT = null; pin("home"); run(reload); };
A.copy = () => { const i = $("lk"); i.select(); try { navigator.clipboard.writeText(i.value); } catch (e) { document.execCommand("copy"); } const b = document.querySelector('[data-a="copy"]'); b.textContent = t("copied"); };
A.wadone = v => { api("/api/outbox/done", {id: +v}).then(reload).catch(() => {}); };
A.del = v => { const [coll, id] = v.split(":"), r = prompt(t("reason_del")); if (r) run(async () => { await api("/api/rec/delete", {coll, id: +id, reason: r}); await reload(); }); };
A.msave = ty => run(async () => { await api("/api/rec", {coll: "mach", ty, date: val("date"), art: val("art"), mc: val("mc"), req: val("req"), prod: val("prod"), short: val("short"), sur: val("sur"), down: val("down")}); await reload(); });
A.dsave = () => run(async () => { await api("/api/rec", {coll: "down", date: val("date"), m: val("m"), s: val("s"), e: val("e"), why: val("why")}); await reload(); });
A.csave = () => run(async () => { const b = {coll: "ctl", t: val("t"), date: val("date"), art: val("art"), col: val("col"), qty: val("qty")}; if (b.t === "recv") b.m = val("m"); if (b.t === "sort") b.good = val("good"); await api("/api/rec", b); await reload(); });
A.nsave = () => run(async () => { await api("/api/rec", {coll: "main", date: val("date"), art: val("art"), col: val("col"), qty: val("qty")}); await reload(); });
A.gsave = coll => run(async () => { await api("/api/rec", {coll, date: val("date"), m: val("m"), req: val("req"), prod: val("prod"), notes: val("notes")}); await reload(); });
A.tsave = () => run(async () => { await api("/api/rec", {coll: "tri", date: val("date"), art: val("art"), dir: val("dir"), qty: val("qty"), notes: val("notes")}); await reload(); });
A.ssave = () => run(async () => { await api("/api/rec", {coll: "short", date: val("date"), art: val("art"), col: val("col"), size: val("size"), in: val("in"), out: val("out"), why: val("why"), notes: val("notes")}); await reload(); });
A.asave = () => run(async () => { await api("/api/articles", {id: EDIT, code: val("code"), kind: val("kind"), ppj: val("ppj"), jalad: val("jalad"), sheets: val("sheets"), mins: val("mins"), notes: val("notes")}); EDIT = null; await reload(); });
A.aedit = v => { EDIT = +v; render(); scrollTo(0, 0); };
A.adeact = v => { const r = prompt(t("reason")); if (r) run(async () => { await api("/api/articles/deactivate", {id: +v, reason: r}); await reload(); }); };
A.uadd = () => run(async () => { await api("/api/users", {name: val("n"), code: val("c"), role: val("r")}); await reload(); });
A.ucode = v => run(async () => { await api("/api/users/update", {id: +v, code: $("rc_" + v).value}); await reload(); msg("saved", true); });
A.utog = v => run(async () => { const u = M.users.find(x => x.id === +v); await api("/api/users/update", {id: +v, active: u.active ? 0 : 1}); await reload(); });
let SU = 0;
A.usec = v => { SU = +v; const u = M.users.find(x => x.id === SU), cur = u.sections || ALLOW[u.role] || []; $("sdn").textContent = u.name + " — " + t("secs");
  $("sdb").innerHTML = u.role === "manager" ? `<p>${t("secnote")}</p>` : SECS.map(s => `<label class="ck"><input type="checkbox" value="${s}"${cur.includes(s) ? " checked" : ""}>${nm(s)}</label>`).join("<br>"); $("sd").showModal(); };
A.usecclose = () => $("sd").close();
A.usecsave = () => run(async () => { await api("/api/users/update", {id: SU, sections: [...document.querySelectorAll("#sdb input:checked")].map(i => i.value)}); await reload(); });
A.usecreset = () => run(async () => { await api("/api/users/update", {id: SU, sections: null}); await reload(); });
A.setsave = () => run(async () => {
  const sc = {}; SECS.forEach(v => { sc[v] = $("sc_" + v).value; });
  await api("/api/settings", {wh: val("wh"), ws: val("ws"), c1: val("c1"), c2: val("c2"), c3: val("c3"), ns: val("ns"), nl: val("nl"), wa: val("wa"), retention: $("f_ret").checked ? "1" : "0", sc});
  await reload(); msg("saved", true); });
C.mwd = (v, el) => { MWD = el.value; render(); };
C.dk = (v, el) => { DK = el.value; render(); };
C.dd = (v, el) => { DD = el.value; render(); };
C.de = (v, el) => { DE = el.value; render(); };
C.cs = () => { const v = $("f_t").value; $("w_m").hidden = v !== "recv"; $("w_g").hidden = v !== "sort"; };
C.akind = () => { const k = $("f_kind"); if (k) $("szl").textContent = SZK[k.value].join(" - "); };
C.urole = (v, el) => run(async () => { await api("/api/users/update", {id: +v, role: el.value}); await reload(); });


A.rstab = v => { RT = v; RSEL = null; REDIT = null; RIMG = null; RSQ = ""; RSH = null; render(); };
A.rsopen = v => { RSEL = +v; REDIT = null; RIMG = null; render(); scrollTo(0, 0); };
A.rsback = () => { RSEL = null; REDIT = null; render(); };
A.rsnew = k => run(async () => {
  const b = {kind: k, name: val("rn"), code: val("rc")}; if (RIMG) { b.image = RIMG.data; b.hash = RIMG.hash; }
  const q = val("rq0"), r = await api("/api/rs/item", b); RIMG = null;
  if (q !== "") { try { await api("/api/rs/move", {item: r.id, qty: q}); } catch (e) { await reload(); throw e; } }
  await reload(); });
A.rsmove = id => run(async () => { await api("/api/rs/move", {item: +id, date: val("date"), qty: val("rq"), note: val("rno")}); await reload(); });
A.rsiedit = v => { REDIT = +v; RIMG = null; render(); };
A.rsicancel = () => { REDIT = null; RIMG = null; render(); };
A.rsisave = id => run(async () => {
  const b = {id: +id, kind: val("rk"), name: val("rn"), code: val("rc")}; if (RIMG) { b.image = RIMG.data; b.hash = RIMG.hash; } else if ($("f_rrm") && $("f_rrm").checked) b.remove_image = true;
  await api("/api/rs/item", b); REDIT = null; RIMG = null; await reload(); });
A.rsidel = id => ask({title: t("rs_del_ask"), fields: [{id: "reason", label: "rs_reason"}], ok: async v => { await api("/api/rs/item/delete", {id: +id, reason: v.reason}); RSEL = null; await reload(); }});
A.rsmedit = id => { const m = rsMoves().find(x => x.id === +id); ask({title: t("rs_edit_ask"), fields: [{id: "qty", label: "qty", type: "number", value: m.qty, attr: QA}, {id: "note", label: "rs_note", value: m.note}, {id: "reason", label: "rs_reason"}], ok: async v => { await api("/api/rs/move/update", {id: +id, qty: v.qty, note: v.note, reason: v.reason}); await reload(); }}); };
A.rsmcancel = id => ask({title: t("rs_cancel_ask"), fields: [{id: "reason", label: "rs_reason"}], ok: async v => { await api("/api/rs/move/cancel", {id: +id, reason: v.reason}); await reload(); }});
A.askok = async () => { const v = {}; ASK.fields.forEach(f => { v[f.id] = $("a_" + f.id).value; }); try { await ASK.ok(v); $("ask").close(); } catch (e) { $("askerr").textContent = t((e && e.error) || "server"); } };
A.askno = () => $("ask").close();
C.rsimg = (v, el) => run(async () => { RIMG = null; const pv = $("rsprev"); if (!el.files[0]) return; RIMG = await prep(el.files[0]); pv.innerHTML = `<img class="rprev" src="${RIMG.data}" alt="">`; });
C.rssimg = (v, el) => run(async () => { if (!el.files[0]) return; const p = await prep(el.files[0]); RSH = p.hash; RSQ = ""; $("f_rsq").value = ""; $("rsres").innerHTML = rsResults(); });
C.rsq = (v, el) => { RSQ = el.value; RSH = null; $("rsres").innerHTML = rsResults(); };

(async () => { try { M = await api("/api/data"); const h = location.hash.slice(1); V = M.sections.includes(h) ? h : (M.sections.length === 1 ? M.sections[0] : "home"); } catch (e) { M = null; } render(); })();
