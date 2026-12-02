"""documents 站入門層（v1.9）：分流首頁、修訂紀錄、入門頁、kit 下載、無死連結、參考手冊內容不變。"""
import glob, hashlib, html, json, os, re, sys, tempfile, unittest, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_site  # noqa: E402

REF_HASH = os.path.join(HERE, "testdata", "ref-hash.json")


def article(s):
    """參考手冊頁只比內文：crumb 之後、pager 之前（導覽分組名、上一章／下一章會變）。"""
    m = re.search(r'<div class="crumb">.*?</div>\n(.*)<div class="pager">', s, flags=re.S)
    return m.group(1)


def ref_hashes(site):
    out = {}
    for p in sorted(glob.glob(os.path.join(site, "ch[0-9]*.html")) + glob.glob(os.path.join(site, "appendix-*.html"))):
        out[os.path.basename(p)] = hashlib.sha256(article(open(p, encoding="utf-8").read()).encode()).hexdigest()
    return out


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
        cls.kit = os.path.join(cls.tmp.name, "web66-skill-kit.zip")
        with zipfile.ZipFile(cls.kit, "w") as z:
            z.writestr("web66-skill-kit/VERSION", "9.9.9\n")
            z.writestr("web66-skill-kit/README.md", "x")
            z.writestr("web66-skill-kit/scripts/tests/kc2_appendix_b_actions.json",
                       '{"type": "array", "items": {"properties": {"payload": {"properties": {"sheet_name": {}}}}}}')
        cls.site = os.path.join(cls.tmp.name, "site")
        cls.pub = os.path.join(cls.tmp.name, "site-publish")
        build_site.main(out=cls.site, kit_zip=cls.kit)
        build_site.publish_layout("documents", out=cls.site, pub=cls.pub)
        cls.read = lambda self, f: open(os.path.join(self.site, f), encoding="utf-8").read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_index_routes(self):
        s = self.read("index.html")
        self.assertIn('href="internal-flow.html"', s)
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
        self.assertEqual(groups, ["開始", "平台內項目", "外部服務接入", "參考手冊", "附錄", "資源"])

    def test_step_labels(self):
        """入門頁標題不帶「1 」「① 」前綴（使用者：數字＋空格＋標題不專業）；改成標題上方的「步驟 N」小標籤，錨點不變。"""
        s = article(self.read("start.html"))
        self.assertEqual(re.findall(r"<h2[^>]*>\s*[0-9①-⑨]\s", s), [])
        self.assertIn('<p class="step-label">開始前</p>', s)
        self.assertIn('<p class="step-label">步驟 1</p>', s)
        ev = article(self.read("evidence-and-cert.html"))
        self.assertIn('<p class="step-label">步驟 1</p>', ev)  # ① 也轉成步驟標籤

    def test_quickstart_prompt_has_kit_name(self):
        """快速上手的提示詞要帶確切的 kit 檔名（隨版本），不能留下 {{KIT_ZIP}} 佔位字。"""
        s = self.read("quickstart-ai.html")
        self.assertNotIn("{{KIT_ZIP}}", s)
        self.assertIn("web66-skill-kit-9.9.9.zip", s)
        self.assertIn("額度", s)  # 第二段（G3–G5）的額度警語

    def test_assets_cache_bust(self):
        """CSS／JS 網址帶版本參數：發新版後讀者不會吃到舊快取的排版（2026-12-02 步驟標籤實測吃到舊 CSS）。"""
        s = self.read("start.html")
        self.assertRegex(s, r'href="assets/site\.css\?v=v\d+\.\d+\.\d+"')
        self.assertRegex(s, r'src="assets/site\.js\?v=v\d+\.\d+\.\d+"')

    def test_version_three_part(self):
        """站上版本一律三段式 vX.Y.Z（使用者 2026-12-02 要求）。"""
        self.assertRegex(self.read("index.html"), r'class="ver"[^>]*>v\d+\.\d+\.\d+<')

    def test_nav_external_group(self):
        """外部廠商要的東西集中在「外部服務接入」群組：SOP、第十五章規則、附錄 G 的 API，不用跳到附錄區找。"""
        s = self.read("index.html")
        grp = re.search(r'<div class="nav-grp">外部服務接入</div>(.*?)<div class="nav-grp">', s, flags=re.S).group(1)
        self.assertEqual(re.findall(r'href="([^"]+)"', grp), ["external-flow.html", "ch15.html", "appendix-g.html"])

    def test_index_start_card_first(self):
        """帶著點子的人先看到「從這裡開始」：入口卡要排在分流卡（internal-flow）之前。"""
        s = article(self.read("index.html"))  # 只看內文：側欄導覽本來就有這些連結，會讓測試空轉
        self.assertIn('href="start.html"', s)
        self.assertLess(s.index('href="start.html"'), s.index('href="internal-flow.html"'))

    def test_nav_start_group(self):
        s = self.read("index.html")
        grp = re.search(r'<div class="nav-grp">開始</div>(.*?)<div class="nav-grp">', s, flags=re.S).group(1)
        self.assertEqual(re.findall(r'href="([^"]+)"', grp),
                         ["index.html", "start.html", "quickstart-ai.html", "capabilities-and-domains.html", "status.html", "quickstart.html", "changelog.html"])

    def test_start_page_route(self):
        """主線頁：依序導向三頁、保留外部路線出口、A/B 判準原句不得走樣、不叫人讀 AGENTS.md。"""
        s = article(self.read("start.html"))
        at = 0  # 依序出現（子序列）：後面的步驟頁要在前一頁之後才算；步驟 2 提早連 internal-flow 不算亂序
        for p in ("first-item", "evidence-and-cert", "internal-flow"):
            i = s.find(f'href="{p}.html"', at)
            self.assertGreaterEqual(i, 0, p)
            at = i
        self.assertIn('href="external-flow.html"', s)
        self.assertIn("同一份輸入，兩個人算出來必須是同一個數字", s)
        self.assertNotIn("AGENTS.md", s)

    def test_onboarding_pages_exist(self):
        for md in glob.glob(os.path.join(DOCS, "入門", "*.md")):
            slug = re.search(r"^slug:\s*(\S+)", open(md, encoding="utf-8").read(), flags=re.M).group(1)
            self.assertTrue(os.path.exists(os.path.join(self.site, slug + ".html")), slug)

    def test_kit_zip_download(self):
        self.assertTrue(os.path.exists(os.path.join(self.site, "downloads", "web66-skill-kit-9.9.9.zip")))
        self.assertIn('href="downloads/web66-skill-kit-9.9.9.zip"', self.read("downloads.html"))

    def test_no_dead_links(self):
        self.assertEqual(dead_links(self.site), [])

    def test_publish_no_dead_links(self):
        self.assertEqual(dead_links(self.pub), [])

    def test_search_has_onboarding(self):
        idx = open(os.path.join(self.site, "assets", "search-index.js"), encoding="utf-8").read()
        self.assertIn("內部項目上架流程", idx)
        self.assertIn("外部服務接入上架 SOP", idx)

    def test_default_kit_zip_must_match_repo_version(self):
        """站上 kit 必須是 KIT_VERSION 指定的版本；版本不符（文件沒跟上 kit）要擋下，不能上架。"""
        orig = build_site.find_kit_zip
        build_site.find_kit_zip = lambda: self.kit          # VERSION 9.9.9 ≠ repo kit/VERSION
        try:
            with self.assertRaises(SystemExit) as cm:
                build_site.main(out=os.path.join(self.tmp.name, "site-stale"))
            self.assertIn("KIT_VERSION", str(cm.exception))
        finally:
            build_site.find_kit_zip = orig

    def test_actions_schema_from_kit(self):
        """附錄 B 的 actions 片段只從 kit 抽出，不手寫：下載檔內容＝kit 內的標準檔；文件正文不再內嵌整份 payload。"""
        got = json.load(open(os.path.join(self.site, "downloads", "schemas", "actions.schema.json"), encoding="utf-8"))
        self.assertIn("sheet_name", got["items"]["properties"]["payload"]["properties"])
        self.assertIn('href="downloads/schemas/actions.schema.json"', self.read("downloads.html"))
        main_md = open(os.path.join(DOCS, build_site.MAIN + ".md"), encoding="utf-8").read()
        appx_b = main_md[main_md.index("## 附錄 B"):main_md.index("## 附錄 C")]
        self.assertNotIn('"questions"', appx_b, "附錄 B 又內嵌了整份 payload，會再次跟 kit 漂移")

    def test_reference_unchanged(self):
        want = json.load(open(REF_HASH, encoding="utf-8"))
        self.assertEqual(ref_hashes(self.site), want)


if __name__ == "__main__":
    unittest.main()
