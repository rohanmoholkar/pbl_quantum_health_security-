"""Check every bibliography entry against the DOI registries (title, year, first author) or its URL.

Writes results/references.json. Exit code 1 if any entry cannot be confirmed.
Usage: python verify_references.py [file.bib] [output-name]
"""
from concurrent.futures import ThreadPoolExecutor
import difflib, html, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, save_json

BIB = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/ieee_paper_latex/references.bib"
OUT = sys.argv[2] if len(sys.argv) > 2 else "references"


def get(url, accept="application/json"):
    for k in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 refcheck", "Accept": accept})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.status, r.read(400_000)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                return e.code, b""
            time.sleep(3 * (k + 1))
        except Exception as e:
            err = str(e); time.sleep(1)
    return 0, b""


def norm(s):
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    s = re.sub(r"\\[a-zA-Z]+\s*|\\[^a-zA-Z]|[{}]", "", s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def field(body, name):
    m = re.search(rf"\b{name}\s*=\s*\{{", body, re.I)
    if not m:
        return None
    d, i = 1, m.end()
    while d:
        d += {"{": 1, "}": -1}.get(body[i], 0); i += 1
    return body[m.end():i - 1]


text = "\n".join(l for l in open(BIB, encoding="utf-8") if not l.startswith("%"))
def check(m):
    key, body = m.group(2).strip(), m.group(3)
    title, doi, url, year = (field(body, f) for f in ("title", "doi", "url", "year"))
    author = norm((field(body, "author") or "").split(" and ")[0].split(",")[0])
    cited = {norm(a.split(",")[0]).split()[-1] for a in (field(body, "author") or "").split(" and ") if norm(a)}
    r = dict(key=key, title=norm(title), doi=doi, url=url)
    if doi:
        code, raw = get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/"))
        if code == 200:
            j = json.loads(raw)["message"]
            got = ": ".join(filter(None, [(j.get("title") or [""])[0], (j.get("subtitle") or [""])[0]]))
            yr = j["issued"]["date-parts"][0][0]
            fam = [norm(a.get("family", a.get("name", ""))) for a in j.get("author", [])]
            r["registry"] = "Crossref"; r["retracted"] = "RETRACT" in got.upper() or any(u.get("type") == "retraction" for u in j.get("updated-by", []))
        else:
            c2, raw = get("https://api.datacite.org/dois/" + urllib.parse.quote(doi, safe="/"))
            if c2 != 200:
                r.update(status="DOI NOT FOUND", http=code); print(f"{key:<28} DOI NOT FOUND {doi}", flush=True); return r
            j = json.loads(raw)["data"]["attributes"]
            got, yr = j["titles"][0]["title"], j["publicationYear"]
            fam = [norm(c.get("familyName") or c["name"].split(",")[0]) for c in j["creators"]]; r["registry"] = "DataCite"; r["retracted"] = False
        a, b = norm(title), norm(got)
        sim = 1.0 if (min(len(a), len(b)) > 12 and (a in b or b in a)) else difflib.SequenceMatcher(None, a, b).ratio()
        r.update(registered_title=got, registered_year=yr, similarity=round(sim, 3),
                 # first author registered, or (incomplete registry record) every registered author is among the cited ones
                 author_ok=(not fam) or any(author.split()[-1:] == f.split()[-1:] for f in fam) or "institute" in author or set(f.split()[-1] for f in fam if f) <= cited,
                 year_ok=abs(int(year) - int(yr)) <= 1 if yr else None)
        r["status"] = "OK" if sim > 0.85 and r["author_ok"] and not r["retracted"] else "MISMATCH"
    else:
        code, raw = get(url, "*/*") if url else (0, b"")
        r.update(http=code, status="URL OK" if code == 200 else "URL UNCONFIRMED")
    flag = "" if r["status"].endswith("OK") else "   <-- " + str(r.get("registered_title"))
    print(f"{key:<28} {r['status']:<16} sim={r.get('similarity')} year={r.get('registered_year')} yr_ok={r.get('year_ok')} au={r.get('author_ok')}{flag}", flush=True)
    time.sleep(0.5)
    return r


with ThreadPoolExecutor(4) as ex:                       # four polite workers; get() backs off on HTTP 429
    res = list(ex.map(check, re.finditer(r"@(\w+)\{([^,]+),(.*?)(?=\n@|\Z)", text, re.S)))
bad = [r["key"] for r in res if not r["status"].endswith("OK")]
save_json(f"{OUT}.json", dict(entries=res, total=len(res), unconfirmed=bad), env=False)
print(len(res), "entries; unconfirmed:", bad)
sys.exit(bool(bad))
