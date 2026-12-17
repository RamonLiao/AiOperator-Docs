#!/usr/bin/env python3
"""把《項目開發規格》產成 API docs 風格的靜態網站（site/）。

用法：python3 build-spec/build_site.py
來源：項目開發規格-承包商版.md（主文，每個 ## 一頁）＋ 入門/*.md（入門路線，每檔一頁）＋ 修訂對照.md
      ＋ repo 根的 PDF／Word（存在才列入下載頁）。不依賴 kit。
產物：純靜態、全相對連結，file:// 直接開或丟任何靜態主機都能用；搜尋索引內嵌成 JS，不需要伺服器。
需要：pandoc。
"""
import glob, html, json, os, re, shutil, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
OUT = os.path.join(DOCS, "site")
MARK = ".generated-by-build_site"  # 只刪自己產的 site/，避免誤刪同名資料夾
MAIN = "項目開發規格-承包商版"
ONBOARD_DIR = os.path.join(DOCS, "入門")
EXAMPLE_DIR = os.path.join(DOCS, "範例")
# 範例 zip 是公開下載檔：這些目錄／檔案不得打進去（env.example 是例外，要留）
ZIP_SKIP_DIRS = {"node_modules", "__pycache__", ".pytest_cache", "dist", ".venv", "data"}
ZIP_SKIP_FILES = {".DS_Store"}
ONBOARD_GROUPS = ("開始", "部署在平台", "部署在外部")
SITE_NAME = "AI 營運官開發者文件"

CN = {c: i for i, c in enumerate("零一二三四五六七八九十")}


def cn2int(s):
    if s == "十":
        return 10
    if s.startswith("十"):
        return 10 + CN[s[1]]
    if len(s) == 2 and s[1] == "十":
        return CN[s[0]] * 10
    if len(s) == 3:
        return CN[s[0]] * 10 + CN[s[2]]
    return CN[s]


def _zip_skip_file(name):
    # env.example 不以 ".env" 開頭，不會被擋；機密檔（.env、.env.local、*.pem）才擋
    return name in ZIP_SKIP_FILES or name in ZIP_SKIP_DIRS or name.startswith(".env") or name.endswith((".pem", ".pyc"))


def pack_example(src_dir, out_dir):
    """把一個範例項目目錄打成 <name>-<version>.zip（回傳檔名）。

    可重現：路徑排序、時間與權限固定。公開下載檔：略過 symlink（檔：islink 擋；目錄：os.walk 不跟隨，
    symlink 目錄只出現在 dirs、不會進 files）、垃圾與機密檔。"""
    mf = open(os.path.join(src_dir, "manifest.yaml"), encoding="utf-8").read()
    name = re.search(r"^name:\s*(\S+)", mf, flags=re.M).group(1)
    version = re.search(r"^version:\s*(\S+)", mf, flags=re.M).group(1)
    fn = f"{name}-{version}.zip"  # zip 內路徑是相對路徑（必要檔在 zip 根目錄），檔名才帶版本
    files = []
    for root, dirs, fnames in os.walk(src_dir, followlinks=False):
        dirs[:] = [d for d in dirs if d not in ZIP_SKIP_DIRS and not _zip_skip_file(d)]
        for f in fnames:
            full = os.path.join(root, f)
            if os.path.islink(full) or _zip_skip_file(f):
                continue
            files.append((os.path.relpath(full, src_dir).replace(os.sep, "/"), full))
    files.sort()
    with zipfile.ZipFile(os.path.join(out_dir, fn), "w", zipfile.ZIP_DEFLATED) as zf:
        for rel, full in files:
            zi = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            with open(full, "rb") as fh:
                zf.writestr(zi, fh.read())
    return fn


def run(argv, inp=None):
    # stdin 明確給值（或 DEVNULL）＋timeout：見專案 CLAUDE.md「驅動腳本呼叫子進程」
    # cwd 固定：呼叫端若站在 site/ 裡，main() 刪 site/ 後 cwd 會消失，pandoc 一啟動就當（11-30 實際踩到）
    r = subprocess.run(argv, capture_output=True, text=True, timeout=180, cwd=HERE,
                       **({"input": inp} if inp is not None else {"stdin": subprocess.DEVNULL}))
    if r.returncode != 0:
        sys.exit(f"失敗：{argv[0]}\n{r.stderr}")
    return r.stdout


def md2html(md):
    out = run(["pandoc", "-f", "markdown", "-t", "html5", "--wrap=none"], md)
    out = re.sub(r'<a href="#cb\d+-\d+"[^>]*></a>', "", out)  # pandoc 的逐行錨點，用不到
    out = re.sub(r"<colgroup>.*?</colgroup>", "", out, flags=re.S)  # pandoc 依分隔線長度給等寬欄，改讓瀏覽器自動配
    # pandoc 的 YAML 高亮把「值  # 註解」整段包成 at，拆出註解
    out = re.sub(r'<span class="at">([^<]*?)(\s+#[^<]*)</span>', r'<span class="at">\1</span><span class="co">\2</span>', out)
    # code 區塊標上語言，CSS 顯示成工具列
    out = re.sub(r'<div class="sourceCode" id="(cb\d+)"><pre\s+class="sourceCode (\w+)"',
                 r'<div class="sourceCode" id="\1" data-lang="\2"><pre class="sourceCode \2"', out)
    return out


def human_size(n):
    """下載頁檔案大小：未滿 0.1 MB 用 KB（Word 約 30 KB，原本顯示成 0.0 MB）。"""
    return f"{n / 1048576:.1f} MB" if n >= 0.1 * 1048576 else f"{max(1, round(n / 1024))} KB"


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def prep(md):
    """拿掉 front matter、PDF 用的 <style>，抽出封面。"""
    md = re.sub(r"^---\ntitle:.*?\n---\n", "", md, flags=re.S)
    md = re.sub(r"<style>.*?</style>\n", "", md, flags=re.S)
    cover = {}
    m = re.search(r'<div class="cover">(.*?)</div>\n', md, flags=re.S)
    if m:
        for k, pat in (("title", r"<h1>(.*?)</h1>"), ("sub", r'class="sub">(.*?)</p>'), ("meta", r'class="meta">(.*?)</p>')):
            mm = re.search(pat, m.group(1))
            cover[k] = mm.group(1) if mm else ""
        md = md.replace(m.group(0), "")
    md = re.sub(r"^---\s*$", "", md, flags=re.M)  # 分隔線在網站上不需要
    return md, cover


# ---- 標題編號 → 穩定 id ----
def heading_id(text, quick=False):
    t = strip_tags(text)
    if quick:
        m = re.match(r"(\d+(?:\.\d+)*)\.?\s", t)
        return "q" + m.group(1).replace(".", "-") if m else None
    m = re.match(r"([一二三四五六七八九十]+)、", t)
    if m:
        return f"ch{cn2int(m.group(1))}"
    m = re.match(r"附錄\s*([A-Z])", t)
    if m:
        return f"appendix-{m.group(1).lower()}"
    m = re.match(r"([A-Z]|\d+)((?:\.\d+)+)\s", t)
    if m:
        return ("s" if m.group(1).isdigit() else "") + (m.group(1) + m.group(2)).lower().replace(".", "-")
    return None


def renumber(frag, quick=False):
    seen = set()

    def fix(m):
        lvl, old, inner = m.group(1), m.group(2), m.group(3)
        new = heading_id(inner, quick) or old
        while new in seen:
            new += "-x"
        seen.add(new)
        return f'<h{lvl} id="{new}">{inner}</h{lvl}>'
    return re.sub(r'<h([2-4]) id="([^"]*)"[^>]*>(.*?)</h\1>', fix, frag)


# ---- 交叉引用自動連結 ----
REF = re.compile(
    # (?<!》)：緊接在《交件須知》等其他文件名後的 §／第X章／附錄 是指那份文件，不連
    r"(?P<appx>(?<!》)附錄\s?(?P<al>[A-H])(?P<an>(?:\.\d+)*))"
    r"|(?P<sec>(?<!》)§(?P<sc>[一二三四五六七八九十]+))"
    r"|(?P<chap>(?<!》)第(?P<cc>[一二三四五六七八九十]+)章)"
    r"|(?P<see>(?<=見)\s?(?P<sn>(?:\d{1,2}|[A-H])(?:\.\d+)+))(?![\d.])"
)


def make_linker(targets):
    """targets: id → 頁面檔名。只連得到已知標題的才連。"""
    def target(m):
        if m.group("appx"):
            hid = f"appendix-{m.group('al').lower()}" if not m.group("an") else (m.group("al") + m.group("an")).lower().replace(".", "-")
        elif m.group("sec"):
            hid = f"ch{cn2int(m.group('sc'))}"
        elif m.group("chap"):
            hid = f"ch{cn2int(m.group('cc'))}"
        else:
            sn = m.group("sn")
            hid = ("s" if sn[0].isdigit() else "") + sn.lower().replace(".", "-")
        return hid if hid in targets else None

    def link_text(txt):
        def rep(m):
            hid = target(m)
            if not hid:
                return m.group(0)
            page = targets[hid]
            frag = "" if hid.startswith(("ch", "appendix-")) else f"#{hid}"
            lead = m.group(0)[: len(m.group(0)) - len(m.group(0).lstrip())]
            return f'{lead}<a class="xref" href="{page}{frag}">{m.group(0).strip()}</a>'
        return REF.sub(rep, txt)

    def apply(frag):
        parts = re.split(r"(<[^>]+>)", frag)
        skip = 0
        for i, p in enumerate(parts):
            if p.startswith("<"):
                m = re.match(r"<(/?)(a|code|pre|h[1-6])\b", p)
                if m:
                    skip += -1 if m.group(1) else 1
            elif skip == 0 and p:
                parts[i] = link_text(p)
        return "".join(parts)
    return apply


# ---- 版面 ----
def wrap_tables(frag):
    return re.sub(r"(<table>.*?</table>)", r'<div class="table-wrap">\1</div>', frag, flags=re.S)


def headings(frag, levels="34"):
    return [(int(l), i, strip_tags(t)) for l, i, t in re.findall(rf'<h([{levels}]) id="([^"]+)">(.*?)</h\1>', frag)]


ICON_SEARCH = '<svg viewBox="0 0 20 20" width="15" height="15" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M13 13l4 4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>'
ICON_THEME = '<svg viewBox="0 0 20 20" width="16" height="16" aria-hidden="true"><circle cx="10" cy="10" r="7" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 3a7 7 0 0 1 0 14z" fill="currentColor"/></svg>'
ICON_MENU = '<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M3 6h14M3 10h14M3 14h14" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>'
ICON_GITHUB = '<svg viewBox="0 0 16 16" width="17" height="17" aria-hidden="true"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>'
ICON_STARTER = '<svg viewBox="0 0 20 20" width="17" height="17" aria-hidden="true"><path d="M10 2.5l6.5 3.5v8L10 17.5 3.5 14V6z M3.5 6L10 9.5 16.5 6 M10 9.5v8" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>'
DOCS_REPO = "https://github.com/RamonLiao/AiOperator-Docs"
STARTER_REPO = "https://github.com/RamonLiao/AiOperator-Starter"


def page_html(*, title, site, nav, toc, body, crumb, prev, nxt, version):
    def pn(x, cls, lab):
        if not x:
            return "<span></span>"
        return f'<a class="pn {cls}" href="{x[0]}"><span class="pn-lab">{lab}</span><span class="pn-t">{html.escape(x[1])}</span></a>'
    toc_html = ""
    if toc:
        items = "".join(f'<a href="#{i}" class="l{l}" data-id="{i}">{html.escape(t)}</a>' for l, i, t in toc)
        toc_html = f'<aside class="toc" aria-label="本頁目錄"><div class="toc-h">本頁</div>{items}</aside>'
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · {html.escape(site)}</title>
<script>(function(){{var t=localStorage.getItem("spec-theme");if(t==="dark"||(!t&&matchMedia("(prefers-color-scheme: dark)").matches))document.documentElement.dataset.theme="dark"}})()</script>
<link rel="stylesheet" href="assets/site.css?v={html.escape(version)}">
</head>
<body class="{'has-toc' if toc else 'no-toc'}">
<a class="skip" href="#content">跳到內文</a>
<header class="top">
  <button class="icon-btn menu-btn" id="menu-btn" aria-label="開啟目錄" aria-expanded="false" aria-controls="sidebar">{ICON_MENU}</button>
  <a class="brand" href="index.html">{html.escape(site)}</a>
  <span class="ver">{html.escape(version)}</span>
  <button class="search-btn" id="search-btn" type="button" aria-label="搜尋規格">{ICON_SEARCH}<span>搜尋規格…</span><kbd>⌘K</kbd></button>
  <a class="top-link" href="downloads.html">下載</a>
  <a class="icon-btn" href="{STARTER_REPO}" target="_blank" rel="noopener" title="開發新手包 AiOperator-Starter" aria-label="開發新手包 AiOperator-Starter（GitHub）">{ICON_STARTER}</a>
  <a class="icon-btn" href="{DOCS_REPO}" target="_blank" rel="noopener" title="規格原稿 AiOperator-Docs（GitHub）" aria-label="規格原稿 AiOperator-Docs（GitHub）">{ICON_GITHUB}</a>
  <button class="icon-btn" id="theme-btn" type="button" aria-label="切換深色／亮色">{ICON_THEME}</button>
</header>
<nav class="sidebar" id="sidebar" aria-label="規格目錄">{nav}</nav>
<div class="scrim" id="scrim"></div>
<main id="content" tabindex="-1">
  <article class="doc">
    <div class="crumb">{crumb}</div>
{body}
    <div class="pager">{pn(prev, 'prev', '上一章')}{pn(nxt, 'next', '下一章')}</div>
  </article>
</main>
{toc_html}
<div class="search-modal" id="search-modal" role="dialog" aria-modal="true" aria-label="搜尋" hidden>
  <div class="search-box">
    <div class="search-input">{ICON_SEARCH}<input id="search-input" type="search" placeholder="搜尋章節、欄位名稱、錯誤碼…" autocomplete="off" spellcheck="false" aria-controls="search-results"><kbd>Esc</kbd></div>
    <div class="search-results" id="search-results" role="listbox"></div>
  </div>
</div>
<script src="assets/search-index.js"></script>
<script src="assets/site.js?v={html.escape(version)}"></script>
</body>
</html>
"""


def nav_html(groups, current):
    out = []
    for gname, items in groups:
        out.append(f'<div class="nav-grp">{html.escape(gname)}</div>')
        for fname, label in items:
            on = ' class="on" aria-current="page"' if fname == current else ""
            out.append(f'<a href="{fname}"{on}>{html.escape(label)}</a>')
    return "".join(out)


def nav_label(t):
    # 「六、宣告方式」維持原樣；「附錄 E：連接器目錄」→「E　連接器目錄」
    m = re.match(r"附錄\s*([A-Z])：(.*)", t)
    return f"{m.group(1)}　{m.group(2)}" if m else t


STEP_MARK = {"①": "1", "②": "2", "③": "3", "④": "4", "⑤": "5", "⑥": "6", "⑦": "7", "⑧": "8", "⑨": "9"}


def step_labels(frag):
    """入門頁的 `## 1 標題`／`## ① 標題`：標題只留文字，編號改成標題上方的小標籤「步驟 N」（0＝開始前）。
    錨點 id 不變，既有連結不會斷。"""
    def sub(m):
        hid, num, title = m.groups()
        n = STEP_MARK.get(num, num)
        label = "開始前" if n == "0" else f"步驟 {n}"
        return f'<p class="step-label">{label}</p><h2 id="{hid}">{title}</h2>'
    return re.sub(r'<h2 id="([^"]+)">([0-9]+|[①-⑨])\s+(.+?)</h2>', sub, frag)


def load_onboarding(d=ONBOARD_DIR):
    """入門/*.md：front matter（title／slug／group／order／summary）＋內文。依 group、order 排序。"""
    out = []
    for p in sorted(glob.glob(os.path.join(d, "*.md"))):
        src = open(p, encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---\n", src, flags=re.S)
        if not m:
            sys.exit(f"{p} 缺 front matter")
        meta = dict(re.findall(r"^(\w+):\s*(.*?)\s*(?:#.*)?$", m.group(1), flags=re.M))
        miss = {"title", "slug", "group", "order", "summary"} - set(meta)
        if miss or meta["group"] not in ONBOARD_GROUPS or not re.fullmatch(r"[a-z0-9-]+", meta["slug"]):
            sys.exit(f"{p} front matter 不合規：缺 {sorted(miss)} 或 group／slug 不對")
        out.append({**meta, "order": int(meta["order"]), "md": src[m.end():]})
    return sorted(out, key=lambda x: (ONBOARD_GROUPS.index(x["group"]), x["order"]))


def main(out=OUT):
    if os.path.exists(out):
        if not os.path.exists(os.path.join(out, MARK)):
            sys.exit(f"{out} 已存在且不是本腳本產的，不覆蓋")
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "assets"))
    os.makedirs(os.path.join(out, "downloads"))
    open(os.path.join(out, MARK), "w").write("build_site.py 產物；整個資料夾每次重建，不要手改\n")

    main_md, cover = prep(open(os.path.join(DOCS, MAIN + ".md"), encoding="utf-8").read())
    meta = strip_tags(cover.get("meta", ""))
    mv = re.search(r"v[\d.]+", meta)
    version = mv.group(0) if mv else "—"
    if not re.fullmatch(r"v\d+\.\d+\.\d+", version):
        sys.exit(f"參考手冊封面版本「{version}」要寫成三段式 vX.Y.Z")
    site = SITE_NAME

    main_frag = renumber(md2html(main_md))

    # 切頁：主文每個 h2 一頁，h2 前的前言＝首頁
    cuts = [m.start() for m in re.finditer(r"<h2 ", main_frag)]
    preface = main_frag[: cuts[0]] if cuts else main_frag
    chunks = [main_frag[a:b] for a, b in zip(cuts, cuts[1:] + [len(main_frag)])]
    pages = []  # (fname, title, frag, group)
    for ch in chunks:
        hid, inner = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', ch).groups()
        t = strip_tags(inner)
        pages.append((f"{hid}.html", t, ch, "附錄" if hid.startswith("appendix-") else "參考手冊"))

    # 交叉引用的目標表（主文所有標題 → 所在頁）
    targets = {}
    for fname, _, frag, _ in pages:
        for _, hid, _ in headings(frag, "234"):
            targets[hid] = fname
    linker = make_linker(targets)

    # 入門頁（每檔一頁）
    onboard = load_onboarding()
    ob_pages = []  # (fname, title, body, group)
    for ob in onboard:
        frag = step_labels(md2html(ob["md"]))
        ob_pages.append((ob["slug"] + ".html", ob["title"],
                         f'<h1 class="title">{html.escape(ob["title"])}</h1><p class="lede">{html.escape(ob["summary"])}</p>'
                         f'{linker(wrap_tables(frag))}', ob["group"]))

    def cards_html(cards):
        return "".join(f'<a class="card" href="{u}"><span class="card-t">{html.escape(t)}</span><span class="card-d">{html.escape(d)}</span></a>' for u, t, d in cards)

    # 首頁：分流（部署在平台／部署在外部），不放版本說明
    first = {g: next(ob for ob in onboard if ob["group"] == g) for g in ONBOARD_GROUPS}
    routes = [(first["部署在平台"]["slug"] + ".html", "我要做部署在平台的服務項目",
               "工具頁與後端跑在平台上。" + first["部署在平台"]["summary"]),
              (first["部署在外部"]["slug"] + ".html", "我已有自己的服務（部署在外部）",
               "程式跑在自家主機，使用者從平台以 SSO 進入。" + first["部署在外部"]["summary"])]
    more = [("status.html", "目前開放狀態", "現在能用哪些連線與能力"),
            ("ch1.html", "基本規則", "金鑰、介面、外部內容與用量回報四項規則"),
            ("downloads.html", "下載", "開發新手包、範例項目、PDF／Word 離線版"),
            ("changelog.html", "修訂紀錄", "各版本改了什麼")]
    # 前言拆兩半：版本說明（blockquote）→ 修訂紀錄頁；其餘（適用範圍、與《交件須知》的關係）留首頁
    notes = "".join(re.findall(r"<blockquote>.*?</blockquote>", preface, flags=re.S))
    about = re.sub(r"<blockquote>.*?</blockquote>", "", preface, flags=re.S)
    start = first["開始"]
    start_card = (f'<a class="card card-start" href="{start["slug"]}.html"><span class="card-t">從這裡開始</span>'
                  f'<span class="card-d">{html.escape(start["summary"])}</span></a>')
    index_body = (f'<h1 class="title">{html.escape(site)}</h1>'
                  f'<p class="lede">想在 AI 營運官上架項目？先選你的路線：</p>'
                  f'<div class="cards">{start_card}</div>'
                  f'<div class="cards">{cards_html(routes)}</div>'
                  f'<h2 id="more">其他文件</h2><div class="cards">{cards_html(more)}</div>'
                  f'<h2 id="about">關於本文件</h2><p class="meta">{cover.get("title", "")}　{cover.get("meta", "")}</p>{linker(wrap_tables(about))}')
    # 舊版附錄 H（修訂對照）搬到修訂紀錄頁，接在版本說明之後
    appendix_h = md2html(open(os.path.join(DOCS, "修訂對照.md"), encoding="utf-8").read())
    changelog_body = (f'<h1 class="title">修訂紀錄</h1><p class="lede">參考手冊（{html.escape(strip_tags(cover.get("title", "")))}）各版本的變更，新的在上。</p>'
                      f'{linker(wrap_tables(notes))}'
                      f'{linker(wrap_tables(appendix_h))}')

    # 下載：repo 根的 PDF／Word（存在才列）＋範例項目 zip（範例/*/manifest.yaml 逐一打包）
    dl = []
    for src in [os.path.join(DOCS, MAIN + ".pdf"), os.path.join(DOCS, MAIN + ".docx")]:
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(out, "downloads", os.path.basename(src)))
            dl.append(os.path.basename(src))
    for mf in sorted(glob.glob(os.path.join(EXAMPLE_DIR, "*", "manifest.yaml"))):
        dl.append(pack_example(os.path.dirname(mf), os.path.join(out, "downloads")))
    size = lambda f: human_size(os.path.getsize(os.path.join(out, 'downloads', f)))
    dl_rows = "".join(f'<tr><td><a href="downloads/{html.escape(f)}" download>{html.escape(f)}</a></td><td>{size(f)}</td></tr>' for f in dl)
    starter = STARTER_REPO
    dl_body = (f'<h1 class="title">下載</h1><p class="lede">開發新手包、範例項目與規格文件的離線版（PDF／Word），與網站內容同源。</p>'
               f'<h2 id="starter">開發新手包</h2>'
               f'<p>部署在平台的服務項目請用開發新手包 <a href="{starter}">AiOperator-Starter</a> 開工：內含範例項目、本機預覽（沙箱 iframe 與內容安全限制與平台相同）、測試與打包工具，以及給 AI 開發工具讀的 <code>AGENTS.md</code>。用法見<a href="quickstart-ai.html">快速上手</a>。</p>'
               f'<p>新手包的 <code>platform_demo/</code> 把平台的 15 種能力各做成一個例子；要用平台能力、Google、LINE 或外部服務，clone 之後執行 <code>npm run pick -- &lt;代號&gt; --with &lt;能力,能力&gt;</code> 挑出需要的能力，指令見<a href="local-dev.html#從示範封包挑能力npm-run-pick">本機開發</a>。</p>'
               f'<pre><code>git clone {starter}.git</code></pre>'
               f'<h2 id="files">檔案</h2><div class="table-wrap"><table><thead><tr><th>檔案</th><th>大小</th></tr></thead><tbody>{dl_rows}</tbody></table></div>')

    # 目錄分組
    ob_of = lambda grp: [(f, t) for f, t, _, g in ob_pages if g == grp]
    page_title = {f: t for f, t, _, _ in pages}
    groups = [("開始", [("index.html", "總覽")] + ob_of("開始") + [("changelog.html", "修訂紀錄")]),
              ("部署在平台", ob_of("部署在平台")),
              ("部署在外部", ob_of("部署在外部") +
               [("ch15.html", "部署在外部的規則（第十五章）"), ("appendix-g.html", "SSO 與用量回報 API（附錄 G）")]),
              ("參考", [("ch1.html", "基本規則"), ("appendix-d.html", "名詞")]),
              ("資源", [("downloads.html", "下載")])]
    # 順序＝上一頁／下一頁；每頁只屬於一個群組，crumb 跟著所在群組
    bodies = {"index.html": index_body, "changelog.html": changelog_body, "downloads.html": dl_body}
    ob_body = {f: b for f, _, b, _ in ob_pages}
    order = []
    for gname, items in groups:
        for fname, label in items:
            order.append((fname, label if fname in bodies or fname in ob_body else page_title[fname],
                          bodies.get(fname, ob_body.get(fname)), gname))
    assert {f for f, _, _, _ in order} >= {f for f, _, _, _ in pages}, "主文有頁沒進導覽"
    frags = {f: fr for f, _, fr, _ in pages}

    index = []
    for i, (fname, t, body, g) in enumerate(order):
        if body is None:  # 章名當頁標題（h1），id 不變，交叉引用照樣連得到
            body = re.sub(r'^<h2 (id="[^"]+")>(.*?)</h2>', r'<h1 \1>\2</h1>', linker(wrap_tables(frags[fname])))
        toc = [h for h in headings(body, "34" if fname in frags else "234")]
        prev = (order[i - 1][0], order[i - 1][1]) if i > 0 else None
        nxt = (order[i + 1][0], order[i + 1][1]) if i + 1 < len(order) else None
        crumb = f'{html.escape(g)}<span aria-hidden="true">/</span>{html.escape(t)}' if fname != "index.html" else html.escape(site)
        doc = page_html(title=t, site=site, nav=nav_html(groups, fname), toc=toc, body=body,
                        crumb=crumb, prev=prev, nxt=nxt, version=version)
        open(os.path.join(out, fname), "w", encoding="utf-8").write(doc)
        # 搜尋索引：每個標題一段
        segs = re.split(r'(?=<h[1-4][ >])', body)
        for seg in segs:
            m = re.match(r'<h([1-4])(?: id="([^"]+)")?[^>]*>(.*?)</h\1>', seg, flags=re.S)
            head = strip_tags(m.group(3)) if m else t
            anchor = f"#{m.group(2)}" if m and m.group(2) else ""
            text = re.sub(r"\s+", " ", strip_tags(seg[m.end():] if m else seg))
            if head or text:
                index.append({"t": head, "p": t, "u": fname + anchor, "x": text})  # 不截斷：長節後半也要搜得到

    open(os.path.join(out, "assets", "search-index.js"), "w", encoding="utf-8").write(
        "window.SEARCH_INDEX=" + json.dumps(index, ensure_ascii=False, separators=(",", ":")) + ";\n")
    for a in ("site.css", "site.js"):
        shutil.copy2(os.path.join(HERE, "site", a), os.path.join(out, "assets", a))

    print(f"site：{out}（{len(order)} 頁、搜尋 {len(index)} 段、下載 {len(dl)} 檔；版本 {version}）")
    print(f"開啟：open '{os.path.join(out, 'index.html')}'")


def publish_layout(prefix, out=OUT, pub=None):
    """S3 發佈版型：<prefix>.html 當入口，其餘照 site/ 放在 <prefix>/ 底下（同網域與其他前端共用桶，不佔根目錄檔名）。"""
    pub = pub or os.path.join(DOCS, "site-publish")
    if os.path.exists(pub):
        if not os.path.exists(os.path.join(pub, MARK)):
            sys.exit(f"{pub} 已存在且不是本腳本產的，不覆蓋")
        shutil.rmtree(pub)
    shutil.copytree(out, os.path.join(pub, prefix))
    os.remove(os.path.join(pub, prefix, MARK))
    open(os.path.join(pub, MARK), "w").write("build_site.py --publish 產物；整個資料夾每次重建，不要手改\n")
    for p in glob.glob(os.path.join(pub, prefix, "*.html")):   # 子頁回首頁一律指入口網址
        s = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(s.replace('href="index.html"', f'href="../{prefix}.html"'))
    entry = open(os.path.join(out, "index.html"), encoding="utf-8").read()
    # 入口頁在根目錄：相對連結補前綴；純錨點、外部網址、絕對路徑不動
    entry = re.sub(r'\b(href|src)="(?!#|[a-z]+:|/)([^"]+)"', rf'\1="{prefix}/\2"', entry)
    # 搜尋結果的 u 是相對於 <prefix>/ 的頁名，入口頁要補前綴（site.js 讀 SPEC_BASE）
    entry = entry.replace('<script src="', f'<script>window.SPEC_BASE="{prefix}/"</script>\n<script src="', 1)
    open(os.path.join(pub, prefix + ".html"), "w", encoding="utf-8").write(entry)
    print(f"publish：{pub}（入口 {prefix}.html＋{prefix}/）")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--publish", metavar="PREFIX", help="另產 S3 發佈版型到 site-publish/（例：documents → /documents.html＋/documents/）")
    a = ap.parse_args()
    if a.publish and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.publish):
        sys.exit("--publish 只能用小寫英數與連字號")
    main()
    if a.publish:
        publish_layout(a.publish)
