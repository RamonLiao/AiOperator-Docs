#!/usr/bin/env python3
"""把《項目開發規格》產成 API docs 風格的靜態網站（site/）。

用法：python3 build-spec/build_site.py
來源：項目開發規格-承包商版.md（參考手冊，每個 ## 一頁）＋ 項目開發規格-簡化版.md（架構總覽）＋ 入門/*.md（入門路線，每檔一頁）＋ schemas/
      ＋ kit zip（環境變數 KIT_ZIP，預設 ../Skills/web66-skill-kit.zip；版本須等於本 repo 的 KIT_VERSION）
產物：純靜態、全相對連結，file:// 直接開或丟任何靜態主機都能用；搜尋索引內嵌成 JS，不需要伺服器。
需要：pandoc。
"""
import glob, html, json, os, re, shutil, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
OUT = os.path.join(DOCS, "site")
MARK = ".generated-by-build_site"  # 只刪自己產的 site/，避免誤刪同名資料夾
MAIN, QUICK = "項目開發規格-承包商版", "項目開發規格-簡化版"
ONBOARD_DIR = os.path.join(DOCS, "入門")
ONBOARD_GROUPS = ("開始", "平台內項目", "外部服務接入")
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
  <a class="top-link" href="downloads.html">下載與 Schema</a>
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


def latest(pattern):
    def key(p):
        m = re.search(r"-v([\d.]+)\.zip$", p)
        return [int(x) for x in m.group(1).split(".")] if m else [0]
    fs = sorted(glob.glob(pattern), key=key)
    return fs[-1] if fs else None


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


KIT_VERSION_FILE = os.path.join(DOCS, "KIT_VERSION")
ACTIONS_SCHEMA_IN_KIT = "scripts/tests/kc2_appendix_b_actions.json"
ACTIONS_SCHEMA_NAME = "actions.schema.json"


def find_kit_zip():
    p = os.environ.get("KIT_ZIP") or os.path.join(os.path.dirname(DOCS), "Skills", "web66-skill-kit.zip")
    if not os.path.exists(p):
        sys.exit(f"找不到 kit zip：{p}（用環境變數 KIT_ZIP 指定）")
    return p


def pinned_kit_version():
    return open(KIT_VERSION_FILE, encoding="utf-8").read().strip()


def kit_version(zp):
    with zipfile.ZipFile(zp) as z:
        names = sorted((n for n in z.namelist() if n.rsplit("/", 1)[-1] == "VERSION"), key=len)
        if not names:
            sys.exit(f"{zp} 裡沒有 VERSION")
        return z.read(names[0]).decode().strip()


def main(out=OUT, kit_zip=None):
    if kit_zip is None:
        # 預設路徑：站上 kit 必須等於 KIT_VERSION（文件對照的版本）；kit 升版要同時改文件與 KIT_VERSION
        kit_zip = find_kit_zip()
        if kit_version(kit_zip) != pinned_kit_version():
            sys.exit(f"{kit_zip} 是 kit {kit_version(kit_zip)}，KIT_VERSION 是 {pinned_kit_version()}："
                     f"換成對應版本的 kit zip，或確認文件已跟上新版 kit 後再改 KIT_VERSION")
    if os.path.exists(out):
        if not os.path.exists(os.path.join(out, MARK)):
            sys.exit(f"{out} 已存在且不是本腳本產的，不覆蓋")
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "assets"))
    os.makedirs(os.path.join(out, "downloads"))
    open(os.path.join(out, MARK), "w").write("build_site.py 產物；整個資料夾每次重建，不要手改\n")

    main_md, cover = prep(open(os.path.join(DOCS, MAIN + ".md"), encoding="utf-8").read())
    quick_md, qcover = prep(open(os.path.join(DOCS, QUICK + ".md"), encoding="utf-8").read())
    meta = strip_tags(cover.get("meta", ""))
    mv = re.search(r"v[\d.]+", meta)
    version = mv.group(0) if mv else "—"
    if not re.fullmatch(r"v\d+\.\d+\.\d+", version):
        sys.exit(f"參考手冊封面版本「{version}」要寫成三段式 vX.Y.Z")
    site = SITE_NAME

    main_frag = renumber(md2html(main_md))
    quick_frag = renumber(md2html(quick_md), quick=True)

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
        # {{KIT_ZIP}}：快速上手的提示詞要寫出確切檔名，隨 kit 版本自動帶入
        frag = step_labels(md2html(ob["md"].replace("{{KIT_ZIP}}", f"web66-skill-kit-{kit_version(kit_zip)}.zip")))
        ob_pages.append((ob["slug"] + ".html", ob["title"],
                         f'<h1 class="title">{html.escape(ob["title"])}</h1><p class="lede">{html.escape(ob["summary"])}</p>'
                         f'{linker(wrap_tables(frag))}', ob["group"]))

    def cards_html(cards):
        return "".join(f'<a class="card" href="{u}"><span class="card-t">{html.escape(t)}</span><span class="card-d">{html.escape(d)}</span></a>' for u, t, d in cards)

    # 首頁：分流（平台內項目／外部服務接入），不放版本說明
    first = {g: next(ob for ob in onboard if ob["group"] == g) for g in ONBOARD_GROUPS}
    routes = [(first["平台內項目"]["slug"] + ".html", "我要做平台內項目",
               "程式跑在平台上，用 kit 在本機開發與檢查。" + first["平台內項目"]["summary"]),
              (first["外部服務接入"]["slug"] + ".html", "我已有自己的服務",
               "程式跑在自家主機，使用者從平台以 SSO 進入。" + first["外部服務接入"]["summary"])]
    more = [("quickstart.html", "架構總覽", "一頁看懂項目、平台、外部產品之間怎麼交換資料"),
            (pages[0][0], "參考手冊", "完整規則：十五章＋附錄，查細節用"),
            ("downloads.html", "下載", "kit、PDF／Word、JSON Schema 與範例"),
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
                  f'<h2 id="about">關於參考手冊</h2><p class="meta">{cover.get("title", "")}　{cover.get("meta", "")}</p>{linker(wrap_tables(about))}')
    # 舊版附錄 H（修訂對照）搬到修訂紀錄頁，接在版本說明之後
    appendix_h = md2html(open(os.path.join(DOCS, "修訂對照.md"), encoding="utf-8").read())
    changelog_body = (f'<h1 class="title">修訂紀錄</h1><p class="lede">參考手冊（{html.escape(strip_tags(cover.get("title", "")))}）各版本的變更，新的在上。</p>'
                      f'{linker(wrap_tables(notes))}'
                      f'{linker(wrap_tables(appendix_h))}')

    quick_body = (f'<h1 class="title">架構總覽</h1><p class="lede">{qcover.get("sub", "")}</p>'
                  f'<p class="meta">{qcover.get("meta", "")}</p>{linker(wrap_tables(quick_frag))}')

    # 下載與 Schema
    dl = []
    kit_name = f"web66-skill-kit-{kit_version(kit_zip)}.zip"
    shutil.copy2(kit_zip, os.path.join(out, "downloads", kit_name))
    dl.append(kit_name)
    for src in [os.path.join(DOCS, MAIN + ".pdf"), os.path.join(DOCS, MAIN + ".docx"),
                os.path.join(DOCS, QUICK + ".pdf"), latest(os.path.join(DOCS, MAIN + "-v*.zip"))]:
        if src and os.path.exists(src):
            shutil.copy2(src, os.path.join(out, "downloads", os.path.basename(src)))
            dl.append(os.path.basename(src))
    sch_md = []
    sch_root = os.path.join(DOCS, "schemas")
    for root, _, fs in sorted(os.walk(sch_root)):
        for n in sorted(fs):
            if not n.endswith(".json"):
                continue
            rel = os.path.relpath(os.path.join(root, n), sch_root)
            dst = os.path.join(out, "downloads", "schemas", rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(root, n), dst)
            body = open(os.path.join(root, n), encoding="utf-8").read().rstrip()
            sch_md.append(f"### {rel}\n\n[下載](downloads/schemas/{rel})\n\n```json\n{body}\n```\n")
    # actions 片段（附錄 B）以 kit 內的標準檔為唯一來源，不在文件手寫，避免漂移
    with zipfile.ZipFile(kit_zip) as z:
        src = next((n for n in z.namelist() if n.endswith("/" + ACTIONS_SCHEMA_IN_KIT)), None)
        if not src:
            sys.exit(f"kit zip 缺 {ACTIONS_SCHEMA_IN_KIT}（附錄 B 的下載檔來源）")
        body = json.dumps(json.loads(z.read(src).decode("utf-8")), ensure_ascii=False, indent=1)
    dst = os.path.join(out, "downloads", "schemas", ACTIONS_SCHEMA_NAME)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "w", encoding="utf-8").write(body + "\n")
    sch_md.append(f"### {ACTIONS_SCHEMA_NAME}\n\nresponse.json 的 `actions` 片段（附錄 B），由 kit 產出。[下載](downloads/schemas/{ACTIONS_SCHEMA_NAME})\n")
    size = lambda f: f"{os.path.getsize(os.path.join(out, 'downloads', f)) / 1048576:.1f} MB"
    dl_rows = "".join(f'<tr><td><a href="downloads/{html.escape(f)}" download>{html.escape(f)}</a></td><td>{size(f)}</td></tr>' for f in dl)
    sch_frag = md2html("\n".join(sch_md))
    sch_frag = re.sub(r'<h3 id="[^"]*">(.*?)</h3>', lambda m: f'<h3 id="schema-{re.sub(r"[^a-z0-9]+", "-", strip_tags(m.group(1)).lower()).strip("-")}">{m.group(1)}</h3>', sch_frag)
    dl_body = (f'<h1 class="title">下載與 Schema</h1><p class="lede">開發工具 kit 與規格文件；PDF／Word 與網站的參考手冊同源。</p>'
               f'<h2 id="files">檔案</h2><div class="table-wrap"><table><thead><tr><th>檔案</th><th>大小</th></tr></thead><tbody>{dl_rows}</tbody></table></div>'
               f'<h2 id="schemas">JSON Schema 與範例</h2>{sch_frag}')

    # 目錄分組
    groups = [("開始", [("index.html", "總覽")] + [(f, t) for f, t, _, g in ob_pages if g == "開始"] +
               [("quickstart.html", "架構總覽"), ("changelog.html", "修訂紀錄")]),
              ("平台內項目", [(f, t) for f, t, _, g in ob_pages if g == "平台內項目"]),
              ("外部服務接入", [(f, t) for f, t, _, g in ob_pages if g == "外部服務接入"] +
               [("ch15.html", "外部託管規則（第十五章）"), ("appendix-g.html", "SSO 與用量回報 API（附錄 G）")]),
              ("參考手冊", [(f, nav_label(t)) for f, t, _, g in pages if g == "參考手冊"]),
              ("附錄", [(f, nav_label(t)) for f, t, _, g in pages if g == "附錄"]),
              ("資源", [("downloads.html", "下載與 Schema")])]
    order = [("index.html", "總覽", index_body, "開始")] + ob_pages + \
            [("quickstart.html", "架構總覽", quick_body, "開始"), ("changelog.html", "修訂紀錄", changelog_body, "開始")] + \
            [(f, t, None, g) for f, t, _, g in pages] + [("downloads.html", "下載與 Schema", dl_body, "資源")]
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

    print(f"site：{out}（{len(order)} 頁、搜尋 {len(index)} 段、下載 {len(dl)} 檔；版本 {version}；kit {kit_name}）")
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
