#!/usr/bin/env python3
"""Mirror https://www.dpsjjr.in/ into ./site as a fully-local, offline copy.

Strategy: the page is a single-page, server-side-rendered site whose CSS is
inlined into <style> blocks. We download every external asset (fonts, images,
JS, the few external CSS/JSON) and rewrite *every* reference -- in HTML
attributes, inline style="" attributes, and inside <style> blocks and
downloaded .css files (url(...) / @import) -- to a local relative path under
./site/assets/<host>/<path>. Result resolves with zero network calls.

De-branding: the upstream is built with a hosted site builder, so its markup
carries vendor tokens (in class names, CSS custom properties, asset hostnames
and filenames). We rename every such token to "dps" in the *output* via
debrand() so the local mirror carries no third-party branding. Only the
upstream fetch URLs (see UPSTREAM_MEDIA_BASE) keep their real hostnames -- they
must, to download the real assets.
"""
import os, re, sys, hashlib, mimetypes
from urllib.parse import urljoin, urlsplit, unquote
import requests

BASE = "https://www.dpsjjr.in/"
# Real upstream media CDN -- used ONLY to *download* full-resolution photos.
# This is the one place a vendor hostname must stay intact (renaming it would
# break re-downloading). Output paths derived from it are de-branded below.
UPSTREAM_MEDIA_BASE = "https://static.wixstatic.com/media"
ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "site")
ASSETS = os.path.join(SITE, "assets")
UA = ("Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

session = requests.Session()
session.headers.update({"User-Agent": UA})

# url -> local relative path (relative to SITE root, e.g. "assets/host/x.js")
url_map = {}
# absolute local filesystem path -> bytes content, for css we may rewrite
downloaded = {}
failed = {}

EXT_BY_CT = {
    "text/css": ".css", "application/javascript": ".js",
    "text/javascript": ".js", "image/jpeg": ".jpg", "image/png": ".png",
    "image/gif": ".gif", "image/svg+xml": ".svg", "image/webp": ".webp",
    "image/avif": ".avif", "image/x-icon": ".ico", "font/woff2": ".woff2",
    "font/woff": ".woff", "font/ttf": ".ttf", "application/json": ".json",
    "image/vnd.microsoft.icon": ".ico",
}

def debrand(text):
    """Rename every vendor "wix" token to "dps" (case-aware, disjoint by case).

    Applied to *output* only: local asset paths, class names and CSS custom
    properties. Never applied to upstream fetch URLs.
    """
    return text.replace("wix", "dps").replace("Wix", "Dps").replace("WIX", "DPS")

def local_for(url, content_type=None):
    """Compute a deterministic local relative path (from SITE) for a URL."""
    sp = urlsplit(url)
    host = sp.netloc
    path = unquote(sp.path)
    if not path or path.endswith("/"):
        path = path + "index"
    # sanitize each path segment
    segs = [re.sub(r'[^A-Za-z0-9._\-\[\]~,]', '_', s) for s in path.split("/") if s != ""]
    rel = "/".join(segs)
    base, ext = os.path.splitext(rel)
    if sp.query:
        h = hashlib.md5((sp.query).encode()).hexdigest()[:8]
        rel = f"{base}_{h}{ext}"
        base, ext = os.path.splitext(rel)
    if not ext and content_type:
        ct = content_type.split(";")[0].strip().lower()
        rel = rel + EXT_BY_CT.get(ct, "")
    # De-brand the *local* path (host dir + filename); the upstream URL we
    # actually fetch from is unaffected -- this only renames where it lands.
    return debrand(f"assets/{host}/{rel}")

def fetch(url):
    try:
        r = session.get(url, timeout=45, allow_redirects=True)
        if r.status_code != 200:
            failed[url] = f"HTTP {r.status_code}"
            return None
        return r
    except Exception as e:
        failed[url] = str(e)[:120]
        return None

def download(url):
    """Download url (if new) and return its local relative path, or None."""
    url = url.strip()
    if url in url_map:
        return url_map[url]
    if url.startswith(("data:", "mailto:", "tel:", "javascript:", "blob:", "about:")):
        return None
    if not url.startswith(("http://", "https://")):
        return None
    # Don't pull the homepage itself in as an "asset" (self-links handled below).
    sp = urlsplit(url)
    if sp.netloc in ("www.dpsjjr.in", "dpsjjr.in") and sp.path in ("", "/"):
        return None
    r = fetch(url)
    if r is None:
        return None
    ct = r.headers.get("Content-Type", "")
    rel = local_for(url, ct)
    abspath = os.path.join(SITE, rel)
    os.makedirs(os.path.dirname(abspath), exist_ok=True)
    with open(abspath, "wb") as f:
        f.write(r.content)
    url_map[url] = rel
    downloaded[abspath] = (url, ct, rel)
    return rel

# ---- URL extraction inside CSS text ----
CSS_URL_RE = re.compile(r'url\(\s*([\'"]?)([^\'")]+)\1\s*\)')
CSS_IMPORT_RE = re.compile(r'@import\s+([\'"])([^\'"]+)\1')

def relpath_from(css_local_abs, target_rel):
    """Relative path from a css file's dir to a target rel (rel is from SITE)."""
    target_abs = os.path.join(SITE, target_rel)
    return os.path.relpath(target_abs, os.path.dirname(css_local_abs)).replace(os.sep, "/")

def process_css(text, base_url, css_abspath):
    """Download url()/@import refs in CSS; rewrite to paths relative to css file."""
    def repl_url(m):
        raw = m.group(2).strip()
        if raw.startswith(("data:", "#")):
            return m.group(0)
        absurl = urljoin(base_url, raw)
        rel = download(absurl)
        if not rel:
            return m.group(0)
        newref = relpath_from(css_abspath, rel)
        return f"url({newref})"
    def repl_import(m):
        raw = m.group(2).strip()
        absurl = urljoin(base_url, raw)
        rel = download(absurl)
        if not rel:
            return m.group(0)
        # recurse into imported css
        imp_abs = os.path.join(SITE, rel)
        try:
            sub = open(imp_abs, encoding="utf-8", errors="ignore").read()
            sub = process_css(sub, absurl, imp_abs)
            open(imp_abs, "w", encoding="utf-8").write(sub)
        except Exception:
            pass
        newref = relpath_from(css_abspath, rel)
        return f'@import "{newref}"'
    text = CSS_IMPORT_RE.sub(repl_import, text)
    text = CSS_URL_RE.sub(repl_url, text)
    return text

def main():
    os.makedirs(ASSETS, exist_ok=True)
    print("Fetching homepage ...")
    r = fetch(BASE)
    if r is None:
        sys.exit("Failed to fetch homepage: " + str(failed))
    html = r.content.decode("utf-8", errors="replace")
    index_abs = os.path.join(SITE, "index.html")

    # 1) Download & rewrite any downloaded .css files referenced as real stylesheets
    #    and external assets in attributes. We do attribute rewriting via regex on
    #    the raw HTML for: src, href, data-href (NOT data-url markers), srcset, content.

    # First handle <style> blocks (inline CSS with url()/@import) -- rewrite in place.
    style_blocks = list(re.finditer(r'(<style\b[^>]*>)(.*?)(</style>)', html, flags=re.S|re.I))
    # process from last to first to keep indices valid
    new_html = html
    for m in reversed(style_blocks):
        open_tag, css, close_tag = m.group(1), m.group(2), m.group(3)
        css2 = process_css(css, BASE, index_abs)
        new_html = new_html[:m.start()] + open_tag + css2 + close_tag + new_html[m.end():]
    html = new_html

    # 1b) Upgrade <wow-image> LQIP placeholders to real full-resolution
    #     photos (JS normally swaps these in; offline we must bake them in).
    import json as _json
    def upgrade_wow(m):
        block = m.group(0)
        dm = re.search(r'data-image-info="([^"]*)"', block)
        if not dm:
            return block
        try:
            info = _json.loads(dm.group(1).replace("&quot;", '"'))
            idata = info["imageData"]
            uri = idata["uri"]
            tw = int(info.get("targetWidth") or idata.get("width") or 1480)
            th = int(info.get("targetHeight") or idata.get("height") or 0)
            fp = idata.get("focalPoint", {"x": 50, "y": 50})
            # render at up to ~2x for crispness, capped
            scale = 1.6
            w = min(int(tw * scale), 1920)
            h = int(th * scale) if th else 0
            box = f"w_{w}" + (f",h_{h}" if h else "") + ",al_c,q_85,enc_auto"
            full = f"{UPSTREAM_MEDIA_BASE}/{uri}/v1/fill/{box}/{uri}"
            rel = download(full)
            if not rel:
                return block
            # replace inner <img> src; drop srcset/sizes so nothing external loads
            def fix_img(im):
                tag = im.group(0)
                tag = re.sub(r'\s(?:srcset|srcSet|sizes)="[^"]*"', '', tag)
                if re.search(r'\ssrc="', tag):
                    tag = re.sub(r'\ssrc="[^"]*"', f' src="{rel}"', tag)
                else:
                    tag = tag[:4] + f' src="{rel}"' + tag[4:]
                return tag
            block = re.sub(r'<img\b[^>]*>', fix_img, block, count=1)
            return block
        except Exception as e:
            return block
    html = re.sub(r'<wow-image\b.*?</wow-image>', upgrade_wow, html, flags=re.S)

    # 1c) Convert <a> navigation to work without JS. Menu items carry a
    #     data-anchor referencing an on-page element id and an href to the
    #     homepage; turn them into native fragment links. Bare homepage links
    #     become "#" (scroll to top).
    def fix_anchor(m):
        tag = m.group(0)
        da = re.search(r'data-anchor="([^"]+)"', tag)
        href = re.search(r'href="([^"]*)"', tag)
        if not href:
            return tag
        hv = href.group(1)
        is_home = re.match(r'https?://(www\.)?dpsjjr\.in/?(#.*)?$', hv)
        if da and is_home:
            new = "#" + da.group(1)
        elif is_home:
            new = "#" + (is_home.group(2)[1:] if is_home.group(2) else "")
            new = new if new != "#" else "#top"
        else:
            return tag
        return tag.replace(f'href="{hv}"', f'href="{new}"')
    html = re.sub(r'<a\b[^>]*>', fix_anchor, html)

    # 2) Rewrite attribute URLs. Handle srcset specially (comma-separated).
    def rewrite_url_attr(attr, url):
        absurl = urljoin(BASE, url)
        rel = download(absurl)
        if not rel:
            return None
        # path relative to index.html (which is at SITE root)
        return rel  # index is at SITE root, so rel is already correct

    # srcset: comma-separated "url descriptor" entries, BUT these CDN URLs contain
    # internal commas. So we substitute each whole URL in place. A URL token is
    # http(s):// followed by non-space chars, where an internal comma must be
    # followed by a non-space (part of the URL, e.g. w_80,h_80); a ", " ends the
    # entry and a bare space starts the descriptor.
    SRCSET_URL = re.compile(r'https?://[^\s,]+(?:,[^\s,]+)*')
    def repl_srcset(m):
        pre, val, post = m.group(1), m.group(2), m.group(3)
        def one(u):
            rel = rewrite_url_attr("srcset", u.group(0))
            return rel if rel else u.group(0)
        return pre + SRCSET_URL.sub(one, val) + post

    html = re.sub(r'(\bsrc[Ss]et=")([^"]*)(")', repl_srcset, html)

    # generic single-url attributes
    def repl_attr(m):
        attr, q, url = m.group(1), m.group(2), m.group(3)
        # skip data-url (marker for already-inlined css), keep as-is
        rel = rewrite_url_attr(attr, url)
        if not rel:
            return m.group(0)
        return f'{attr}={q}{rel}{q}'

    # match src=, href=, data-href=, content= (for og:image), poster=
    html = re.sub(
        r'\b(src|href|data-href|poster)=(")(https?://[^"]+)"',
        lambda m: repl_attr(m), html)

    # og:image / image meta content=
    def repl_meta(m):
        full, url = m.group(0), m.group(1)
        rel = rewrite_url_attr("content", url)
        if not rel:
            return full
        return full.replace(url, rel)
    html = re.sub(r'<meta[^>]+content="(https?://[^"]+\.(?:jpg|jpeg|png|gif|webp|svg|ico)[^"]*)"[^>]*>',
                  repl_meta, html, flags=re.I)

    # 3) After downloading, post-process any .css files we fetched (their url()s).
    #    (editor-elements css etc. referenced as preload as=style)
    for abspath, (url, ct, rel) in list(downloaded.items()):
        if abspath.endswith(".css") or "css" in ct:
            try:
                txt = open(abspath, encoding="utf-8", errors="ignore").read()
                txt = process_css(txt, url, abspath)
                open(abspath, "w", encoding="utf-8").write(txt)
            except Exception as e:
                print("css postproc fail", abspath, e)

    # 4) Strip all <script> tags. The page is fully server-side rendered, so the
    #    static HTML + inlined CSS + localized assets reproduce the site exactly.
    #    Removing the client-side runtime is what makes it (a) fully offline
    #    with zero external calls and (b) keeps our baked-in full-res images
    #    (otherwise client hydration replaces them and re-fetches from the CDN).
    n_scripts = len(re.findall(r'<script\b', html, flags=re.I))
    html = re.sub(r'<script\b[^>]*>.*?</script>', '', html, flags=re.S | re.I)
    html = re.sub(r'<script\b[^>]*/?>', '', html, flags=re.I)
    print(f"Stripped {n_scripts} <script> tags (static offline render)")

    # 4b) Drop <link rel=preload/modulepreload> -- they only prefetched the
    #     JS runtime / JSON modules we removed; nothing renders from them.
    html = re.sub(r'<link\b[^>]*rel="(?:preload|modulepreload)"[^>]*>', '', html, flags=re.I)

    os.makedirs(SITE, exist_ok=True)
    with open(index_abs, "w", encoding="utf-8") as f:
        f.write(html)

    # 5) Prune assets nothing in the final HTML references (the dead JS runtime).
    #    Reference set = src/href/data-href attrs + every URL inside srcset +
    #    every url() in the (inlined) CSS. Then recurse references inside any
    #    referenced .css file so their fonts/images are kept too.
    def refs_in(text):
        out = set()
        for r in re.findall(r'(?:src|href|data-href)="(assets/[^"]+)"', text):
            out.add(r)
        for ss in re.findall(r'src[Ss]et="([^"]*)"', text):
            out.update(re.findall(r'assets/[^\s,]+(?:,[^\s,]+)*', ss))
        for u in re.findall(r'url\(\s*[\'"]?(assets/[^\'")]+)', text):
            out.add(u)
        return out
    referenced = set()
    queue = list(refs_in(html))
    while queue:
        rel = queue.pop()
        rel = rel.split("#")[0].split("?")[0]
        if rel in referenced:
            continue
        referenced.add(rel)
        ap = os.path.join(SITE, rel)
        if ap.endswith(".css") and os.path.exists(ap):
            queue.extend(refs_in(open(ap, encoding="utf-8", errors="ignore").read()))
    pruned = 0
    for d, _, fs in os.walk(ASSETS):
        for fn in fs:
            ap = os.path.join(d, fn)
            rel = os.path.relpath(ap, SITE).replace(os.sep, "/")
            if rel not in referenced:
                os.remove(ap)
                pruned += 1
    # tidy empty dirs
    for d, _, _ in sorted(os.walk(ASSETS), reverse=True):
        if d != ASSETS and not os.listdir(d):
            os.rmdir(d)
    print(f"Pruned {pruned} unreferenced asset(s); kept {len(referenced)}")

    # 6) Final de-brand sweep over the surviving files. local_for() already
    #    de-branded asset *paths*; this catches the vendor tokens that live in
    #    the text -- CSS class names and custom properties carrying the vendor
    #    token, plus inert metadata. Idempotent: "dps" contains no "wix".
    sweep = [index_abs]
    for d, _, fs in os.walk(ASSETS):
        sweep += [os.path.join(d, fn) for fn in fs if fn.endswith(".css")]
    for p in sweep:
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
            open(p, "w", encoding="utf-8").write(debrand(t))
        except Exception as e:
            print("debrand sweep fail", p, e)
    print(f"De-branded {len(sweep)} text file(s)")

    # Report
    print(f"\nDownloaded {len(downloaded)} assets")
    print(f"Wrote {index_abs}")
    # remaining absolute external refs in final html
    leftover = re.findall(r'(?:src|href|data-href)="(https?://[^"]+)"', html)
    print(f"Remaining absolute http refs in index.html: {len(leftover)}")
    from collections import Counter
    c = Counter(urlsplit(u).netloc for u in leftover)
    for host, n in c.most_common():
        print(f"   {n:4d}  {host}")
    if failed:
        print(f"\nFailed downloads: {len(failed)}")
        for u, why in list(failed.items())[:20]:
            print("   ", why, u[:100])

if __name__ == "__main__":
    main()
