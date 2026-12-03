import urllib.parse, urllib.request
import store


def _get(url):
    urllib.request.urlopen(url, timeout=10).read()


def wa_link(number, text):
    return f"https://wa.me/{number}?text={urllib.parse.quote(text)}"


def queue(c, ctx, text):
    cur = c.execute("insert into outbox(at,to_number,text) values(?,?,?)", (ctx.stamp(), store.get(c, "wa"), text))
    return cur.lastrowid


def deliver(ctx, oid):
    """wa_provider=callmebot يرسل تلقائيًا؛ غير ذلك تبقى الرسالة pending ويفتحها المدير برابط واتساب."""
    c = ctx.conn()
    try:
        if store.get(c, "wa_provider") != "callmebot": return
        num, text = c.execute("select to_number,text from outbox where id=?", (oid,)).fetchone()
        url = (f"https://api.callmebot.com/whatsapp.php?phone=%2B{num}&text={urllib.parse.quote(text)}"
               f"&apikey={store.get(c, 'wa_apikey')}")
        try:
            _get(url); c.execute("update outbox set status='sent' where id=?", (oid,))
        except Exception as e:
            c.execute("update outbox set status='failed', error=? where id=?", (str(e)[:200], oid))
    finally:
        c.close()
