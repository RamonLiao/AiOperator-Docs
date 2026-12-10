#!/usr/bin/env python3
"""重產《項目開發規格（承包商版）》的 docx、pdf 與寄件 zip。

用法：python3 build-spec/build.py [--version v1.0]
來源：項目開發規格-承包商版.md（唯一原稿；docx／pdf 都由它產生，不要手改產物）
需要：pandoc、Chrome（優先用 Playwright 的 chrome-headless-shell，桌面版 Chrome 在背景常卡住）
"""
import argparse, glob, html, os, re, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
NAME = "項目開發規格-承包商版"
# 2026-12-06 kit 退場：簡化版已搬到 舊版kit/，只剩承包商版
NAMES = [NAME]


def run(argv):
    # stdin=DEVNULL＋timeout：見專案 CLAUDE.md「驅動腳本呼叫子進程」
    r = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180)
    if r.returncode != 0:
        sys.exit(f"失敗：{argv[0]}\n{r.stderr}")
    return r


def find_chrome():
    shells = sorted(glob.glob(os.path.expanduser(
        "~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell")))
    if shells:
        return [shells[-1]]
    desktop = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if os.path.exists(desktop):
        return [desktop, "--headless=new"]
    sys.exit("找不到 Chrome：請先 `npx playwright install chromium-headless-shell`")


def strip_changelog(s):
    """拿掉前言（第一個 ## 之前）的 blockquote＝各版說明。修訂紀錄只放網站〈修訂紀錄〉頁，
    不進可下載的 PDF／Word（build_site.py 同樣把前言 blockquote 當版本說明搬到修訂紀錄頁）。"""
    i = s.find("\n## ")
    head, body = (s, "") if i < 0 else (s[:i + 1], s[i + 1:])
    head = "\n".join(l for l in head.split("\n") if not l.startswith(">"))
    return re.sub(r"\n{3,}", "\n\n", head) + body


def md_for_docx(s):
    """Word 不吃 HTML：封面轉標題，流程圖轉「負責／流程」表格。"""
    s = re.sub(r"^---\ntitle:.*?\n---\n", "", s, flags=re.S)
    cover = re.search(r'<div class="cover">(.*?)</div>\n', s, flags=re.S)
    if cover:
        h1 = re.search(r"<h1>(.*?)</h1>", cover.group(1)).group(1)
        sub = re.search(r'class="sub">(.*?)</p>', cover.group(1)).group(1)
        meta = re.search(r'class="meta">(.*?)</p>', cover.group(1)).group(1)
        s = s.replace(cover.group(0), f"# {h1}\n\n**{sub}**\n\n{meta}\n")

    def inline(t):
        t = re.sub(r"</?b>", "**", t)
        t = re.sub(r"</?code>", "`", t)
        t = re.sub(r"</?u>", "", t).replace("<br>", "；")
        return html.unescape(t).replace("|", "\\|")

    def fig(m):
        body = m.group(0)
        legend = dict(re.findall(r'<span class="chip (\w+)">(.*?)</span>', body))
        rows = [f"| {legend.get(c, '')} | {inline(t)} |"
                for c, t in re.findall(r'<div class="step (\w+)[^"]*">(.*?)</div>', body)]
        return "| 負責 | 流程（由上而下） |\n|---|---|\n" + "\n".join(rows) + "\n"

    s = re.sub(r'<div class="figure">.*?\n</div>\n</div>\n', fig, s, flags=re.S)
    s = re.sub(r'<div class="(keep|note)">\n|</div>\n', "", s)
    if "<div" in s:
        sys.exit("docx 前處理後仍有 <div>，請在 md_for_docx 補規則")
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1.0", help="寄件 zip 檔名用的版本號")
    a = ap.parse_args()
    outs = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, name in enumerate(NAMES):
            srcp = os.path.join(DOCS, name + ".md")
            src = strip_changelog(open(srcp, encoding="utf-8").read())
            docx = os.path.join(DOCS, name + ".docx")
            pdf = os.path.join(DOCS, name + ".pdf")
            md = os.path.join(tmp, f"docx{i}.md")
            open(md, "w", encoding="utf-8").write(md_for_docx(src))
            run(["pandoc", md, "-f", "markdown", "-t", "docx",
                 "--reference-doc", os.path.join(HERE, "reference.docx"), "-o", docx])
            page = os.path.join(tmp, f"spec{i}.html")
            html_md = os.path.join(tmp, f"html{i}.md")
            open(html_md, "w", encoding="utf-8").write(src)
            run(["pandoc", html_md, "-f", "markdown", "-t", "html5", "-s", "--embed-resources",
                 "--resource-path", DOCS, "--css", os.path.join(HERE, "spec.css"),
                 "--metadata", "lang=zh-Hant", "-o", page])
            run(find_chrome() + ["--disable-gpu", "--no-pdf-header-footer",
                                 f"--print-to-pdf={pdf}", "file://" + page])
            outs.append((docx, pdf))
    z = os.path.join(DOCS, f"{NAME}-{a.version}.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for docx, pdf in outs:
            f.write(pdf, os.path.basename(pdf))
            f.write(docx, os.path.basename(docx))
        for root, _, fs in os.walk(os.path.join(DOCS, "schemas")):
            for n in sorted(fs):
                if n != ".DS_Store":
                    p = os.path.join(root, n)
                    f.write(p, os.path.relpath(p, DOCS))
    for docx, pdf in outs:
        pages = run(["pdfinfo", pdf]).stdout
        print(f"docx：{docx}\npdf：{pdf}（{re.search(r'Pages:\s+(\d+)', pages).group(1)} 頁）")
    print(f"zip：{z}")


if __name__ == "__main__":
    main()
