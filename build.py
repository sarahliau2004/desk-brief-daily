"""Builds site/index.html from public RSS feeds. Python standard library only."""
import hashlib, html, os, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

CONTACT = "sarahliau2004@gmail.com"  # EDIT: the SEC asks bots to identify themselves with a real contact
UA = f"DeskBriefDaily/1.0 ({CONTACT})"
QUIZ_URL = "https://claude.ai/artifact/MPG8BBXc8iCr8b6CoNju8A"
PER_SECTION = 8


def gnews(name, q):
    return (name, "https://news.google.com/rss/search?q="
            + urllib.parse.quote(q + " when:7d") + "&hl=en-US&gl=US&ceid=US:en")


SECTIONS = [
    ("Regulators", "SEC and Federal Register items that can change rules you work under.", [
        ("SEC press releases", "https://www.sec.gov/rss/news/press.xml"),
        ("SEC proposed rules", "https://www.sec.gov/rss/rules/proposed.xml"),
        ("SEC speeches", "https://www.sec.gov/rss/news/speech.xml"),
        ("Federal Register (SEC)", "https://www.federalregister.gov/articles/search.rss?conditions%5Bagency_ids%5D%5B%5D=466&order=newest"),
    ]),
    ("Broker-dealers and capital", "Net capital, FINRA, market maker and prime brokerage news.",
     [gnews("Broker-dealer news", 'broker-dealer OR "net capital" OR FINRA OR "market maker"')]),
    ("Clearing and settlement", "Trade lifecycle, T+1, clearing and Treasury market structure.",
     [gnews("Clearing news", 'DTCC OR NSCC OR "T+1" OR "Treasury clearing" OR "central counterparty"')]),
    ("Accounting standards", "FASB, PCAOB, fair value and fund accounting.",
     [gnews("Accounting news", 'FASB OR PCAOB OR "fair value" OR "fund accounting"')]),
    ("Finance automation and AI", "How automation and AI are changing finance and accounting work.",
     [gnews("Automation news", 'finance automation OR "AI in accounting" OR "financial close" OR controllership')]),
]


def local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read(3_000_000)


def parse(data, label):
    root = ET.fromstring(data)
    out = []
    for el in root.iter():
        if local(el.tag) not in ("item", "entry"):
            continue
        f = {}
        for c in el:
            n = local(c.tag)
            if n == "link":
                f["link"] = c.attrib.get("href") or (c.text or "").strip()
            elif n in ("title", "pubDate", "published", "updated", "date", "source"):
                f.setdefault(n, (c.text or "").strip())
        title, link = f.get("title", ""), f.get("link", "")
        if not title or not link.startswith("https://"):
            continue
        src = f.get("source") or label
        if f.get("source") and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        out.append({"title": title, "link": link, "source": src,
                    "date": parse_date(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date"))})
    return out


def collect():
    sections, failures = [], []
    for name, blurb, feeds in SECTIONS:
        items = []
        for label, url in feeds:
            try:
                got = parse(fetch(url), label)
                if not got:
                    failures.append(f"{label} (no items found)")
                items += got
            except Exception as e:
                failures.append(f"{label} ({type(e).__name__})")
        seen, uniq = set(), []
        floor = datetime.min.replace(tzinfo=timezone.utc)
        for it in sorted(items, key=lambda i: i["date"] or floor, reverse=True):
            k = it["title"].lower()
            if k not in seen:
                seen.add(k)
                uniq.append(it)
        sections.append((name, blurb, uniq[:PER_SECTION]))
    return sections, failures


TEMPLATE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Desk Brief Daily</title><style>
:root{--bg:#f6f4ef;--card:#fff;--ink:#1c1f26;--mut:#6a6f7a;--line:#e3e0d8;--acc:#0b6e4f;--acc2:#e8f3ee}
@media (prefers-color-scheme:dark){:root{--bg:#13161b;--card:#1c2027;--ink:#eceae4;--mut:#9aa0ab;--line:#2c313a;--acc:#4fd1a1;--acc2:#16322a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Georgia,serif}
.w{max-width:780px;margin:0 auto;padding:18px 16px 60px}h1{margin:0;font-size:28px}h2{margin:26px 0 2px;font-size:19px}
.s,.m{font:13px system-ui,sans-serif;color:var(--mut)}.pill{font:600 13px system-ui,sans-serif;background:var(--acc2);color:var(--acc);padding:5px 10px;border-radius:99px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:10px 0}
ul{list-style:none;margin:8px 0;padding:0}li{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:8px 0}
li.r{opacity:.55}li a{color:var(--ink);font-weight:600;text-decoration:none}li a:hover{color:var(--acc)}
button{font:600 12px system-ui,sans-serif;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:7px;padding:4px 9px;cursor:pointer;margin-top:6px}
.bar{height:8px;background:var(--line);border-radius:9px;overflow:hidden;margin-top:6px}.bar i{display:block;height:100%;width:0;background:var(--acc)}
a.q{color:var(--acc)}
</style></head><body><div class="w">
<div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:flex-end"><div><h1>Desk Brief Daily</h1><div class="s">Updated __UPDATED__</div></div><span class="pill" id="stk">0-day streak</span></div>
<div class="card"><b id="gt">Goal: read 3 headlines today (0/3)</b><div class="bar"><i id="gb"></i></div>
<div class="s" style="margin-top:8px">For each headline ask one question: does this change a calculation, a control or a process I own? If not, skip it. Then take a quiz round in <a class="q" href="__QUIZ__" target="_blank" rel="noopener noreferrer">The Desk Brief</a>.</div></div>
__BODY__
__FAIL__
<p class="s">Headlines link to the original publishers. Progress is stored in this browser only.</p></div>
<script>
const K="deskbrief_daily",T=new Date().toLocaleDateString("en-CA");let S;
try{S=JSON.parse(localStorage.getItem(K)||"{}")}catch(e){S={}}
S.read=S.read||{};S.days=S.days||[];
function save(){try{localStorage.setItem(K,JSON.stringify(S))}catch(e){}}
function mark(id){const a=S.read[T]=S.read[T]||[];if(!a.includes(id))a.push(id);if(a.length>=3&&!S.days.includes(T))S.days.push(T);save();paint()}
function streak(){let n=0,d=new Date();if(!S.days.includes(T))d.setDate(d.getDate()-1);
while(S.days.includes(d.toLocaleDateString("en-CA"))){n++;d.setDate(d.getDate()-1)}return n}
function paint(){const a=S.read[T]||[];document.querySelectorAll("li[data-id]").forEach(li=>li.classList.toggle("r",a.includes(li.dataset.id)));
document.getElementById("gt").textContent="Goal: read 3 headlines today ("+Math.min(3,a.length)+"/3)";
document.getElementById("gb").style.width=Math.min(100,a.length/3*100)+"%";
document.getElementById("stk").textContent=streak()+"-day streak"}
document.addEventListener("click",e=>{const li=e.target.closest("li[data-id]");if(li&&(e.target.closest("a")||e.target.closest("button")))mark(li.dataset.id)});
paint();
</script></body></html>"""


def render(sections, failures):
    now = datetime.now(timezone.utc)
    updated = now.astimezone(ZoneInfo("America/Chicago")).strftime("%A, %B %d, %Y at %I:%M %p Central")
    body = []
    for name, blurb, items in sections:
        body.append(f"<h2>{html.escape(name)}</h2><div class='s'>{html.escape(blurb)}</div><ul>")
        if not items:
            body.append("<li class='m'>No items loaded today.</li>")
        for it in items:
            i = hashlib.md5(it["link"].encode()).hexdigest()[:10]
            d = it["date"].astimezone(ZoneInfo("America/Chicago")).strftime("%b %d") if it["date"] else ""
            meta = " · ".join(x for x in (it["source"], d) if x)
            body.append(f"<li data-id='{i}'><a href='{html.escape(it['link'], quote=True)}' target='_blank' rel='noopener noreferrer'>"
                        f"{html.escape(it['title'])}</a><div class='m'>{html.escape(meta)}</div><button>Mark read</button></li>")
        body.append("</ul>")
    fail = ""
    if failures:
        fail = "<p class='s'>Feeds that did not load today: " + html.escape(", ".join(failures)) + ".</p>"
    return (TEMPLATE.replace("__UPDATED__", html.escape(updated)).replace("__QUIZ__", QUIZ_URL)
            .replace("__BODY__", "".join(body)).replace("__FAIL__", fail))


if __name__ == "__main__":
    secs, fails = collect()
    os.makedirs("site", exist_ok=True)
    with open("site/index.html", "w", encoding="utf-8") as f:
        f.write(render(secs, fails))
    print("Built site/index.html; failures:", fails or "none")
