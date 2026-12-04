"""入門教學只能寫 kit 現有的指令與旗標：對 KIT_VERSION 指定的 kit zip 實際核對。
專屬頁路線（2026-12）之後入門頁不再教 kit 指令；有寫到的仍須對得上，場域子別表仍以 kit 為權威。"""
import glob, os, re, subprocess, sys, tempfile, unittest, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_site  # noqa: E402

ONBOARD_PAGES = sorted(glob.glob(os.path.join(DOCS, "入門", "*.md")))  # 全部入門頁都要核對


class OnboardingClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        zp = build_site.find_kit_zip()
        assert build_site.kit_version(zp) == build_site.pinned_kit_version(), "kit zip 與 KIT_VERSION 不符"
        cls.tmp = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(zp) as z:
            z.extractall(cls.tmp.name)
        cls.kit = os.path.dirname(next(os.path.join(r, f) for r, _, fs in os.walk(cls.tmp.name) for f in fs if f == "run_kit.py"))
        cls.md = ""
        for p in ONBOARD_PAGES:
            with open(p, encoding="utf-8") as f:
                cls.md += f.read() + "\n"
        r = subprocess.run(["python3.13", "-B", "run_kit.py", "--help"], cwd=cls.kit, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=60)
        cls.help = r.stdout + r.stderr
        cls.subcmds = set(re.findall(r"run_kit\.py ([\w-]+) <", cls.help))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_help_parsed(self):
        self.assertTrue({"init", "check", "test", "evidence", "judge", "certify", "package", "status", "fixture-gen"} <= self.subcmds, self.subcmds)

    def test_subcommands_exist(self):
        used = set(re.findall(r"run_kit\.py ([\w-]+)", self.md))
        self.assertEqual(used - self.subcmds, set())

    def test_flags_exist(self):
        for flag in set(re.findall(r"run_kit\.py [\w-]+ \S+ (--[\w-]+)", self.md)):
            self.assertIn(flag, self.help)

    def test_kit_files_exist(self):
        for name in ("AGENTS.md", "runtime.lock", "VERSION"):
            if name in self.md:
                self.assertTrue(os.path.exists(os.path.join(self.kit, name)), name)
        for p in re.findall(r"`(範本/[^`]+)`", self.md):
            self.assertTrue(os.path.exists(os.path.join(self.kit, p)), p)

    def test_flags_after_dir(self):
        """kit 的旗標解析會吞掉緊接的非 -- 字串：旗標放在目錄前，目錄就被吃掉。"""
        self.assertEqual(re.findall(r"run_kit\.py [\w-]+ --[\w-]+", self.md), [])

    def test_domains_match_kit(self):
        """場域與子別表必須與 kit data/domains.json 一字不差（含順序與範圍說明）：kit 改分類、文件沒跟上就紅。"""
        import json
        with open(os.path.join(self.kit, "data", "domains.json"), encoding="utf-8") as f:
            kit = json.load(f)
        with open(os.path.join(DOCS, "入門", "平台能力與項目分類.md"), encoding="utf-8") as f:
            page = f.read()
        sec = re.search(r"^## 場域與子別\n(.*?)(?=^## |\Z)", page, re.S | re.M).group(1)
        rows, dom = [], None
        for line in sec.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not line.startswith("|") or len(cells) != 3 or cells[0] == "場域" or re.fullmatch(r"-+", cells[1]):
                continue
            dom = cells[0] or dom
            rows.append((dom, cells[1], cells[2]))
        want = [(d, s, kit["subdomain_notes"][s]) for d, subs in kit["domains"].items() for s in subs]
        self.assertEqual(rows, want)


if __name__ == "__main__":
    unittest.main()
