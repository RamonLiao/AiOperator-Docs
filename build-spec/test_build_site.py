"""documents 站（kit 退場後）：分流首頁、修訂紀錄、入門頁、下載頁、kit 內容已移除、無死連結、附錄 G 內容與錨點不變。"""
import ast, glob, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_site  # noqa: E402
import platform_tools_table  # noqa: E402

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
        self.assertEqual(re.findall(r'href="([^"]+)"', grp),
                         ["external-flow.html", "ext-files-api.html", "ext-connections-api.html", "ch15.html", "appendix-g.html"])

    def test_no_stale_ext_api_status(self):
        """檔案 API、連線 API 已於測試與正式環境開放：入門各頁與承包商版現行條文（不含 `>` 開頭的歷史版本說明）
        不得再留「只在測試環境開放」「正式環境（開放前／尚未開放）」「第 5 層…在測試環境開放」這類舊說法。
        v3.8.10 起部署在平台的項目也已開放檔案存放。"""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        paths = glob.glob(os.path.join(root, "入門", "*.md")) + [os.path.join(root, "項目開發規格-承包商版.md")]
        stale = [r"只在測試環境開放", r"正式環境(開放前|尚未開放)", r"須等正式環境", r"(第 5 層|雲端存儲|檔案 API|連線 API)[^|\n]{0,40}在測試環境開放",
                 r"測試環境開放[^|\n]{0,20}正式環境(開放前|尚未)"]
        for p in paths:
            for n, line in enumerate(open(p, encoding="utf-8"), 1):
                if line.startswith(">"):
                    continue
                for pat in stale:
                    self.assertIsNone(re.search(pat, line), f"{os.path.basename(p)}:{n} 舊說法 {pat}：{line.strip()[:60]}")

    def test_declared_connections_can_apply_for_listing(self):
        """v3.8.3：宣告了 LINE 或 Google 連線的項目可照常申請上架、核准後生效，四頁說法一致。
        留著「暫不核准」會讓開發商以為不能送審；寫「即同意」或已有同意機制則與平台現況不符。"""
        for name in ("ext-connections-api.html", "status.html", "external-flow.html", "ch15.html"):
            t = strip(self.read(name))
            self.assertRegex(t, r"宣告了 LINE 或 Google 連線的項目可照常申請上架，核准後[^。]{0,12}生效", name)
            self.assertIn("測試機可以測 Google 與 LINE", t, name)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        spec = os.path.join(root, "項目開發規格-承包商版.md")
        for p in glob.glob(os.path.join(root, "入門", "*.md")) + [spec]:
            for n, line in enumerate(open(p, encoding="utf-8"), 1):
                if p == spec and line.startswith(">"):   # 承包商版的 `>` 是歷次版本說明；入門的 `>` 是現行提示，要查
                    continue
                for w in ("暫不核准", "開放時會再通知", "正在完善企業授權", "即同意", "即視為同意"):
                    self.assertNotIn(w, line, f"{os.path.basename(p)}:{n}")

    def test_ext_api_pages(self):
        """部署在外部的檔案 API、連線 API：狀態標示（測試與正式環境都已開放）、宣告步驟與畫面用字、LINE token 處理；
        內部名稱由 test_no_internal_names 的本機清單檢查；舊的「只有兩個介面」「不能使用連線」說法不能回來。"""
        files, conns = article(self.read("ext-files-api.html")), article(self.read("ext-connections-api.html"))
        for page in (files, conns):
            t = strip(page)
            self.assertIn("測試環境與正式環境都已開放", t)
            for w in ("只在測試環境開放", "正式環境尚未開放", "另行公告", "另行通知"):
                self.assertNotIn(w, t, w)
        tc = strip(conns)
        for w in ("不提供", "怎麼宣告連線", "外部服務連線（選填）", "修改資訊／網址", "LINE 官方帳號",
                  "測試機只能用測試員工自己的 LINE 官方帳號測試；公司的 LINE 要上架後才能取得", "雲端硬碟（只限本服務建立或開啟的檔案）", "寄送 Gmail", "行事曆活動",
                  "drive.file", "spreadsheets", "gmail.send", "calendar.events", "forms.body",
                  "沒有到期時間", "不寫進 log", "upstream_unavailable", "不用請企業或員工重新連結"):
            self.assertIn(w, tc, w)
        for page in ("status.html", "start.html", "external-flow.html", "capabilities-and-domains.html", "ch15.html"):
            t = strip(self.read(page))
            for w in ("只在測試環境開放", "正式環境尚未開放", "須等正式環境開放後才能上架"):
                self.assertNotIn(w, t, f"{page}：{w}")
        for w in ("每日／每月用量查詢", "報表查詢與匯出"):   # 平台沒有這個頁面
            self.assertNotIn(w, strip(self.read("external-flow.html")), w)
        for name in ("ch15.html", "appendix-g.html", "status.html", "start.html", "capabilities-and-domains.html"):
            t = strip(self.read(name))
            for w in ("只有兩個介面", "只有這兩個介面", "雙方唯一的資料交換", "只能部署在平台"):
                self.assertNotIn(w, t, f"{name}：{w}")
        self.assertNotIn("部署在外部的項目不能使用平台上的連線", strip(self.read("status.html")))

    def test_ext_connections_personal(self):
        """v3.8.6：連線 API 可取員工個人 Google。開發商照頁面寫程式：少一種 reason、或看不出哪些帶 setup_url，
        就會把「請員工允許」做成「請企業管理者設定」；舊說法留著會讓人以為不能用。"""
        html = article(self.read("ext-connections-api.html"))
        t = strip(html)
        for w in ("account", "company", "personal", "setup_url", "我的連線", "外部項目使用我的 Google", "不會互相代替",
                  "最長約 1 小時", "可能比 token 實際的剩餘時間短"):
            self.assertIn(w, t, w)
        want = {"consent_required": "是", "scope_insufficient": "是", "needs_setup": "是",
                "personal_unavailable": "否", "personal_not_enabled": "否"}
        part = html[html.index("五種"):]
        rows = re.findall(r"<tr>(.*?)</tr>", part[:part.index("</table>")], flags=re.S)[1:]
        got = {strip(c[0]).strip(): strip(c[2]).strip() for c in (re.findall(r"<td[^>]*>(.*?)</td>", x, flags=re.S) for x in rows)}
        self.assertEqual(got, want)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        spec = os.path.join(root, "項目開發規格-承包商版.md")
        for p in glob.glob(os.path.join(root, "入門", "*.md")) + [spec]:
            for n, line in enumerate(open(p, encoding="utf-8"), 1):
                if p == spec and line.startswith(">"):
                    continue
                for w in ("不提供員工個人帳號", "不含員工個人帳號", "只提供企業帳號"):
                    self.assertNotIn(w, line, f"{os.path.basename(p)}:{n}")

    def test_ext_google_folder_rule(self):
        """v3.8.7：外部項目建立的 Google 檔案要放在 AI營運官/<項目名稱>/。平台擋不住，只靠文件與審核：
        規則頁、實測步驟、退回原因、檢查清單少一處，開發商就會做錯或審核沒有依據。沒寫 drive.file，照做的人會卡在沒有權限。"""
        page = strip(article(self.read("ext-connections-api.html")))
        for w in ("Google 檔案的存放位置", "AI營運官/<項目名稱>/<檔案>", "要宣告「雲端硬碟」（drive.file）",
                  "不能讀取、移動或刪除", "把檔案放進項目資料夾"):
            self.assertIn(w, page, w)
        self.assertIn("AI營運官/<項目名稱>/", strip(article(self.read("external-flow.html"))))
        self.assertIn("AI營運官/<項目名稱>/", strip(article(self.read("status.html"))))
        self.assertEqual(strip(article(self.read("ch15.html"))).count("AI營運官/<項目名稱>/"), 3)  # 15.2、15.6、15.7

    def test_ext_line_token_rejected(self):
        """v3.8.8：企業在 LINE 後台換過 token 時，平台仍回 200 與舊 token。頁面沒寫清楚，開發商會照 200 一直重取；
        已上架的項目適不適用存放位置沒寫，審核時會各說各話。"""
        t = strip(article(self.read("ext-connections-api.html")))
        for w in ("重新取得後 LINE 仍然回應授權錯誤", "停止重試", "重新設定 LINE 官方帳號", "只代表企業設定過 LINE 官方帳號", "已經上架的項目也適用"):
            self.assertIn(w, t, w)

    def test_ext_two_env_keys(self):
        """v3.8.9：已上架的外部項目，測試、正式兩組金鑰並列在第 4 步。舊文寫「正式金鑰也在取得金鑰那一步」，
        開發商會去第 2 步找不到正式金鑰；舊步驟名「取得金鑰」也與畫面不符。"""
        t = strip(article(self.read("external-flow.html")))
        for w in ("兩個環境的 API 金鑰", "第 2 步「測試環境金鑰」", "已上架的項目在第 4 步也可以", "兩把就會不同"):
            self.assertIn(w, t, w)
        self.assertNotIn("第 2 步「取得金鑰」", t)
        for p in ("ext-files-api.html", "ext-connections-api.html"):
            u = strip(article(self.read(p)))
            self.assertIn("在上架平台的項目頁查看", u, p)
            self.assertNotIn("取得金鑰那一步", u, p)

    def test_external_api_section(self):
        """v3.8.14：自帶金鑰的範例原本只有 LLM，廠商會以為其他外部 API 不能接。〈對外連線〉要有一般外部 API 的完整做法：
        宣告網域、列金鑰、費用歸屬、失敗不回 2xx（回 2xx 會扣點）、對方不是 HTTPS 443 時怎麼辦。"""
        s = self.read("platform-interface.html")
        t = strip(article(s))
        i = t.index("平台能力沒有涵蓋的服務")
        sec = t[i: t.index("執行環境", i)]
        for w in ("allow: [api.example.com]", "EXAMPLE_API_KEY=", "kind: paid, est_usd: 0.01", "外部服務的費用由你負擔",
                  "整個請求最多 60 秒", "不要回 2xx", "沒有網路的環境", "443 以外的 port", "架一層 HTTPS API"):
            self.assertIn(w, sec, w)
        m = re.search(r'href="#([^"]+)"[^>]*>呼叫其他外部 API</a>', article(s))
        self.assertTrue(m, "用途列缺少連到本節的連結")
        self.assertIn(f'id="{m.group(1)}"', s)

    def test_llm_tool_calling_docs(self):
        """v3.8.15：write 端點可用 llm、工具由後端執行。舊說法（只能在 paid、不開工具）若留著，廠商會把對話端點設成 paid，
        對話中再叫付費工具就被擋；少了「重送不重做」則會重複寄信。"""
        docs = os.path.join(DOCS, "入門")
        api = open(os.path.join(docs, "平台介面.md"), encoding="utf-8").read()
        for w in ["### 工具呼叫", "### 在 write 端點使用平台能力", "capabilities: [llm]", "/v1/capabilities/<能力>", "function_call_output",
                  "capability_not_declared", "US$0.5", "120000", "`call_id` 重送時不再執行", "`aip_` 開頭"]:
            self.assertIn(w, api, w)
        self.assertIn("`endpoints[].capabilities`", open(os.path.join(docs, "封包欄位定義.md"), encoding="utf-8").read())
        for f in ("平台介面.md", "本機開發.md", "封包欄位定義.md", "做出第一個服務項目.md"):
            t = open(os.path.join(docs, f), encoding="utf-8").read()
            for old in ["不開工具", "只能在 paid 端點處理請求期間", "只有 `paid` 扣點", "只有 paid 端點扣點"]:
                self.assertNotIn(old, t, f"{f}: {old}")

    def test_charge_confirm_section(self):
        """v3.8.16：扣點確認與點數改由平台外框顯示。文件若沒跟上，開發商做出的項目會連問兩次，自己寫的數字又和平台對不起來；
        沒寫 428 charge_declined，使用者按取消後會看到錯誤訊息。"""
        s = article(self.read("platform-interface.html"))
        sec = strip(re.search(r'<h2 id="扣點">.*?(?=<h2\b)', s, flags=re.S).group(0))
        for w in ["平台會跳出確認框", "項目不要顯示點數", "（會扣點）", "charge_declined", "已取消，沒有扣點", "60 秒", "paid_in_flight",
                  "這個頁面不再詢問", "連續取消 3 次", "付費 GET", "240 秒", "重新打包", "這個項目的對話會依用量扣點", "不取代",
                  "不計入下一列的連續取消", "result_unknown", "不可自動重送"]:   # 沒寫 result_unknown，項目可能自動重送而重複扣點
            self.assertIn(w, sec, w)
        # 開發商照錯誤碼表寫處理分支；少了 428，使用者取消會落到「操作失敗」
        rows = [strip(r) for r in re.findall(r"<tr[^>]*>.*?</tr>", s, flags=re.S)]
        self.assertTrue([r for r in rows if r.split()[:2] == ["428", "charge_declined"]], "閘道錯誤表缺 428 charge_declined")
        self.assertIn("項目不要顯示點數", strip(self.read("page-ui.html")))
        # 明知做不了還讓使用者按，會先確認扣點才被告知做不了
        self.assertIn("送出前就知道做不了的，先停用按鈕並說明原因，不要讓使用者先確認扣點", strip(self.read("page-ui.html")))
        local = strip(self.read("local-dev.html"))
        for w in ["確認框", "金額用 US$", "charge_declined"]:
            self.assertIn(w, local, w)
        # 全站不得再要求項目自己顯示金額或做扣點確認（修訂紀錄是歷史，不查）
        old = ["確認金額", "畫面須說明「依用量扣點」", "扣點前", "寫到外部或扣點", "預估金額", "顯示預估"]
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            if os.path.basename(p) == "changelog.html":
                continue
            text = strip(open(p, encoding="utf-8").read())
            self.assertEqual([w for w in old if w in text], [], os.path.basename(p))
        # 公開範例是開發商照抄的樣板
        ex = os.path.join(DOCS, "範例", "daily_note")
        for f, banned in (("frontend/Page.tsx", ["US$", "EST_USD", "確認送出"]), ("docs/使用者說明.md", ["預估金額"])):
            body = open(os.path.join(ex, f), encoding="utf-8").read()
            self.assertEqual([w for w in banned if w in body], [], f)

    def test_charge_endpoint_redirect(self):
        """v3.8.16：付費與對話端點回轉址時平台改回 502。沒寫清楚，開發商用轉址交付結果的付費端點會整個失敗，而且能力費用照扣。"""
        s = article(self.read("platform-interface.html"))
        sec = strip(re.search(r'<h2 id="扣點">.*?(?=<h2\b)', s, flags=re.S).group(0))
        self.assertIn("付費與對話端點不要回轉址，結果直接放在回應內容", sec)
        rows = [strip(r) for r in re.findall(r"<tr[^>]*>.*?</tr>", s, flags=re.S)]
        local = [strip(r) for r in re.findall(r"<tr[^>]*>.*?</tr>", article(self.read("local-dev.html")), flags=re.S)]
        for name, table, key in (("平台介面 轉址列", rows, "轉址（3xx）"), ("本機開發 回應標頭列", local, "後端回應標頭")):
            row = "".join(r for r in table if r.strip().startswith(key))
            for w in ("301", "302", "303", "307", "308", "paid", "capabilities", "502"):
                self.assertIn(w, row, f"{name}：{w}")
        # 本機預覽也擋：例外寫在本機欄、平台欄是「同左」，否則開發商會以為本機過了、只有平台會擋
        cells = [strip(c) for r in re.findall(r"<tr[^>]*>.*?</tr>", article(self.read("local-dev.html")), flags=re.S)
                 if strip(r).strip().startswith("後端回應標頭") for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
        self.assertEqual(len(cells), 3)
        self.assertIn("308", cells[1])
        self.assertEqual(cells[2].strip(), "同左")
        # 502 的閘道錯誤列也要涵蓋這個情形，開發商才查得到原因
        self.assertTrue([r for r in rows if "服務暫時無法使用" in r and "回應被拒收" in r and "回轉址" in r])

    def test_paid_fixed_fee(self):
        """v3.8.16：paid 端點的固定費用是 points 或 est_usd 二選一。沒寫清楚，開發商會兩個都填而上傳被擋，
        或想收固定點數卻填美元、實扣跟著匯率跑。匯率、倍率與平台參數不寫進公開文件。"""
        def section(page, hid):
            return strip(re.search(rf'<h2 id="{hid}">.*?(?=<h2\b|<div class="pager">)', article(self.read(page)), flags=re.S).group(0))
        sec = section("platform-interface.html", "扣點")
        for w in ["points: 5", "直接扣 5 點", "est_usd: 0.1", "依平台匯率換算", "二選一", "兩個都填或都沒填", "0 到 1000、", "最多 3 位小數",
                  "只有 paid 端點可以填", "只在後端回 2xx 時收", "扣點結果請看餘額", "下次會再問", "轉址到會收費的端點"]:
            self.assertIn(w, sec, w)
        # 查無結果要怎麼不收費：少了這段，開發商回 2xx 加「查無結果」，使用者照樣被收固定費用
        for w in ["沒有成功完成時不扣項目費；如有使用平台的 AI、搜尋等能力，已使用的費用仍會計算", "回非 2xx 就不收固定費用",
                  "查無結果不收費", "沒有符合條件的對象，未扣點", "用過平台能力時，不能寫「未扣點」", "審核人員看得到每個付費端點會扣多少"]:
            self.assertIn(w, sec, w)
        rows = [[strip(c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
                for r in re.findall(r"<tr[^>]*>.*?</tr>", article(self.read("package-fields.html")), flags=re.S)]
        fields = {c[0]: " ".join(c) for c in rows if c}
        for w in ["二選一", "0 到 1000、", "最多 3 位小數", "只有 paid 端點可以填"]:
            self.assertIn(w, fields.get("endpoints[].points", ""), w)
        self.assertIn("二選一", fields.get("endpoints[].est_usd", ""))
        for page in ("first-item.html", "local-dev.html"):
            self.assertIn("points", strip(self.read(page)), page)
        self.assertIn("不從本機餘額扣", strip(self.read("local-dev.html")))
        # 舊說法（paid 只能填 est_usd）與平台內部的換算參數
        old = ["須附 est_usd", "並填 est_usd", "paid 時須附", "依 est_usd 扣點", "POINTS_"]
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            if os.path.basename(p) == "changelog.html":
                continue
            text = strip(open(p, encoding="utf-8").read())
            self.assertEqual([w for w in old if w in text], [], os.path.basename(p))
        for page in ("platform-interface.html", "package-fields.html", "first-item.html", "local-dev.html"):
            self.assertNotIn("倍率", strip(self.read(page)), page)

    def test_free_endpoint(self):
        """v3.8.16：paid 端點寫 points: 0 是免費端點。沒寫清楚，開發商會讓頁面一打開就跳確認框、連續讀取互相 429，
        或在免費端點呼叫收費能力拿到 403；把 est_usd: 0 當免費也會照樣跳框。"""
        s = article(self.read("platform-interface.html"))
        sec = strip(re.search(r'<h3 id="免費端點">.*?(?=<h[23]\b)', s, flags=re.S).group(0))
        for w in ["points: 0", "不跳確認框", "不扣點", "paid_in_flight", "不能與 cap_est_usd 同時填", "llm、search、fetch、ocr、places",
                  "paid_capability_in_free_endpoint", "不收費的動作一般直接用 read／write", "平台另外通知", "est_usd: 0 不算免費", "POST、PUT、PATCH、DELETE", "轉址到會收費的端點"]:
            self.assertIn(w, sec, w)
        # 黃頁查詢未對開發商開放：拿它舉例，開發商會照著做出用不了的項目
        self.assertNotIn("黃頁", sec)
        self.assertNotIn("status.html", re.search(r'<h3 id="免費端點">.*?(?=<h[23]\b)', s, flags=re.S).group(0))
        rows = [strip(r).split() for r in re.findall(r"<tr[^>]*>.*?</tr>", s, flags=re.S)]
        self.assertTrue([r for r in rows if r[:2] == ["403", "paid_capability_in_free_endpoint"]], "能力錯誤碼表缺這一列")
        for page in ("package-fields.html", "first-item.html", "local-dev.html"):
            self.assertIn("points: 0", strip(self.read(page)), page)

    def test_free_endpoint_limit_and_starter_behavior(self):
        """v3.8.16：免費端點有使用上限、本機預覽不模擬；少了這些，開發商本機全過、上線後頁面連續重送拿到一串 429。
        沒宣告 cap_est_usd 卻用到能力，「不再詢問」每次都失效；預覽的固定點數顯示與欄位寫法要和新手包一致。"""
        s = article(self.read("platform-interface.html"))
        free = strip(re.search(r'<h3 id="免費端點">.*?(?=<h[23]\b)', s, flags=re.S).group(0))
        for w in ["有上限", "429 too_many_requests", "Retry-After", "稍後重試", "不要自動連續重送"]:
            self.assertIn(w, free, w)
        self.assertIsNone(re.search(r"\d+\s*(個|次)", free.replace("429", "")), "上限數字可能調整，不寫確切值")
        rows = [strip(r).split() for r in re.findall(r"<tr[^>]*>.*?</tr>", s, flags=re.S)]
        self.assertTrue([r for r in rows if r[:2] == ["429", "too_many_requests"]], "閘道錯誤表缺 429 too_many_requests")
        self.assertIn("建議有用到能力就填 cap_est_usd", strip(s))
        local = article(self.read("local-dev.html"))
        lrows = [strip(r) for r in re.findall(r"<tr[^>]*>.*?</tr>", local, flags=re.S)]
        self.assertTrue([r for r in lrows if "免費端點" in r and "不模擬" in r and "too_many_requests" in r], "差異表缺免費端點上限")
        t = strip(local)
        for w in ["5 點＋US$0.005", "不會因為固定點數不夠回 402"]:
            self.assertIn(w, t, w)
        for w in ["不加引號", "不要寫空值"]:
            row = [strip(r) for r in re.findall(r"<tr[^>]*>.*?</tr>", article(self.read("package-fields.html")), flags=re.S)
                   if strip(r).strip().startswith("endpoints[].points")]
            self.assertIn(w, "".join(row), w)

    def test_charge_review_wording(self):
        """v3.8.16 審查：免費端點不跳框、不能呼叫收費能力，別處的舊句沒排除它，開發商照做會拿到 403；
        項目合計上限沒寫，高流量查詢會被放在免費端點；轉址到對話端點同樣會收費。"""
        api = strip(article(self.read("platform-interface.html")))
        first = strip(self.read("first-item.html"))
        local = strip(self.read("local-dev.html"))
        for w in ["想固定收幾點（用到平台能力時，能力費另計）", "想以美元定價", "同一項目所有使用者合計的同時請求數也有上限",
                  "高流量查詢請用 read", "一次只能進行一個平台能力呼叫", "（宣告 capabilities 的 write 除外）",
                  "會收費的端點（付費端點，或宣告 capabilities 的對話端點）"]:
            self.assertIn(w, api, w)
        self.assertNotIn("沒用到平台能力、想收固定點數", api)
        for w in ["其他端點轉址到 paid 端點也回 502", "轉址到 paid 端點時平台同樣回 502", "轉址到付費端點"]:
            self.assertNotIn(w, api, w)
        for name, t in (("first-item", first), ("local-dev", local)):
            self.assertIn("只能在 paid 端點（免費端點除外）", t, name)
            self.assertNotIn("只能在 paid 端點，", t, name)
        self.assertIn("送出 paid 請求時（points: 0 的免費端點除外）", first)
        self.assertIn("points 的固定點數顯示點數", first)
        rows = [strip(r) for r in re.findall(r"<tr[^>]*>.*?</tr>", article(self.read("platform-interface.html")), flags=re.S)]
        # 平台與本機預覽回同一個代碼；寫兩個，開發商會多寫一條本機才走得到的分支
        frame = [r.split() for r in rows if r.split()[:2] == ["429", "busy"] and "同時進行中的請求過多" in r]
        self.assertTrue(frame, "格式三缺外框同時請求過多的 429 busy")
        self.assertFalse([r for r in rows if "同時進行中的請求過多" in r and ("too_many_requests" in r or "本機預覽" in r)])

    def test_charge_rows_and_sentences(self):
        """v3.8.16：這幾條規則的關鍵字在頁面別處也出現，只查關鍵字的話整句或整列刪掉仍會綠，所以按列與整句查。
        免費端點在本機預覽不結算、不印扣點行；沒寫清楚，開發商會以為沒印是端點沒跑到。"""
        s = article(self.read("platform-interface.html"))
        rows = [[strip(c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
                for r in re.findall(r"<tr[^>]*>.*?</tr>", s, flags=re.S)]
        charging = "會收費的端點（付費端點，或宣告 capabilities 的對話端點）"
        self.assertIn("read 與一般 write 端點照請求與回應的限制的轉址規則，但不收費的端點（read、一般 write、免費端點）轉址到"
                      + charging + "時，平台同樣回 502，目的端點不會執行。", strip(s))
        free = re.search(r'<h3 id="免費端點">.*?(?=<h[23]\b)', s, flags=re.S).group(0)
        row = [strip(r) for r in re.findall(r"<tr[^>]*>.*?</tr>", free, flags=re.S) if strip(r).strip().startswith("轉址")]
        self.assertEqual(len(row), 1, "免費端點表缺轉址列")
        self.assertIn("對話端點", row[0])
        redirect = [c for c in rows if c and c[0] == "轉址（3xx）"]
        self.assertEqual(len(redirect), 1)
        self.assertIn("不收費的端點轉址到" + charging + "也回 502", redirect[0][1])
        busy = [c for c in rows if c[:2] == ["429", "busy"] and "能力呼叫" in c[2]]
        self.assertEqual(len(busy), 1)
        self.assertIn("免費端點的請求為 1 個", busy[0][2])
        for page in ("first-item.html", "local-dev.html"):
            lines = [strip(x) for x in re.findall(r"<li[^>]*>.*?</li>", article(self.read(page)), flags=re.S)]
            line = [x for x in lines if "每個 paid 請求" in x and "[點數]" in x]
            self.assertEqual(len(line), 1, page)
            self.assertIn("免費端點不印", line[0], page)

    def test_points_cap(self):
        """v3.8.16：points 上限是 1000（超過不能上傳）。舊上限若留在任何一頁，開發商照著填會在上傳時被擋；
        大額只提醒不擋，沒寫的話開發商會以為掃描提醒等於退件。"""
        old = re.compile(r"(?<!\d)100,?000(?!\d)")   # 時間戳 1781000000 內含這串數字，要看前後不是數字
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            text = strip(open(p, encoding="utf-8").read())
            self.assertIsNone(old.search(text), os.path.basename(p))
        s = article(self.read("platform-interface.html"))
        sec = strip(re.search(r'<h3 id="固定費用">.*?(?=<h[23]\b)', s, flags=re.S).group(0))
        self.assertIn("points 超過 100、或 est_usd 超過 1 時，上傳掃描會提醒你確認有沒有填錯（不擋）", sec)

    def test_env_change_section(self):
        """v3.8.14：部署後可以直接換環境變數。舊說明（換一個值也要上傳新版本、「與測試相同」勾選框）若留著，廠商會照舊流程多跑一次審核；
        沒寫失敗會改回舊值、健康檢查不驗金鑰，廠商會以為套用成功就代表金鑰正確。按鈕與狀態文字要和上架平台畫面一致。"""
        s = self.read("platform-flow.html")
        t = strip(article(s))
        i = t.index("項目部署後要換金鑰或其他設定值")
        sec = t[i: t.index("平台為這個項目建立專屬的執行環境", i)]
        for w in ("修改測試的值", "修改正式的值", "套用到測試機", "套用到正式機", "確定套用", "套用中", "套用失敗，沿用舊值",
                  "不會檢查金鑰是否正確", "只有上傳這個項目的帳號", "一次只能有一筆", "無法確認套用結果"):
            self.assertIn(w, sec, w)
        for w in ("同測試機", "同正式機當前值", "填寫新值"):
            self.assertIn(w, t, w)
        # 項目名稱連到最新版；沒寫「查看已上架版本」這個入口，會找不到正式環境的修改處
        self.assertIn("要在已上架版本的項目頁修改", sec)
        self.assertIn("查看已上架版本", sec)
        self.assertNotIn("請先留下已上架版本的項目頁網址", sec)
        for w in ("與測試相同", "沒有只改單一值的入口", "環境變數都不能再改", "正式環境接收功能還在開發"):
            self.assertNotIn(w, t, w)
        for page in ("platform-flow.html", "platform-interface.html"):
            m = re.search(r'href="(?:platform-flow\.html)?#([^"]+)"[^>]*>已部署後修改環境變數</a>', article(self.read(page)))
            self.assertTrue(m, page)
            self.assertIn(f'id="{m.group(1)}"', s, page)

    def test_pick_section(self):
        """v3.8.12／v3.8.13：〈本機開發〉有 npm run pick 說明。指令格式、`--` 不能省、15 種能力、錯誤訊息要與新手包 shell-v0.3.0 實際輸出一致；
        少了其中之一，廠商會照 README 的單行例子漏掉 `--`，或不知道錯誤訊息怎麼處理。
        v3.8.13：示範項目 platform_demo 直接在公開的新手包裡，取得方式是 git clone，不再寫「由我方窗口提供」，也不提 aiop-full-demo。"""
        t = strip(article(self.read("local-dev.html")))
        for w in ("從示範封包挑能力", "npm run pick -- --list", "npm run pick -- my_item --with kv,files", "git clone https://github.com/RamonLiao/AiOperator-Starter.git",
                  "`--` 不能省", "多給了參數", "沒有這些能力", "不合規則", "項目代號不能是 platform_demo", "請用 --with 指定要保留的能力",
                  "已存在", "找不到示範資料夾", "CHANGELOG.md", "shell-v0.3.0", "npm run new -- <代號>"):
            self.assertIn(w.replace("`", ""), t, w)
        for cap in ("kv", "files", "fetch", "llm", "ocr", "places", "search", "calendar", "drive", "forms", "gmail", "sheets", "line", "tdx", "states"):
            self.assertIn(cap, t, cap)
        for w in ("由我方窗口提供", "aiop-full-demo", "重新解壓"):
            self.assertNotIn(w, t, w)

    def test_pick_pack_warning(self):
        """v3.8.13：npm run pack 發現示範內容會印「警告:」但照樣產出 zip；文件要說清楚是警告、不擋，否則廠商會以為被擋下或完全不知道要改。"""
        t = strip(article(self.read("local-dev.html")))
        sec = t[t.index("從示範封包挑能力"):]
        self.assertRegex(sec, r"npm run pack[^。]*警告:[^。]*照樣產出 zip")
        i = sec.index("警告:")
        for w in ("名稱", "簡介", "痛點", "廠商", "聯絡方式", "截圖"):
            self.assertIn(w, sec[i - 80: i + 80], w)

    def test_first_item_points_to_pick(self):
        """v3.8.13：〈做出第一個服務項目〉的開工提示要給 pick 指令，並連到〈本機開發〉的 pick 段（連結的錨點要真的存在）。"""
        s = self.read("first-item.html")
        self.assertIn("npm run pick -- my_item --with kv,files", strip(s))
        m = re.search(r'href="local-dev\.html#([^"]+)"[^>]*>從示範封包挑能力</a>', s)
        self.assertTrue(m, "缺少連到〈本機開發〉pick 段的連結")
        self.assertIn(f'id="{m.group(1)}"', self.read("local-dev.html"))

    def test_downloads_mentions_platform_demo_pick(self):
        """v3.8.13：下載頁的新手包說明提到 platform_demo 與 npm run pick，讀者才知道示範項目在新手包裡。"""
        t = strip(self.read("downloads.html"))
        self.assertIn("platform_demo", t)
        self.assertIn("npm run pick", t)

    def test_quickstart_unchanged_since_3812(self):
        """v3.8.13：〈快速上手〉的提示詞是給 AI 開發工具貼的，不隨本版動；與 v3.8.12 的 commit 逐位元組相同。"""
        base = "ecef679337f0dddf334b063babefe0b5df71ca7e"
        repo = os.path.dirname(HERE)
        try:
            r = subprocess.run(["/usr/bin/git", "-C", repo, "show", f"{base}:入門/快速上手.md"], capture_output=True,
                               stdin=subprocess.DEVNULL, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            self.skipTest("無法執行 git")
        if r.returncode != 0:
            self.skipTest("本機沒有基底 commit")
        with open(os.path.join(repo, "入門", "快速上手.md"), "rb") as f:
            self.assertEqual(f.read(), r.stdout)

    def test_daily_note_vitest_limits(self):
        """v3.8.13：daily_note 的前端測試限制並行與逾時（與新手包 platform_demo 一致）；少了，多項目同時跑時測試容易逾時。"""
        cfg = open(os.path.join(DOCS, "範例", "daily_note", "frontend", "vitest.config.ts"), encoding="utf-8").read()
        for w in ("minWorkers: 1,", "maxWorkers: 2,", "testTimeout: 30_000,"):
            self.assertIn(w, cfg, w)

    def test_line_two_layer(self):
        """v3.8.11：LINE 連線標頭與員工個人 LINE 已開放。五處說法要一致：平台介面（帳號選擇、409／502、約 15 分鐘失效）、
        連線 API（expires_in 兩種型別、personal 不再 400、測試機可測 LINE、不退回企業帳號）、本機、狀態頁、入門。
        舊說法（LINE 只有企業帳號、尚未上線、測試機不能測 LINE、not_available_in_test）留著，開發商會照舊文少處理一種 expires_in。"""
        pi = strip(article(self.read("platform-interface.html")))
        for w in ("Google 與 LINE 連線標頭已開放", "15 分鐘短效 token", "LINE 連線已失效，請重新連結", "請先連結 LINE",
                  "服務暫時無法使用", "最長約 15 分鐘後失效", "不會改用企業帳號"):
            self.assertIn(w, pi, w)
        cc = strip(article(self.read("ext-connections-api.html")))
        for w in ("不大於 900 秒", "不要假設它一定是數字或一定是 null", "員工個人 LINE", "我的連線",
                  "測試員工本人連結的個人 LINE", "請員工到 AI 營運官重新連結 LINE", "consent_required", "no_connection"):
            self.assertIn(w, cc, w)
        for w in ("LINE 只有企業帳號", "LINE 沒有個人帳號", "line 搭配 personal", "not_available_in_test", "不能測 LINE", "無法測 LINE"):
            self.assertNotIn(w, cc, w)
        for name in ("status.html", "start.html", "first-item.html", "package-fields.html", "local-dev.html", "external-flow.html", "ch15.html"):
            t = strip(self.read(name))
            for w in ("LINE 連線標頭準備中", "conn: line 準備中", "尚未上線", "不能測 LINE", "LINE 在測試機無法測"):
                self.assertNotIn(w, t, f"{name}：{w}")

    def test_platform_file_storage(self):
        """v3.8.10：部署在平台的項目開放檔案存放。數字抄自平台程式（單檔 50 MiB、暫存 3 天／512／200 MiB、長存 1 GiB、
        429 的次數與同時數）；少一個，開發商就會照舊文以為「只能用 KV」或不知道要處理 429。"""
        t = strip(article(self.read("platform-interface.html")))
        for w in ("檔案存放", "單檔上限 50 MiB", "3 天", "每家公司每個項目 512 MiB，其中每人 200 MiB", "每家公司每個項目 1 GiB，含舊版本",
                  "aiop.upload", "/files/keep", "/files/content", "/files/temp", "shell-v0.2.5", "重新建置",
                  "每分鐘 120 次", "每分鐘 600 次", "同時寫入 4 個", "同時讀取 8 個", "同時列出 1 個", "同時 16 個", "Retry-After",
                  "body_timeout", "quota_exceeded", "length_required", "mismatch", "is_current", "forbidden_source", "不掃毒", "_uploads/"):
            self.assertIn(w, t, w)
        self.assertNotIn("整份請求受同一個上限，大檔不可行", t)
        self.assertNotIn("需要長存的資料只能放在平台的 KV。", t)
        for name in ("status.html", "capabilities-and-domains.html", "ext-files-api.html"):
            u = strip(article(self.read(name)))
            self.assertIn("檔案存放", u, name)
            for w in ("部署在平台的項目尚未開放檔案存放", "部署在平台的項目：未開放", "檔案存放尚未開放", "一頁式活動報名網頁"):
                self.assertNotIn(w, u, f"{name}：{w}")
        # 掃描訊息與引用處同一句（Hub 的掃描文案要同步改）
        for name in ("package-and-scan.html",):
            self.assertIn("要長存資料請用平台 KV 或檔案存放。", strip(article(self.read(name))), name)
        # 上傳頁完整網址與 MTS 帳號取得方式
        pf = strip(article(self.read("platform-flow.html")))
        for w in ("https://aihub.tw66.com.tw/upload", "沒有自助註冊"):
            self.assertIn(w, pf, w)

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
        self.assertEqual([f for f in dl if f.endswith(".json") or (f.endswith(".zip") and f != "daily_note-1.2.0.zip")], [])

    def test_example_zip_in_downloads(self):
        """範例項目要能從下載頁取得；其他 zip（kit 等）不得出現。"""
        dl = os.listdir(os.path.join(self.site, "downloads"))
        self.assertEqual([f for f in dl if f.endswith(".zip")], ["daily_note-1.2.0.zip"])
        s = self.read("downloads.html")
        self.assertIn('href="downloads/daily_note-1.2.0.zip"', s)
        self.assertIn("開發新手包、範例項目與規格文件的離線版（PDF／Word），與網站內容同源。", strip(s))

    def test_starter_is_the_entry(self):
        """新手入口是開發新手包：下載頁與入門頁連得到；提示詞叫 AI 先讀 AGENTS.md（規則與網址在那裡，AI 才讀得到）。"""
        url = 'href="https://github.com/RamonLiao/AiOperator-Starter"'
        for f in ["downloads.html", "quickstart-ai.html", "start.html", "first-item.html", "platform-interface.html"]:
            self.assertIn(url, self.read(f), f)
        prompts = re.findall(r"<pre[^>]*><code>(.*?)</code></pre>", self.read("quickstart-ai.html"), flags=re.S)
        ai = [p for p in prompts if "請先讀" in p]
        self.assertEqual(len(ai), 2, "快速上手要有示範、自己的項目兩份提示詞")
        for p in ai:
            self.assertIn("AGENTS.md", p)
            # 使用者在空資料夾貼提示詞也要能開工：AI 自己下載新手包並安裝，而且排在讀 AGENTS.md 之前
            clone = "git clone https://github.com/RamonLiao/AiOperator-Starter.git"
            self.assertIn(clone, p)
            self.assertIn("npm install", p)
            self.assertLess(p.index(clone), p.index("npm install"))
            self.assertLess(p.index("npm install"), p.index("請先讀"))
            # 文件 repo 內有舊版 kit 的流程，不能叫 AI 整包下載
            self.assertNotIn("AiOperator-Docs", p)

    def test_test_quota_marked_not_enabled(self):
        """測試額度平台還沒實作：寫成現行規則，開發商會以為超量會被擋。啟用時連同頁面一起改這條。"""
        flow = self.read("platform-flow.html")
        for name in ["每人每月額度", "單次執行上限", "執行頻率"]:
            rows = [r for r in re.findall(r"<tr.*?</tr>", flow, flags=re.S) if name in r]
            self.assertEqual(len(rows), 1, name)
            self.assertIn("尚未啟用", strip(rows[0]), name)
        self.assertRegex(strip(self.read("status.html")), r"測試額度[^|]*規劃中，尚未啟用")

    def test_onboarding_no_stale_preview_claims(self):
        # 開發新手包 v0.1 已提供本機預覽、要求 Node 22：入門不得再寫本機預覽準備中或 Node.js 20
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            if os.path.basename(p) == "changelog.html":
                continue
            t = strip(open(p, encoding="utf-8").read())
            self.assertNotIn("本機預覽準備中", t, os.path.basename(p))
            self.assertNotIn("Node.js 20", t, os.path.basename(p))

    def test_example_zip_structure(self):
        """封包結構是開發者照抄的樣板：必備檔、manifest／ops／router 三者一致（spec §5、§7）。"""
        import zipfile
        zf = zipfile.ZipFile(os.path.join(self.site, "downloads", "daily_note-1.2.0.zip"))
        self.addCleanup(zf.close)
        names = zf.namelist()
        # Hub 要求必要檔在 zip 根目錄，不能多包一層資料夾
        self.assertEqual(names.count("manifest.yaml"), 1, names)
        self.assertFalse([n for n in names if n.startswith("daily_note-1.2.0/")], names)
        rel = [n for n in names if not n.endswith("/")]
        for need in ["manifest.yaml", "SKILL.md", "ops.yaml", "env.example", "schemas/request.json",
                     "schemas/response.json", "backend/router.py", "backend/requirements.txt",
                     "frontend/Page.tsx", "frontend/api.ts", "frontend/package.json",
                     "frontend/package-lock.json", "docs/使用者說明.md", "CHANGELOG.md"]:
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
                self.assertEqual(fn, "daily_note-1.2.0.zip")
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
                         "X-Aip-Callback-Token", "X-Aip-Conn-google", "X-Aip-Conn-line",
                         "X-Aip-Company-Admin"}, set())   # v3.3.0 KV 公司共用範圍新增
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

    # ---- 平台工具（v3.10.0）----
    def _tools_md(self):
        """入門〈平台介面〉的〈平台工具〉一節（原稿）。"""
        src = open(os.path.join(DOCS, "入門", "平台介面.md"), encoding="utf-8").read()
        return re.search(r"^## 平台工具\n(.*?)(?=^## )", src, flags=re.S | re.M).group(1)

    def _tools_html(self):
        s = article(self.read("platform-interface.html"))
        return re.search(r'<h2 id="平台工具">.*?(?=<h2 |$)', s, flags=re.S).group(0)

    def test_platform_tools_json_copy(self):
        """工具表的來源是平台匯出的 platform-tools.json。手改複本會讓文件和平台不一致；平台重新匯出時一起換雜湊。"""
        with open(platform_tools_table.JSON_PATH, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(),
                             "185ad63bfcd9e46e575a80c1ad96270292859f0efee9ad607db6fecd1e9d6308")

    def test_platform_tools_tables(self):
        """原稿裡的表格＝由 JSON 產生的結果（改了 JSON 忘了重跑、或手改表格都會紅）；每個工具有起始版本。"""
        data = platform_tools_table.load()
        md = self._tools_md()
        for key, block in platform_tools_table.render(data).items():
            self.assertEqual(platform_tools_table.current(md, key), block, key)
        rows = [strip(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", self._tools_html(), flags=re.S)]
        for item in data["items"].values():
            for t in item["tools"]:
                row = next(r for r in rows if r.strip().split("\n")[:2] == [t["name"], t["title"]])
                self.assertIn(t["since"], row, t["name"])
                self.assertIn(t["description"].split("\n")[0], row, t["name"])

    def test_platform_tools_page(self):
        """開發商只看這一節就要能做出來：流程、每個錯誤碼、上限、不能省的安全說明都要在；內部資訊 0 筆。"""
        html_ = self._tools_html()
        t = strip(html_)
        for w in ("platform_tools", "/v1/tools", "/v1/tools/call", "aiop.confirmTool", "confirm_required", "confirm_id",
                  "準備中", "v3.10.0", "以平台的回應為準", "content_changed", "result_unknown", "沒收到回應",
                  "不確定這個動作有沒有完成", "重送同一個 confirm_id 是安全的", "不能當成指令", "公司管理員",
                  "個人 Google 帳號", "aip_", "版本升級與向下相容", "忽略不認得的欄位", "本機測不到的情況", "demo_only",
                  "60 次", "同時 4 個", "10 分鐘", "5 張", "60 張", "200 筆", "50 封", "30 張", "審核人員", "每個新版本都要審核"):
            self.assertIn(w, t, w)
        for e in platform_tools_table.load()["errors"]:
            self.assertIn(f'<code>{e["code"]}</code>', html_, e["code"])
        # 內部名稱不寫在這裡（本檔是公開的）：由 test_no_internal_names 的本機清單檢查
        for pat in ("倍率", "匯率", "美元", r"US\$", "(?i)migration", "(?i)staffid", "est_usd"):
            self.assertIsNone(re.search(pat, t), pat)

    def test_platform_tools_snippets(self):
        """片段是讀者直接複製的：要能解析；完整迴圈四個檔案都在。"""
        md = self._tools_md()
        for lang, code in re.findall(r"^```(\w+)\n(.*?)^```", md, flags=re.S | re.M):
            if lang == "json":
                json.loads(code)
            elif lang == "python":
                ast.parse(code)
            elif lang == "yaml":
                self.assertEqual(subprocess.run(["ruby", "-ryaml", "-e", "YAML.safe_load(STDIN.read)"], input=code,
                                                text=True, capture_output=True, timeout=30).returncode, 0, code)
        self.assertEqual(re.findall(r"^<!-- loop: (\S+) -->\n\n```", md, flags=re.M),
                         ["manifest.yaml", "ops.yaml", "backend/router.py", "frontend/Page.tsx"])

    def test_platform_tools_other_pages(self):
        """其他頁只放一句話加連結；舊的「寫入前由項目自己確認」要排除平台工具，否則開發商會做出兩次確認。"""
        link = 'href="platform-interface.html#平台工具"'
        for page in ("package-fields.html", "local-dev.html", "first-item.html", "platform-flow.html",
                     "status.html", "page-ui.html", "start.html", "package-and-scan.html"):
            self.assertIn(link, article(self.read(page)), page)
        rows = [strip(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", self.read("status.html"), flags=re.S)]
        self.assertIn("準備中", next(r for r in rows if r.startswith("平台工具") or "\n平台工具" in r[:8]))
        with open(os.path.join(DOCS, "入門", "平台介面.md"), encoding="utf-8") as f:
            t = f.read()
        for old in ("寫入外部、發訊息前先讓使用者看內容並確認，照舊由項目做。", "這個前綴保留給平台工具。"):
            self.assertNotIn(old, t, old)

    def test_platform_tools_review_fixes(self):
        """開發商照文件做會踩到的情況：結果沒有 data、掉回應、讀別人的列號、結果太多、沒開通、錯誤沒附訊息、尚未開放就送審。
        少任何一句，做出的項目會叫使用者重做已完成的動作，或改錯人的資料。"""
        t = strip(self._tools_html())
        for w in ("已完成，但內容無法顯示，請到原本的地方查看，不要重做", "timeout=135", "還不確定有沒有完成，請按「繼續」查結果，先不要重新整理",
                  "查別人或全公司時，列裡沒有 _row；owner 填自己的員工編號時仍會有", "縮短內文或減少欄位", "每位員工最多 5000 筆", "沒有總上限", "404 unknown_tool", "403 item_not_enabled",
                  'body.get("message") or "工具暫時無法使用"', "文件自 v3.10.0 收錄，平台尚未開放", "不能送審", "content_too_large",
                  "平台仍會再跳確認框", "result_line", "模型可能說錯"):
            self.assertIn(w, t, w)
        for w in ("150 張", "收檔 1 個"):
            self.assertNotIn(w, t, w)
        rows = [strip(r).strip().split("\n") for r in re.findall(r"<tr[^>]*>(.*?)</tr>", self._tools_html(), flags=re.S)]
        data = {r[0]: r[-1] for r in rows if len(r) > 1 and r[1] == "business_card_contacts"}
        self.assertNotIn("同 aip_card_list", data["aip_card_append"])
        self.assertIn("新增的列", data["aip_card_append"])
        self.assertIn("那一列", data["aip_card_update_row"])
        self.assertIn("查自己的", data["aip_card_list"])

    def test_platform_tools_summary(self):
        """要確認的工具 ok:true 只代表有執行（寄信可能一封都沒寄成）。結果列要照平台的 summary，不能自己猜。"""
        t = strip(self._tools_html())
        for w in ("summary.status", "summary.text", "只代表動作有執行", "partial", "部分完成", "沒有完成", "讀取類沒有這一欄"):
            self.assertIn(w, t, w)
        code = re.search(r"<!-- loop: backend/router.py -->\n\n```python\n(.*?)^```", self._tools_md(),
                         flags=re.S | re.M).group(1)
        wanted = [n for n in ast.parse(code).body
                  if (isinstance(n, ast.FunctionDef) and n.name == "result_line")
                  or (isinstance(n, ast.Assign) and n.targets[0].id in ("UNSURE", "LABELS"))]
        ns = {}
        exec(compile(ast.Module(body=wanted, type_ignores=[]), "router", "exec"), ns)
        line = ns["result_line"]
        for status, head in (("done", "✓ 已完成"), ("partial", "部分完成"), ("none", "沒有完成"), ("unknown", "結果不明"),
                             ("later_added", "結果不明")):
            got = line("寄信", {"ok": True, "data": {}, "summary": {"status": status, "text": "已寄 0 封"}})
            self.assertTrue(got.startswith(head), status)
            self.assertIn("已寄 0 封", got)

    def test_platform_tools_invalid_args_line(self):
        """invalid_args 的 message 可能是英文技術訊息：使用者只看「參數不正確」，細節只給模型修參數。"""
        code = re.search(r"<!-- loop: backend/router.py -->\n\n```python\n(.*?)^```", self._tools_md(),
                         flags=re.S | re.M).group(1)
        wanted = [n for n in ast.parse(code).body
                  if (isinstance(n, ast.FunctionDef) and n.name in ("result_line", "shorten"))
                  or (isinstance(n, ast.Assign) and n.targets[0].id in ("UNSURE", "LABELS"))]
        ns = {"json": json, "OUTPUT_MAX": 4000}
        exec(compile(ast.Module(body=wanted, type_ignores=[]), "router", "exec"), ns)
        bad = {"ok": False, "error": {"code": "invalid_args", "message": "參數不正確：'cards' is a required property"}}
        self.assertEqual(ns["result_line"]("存進通訊錄", bad), "沒有執行：存進通訊錄。參數不正確")
        self.assertIn("required property", ns["shorten"](bad, ""))

    def _tools_block(self, group, name):
        return re.search(rf"<!-- {group}: {re.escape(name)} -->\n\n```\w+\n(.*?)^```", self._tools_md(),
                         flags=re.S | re.M).group(1)

    def test_platform_tools_blind_test_fixes(self):
        """盲測卡點。斷線後「繼續」是新請求，後端不知道先前掉過回應就會把做過的事說成沒有執行，使用者再做一次。"""
        t = strip(self._tools_html())
        for w in ("lost: true", "不用 AI 的項目", "404 unknown_tool", "一批一張確認單", "完成到第幾批", "不要一次開多張",
                  "先不要重新整理", "只存 confirm_id 與動作名稱", "不跳框，直接回 approved", "才有 150 秒", "npm run new",
                  "保留 pytest"):
            self.assertIn(w, t, w)
        self.assertEqual(re.findall(r"^<!-- form: (\S+) -->\n\n```", self._tools_md(), flags=re.M),
                         ["manifest.yaml", "ops.yaml", "backend/router.py", "frontend/Page.tsx"])
        for name in ("backend/router.py",):
            self.assertIn("lost", self._tools_block("loop", name))
        self.assertIn("lost: true", self._tools_block("loop", "frontend/Page.tsx"))
        code = self._tools_block("form", "backend/router.py")
        keep = [n for n in ast.parse(code).body
                if (isinstance(n, ast.FunctionDef) and n.name in ("why", "outcome"))
                or (isinstance(n, ast.Assign) and n.targets[0].id in ("NOT_OPEN", "UNSURE_LINE", "UNSURE", "NOT_RUN", "LABELS"))]
        ns = {}
        exec(compile(ast.Module(body=keep, type_ignores=[]), "router", "exec"), ns)
        refused = (403, {"error": "tools_disabled", "message": "平台工具目前停用中"})
        self.assertIn("沒有執行", ns["outcome"](*refused, False)["line"])
        for status, body, lost in ((*refused, True), (404, {"error": "unknown_tool"}, True), (410, {"error": "confirm_expired"}, False)):
            got = ns["outcome"](status, body, lost)
            self.assertFalse(got["done"])
            self.assertIn("結果不明", got["line"], body)
        self.assertIn("沒有執行", ns["outcome"](409, {"error": "declined"}, True)["line"])
        for status, done in (("done", True), ("partial", False), ("unknown", False)):
            self.assertIs(ns["outcome"](200, {"ok": True, "summary": {"status": status, "text": "x"}}, False)["done"], done)

    def test_platform_tools_review_round2(self):
        """分批停下後再按若從第 1 批重來會重複寫入；附檔案的兌換會扣點，掉回應不能變成未處理的例外。"""
        t = strip(self._tools_html())
        for w in ("完成到第", "從名單移除", "停用再存", "保留約 45 分鐘", "不要默默刪掉", "版本完全沒宣告 platform_tools 回 403 tools_not_declared",
                  "工具不屬於宣告的代號", "以有沒有 data 判斷，不要看 error.code", "上一筆結果不明，請先查看有沒有完成"):
            self.assertIn(w, t, w)
        for w in ("async def remember", "超過 10 分鐘的也刪掉"):
            self.assertNotIn(w, t, w)
        files = re.search(r"async def call_with_files.*?(?=^```)", self._tools_md(), flags=re.S | re.M).group(0)
        for w in ("timeout=135", "(httpx.HTTPError, ValueError)", "return None"):
            self.assertIn(w, files, w)
        code = self._tools_block("form", "backend/router.py")
        keep = [n for n in ast.parse(code).body
                if (isinstance(n, ast.FunctionDef) and n.name in ("why", "outcome"))
                or (isinstance(n, ast.Assign) and n.targets[0].id in ("NOT_OPEN", "UNSURE_LINE", "UNSURE", "NOT_RUN", "LABELS"))]
        ns = {}
        exec(compile(ast.Module(body=keep, type_ignores=[]), "router", "exec"), ns)
        summary = lambda s: (200, {"ok": True, "summary": {"status": s, "text": "x"}})
        for got, lost, unsure in ((summary("done"), False, False), (summary("partial"), False, True),
                                  (summary("unknown"), False, True), (summary("none"), False, False),
                                  ((409, {"error": "declined"}), False, False), ((403, {"error": "tools_disabled"}), True, True),
                                  ((403, {"error": "tools_disabled"}), False, False), ((410, {"error": "confirm_expired"}), False, True),
                                  ((200, {"ok": False, "error": {"code": "result_unknown"}}), False, True)):
            self.assertIs(ns["outcome"](*got, lost)["unsure"], unsure, (got, lost))

    def test_platform_tools_limits_and_timeouts(self):
        """上限、時限、截斷規則寫錯，開發商會把讀取放在撐不到的端點、或以為被截掉的內容已完整寫入。"""
        t = strip(self._tools_html())
        for w in ("保留中的單", "讀取逾時，可稍後再試", "意思", "非 read 端點", "read 端點 60 秒", "確認後執行時", "256KB", "413",
                  "對話太長", "最舊的完整回合", "最多 12 組", "0–3650", "主旨 200 字", "內文 4000 字", "每格 2000 字",
                  "確認框顯示截斷後的內容", "審核身分（", "測試身分（"):
            self.assertIn(w, t, w)
        self.assertNotIn("平台的 message", t)
        md = self._tools_md()
        code = re.search(r"<!-- loop: backend/router.py -->\n\n```python\n(.*?)^```", md, flags=re.S | re.M).group(1)
        fn = next(n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef) and n.name == "shorten")
        ns = {"json": json, "OUTPUT_MAX": 400}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "router", "exec"), ns)
        rows = [{"姓名": f"客{i}", "備註": "x" * 50} for i in range(30)]
        got = json.loads(ns["shorten"]({"ok": True, "data": {"added": 30, "rows": rows}}, ""))
        self.assertEqual(got["data"]["added"], 30)
        flow = strip(article(self.read("platform-flow.html")))
        self.assertIn("每個新版本都要審核", flow)
        self.assertNotIn("多宣告", t + flow)

    def test_platform_tools_marked_pending(self):
        """平台還沒開放：任何一處提到平台工具都要看得出是準備中，否則開發商會拿去送審。"""
        for p in sorted(glob.glob(os.path.join(DOCS, "入門", "*.md"))):
            with open(p, encoding="utf-8") as f:
                src = f.read()
            if p.endswith("平台介面.md"):
                src = src.replace(self._tools_md(), "")
                head = next(x for x in src.splitlines() if x.startswith("> **現在可用與準備中。**"))
                self.assertIn("平台工具", head.split("仍準備中的是")[1].split("。")[0])
            for n, line in enumerate(src.splitlines(), 1):
                if "#平台工具)" in line and not p.endswith("目前開放狀態.md"):
                    self.assertIn("準備中", line, f"{os.path.basename(p)}:{n}")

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
                          "package-and-scan.html", "package-fields.html", "local-dev.html"])

    def test_phase2_stale_terms_gone(self):
        banned = ["底線換連字號", "/v1/hsr-trip-prep", "專屬的分支", "合併到主線", "不用宣告"]
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            if os.path.basename(p) == "changelog.html":
                continue
            text = strip(open(p, encoding="utf-8").read())
            self.assertEqual([w for w in banned if w in text], [], os.path.basename(p))

    def test_index_cards_no_repeat(self):
        # be3ab69 修過、v3.0.0 改名時又回退：前綴與入門 summary 各寫一次「交封包」
        for d in re.findall(r'<span class="card-d">(.*?)</span>', self.read("index.html")):
            self.assertLessEqual(d.count("交封包"), 1, d)

    def test_no_hub_term(self):
        # 對外一律稱「平台」；GitHub／HubSpot 不算
        for p in sorted(glob.glob(os.path.join(self.site, "*.html"))):
            if os.path.basename(p) == "changelog.html":
                continue
            text = strip(open(p, encoding="utf-8").read())
            self.assertEqual(re.findall(r"(?<![A-Za-z])Hub(?![A-Za-z])", text), [], os.path.basename(p))

    def test_local_dev_google_header(self):
        """v3.6.0：本機預覽帶 Google 連線標頭的說明（token 來源、沒填的 409、LINE 不帶、第二個範例）要寫在本機開發頁。"""
        t = strip(self.read("local-dev.html"))
        for w in ["Google 連線標頭在本機", "conn.google", "aiop.local.json", "請先連結 Google", "不帶 X-Aip-Conn-line", "drive_folders"]:
            self.assertIn(w, t, w)
        self.assertEqual(t.count("不帶 X-Aip-Conn-line"), 2)   # 差異表列與說明表各一次
        # 第二個範例放在開發新手包，下載頁與範例目錄不收
        self.assertNotIn("drive_folders", strip(self.read("downloads.html")))
        self.assertFalse(os.path.exists(os.path.join(DOCS, "範例", "drive_folders")))

    def test_google_conn_header_open(self):
        """v3.6.0：Google 連線標頭已開放；v3.8.11 起 LINE 也已開放，不得再有「連線標頭準備中」的句子。"""
        pi = strip(self.read("platform-interface.html"))
        for w in ["請先連結 Google", "Google 帳號連線有多個，請先在設定選擇要使用的帳號", "此項目未宣告 Google 權限",
                  "此項目要求的 Google 權限不開放", "google_scopes 整包", "不會送到你的後端", "不用列在 network.allow"]:
            self.assertIn(w, pi, w)
        st = strip(self.read("status.html"))
        self.assertIn("Google 與 LINE 連線標頭已開放", st)
        self.assertIn("驗證過的是 gdrive", st)
        self.assertNotIn("連線標頭屬準備中", st)
        for p in sorted(glob.glob(os.path.join(DOCS, "入門", "*.md"))):   # 入門各頁；歷次版本說明與修訂對照是歷史紀錄，不查
            slug = re.search(r"^slug:\s*(\S+)", open(p, encoding="utf-8").read(), flags=re.M).group(1)
            name = slug + ".html"
            t = strip(self.read(name))
            for sent in re.split(r"[。\n]", t):
                if "準備中" in sent and re.search(r"連線標頭|連線宣告|X-Aip-Conn", sent):
                    self.fail(f"{name}：連線標頭已全數開放，不應再標準備中：{sent[:60]}")

    def test_scan_report_presentation(self):
        """v3.6.2：開發商照掃描報告修封包；報告多出的一列、訊息原文、測試未通過的格式要與平台畫面一致，否則會以為平台能力建議是退件原因。"""
        s = article(self.read("package-and-scan.html"))
        sec = re.search(r'<h2 id="平台掃描的項目">.*?(?=<h2\b)', s, flags=re.S).group(0)
        tbl = re.search(r"<table>.*?</table>", sec, flags=re.S).group(0)
        rows = [(strip(a), strip(b)) for a, b in re.findall(r"<tr[^>]*>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", tbl, flags=re.S)]
        self.assertEqual([a for a, _ in rows], ["封包結構", "禁放檔案", "寫死金鑰", "危險呼叫", "相依套件", "API 門禁", "測試", "畫面規則", "平台能力建議"])
        for w in ["不是檢查項目", "只有警告", "不影響掃描結果"]:
            self.assertIn(w, rows[-1][1], w)
        for hid in ["程式中的外部網域", "測試未通過時的報告", "平台能力建議"]:
            self.assertIn(f'<h3 id="{hid}">', sec, hid)
        t = strip(sec)
        for w in ["程式中出現外部網域 <網域>，請確認已列在 manifest.yaml 的 network.allow",
                  "其中之一，而且已列在 network.allow 時，不再出這一句", "其他網域即使已列在 network.allow，仍會出這一句",
                  "N 是這個服務的變數總數",
                  "測試未通過：<測試名>", "期望：", "實得：", "錯誤訊息：<斷言原文>", "另有 N 個測試未通過（只列前 10 個）", "（前段已截斷）", "最長 2KB",
                  "沒有建議時不出現這一列", "api.openai.com", "api.search.brave.com", "places.googleapis.com", "OPENAI", "BRAVE", "PLACES", "AZURE",
                  "network.allow 的 <網域> 平台能力已涵蓋。建議改用平台能力 ${AIP_CALLBACK_URL}/cap/<能力>（帶 X-Aip-Callback-Token，不用自備金鑰）。只是提醒，不影響上架。",
                  "<變數名> 看起來是自備 <服務名> 的設定，平台能力已涵蓋。"]:
            self.assertIn(w, t, w)
        pf = strip(article(self.read("platform-flow.html")))
        for w in ["看起來是自備 <服務名> 的設定：平台不提供，要自己填；建議改用平台能力 /cap/<能力>（不用自備金鑰）。", "照常可以送出"]:
            self.assertIn(w, pf, w)

    def test_allowlist_appendix(self):
        """v3.6.2：附錄的允許清單是開發商挑套件的依據；少列一個，開發商會以為用了就被警告。pytest 與 @testing-library/dom 是範本每次都用到的兩個。"""
        s = article(self.read("package-and-scan.html"))
        sec = re.search(r'<h2 id="附錄相依套件允許清單">.*', s, flags=re.S).group(0)
        py = re.findall(r"<code>(.*?)</code>", re.search(r'<h3 id="python">.*?</table>', sec, flags=re.S).group(0))
        npm = [html.unescape(x) for x in re.findall(r"<code>(.*?)</code>", re.search(r'<h3 id="npm">.*?</table>', sec, flags=re.S).group(0))]
        self.assertEqual([len(py), len(npm)], [32, 26])
        self.assertEqual([len(set(py)), len(set(npm))], [32, 26])   # 沒有重複
        self.assertEqual(py, sorted(py))
        self.assertEqual(npm, sorted(npm))
        self.assertIn("pytest", py)
        self.assertIn("@testing-library/dom", npm)
        self.assertEqual([x for x in py if x.startswith("pytest")], ["pytest"])   # 只收 pytest 本身，外掛不在清單內
        self.assertIn("比對的是完整的套件名稱", strip(sec))
        self.assertNotIn("其他 @testing-library/ 開頭", strip(sec))   # 會被讀成整組都不在清單；清單其實有 react、user-event
        self.assertEqual([x for x in npm if x.startswith("@testing-library/")], ["@testing-library/dom", "@testing-library/react", "@testing-library/user-event"])
        # 自帶金鑰的範例正好會觸發平台能力建議：兩頁要互相指得到，不然開發商照範例寫卻看到警告
        pi = article(self.read("platform-interface.html"))
        self.assertIn('href="package-and-scan.html#平台能力建議"', pi)
        self.assertIn("這只是提醒，不影響掃描結果", strip(pi))

    def test_google_409_details_verbatim(self):
        """v3.6.1：〈Google 連線的 409〉表列的 detail 是使用者實際看到的字，工具頁會拿來比對或顯示；須與平台回的四句逐字相同、不多不少。"""
        s = article(self.read("platform-interface.html"))
        sec = re.search(r'<h3 id="google-連線的-409">.*?(?=<h[23]\b)', s, flags=re.S).group(0)
        rows = re.findall(r"<tr[^>]*>\s*<td><code>(.*?)</code></td>\s*<td>(.*?)</td>", sec, flags=re.S)
        self.assertEqual(sorted(html.unescape(d) for d, _ in rows), sorted([
            "請先連結 Google", "Google 帳號連線有多個，請先在設定選擇要使用的帳號",
            "此項目未宣告 Google 權限", "此項目要求的 Google 權限不開放"]))
        why = {html.unescape(d): strip(w) for d, w in rows}
        self.assertIn("測試員工", why["請先連結 Google"])
        self.assertIn("公司層級的 Google 連線", why["Google 帳號連線有多個，請先在設定選擇要使用的帳號"])
        self.assertIn("google_scopes", why["此項目未宣告 Google 權限"])
        self.assertIn("未開放的範圍", why["此項目要求的 Google 權限不開放"])

    def test_google_outage_is_not_409(self):
        """Google 故障／限流是 502（逾時 504），稍後重試；寫成 409「請先連結 Google」會讓開發商叫使用者白白重新授權。"""
        s = article(self.read("platform-interface.html"))
        sec = strip(re.search(r'<h3 id="google-連線的-409">.*?(?=<h[23]\b)', s, flags=re.S).group(0))
        for w in ["限流（5xx 或 429）", "不是 409", "504 服務回應逾時", "不要引導使用者重新連結", "授權已失效"]:
            self.assertIn(w, sec, w)
        self.assertNotIn("平台換不到", sec)
        rows = {(a, strip(d)): strip(w) for a, d, w in
                re.findall(r"<tr[^>]*>\s*<td>(\d{3})</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>", s, flags=re.S)}
        self.assertIn("Google 故障、限流", rows[("502", "服務暫時無法使用")])
        self.assertIn("等 Google 回應逾時", rows[("504", "服務回應逾時")])

    def test_local_preview_google_scope_not_allowed(self):
        """v3.6.1：本機預覽對 google_scopes 的三關與平台同序（沒宣告 → 未開放 → 沒填 token）；少寫「未開放」這關，開發商會以為本機綠＝上平台也綠。"""
        s = article(self.read("local-dev.html"))
        sec = re.search(r'<h2 id="google-連線標頭在本機">.*?(?=<h2\b)', s, flags=re.S).group(0)
        rows = [(strip(a), strip(b)) for a, b in re.findall(r"<tr[^>]*>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", sec, flags=re.S)]
        idx = lambda w: [i for i, (_, b) in enumerate(rows) if w in b]
        no_scope, not_allowed, not_linked = idx("此項目未宣告 Google 權限"), idx("此項目要求的 Google 權限不開放"), idx("請先連結 Google")
        self.assertEqual([len(no_scope), len(not_allowed), len(not_linked)], [1, 1, 1], rows)
        self.assertLess(no_scope[0], not_allowed[0])
        self.assertLess(not_allowed[0], not_linked[0])
        cond, what = rows[not_allowed[0]]
        self.assertIn("平台未開放的範圍", cond)
        for w in ['{"detail":"此項目要求的 Google 權限不開放"}', "請求不送到後端", "conn.google 有沒有填都一樣"]:
            self.assertIn(w, what, w)
        self.assertIn("先於下面三列", rows[no_scope[0]][1])
        for i in (not_linked[0], [i for i, (_, b) in enumerate(rows) if "轉給後端時帶" in b][0]):
            self.assertIn("都在開放範圍內", rows[i][0])
        self.assertIn("寫了平台未開放的範圍回 409「此項目要求的 Google 權限不開放」", strip(s))   # 差異表
        self.assertIn("本機預覽同樣回 409", strip(self.read("package-fields.html")))
        pi = article(self.read("platform-interface.html"))
        t409 = re.search(r'<h3 id="google-連線的-409">.*?(?=<h[23]\b)', pi, flags=re.S).group(0)
        why = {html.unescape(d): strip(w) for d, w in re.findall(r"<tr[^>]*>\s*<td><code>(.*?)</code></td>\s*<td>(.*?)</td>", t409, flags=re.S)}
        self.assertIn("本機預覽也會回同一句", why["此項目要求的 Google 權限不開放"])
        self.assertIn("本機預覽不會遇到", why["Google 帳號連線有多個，請先在設定選擇要使用的帳號"])

    def test_llm_model_default_and_allowed(self):
        """開發商要看得到預設模型、可指定的模型、清單外怎麼回，想固定模型要寫明 model；與本機開發頁（能力表產生）一致。"""
        s = self.read("platform-interface.html")
        models = {"gpt-6-luna", "gpt-5.6-luna", "gpt-6.1-terra"}
        t = strip(s)
        for w in ["省略 model 時使用預設模型 gpt-6-luna", "想固定用某個模型，就在每次呼叫寫明 model", "400 model_not_allowed",
                  "平台不會改用預設模型", "可指定的模型與預設模型可能調整", "以回應的 model 欄為準"]:
            self.assertIn(w, t, w)
        local = strip(self.read("local-dev.html"))
        self.assertIn("llm 可用模型：gpt-6-luna、gpt-5.6-luna、gpt-6.1-terra（省略 model → gpt-6-luna）", local)
        self.assertEqual(set(re.findall(r"gpt-[0-9][\w.-]*[a-z]", t)), models)

    def _section(self, title):
        src = open(os.path.join(DOCS, "入門", "平台介面.md"), encoding="utf-8").read()
        return re.search(rf"^### {title}\n(.*?)(?=^##)", src, flags=re.S | re.M).group(1)

    def test_llm_model_section(self):
        """舊版本仍是 4000、純文字仍是 60000：漏寫的話，開發商照 16000／120000 設計，上線後輸出被截、請求被拒。"""
        t = self._section("選模型、推理強度與輸出上限")
        for w in ["`none`、`low`、`medium`、`high`", "上限 16000 只適用重新上傳並上架的版本", "仍以 4000 計", "省略時是 4000",
                  "不延續先前的推理", "/v1/capabilities/llm/models", "每次請求最多 5 次", "純文字仍是 60000", "local-dev.html#平台能力表"]:
            self.assertIn(w, t, w)

    def test_default_model_change_notice(self):
        """預設模型更換不需重新上架就生效（和 16000 的規則相反）：沒寫清楚，已上架項目的行為會在開發商不知情下改變。"""
        with open(os.path.join(DOCS, "項目開發規格-承包商版.md"), encoding="utf-8") as f:
            note = next(x for x in f.read().splitlines() if x.startswith("> **v3.11.0**"))
        for t in (self._section("選模型、推理強度與輸出上限"), note):
            for w in ["已上架、沒指定 `model` 的項目也自動改用", "不需要重新上架", '`model: "gpt-5.6-luna"` 後上傳新版本']:
                self.assertIn(w, t, w)

    def test_llm_default_null(self):
        """default 為 null 時不帶 model 會失敗：寫反了，開發商的退路剛好是必定失敗的那一條。"""
        t = self._section("選模型、推理強度與輸出上限")
        for w in ["不帶 `model` 的呼叫會失敗", "從 `models` 挑一個指定", "`models` 是空的代表目前沒有可用的模型", 'body["model"] = ids[0]']:
            self.assertIn(w, t, w)
        self.assertNotIn("這時不要帶 `model`", t)

    def test_llm_image_section(self):
        t = self._section("看圖")
        for w in ["256 KB", "aiop.upload", "(#檔案存放)", "最多 4 張", "5 MiB", "image/png", "image/jpeg", "每一輪都重複計費", "去掉拍攝資訊"]:
            self.assertIn(w, t, w)
        self.assertNotIn("圖片與檔案不支援", open(os.path.join(DOCS, "入門", "平台介面.md"), encoding="utf-8").read())

    def test_write_endpoint_capabilities(self):
        """網址與查詢限制漏寫，對話項目上線後抓網頁一律被擋；user_message 放了模型內容，限制就失效。"""
        t = self._section("對話端點抓網頁")
        for w in ["url_not_allowed", "user_message", "只放使用者親手輸入的文字", "24 小時", "不要交給模型抄寫", "同一位使用者與同一個項目",
                  "須先經 `search`", "新的 `ref`"]:
            self.assertIn(w, t, w)
        t = self._section("對話端點的搜尋與地點查詢")
        for w in ["Email", "台灣手機號碼", "身分證字號", "400 `personal_data_in_query`", "2026-09-15"]:
            self.assertIn(w, t, w)
        t = self._section("在 write 端點使用平台能力")
        for w in ["`llm`、`search`、`fetch`、`places`、`ocr`", "(#對話端點抓網頁)", "(#對話端點的搜尋與地點查詢)", "(#費用)"]:
            self.assertIn(w, t, w)
        fields = open(os.path.join(DOCS, "入門", "封包欄位定義.md"), encoding="utf-8").read()
        self.assertNotIn("目前只有 `llm`", fields)
        self.assertIn("platform-interface.html#在-write-端點使用平台能力", fields)

    def test_capability_errors_and_fees(self):
        t = self._section("能力錯誤的處理")
        for w in ["model_not_allowed", "model_unsupported", "model_retired", "input_too_long", "bad_image", "image_too_large",
                  "body_timeout", "personal_data_in_query", "url_not_allowed"]:
            self.assertIn(f"`{w}`", t, w)
        t = self._section("費用")
        for w in ["快取寫入價", "照扣上限", "本身不收費", "不要對使用者說「不會扣點」", "US$0.005808", "US$0.032"]:
            self.assertIn(w, t, w)

    def test_capability_snippets(self):
        """貼用的 Python 範例要能編譯。"""
        src = open(os.path.join(DOCS, "入門", "平台介面.md"), encoding="utf-8").read()
        found = dict(re.findall(r"^<!-- cap: (\w+) -->\n\n```python\n(.*?)^```", src, flags=re.S | re.M))
        self.assertEqual(sorted(found), ["errors", "fetch", "image", "models"])
        for name, code in found.items():
            compile(code, name, "exec")

    def test_status_has_line_conn(self):
        t = strip(self.read("status.html"))
        self.assertIn("conn: line", t)
        self.assertIn("使用者自備的其他服務金鑰", t)


DEPLOY_SH = os.path.join(HERE, "deploy-docs-s3.sh")
UTF8 = "en_US.UTF-8"   # 這台 /bin/bash 3.2 在 UTF-8 下會把緊接的全形字吃進變數名（B1）；測試一律在 UTF-8 下跑

FAKE_BUILD = r'''import os, sys
open(os.environ["FAKE_BUILD_MARK"], "a").write("called\n")
if os.environ.get("FAKE_ORDER_LOG"):
    open(os.environ["FAKE_ORDER_LOG"], "a").write("site\n")
prefix = sys.argv[sys.argv.index("--publish") + 1]
pub = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site-publish")
d = os.path.join(pub, prefix)
os.makedirs(os.path.join(d, "guide"), exist_ok=True)
os.makedirs(os.path.join(d, "assets"), exist_ok=True)
for i in range(int(os.environ["FAKE_N_HTML"])):
    open(os.path.join(d, "guide/p0.html" if i == 0 else f"p{i}.html"), "w").write("x")
open(os.path.join(d, "assets", "site.css"), "w").write("x")
if os.environ.get("FAKE_ENTRY", "1") == "1":
    open(os.path.join(pub, prefix + ".html"), "w").write("x")
'''
# 假 build.py：記順序；FAKE_SPEC_FAIL=1 模擬產 PDF 失敗；否則在 repo 根寫出 PDF／Word
FAKE_SPEC_BUILD = r'''import os, sys
if os.environ.get("FAKE_ORDER_LOG"):
    open(os.environ["FAKE_ORDER_LOG"], "a").write("spec " + " ".join(sys.argv[1:]) + "\n")
if os.environ.get("FAKE_SPEC_FAIL") == "1":
    sys.exit("pandoc 失敗")
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.environ.get("FAKE_SPEC_EMPTY") != "1":
    for ext in ("pdf", "docx"):
        open(os.path.join(root, "項目開發規格-承包商版." + ext), "w").write("x")
'''
FAKE_SCP = r'''import os, shutil, sys, tarfile
src, dst = sys.argv[-2], os.path.join(os.environ["FAKE_REMOTE_HOME"], sys.argv[-1].split(":", 1)[1])
open(os.environ["FAKE_SCP_LOG"], "a").write(sys.argv[-1] + "\n")
if os.environ.get("FAKE_DROP_ONE") == "1":   # 模擬傳輸／解壓不完整：少一頁
    with tarfile.open(src) as t, tarfile.open(dst, "w:gz") as o:
        dropped = False
        for m in t.getmembers():
            if not dropped and m.isfile() and m.name.endswith(".html") and "/" in m.name:
                dropped = True
                continue
            o.addfile(m, t.extractfile(m) if m.isfile() else None)
else:
    shutil.copy(src, dst)
'''
FAKE_SSH = '#!/bin/bash\nexec env HOME="$FAKE_REMOTE_HOME" /bin/bash -c "${@: -1}"\n'
FAKE_AWS = r'''import json, os, sys
a = sys.argv[1:]
open(os.environ["FAKE_AWS_LOG"], "a").write(json.dumps(a) + "\n")
if a[:2] == ["s3", "ls"] and (a[2:3] != [os.environ["FAKE_LS_EXPECT"]] or "--recursive" not in a):
    print(f"fake aws: s3 ls 參數不對：{a}", file=sys.stderr)   # 拿掉 --recursive 或目的地寫錯 → 失敗
    sys.exit(2)
elif a[:2] == ["s3", "ls"] and os.environ.get("FAKE_LS_RAW"):   # 模擬 ls 輸出格式改變
    print(os.environ["FAKE_LS_RAW"])
elif a[:2] == ["s3", "ls"] and os.environ.get("FAKE_LS_ERR"):   # 模擬權限錯誤：rc=1、stderr 有字
    print(os.environ["FAKE_LS_ERR"], file=sys.stderr)
    sys.exit(1)
elif a[:2] == ["s3", "ls"]:
    keys = [k for k in os.environ.get("FAKE_ONLINE", "").split("\n") if k]
    if not keys:
        sys.exit(1)   # 模擬 awscli 對空前綴：rc=1、無輸出
    pfx = a[2][len("s3://bkt/"):]
    for k in keys:
        if k.startswith(pfx):   # 照真實 CLI：只回該前綴底下的 key
            print(f"2026-12-01 10:00:00       1234 {k}")
elif a[:1] == ["cloudfront"]:
    print("INVFAKE")
'''


def wr(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def rd(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def local_pages(n=18):
    return ["guide/p0.html"] + [f"p{i}.html" for i in range(1, n)]


class DeployScript(unittest.TestCase):
    """deploy-docs-s3.sh 的 HTML 同步帶 --delete（會刪 S3 檔）。每個案例在隔離的暫存 repo 裡跑腳本的副本，
    ssh／scp／aws／build_site.py 都是假的；不碰真實 repo、真實設定檔與網路。"""
    SCRIPT = None   # mutation 用：子類別放改壞的腳本文字

    def script_text(self):
        return self.SCRIPT if self.SCRIPT is not None else rd(DEPLOY_SH)

    def run_deploy(self, prefix="documents", conf_prefix=True, env=None, n_html=18, entry=True,
                   online=None, drop_one=False, origin_broken=False, old_python=False, stale_spec=False):
        """回傳 (CompletedProcess, aws 呼叫清單, build_site 有沒有被呼叫, repo 的 tag, scp 目的檔名, 遠端家目錄剩下的檔)。"""
        with tempfile.TemporaryDirectory() as root:
            j = lambda *p: os.path.join(root, *p)  # noqa: E731
            repo, binp, rhome, tmp = j("repo"), j("bin"), j("rhome"), j("tmp")
            for p in (j("repo", "build-spec"), binp, rhome, tmp, j("home")):
                os.makedirs(p)
            wr(j("gitconfig"), "")
            base = {"PATH": f"{binp}:/usr/bin:/bin", "HOME": j("home"), "TMPDIR": tmp, "LANG": UTF8, "LC_ALL": UTF8,
                    "GIT_CONFIG_GLOBAL": j("gitconfig"), "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
            git = lambda *a: subprocess.run(["/usr/bin/git", *a], env=base, check=True, capture_output=True,  # noqa: E731
                                            text=True, stdin=subprocess.DEVNULL, timeout=60).stdout
            with open(j("repo", "build-spec", "deploy-docs-s3.sh"), "w", encoding="utf-8") as f:
                f.write(self.script_text())
            wr(j("repo", "build-spec", "build_site.py"), FAKE_BUILD)
            wr(j("repo", "build-spec", "build.py"), FAKE_SPEC_BUILD)
            wr(j("repo", "項目開發規格-承包商版.md"), '<p class="meta">測試 v9.9.9</p>\n')
            wr(j("repo", ".gitignore"), "site-publish/\n*.pdf\n*.docx\n")
            git("init", "-q", "--bare", "-b", "main", j("origin.git"))
            git("init", "-q", "-b", "main", repo)
            git("-C", repo, "add", ".")
            git("-C", repo, "commit", "-q", "-m", "t")
            git("-C", repo, "remote", "add", "origin", j("origin.git"))
            git("-C", repo, "push", "-q", "-u", "origin", "main")
            if stale_spec:   # 上次建好、留在 repo 根的 PDF／Word（gitignore，工作區仍算乾淨）
                for ext in ("pdf", "docx"):
                    wr(j("repo", "項目開發規格-承包商版." + ext), "old")
            if origin_broken:
                git("-C", repo, "remote", "set-url", "origin", j("no-such-origin.git"))
            for name, body in (("scp", FAKE_SCP), ("aws", FAKE_AWS)):
                wr(j("bin", name), f"#!{sys.executable}\n" + body)
            wr(j("bin", "ssh"), FAKE_SSH)
            if old_python:   # 模擬 PATH 上的 python3 是 3.11 以下：只有版本檢查回 1，其餘照常
                wr(j("bin", "python3"), '#!/bin/bash\n[ "$1" = -c ] && [[ "$2" == *version_info* ]] && exit 1\n'
                   f'exec {sys.executable} "$@"\n')
                os.chmod(j("bin", "python3"), 0o755)
            else:
                os.symlink(sys.executable, j("bin", "python3"))
            for name in ("scp", "aws", "ssh"):
                os.chmod(j("bin", name), 0o755)
            conf = j("deploy.conf")
            with open(conf, "w", encoding="utf-8") as f:
                f.write("DEPLOY_HOST=invalid.invalid\nDEPLOY_KEY=/nonexistent\nBUCKET=bkt\nDIST_ID=DISTX\n"
                        "SITE_URL=https://example.invalid\n" + (f"PREFIX='{prefix}'\n" if conf_prefix else ""))
            if online is None:
                online = [f"{prefix}/{p}" for p in local_pages(n_html)] + [f"{prefix}/assets/site.css"]
            run_env = {**base, "DOCS_DEPLOY_CONF": conf, "FAKE_BUILD_MARK": j("build.mark"), "FAKE_N_HTML": str(n_html),
                       "FAKE_ENTRY": "1" if entry else "0", "FAKE_REMOTE_HOME": rhome, "FAKE_AWS_LOG": j("aws.log"),
                       "FAKE_SCP_LOG": j("scp.log"), "FAKE_ONLINE": "\n".join(online),
                       "FAKE_LS_EXPECT": f"s3://bkt/{prefix}/",
                       "FAKE_DROP_ONE": "1" if drop_one else "0", **(env or {})}
            r = subprocess.run(["/bin/bash", j("repo", "build-spec", "deploy-docs-s3.sh")], cwd=repo, env=run_env,
                               capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
            calls = [json.loads(l) for l in rd(j("aws.log")).splitlines()] if os.path.exists(j("aws.log")) else []
            scp = rd(j("scp.log")).split() if os.path.exists(j("scp.log")) else []
            return r, calls, os.path.exists(j("build.mark")), git("-C", repo, "tag", "-l").split(), scp, os.listdir(rhome)

    @staticmethod
    def mutating(calls):
        return [c for c in calls if c[:2] != ["s3", "ls"]]

    def test_deploy_rejects_bad_prefix(self):
        """PREFIX 拼進 S3 路徑與 --delete 範圍：壞值在 git／建站／網路之前擋下。"""
        for bad in ["/", ".", "..", "a/b", "doc s", "*", "-x", "Docs", "documents\n"]:
            r, calls, built, tags, _, _ = self.run_deploy(prefix=bad)
            self.assertNotEqual(r.returncode, 0, repr(bad))
            self.assertIn("PREFIX", r.stderr, repr(bad))
            self.assertFalse(built, repr(bad))
            self.assertEqual(calls, [], repr(bad))
        # origin 壞掉：若檢查排在 git fetch 之後，這裡會先死在 git 而不是 PREFIX
        r, calls, built, _, _, _ = self.run_deploy(prefix="a/b", origin_broken=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("PREFIX", r.stderr)
        self.assertNotIn("fatal", r.stderr)
        self.assertFalse(built)

    def test_deploy_builds_pdf_before_site(self):
        """下載區 PDF／Word 是未追蹤產物：發版（含 DRYRUN）先跑 build.py（帶封面版本號），再建站。"""
        for dry in ("", "1"):
            with tempfile.TemporaryDirectory() as t:
                log = os.path.join(t, "order.log")
                r, calls, built, _, _, _ = self.run_deploy(env={"FAKE_ORDER_LOG": log, "DRYRUN": dry})
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(rd(log).splitlines(), ["spec --version v9.9.9", "site"], dry)
                self.assertIn("項目開發規格-承包商版.pdf", r.stdout)

    def test_deploy_stops_when_pdf_build_fails(self):
        """build.py 失敗或沒產出檔案：不建站、不碰 S3、不打 tag。"""
        for env in ({"FAKE_SPEC_FAIL": "1"}, {"FAKE_SPEC_EMPTY": "1"}):
            for stale in (False, True):   # 留有上次的舊檔也不能過
                r, calls, built, tags, scp, _ = self.run_deploy(env=env, stale_spec=stale)
                self.assertNotEqual(r.returncode, 0, (env, stale))
                self.assertFalse(built, (env, stale))
                self.assertEqual((calls, tags, scp), ([], [], []), (env, stale))

    def test_deploy_requires_python_312(self):
        r, calls, built, tags, _, _ = self.run_deploy(old_python=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("3.12", r.stderr)
        self.assertFalse(built)
        self.assertEqual((calls, tags), ([], []))

    def test_deploy_prefix_env_not_leaked(self):
        """設定檔沒寫 PREFIX 時，shell 環境的 PREFIX 不得漏進來（--delete 會指到同桶別的前端）。"""
        r, calls, _, _, _, _ = self.run_deploy(conf_prefix=False, env={"PREFIX": "otherapp"})
        self.assertEqual(r.returncode, 0, r.stderr)
        paths = [a for c in calls for a in c if a.startswith("s3://") or a.startswith("/")]
        self.assertTrue(paths)
        self.assertEqual([p for p in paths if "otherapp" in p or "documents" not in p], [])

    def test_deploy_dryrun_values(self):
        for v in ["true", "yes"]:
            r, calls, built, tags, _, _ = self.run_deploy(env={"DRYRUN": v})
            self.assertNotEqual(r.returncode, 0, v)
            self.assertIn("DRYRUN", r.stderr, v)
            self.assertEqual((calls, built, tags), ([], False, []), v)
        r, calls, _, tags, _, _ = self.run_deploy(env={"DRYRUN": "1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        s3 = [c for c in calls if c[:2] in (["s3", "sync"], ["s3", "cp"])]
        self.assertEqual(len(s3), 3)
        self.assertTrue(all("--dryrun" in c for c in s3), s3)
        self.assertFalse([c for c in calls if c[0] == "cloudfront"])
        self.assertEqual(tags, [])
        r, calls, _, tags, _, _ = self.run_deploy()
        self.assertEqual(r.returncode, 0, r.stderr)
        s3 = [c for c in calls if c[:2] in (["s3", "sync"], ["s3", "cp"])]
        self.assertEqual(len(s3), 3)
        self.assertFalse([c for c in s3 if "--dryrun" in c])
        self.assertTrue([c for c in calls if c[0] == "cloudfront"])
        self.assertEqual(tags, ["docs-v9.9.9"])

    def test_deploy_local_guards(self):
        """本機產物頁數低於下限或缺入口頁：連 aws 都不能碰。"""
        for kw in ({"n_html": 9}, {"entry": False}):
            r, calls, _, tags, scp, _ = self.run_deploy(**kw)
            self.assertNotEqual(r.returncode, 0, kw)
            self.assertEqual((calls, tags, scp), ([], [], []), kw)

    def test_deploy_remote_count_mismatch(self):
        """遠端解壓少一頁：就算允許刪除，也不得有任何變更 S3 的 aws 呼叫。"""
        r, calls, _, tags, _, _ = self.run_deploy(drop_one=True, env={"DOCS_MAX_DELETE": "5"})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("遠端解壓後", r.stderr)
        self.assertEqual((self.mutating(calls), tags), ([], []))

    def test_deploy_delete_confirmation(self):
        """線上有、這次沒有的 HTML 要先列出來；數量超過 DOCS_MAX_DELETE 就不得變更 S3。"""
        extra = ["documents/old page.html", "documents/ch2.html", "documents/appendix/a.html"]
        noise = ["documents/assets/site.css", "otherapp/x.html", "documents-old/y.html"]
        online = [f"documents/{p}" for p in local_pages()] + extra + noise
        r, calls, _, tags, _, _ = self.run_deploy(online=online)
        out = r.stdout + r.stderr
        self.assertNotEqual(r.returncode, 0)
        for k in extra:
            self.assertIn("會刪除：" + k, out, k)
        for k in noise:
            self.assertNotIn("會刪除：" + k, out, k)
        self.assertEqual((self.mutating(calls), tags), ([], []))
        r, calls, _, _, _, _ = self.run_deploy(online=online, env={"DOCS_MAX_DELETE": "2"})
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.mutating(calls), [])
        r, calls, _, tags, _, _ = self.run_deploy(online=online, env={"DOCS_MAX_DELETE": "3"})
        self.assertEqual(r.returncode, 0, r.stderr)
        html = [c for c in calls if c[:2] == ["s3", "sync"] and "*.html" in c and "--include" in c]
        self.assertEqual(len(html), 1)
        self.assertIn("--delete", html[0])
        self.assertEqual(tags, ["docs-v9.9.9"])
        r, calls, _, tags, _, _ = self.run_deploy(online=online, env={"DRYRUN": "1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        for k in extra:
            self.assertIn("會刪除：" + k, r.stdout + r.stderr, k)
        s3 = [c for c in calls if c[:2] in (["s3", "sync"], ["s3", "cp"])]
        self.assertTrue(s3 and all("--dryrun" in c for c in s3), s3)
        self.assertEqual(tags, [])
        # 線上只有非 HTML → 沒有要刪的 HTML，不中止
        r, _, _, _, _, _ = self.run_deploy(online=["documents/assets/site.css"])
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_deploy_ls_output_guards(self):
        """ls 輸出看不懂、或 key 不在前綴底下：清單會靜默變空，不能當成「沒有要刪的」，要中止。"""
        ok = "".join(f"2026-12-01 10:00:00       1234 documents/{p}\n" for p in local_pages())
        for raw, msg in (("documents/ch2.html\ndocuments/p1.html", "行看得懂"),                  # 沒有日期／大小欄
                         (ok + "2026-12-01 10:00:00       1234 old.html", "documents/ 底下")):  # 格式對、key 不帶前綴
            r, calls, _, tags, _, _ = self.run_deploy(env={"FAKE_LS_RAW": raw})
            self.assertNotEqual(r.returncode, 0, raw[-40:])
            self.assertIn(msg, r.stderr, raw[-40:])
            self.assertEqual((self.mutating(calls), tags), ([], []), raw[-40:])

    def test_deploy_lists_non_html_deletes(self):
        """非 HTML sync 一直帶 --delete：線上有、這次沒有的非 HTML 要列出（不設門檻、不因此中止）。"""
        extra = ["documents/downloads/old.zip", "documents/assets/old.css"]
        online = [f"documents/{p}" for p in local_pages()] + ["documents/assets/site.css"] + extra
        for env in ({"DRYRUN": "1"}, {}):
            r, calls, _, tags, _, _ = self.run_deploy(online=online, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            for k in extra:
                self.assertIn("會刪除（非 HTML）：" + k, r.stdout, (env, k))
            self.assertIn("非 HTML：2 個", r.stdout, env)
            self.assertIn("HTML：0 個", r.stdout, env)
            self.assertNotIn("會刪除（非 HTML）：documents/assets/site.css", r.stdout, env)
        self.assertEqual(tags, ["docs-v9.9.9"])

    def test_deploy_first_deploy_flag(self):
        """列不出線上檔案一律中止；只有明講 DOCS_FIRST_DEPLOY=1 且 ls 是「rc=1、無任何輸出」才當成空前綴放行。"""
        r, calls, _, tags, _, _ = self.run_deploy(online=[])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("列不出線上現有檔案", r.stderr)
        self.assertEqual((self.mutating(calls), tags), ([], []))
        r, calls, _, tags, _, _ = self.run_deploy(online=[], env={"DOCS_FIRST_DEPLOY": "1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(tags, ["docs-v9.9.9"])
        r, calls, _, tags, _, _ = self.run_deploy(env={"DOCS_FIRST_DEPLOY": "1", "FAKE_LS_ERR": "An error occurred (AccessDenied)"})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("AccessDenied", r.stderr)
        self.assertEqual((self.mutating(calls), tags), ([], []))
        r, calls, built, tags, _, _ = self.run_deploy(env={"DOCS_FIRST_DEPLOY": "yes"})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("DOCS_FIRST_DEPLOY", r.stderr)
        self.assertEqual((calls, built, tags), ([], False, []))

    def test_deploy_html_sync_args(self):
        """正式部署的 sync 參數；遠端 tgz 每次不同名、跑完清掉。"""
        r, calls, _, _, scp, left = self.run_deploy()
        self.assertEqual(r.returncode, 0, r.stderr)
        syncs = [c for c in calls if c[:2] == ["s3", "sync"]]
        self.assertEqual(len(syncs), 2)
        non_html, html = syncs
        pair = lambda c, a, b: any(c[i:i + 2] == [a, b] for i in range(len(c)))  # noqa: E731
        self.assertTrue(pair(non_html, "--exclude", "*.html") and "--delete" in non_html)
        self.assertTrue(pair(html, "--exclude", "*") and pair(html, "--include", "*.html") and "--delete" in html)
        for c in syncs:
            self.assertEqual(c[2:4], ["documents/", "s3://bkt/documents/"])
        self.assertTrue(len(scp) == 1 and re.fullmatch(r"invalid\.invalid:contractor-spec-publish-\S+\.tgz", scp[0]), scp)
        self.assertNotEqual(scp[0], "invalid.invalid:contractor-spec-publish.tgz")
        self.assertEqual(left, [])

    def test_deploy_no_bare_var_before_nonascii(self):
        """B1：bash 3.2＋UTF-8 會把緊接的全形字當變數名的一部分（set -u 直接中止），緊接非 ASCII 的變數要寫 ${X}。"""
        bad = [(i, m.group(0)) for i, l in enumerate(self.script_text().splitlines(), 1)
               for m in re.finditer(r"\$[A-Za-z_][A-Za-z0-9_]*(?=[^\x00-\x7f])", l)]
        self.assertEqual(bad, [])


class DownloadSize(unittest.TestCase):
    def test_download_size_uses_kb_below_0_1_mb(self):
        self.assertEqual(build_site.human_size(30440), "30 KB")
        self.assertEqual(build_site.human_size(300), "1 KB")
        self.assertEqual(build_site.human_size(1675435), "1.6 MB")
        self.assertEqual(build_site.human_size(104858), "0.1 MB")


@unittest.skipIf(sys.version_info < (3, 12), "build.py 需要 Python 3.12+（README：測試用 python3.13）")
class OfflineSpecNoChangelog(unittest.TestCase):
    """可下載的 PDF／Word 不收修訂紀錄（各版說明在網站〈修訂紀錄〉頁）；build.py 餵給 pandoc 的原稿要先拿掉。"""

    def setUp(self):
        # build.py 用了 3.12+ 的 f-string 語法：在這裡才 import，舊版 python3 不會讓整個測試檔載入失敗
        global build
        import build
        self.raw = open(os.path.join(DOCS, build.NAME + ".md"), encoding="utf-8").read()

    def test_real_source_has_version_notes(self):
        # 前提：原稿確實有版本說明，否則下面的斷言恆真
        self.assertGreater(len(re.findall(r"^> \*\*v\d", self.raw, flags=re.M)), 3)

    def test_pdf_and_docx_sources_drop_version_notes(self):
        src = build.strip_changelog(self.raw)
        for label, text in [("pdf", src), ("docx", build.md_for_docx(src))]:
            with self.subTest(label):
                self.assertEqual(re.findall(r"^> \*\*v\d[^\n]{0,20}", text, flags=re.M), [])
                self.assertNotIn("修訂對照", text)
                self.assertNotIn("\n\n\n", text[:text.find("\n## ")])  # 前言拿掉後不留大段空行

    def test_body_untouched(self):
        # 只動前言：第一個 ## 之後（含附錄 G 的「更正」blockquote）逐字不變
        i = self.raw.find("\n## ")
        self.assertTrue(build.strip_changelog(self.raw).endswith(self.raw[i + 1:]))
        self.assertIn("> **更正**", build.strip_changelog(self.raw))


if __name__ == "__main__":
    unittest.main()
