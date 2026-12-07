"""documents 站（kit 退場後）：分流首頁、修訂紀錄、入門頁、下載頁、kit 內容已移除、無死連結、附錄 G 內容與錨點不變。"""
import glob, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_site  # noqa: E402

REF_HASH = os.path.join(HERE, "testdata", "ref-hash.json")
ANCHORS = os.path.join(HERE, "testdata", "stable-anchors.json")
# 內部名稱清單不進公開 repo：放在不追蹤的本機檔，一行一個，# 開頭為註解
INTERNAL_NAMES = os.path.join(HERE, "testdata", "internal-names.local.txt")


def article(s):
    """參考手冊頁只比內文：crumb 之後、pager 之前（導覽分組名、上一章／下一章會變）。"""
    m = re.search(r'<div class="crumb">.*?</div>\n(.*)<div class="pager">', s, flags=re.S)
    return m.group(1)


def ref_hashes(site):
    """只守附錄 G（同事 API 文件的鏡像，內容不可改）；其餘章節已改寫或移除。"""
    out = {}
    for p in [os.path.join(site, "appendix-g.html")]:
        # pandoc 的程式碼區塊 id（cb12、cb12-3）是全文流水號：前面章節一移除就會位移，不是內容，雜湊前先抹平
        body = re.sub(r"cb\d+(-\d+)?", "cbN", article(open(p, encoding="utf-8").read()))
        out[os.path.basename(p)] = hashlib.sha256(body.encode()).hexdigest()
    return out


def strip(s):
    """去標籤取純文字（含 <head> 的 title／script 一併拿掉，只看內文與導覽）。"""
    s = re.sub(r"<(script|style|head)\b.*?</\1>", "", s, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def dead_links(root):
    bad = []
    pages = {}
    for p in glob.glob(os.path.join(root, "**", "*.html"), recursive=True):
        pages[os.path.abspath(p)] = open(p, encoding="utf-8").read()
    for p, s in pages.items():
        for href in re.findall(r'\bhref="([^"]+)"', s):
            if re.match(r"[a-z]+:|//", href) or href.startswith("#") and len(href) == 1:
                continue
            path, _, frag = href.partition("#")
            path = path.split("?", 1)[0]
            tgt = os.path.normpath(os.path.join(os.path.dirname(p), html.unescape(path))) if path else p
            if not os.path.exists(tgt):
                bad.append(f"{os.path.relpath(p, root)} → {href}")
            elif frag and tgt.endswith(".html") and f'id="{frag}"' not in pages.get(tgt, ""):
                bad.append(f"{os.path.relpath(p, root)} → {href}（錨點不存在）")
    return bad


class BuildSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.site = os.path.join(cls.tmp.name, "site")
        cls.pub = os.path.join(cls.tmp.name, "site-publish")
        build_site.main(out=cls.site)
        build_site.publish_layout("documents", out=cls.site, pub=cls.pub)
        cls.read = lambda self, f: open(os.path.join(self.site, f), encoding="utf-8").read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_index_routes(self):
        s = self.read("index.html")
        self.assertIn('href="platform-flow.html"', s)
        self.assertIn('href="external-flow.html"', s)
        self.assertNotIn("v1.5.1 更正", s)

    def test_changelog_has_history(self):
        s = self.read("changelog.html")
        self.assertIn("v1.8（驗收工具 kit 1.33.0）", s)
        self.assertIn("v1.5.1 更正", s)
        self.assertIn("v1.9", s)

    def test_changelog_has_appendix_h(self):
        """舊附錄 H（修訂對照）搬到修訂紀錄頁：頁內要有 H.1 與原第一列，不再有獨立附錄頁，主文不留「附錄 H」。"""
        s = self.read("changelog.html")
        self.assertIn("H.1 v1.8", s)
        self.assertIn("user_inputs[].upload", s)
        self.assertFalse(os.path.exists(os.path.join(self.site, "appendix-h.html")))
        main_md = open(os.path.join(DOCS, build_site.MAIN + ".md"), encoding="utf-8").read()
        self.assertNotIn("附錄 H", main_md)

    def test_nav_groups_order(self):
        groups = re.findall(r'<div class="nav-grp">(.*?)</div>', self.read("index.html"))
        self.assertEqual(groups, ["開始", "部署在平台", "部署在外部", "參考", "資源"])

    def test_step_labels(self):
        """入門頁標題不帶「1 」「① 」前綴（使用者：數字＋空格＋標題不專業）；改成標題上方的「步驟 N」小標籤，錨點不變。"""
        s = article(self.read("start.html"))
        self.assertEqual(re.findall(r"<h2[^>]*>\s*[0-9①-⑨]\s", s), [])
        self.assertIn('<p class="step-label">開始前</p>', s)
        self.assertIn('<p class="step-label">步驟 1</p>', s)
        pk = article(self.read("package-and-scan.html"))
        self.assertIn('<p class="step-label">步驟 1</p>', pk)

    def test_assets_cache_bust(self):
        """CSS／JS 網址帶版本參數：發新版後讀者不會吃到舊快取的排版（2026-12-02 步驟標籤實測吃到舊 CSS）。"""
        s = self.read("start.html")
        self.assertRegex(s, r'href="assets/site\.css\?v=v\d+\.\d+\.\d+"')
        self.assertRegex(s, r'src="assets/site\.js\?v=v\d+\.\d+\.\d+"')

    def test_version_three_part(self):
        """站上版本一律三段式 vX.Y.Z（使用者 2026-12-02 要求）。"""
        self.assertRegex(self.read("index.html"), r'class="ver"[^>]*>v\d+\.\d+\.\d+<')

    def test_nav_external_group(self):
        """外部廠商要的東西集中在「部署在外部」群組：SOP、第十五章規則、附錄 G 的 API，不用跳到附錄區找。"""
        s = self.read("index.html")
        grp = re.search(r'<div class="nav-grp">部署在外部</div>(.*?)<div class="nav-grp">', s, flags=re.S).group(1)
        self.assertEqual(re.findall(r'href="([^"]+)"', grp), ["external-flow.html", "ch15.html", "appendix-g.html"])

    def test_index_start_card_first(self):
        """帶著點子的人先看到「從這裡開始」：入口卡要排在分流卡（platform-flow）之前。"""
        s = article(self.read("index.html"))  # 只看內文：側欄導覽本來就有這些連結，會讓測試空轉
        self.assertIn('href="start.html"', s)
        self.assertLess(s.index('href="start.html"'), s.index('href="platform-flow.html"'))

    def test_nav_start_group(self):
        s = self.read("index.html")
        grp = re.search(r'<div class="nav-grp">開始</div>(.*?)<div class="nav-grp">', s, flags=re.S).group(1)
        self.assertEqual(re.findall(r'href="([^"]+)"', grp),
                         ["index.html", "start.html", "quickstart-ai.html", "capabilities-and-domains.html", "status.html", "changelog.html"])

    def test_start_page_route(self):
        """主線頁（部署在平台）：依序導向做出第一個服務項目 → 封包與掃描 → 上架流程、保留外部路線出口、不叫人讀 AGENTS.md。"""
        s = article(self.read("start.html"))
        at = 0  # 依序出現（子序列）
        for p in ("first-item", "package-and-scan", "platform-flow"):
            i = s.find(f'href="{p}.html"', at)
            self.assertGreaterEqual(i, 0, p)
            at = i
        self.assertIn('href="external-flow.html"', s)
        self.assertNotIn("AGENTS.md", s)

    def test_onboarding_pages_exist(self):
        for md in glob.glob(os.path.join(DOCS, "入門", "*.md")):
            slug = re.search(r"^slug:\s*(\S+)", open(md, encoding="utf-8").read(), flags=re.M).group(1)
            self.assertTrue(os.path.exists(os.path.join(self.site, slug + ".html")), slug)

    def test_no_dead_links(self):
        self.assertEqual(dead_links(self.site), [])

    def test_publish_no_dead_links(self):
        self.assertEqual(dead_links(self.pub), [])

    def test_search_has_onboarding(self):
        idx = open(os.path.join(self.site, "assets", "search-index.js"), encoding="utf-8").read()
        self.assertIn("上架流程（部署在平台）", idx)
        self.assertIn("上架流程（部署在外部）", idx)

    def test_reference_unchanged(self):
        """附錄 G 內文不得變動（只守這一頁；改動附錄 G 要有意識地重算 ref-hash.json）。"""
        want = json.load(open(REF_HASH, encoding="utf-8"))
        self.assertEqual(ref_hashes(self.site), want)

    def test_kit_pages_removed(self):
        """kit 退場：被移除的章節、附錄、架構總覽頁與 kit／schema 下載都不能再出現在站上。"""
        gone = [f"ch{n}.html" for n in range(2, 15)] + [f"appendix-{c}.html" for c in "abcef"] + \
               ["quickstart.html", "kit-vs-package.html", "internal-flow.html"]
        self.assertEqual([f for f in gone if os.path.exists(os.path.join(self.site, f))], [])
        dl = os.listdir(os.path.join(self.site, "downloads"))
        self.assertEqual([f for f in dl if f.endswith(".json") or (f.endswith(".zip") and f != "daily_note-1.0.0.zip")], [])

    def test_example_zip_in_downloads(self):
        """範例項目要能從下載頁取得；其他 zip（kit 等）不得出現。"""
        dl = os.listdir(os.path.join(self.site, "downloads"))
        self.assertEqual([f for f in dl if f.endswith(".zip")], ["daily_note-1.0.0.zip"])
        s = self.read("downloads.html")
        self.assertIn('href="downloads/daily_note-1.0.0.zip"', s)
        self.assertIn("規格文件的離線版（PDF／Word）與範例項目，與網站內容同源。", strip(s))

    def test_example_zip_structure(self):
        """封包結構是開發者照抄的樣板：必備檔、manifest／ops／router 三者一致（spec §5、§7）。"""
        import zipfile
        zf = zipfile.ZipFile(os.path.join(self.site, "downloads", "daily_note-1.0.0.zip"))
        self.addCleanup(zf.close)
        names = zf.namelist()
        # Hub 要求必要檔在 zip 根目錄，不能多包一層資料夾
        self.assertEqual(names.count("manifest.yaml"), 1, names)
        self.assertFalse([n for n in names if n.startswith("daily_note-1.0.0/")], names)
        rel = [n for n in names if not n.endswith("/")]
        for need in ["manifest.yaml", "SKILL.md", "ops.yaml", "env.example", "schemas/request.json",
                     "schemas/response.json", "backend/router.py", "backend/requirements.txt",
                     "frontend/Page.tsx", "frontend/api.ts", "frontend/package.json",
                     "frontend/package-lock.json", "docs/使用者說明.md"]:
            self.assertIn(need, rel)
        self.assertTrue([r for r in rel if r.startswith("tests/")])
        self.assertTrue([r for r in rel if r.startswith("docs/screenshots/")])
        text = lambda f: zf.read(f).decode("utf-8")
        name = re.search(r"^name:\s*(\S+)", text("manifest.yaml"), flags=re.M).group(1)
        self.assertRegex(name, r"^[a-z][a-z0-9_]{2,63}$")
        ops = text("ops.yaml")
        self.assertEqual(re.search(r"^prefix:\s*(\S+)", ops, flags=re.M).group(1), "/v1/vendor/" + name)
        eps = re.findall(r"\{([^}]*)\}", ops)
        parsed = []
        for e in eps:
            d = {k: v.strip() for k, v in re.findall(r"(\w+):\s*([^,]+)", e)}
            parsed.append(d)
        self.assertTrue(parsed)
        want = {(d["method"].upper(), d["path"]) for d in parsed}
        got = set()
        for r in rel:
            if r.startswith("backend/") and r.endswith(".py"):
                for m, p in re.findall(r'@router\.(\w+)\("([^"]*)"', text(r)):
                    got.add((m.upper(), p))
        self.assertEqual(got, want)
        for d in parsed:
            self.assertIn(d["kind"], ("read", "write", "paid"))
            if d["kind"] == "paid":
                self.assertIn("est_usd", d)

    def test_example_zip_excludes_junk(self):
        """zip 是公開下載檔：垃圾、機密、symlink 一律不得打進去；env.example 要留；輸出須可重現。"""
        import zipfile
        src = os.path.join(build_site.EXAMPLE_DIR, "daily_note")
        with tempfile.TemporaryDirectory() as t:
            cp = os.path.join(t, "daily_note")
            shutil.copytree(src, cp, symlinks=True)
            for f in ["node_modules/x.js", "backend/__pycache__/a.pyc", ".env", "dist/a.js", ".pytest_cache/v",
                      "frontend/node_modules/y.js", "key.pem", ".DS_Store", "data/d.json", ".venv/z", "backend/b.pyc",
                      "backend/.env/sub/x", "x.pem/y", "backend/.DS_Store/z", "docs/dist", "docs/data", "docs/node_modules",
                      ".env.local"]:
                os.makedirs(os.path.dirname(os.path.join(cp, f)), exist_ok=True)
                with open(os.path.join(cp, f), "w") as fh:
                    fh.write("x")
            outside = os.path.join(t, "outside")
            os.makedirs(outside)
            with open(os.path.join(outside, "secret.txt"), "w") as fh:
                fh.write("secret")
            os.symlink(os.path.join(outside, "secret.txt"), os.path.join(cp, "link.txt"))
            os.symlink(outside, os.path.join(cp, "linkdir"))
            outs = []
            for i in (1, 2):
                o = os.path.join(t, f"out{i}")
                os.makedirs(o)
                fn = build_site.pack_example(cp, o)
                self.assertEqual(fn, "daily_note-1.0.0.zip")
                outs.append(os.path.join(o, fn))
                if i == 1:
                    time.sleep(1.1)
                    os.utime(os.path.join(cp, "SKILL.md"), None)
            with zipfile.ZipFile(outs[0]) as z0:
                names = z0.namelist()
            joined = "\n".join(names)
            for bad in ["node_modules", "__pycache__", ".pyc", ".env.local", "/.env", ".pem", ".DS_Store",
                        "dist/", ".pytest_cache", "/data/", ".venv", "link.txt", "linkdir", "secret"]:
                self.assertNotIn(bad, joined)
            # 排除規則目錄名、檔名兩層都要擋：逐一檢查路徑每一段
            for n in names:
                for part in n.split("/"):
                    self.assertNotIn(part, build_site.ZIP_SKIP_DIRS, n)
                    self.assertFalse(part == ".DS_Store" or part.startswith(".env") or part.endswith((".pem", ".pyc")), n)
            self.assertIn("env.example", names)
            self.assertIn("manifest.yaml", names)
            self.assertEqual(names, sorted(names))
            h = []
            for o in outs:
                with open(o, "rb") as fh:
                    h.append(hashlib.sha256(fh.read()).hexdigest())
            self.assertEqual(h[0], h[1])

    def test_no_kit_terms(self):
        """保留頁不再帶 kit 模型的詞；kit 只允許出現在「不再受理新項目」那一句（修訂紀錄除外）。"""
        banned = ["tool.yaml", "_in/", "交件須知", "證書", "run_kit", "connectors.json", "專屬頁", "外部託管", "外部服務接入"]
        gate = re.compile(r"(?<![A-Za-z0-9.])G[1-5](?![0-9.])")

        def bad_terms(text):
            hits = [w for w in banned if w in text] + gate.findall(text)
            for sent in text.split("。"):
                if re.search(r"[Kk]it", sent) and "不再受理新項目" not in sent:
                    hits.append("kit：" + sent[:40])
            return hits
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            name = os.path.basename(p)
            if name == "changelog.html":
                continue
            text = strip(open(p, encoding="utf-8").read())
            self.assertEqual(bad_terms(text), [], name)
        idx = open(os.path.join(self.site, "assets", "search-index.js"), encoding="utf-8").read()
        data = json.loads(idx[idx.index("=") + 1:].rstrip().rstrip(";"))
        for seg in data:
            if seg["u"].startswith("changelog.html"):
                continue
            self.assertEqual(bad_terms(seg["t"] + "。" + seg["x"]), [], seg["u"])

    def test_build_without_kit_zip(self):
        """建站不依賴 kit zip：KIT_ZIP 指向不存在的路徑也要建得出來（以子進程跑，確保走真實入口）。"""
        out = os.path.join(self.tmp.name, "site-nokit")
        code = f"import sys; sys.path.insert(0, {HERE!r}); import build_site; build_site.main(out={out!r})"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           timeout=180, env={**os.environ, "KIT_ZIP": os.path.join(self.tmp.name, "no-such.zip")})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(out, "index.html")))

    def test_interface_facts(self):
        t = strip(self.read("platform-interface.html"))
        for w in ["X-Aip-Mid", "X-Aip-Staffid", "X-Aip-Request-Id", "X-Aip-Callback-Token", "X-Aip-Conn-google",
                  "X-Aip-Conn-line", "AIP_CALLBACK_URL", "AIP_ITEM", "64KB", "1000 筆", "5 分鐘",
                  "bad_key", "bad_json", "invalid_token", "too_many_keys", "value_too_large",
                  "gsheets", "gdrive", "gmail", "gcal", "line", "network.allow", "/healthz", "Python 3.13",
                  "256MB", "React 19", "只有 paid", "準備中"]:
            self.assertIn(w, t, w)
        # 只允許 spec §5 的標頭與變數
        self.assertEqual(set(re.findall(r"X-Aip-[A-Za-z-]+", t)) - {"X-Aip-Mid", "X-Aip-Staffid", "X-Aip-Request-Id",
                         "X-Aip-Callback-Token", "X-Aip-Conn-google", "X-Aip-Conn-line"}, set())
        self.assertEqual(set(re.findall(r"\bAIP_[A-Z_]+", t)) - {"AIP_CALLBACK_URL", "AIP_ITEM"}, set())
        # Review Focus 2、3、5 的三句話（用關鍵片語斷言）
        for w in ["須宣告為 paid", "只在處理該次請求時", "不會送到你的後端"]:
            self.assertIn(w, t, w)

    def test_interface_prepared_callout_first(self):
        s = article(self.read("platform-interface.html"))
        self.assertLess(s.index("<blockquote>"), s.index("<h2"))   # 總提示框在第一個小節之前

    def test_fields_page_facts(self):
        t = strip(self.read("package-fields.html"))
        for w in ["^[a-z][a-z0-9_]{2,63}$", "40 字", "50 字", "64KB", "/v1/vendor/", "read", "write", "paid",
                  "est_usd", "google_scopes", "shell", "network.allow", "選填", "package-lock.json", "--only-binary"]:
            self.assertIn(w, t, w)

    def test_fields_cover_example(self):
        """範例 manifest.yaml／ops.yaml 用到的每個鍵都以行內 code 列在欄位表；欄位表標「必填：是」的欄位，範例檔都有。"""
        ex = os.path.join(DOCS, "範例", "daily_note")
        man = open(os.path.join(ex, "manifest.yaml"), encoding="utf-8").read()
        ops = open(os.path.join(ex, "ops.yaml"), encoding="utf-8").read()
        man_keys = set(re.findall(r"^([A-Za-z_]\w*):", man, flags=re.M))
        if re.search(r"^network:\s*\n\s+allow:", man, flags=re.M):
            man_keys.discard("network")  # 巢狀鍵以 network.allow 為欄位名
            man_keys.add("network.allow")
        ops_keys = set(re.findall(r"^([A-Za-z_]\w*):", ops, flags=re.M))
        ep_keys = set()
        for e in re.findall(r"\{([^}]*)\}", ops):
            ep_keys |= {k for k, _ in re.findall(r"(\w+):\s*([^,]+)", e)}
        ops_keys |= {"endpoints[]." + k for k in ep_keys}
        s = self.read("package-fields.html")
        # 欄位表：表頭為 欄位｜型別｜必填｜規則｜範例；「必填」欄只能是「是」或「否」
        required = []
        listed = set()  # 只收欄位表第一欄的行內 code；散文或其他列提到同名 code 不算「列出」
        n_rows = 0
        for tbl in re.findall(r"<table>.*?</table>", s, flags=re.S):
            heads = [strip(h).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", tbl, flags=re.S)]
            if heads[:3] != ["欄位", "型別", "必填"]:
                continue
            for row in re.findall(r"<tr>(.*?)</tr>", tbl, flags=re.S):
                cells = [strip(c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S)]
                if not cells:
                    continue
                n_rows += 1
                first = re.search(r"<td[^>]*>(.*?)</td>", row, flags=re.S).group(1)
                listed |= {html.unescape(c) for c in re.findall(r"<code>(.*?)</code>", first, flags=re.S)}
                self.assertIn(cells[2], ("是", "否"), cells[0])
                if cells[2] == "是":
                    required.append(cells[0])
        self.assertGreaterEqual(n_rows, 17)
        for k in sorted(man_keys | ops_keys):
            self.assertIn(k, listed, k)
        self.assertTrue(required)
        for f in required:
            self.assertIn(f, man_keys | ops_keys, f)

    def test_no_internal_names(self):
        if not os.path.exists(INTERNAL_NAMES):
            if os.environ.get("DOCS_SKIP_INTERNAL_NAMES") == "1":
                self.skipTest("DOCS_SKIP_INTERNAL_NAMES=1：略過內部名稱檢查")
            self.fail("缺少本機清單 testdata/internal-names.local.txt（不進 repo，向維護者索取）；"
                      "確定要略過這項檢查，設 DOCS_SKIP_INTERNAL_NAMES=1")
        with open(INTERNAL_NAMES, encoding="utf-8-sig") as f:
            lines = [w.strip() for w in f]
        banned = [w for w in lines if w and not w.startswith("#")]
        self.assertTrue(banned)
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            text = strip(open(p, encoding="utf-8").read())
            self.assertEqual([w for w in banned if w in text], [], os.path.basename(p))

    def test_stable_anchors(self):
        """外部廠商手上有第十五章／附錄 G 的錨點引用：改動前的 id 一個都不能少（多出來可以）。"""
        want = json.load(open(ANCHORS, encoding="utf-8"))
        for f, ids in want.items():
            got = re.findall(r'\bid="([^"]*)"', self.read(f))
            # cbN 是 pandoc 程式碼區塊的流水號（章節移除後必然位移），不是可引用的錨點，不列入
            self.assertEqual([i for i in ids if i not in got and not re.fullmatch(r"cb\d+(-\d+)?", i)], [], f)

    def test_platform_group_order(self):
        s = self.read("index.html")
        grp = re.search(r'<div class="nav-grp">部署在平台</div>(.*?)<div class="nav-grp">', s, flags=re.S).group(1)
        self.assertEqual(re.findall(r'href="([^"]+)"', grp),
                         ["platform-flow.html", "first-item.html", "platform-interface.html", "page-ui.html",
                          "package-and-scan.html", "package-fields.html"])

    def test_phase2_stale_terms_gone(self):
        banned = ["底線換連字號", "/v1/hsr-trip-prep", "專屬的分支", "合併到主線", "不用宣告"]
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            if os.path.basename(p) == "changelog.html":
                continue
            text = strip(open(p, encoding="utf-8").read())
            self.assertEqual([w for w in banned if w in text], [], os.path.basename(p))

    def test_status_has_line_conn(self):
        t = strip(self.read("status.html"))
        self.assertIn("conn: line", t)
        self.assertIn("使用者自備的其他服務金鑰", t)


if __name__ == "__main__":
    unittest.main()
