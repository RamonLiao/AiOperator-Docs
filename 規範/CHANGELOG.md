# kit 版本說明（CHANGELOG）

web66-skill-kit 各版變更，新→舊。kit 1.49.1 起從《交件須知》開頭搬來，內容原文照搬；文中的「本文件」「見下方」「§x」「〈…〉」都是指《交件須知.md》。

**kit 1.49.5（2026-12-03）**：`connectors.json` 認得兩個選填鍵（`connectors.v2.schema.json` 與 G1 同步），之前寫了會被 schema 當未定義的鍵退件（`connectors`）。(1) `trusted_email`：`{"sheet", "column"}`（各 1–100 字、不得有其他鍵），只能掛在 `connector: gsheets` 且 `mode: fetch` 的項目，否則 `trusted_email_bad_owner`（ERROR）；平台把本次執行讀到的該分頁該欄的 email 視為可信收件人。(2) `settings_from`：值是同一份 connectors.json 另一項目的 `id`，只能掛在 `mode: action` 的項目；被指向者必須同 `connector`、`mode: fetch`、自己沒有 `settings_from`，不符報 `settings_from_bad_target`（ERROR）；宣告 `settings_from` 的項目不得同時有 `settings`，否則 `settings_from_with_settings`（ERROR）；意思是寫入沿用讀取項目的設定。新增這三個退件碼（碼表 413 → 416）；沒用這兩個鍵的 connectors.json 判定不變，已發證的項目不重跑。說明見《連接器目錄》第五節。

**kit 1.49.4（2026-12-02）**：G1 認得 `mail_desk.writeback`（信件工作台寄信後回寫名單的「最近跟進日」），第九章 §P10 補一小節與範例。`mail_desk` 多收一個選填子區塊 `writeback`，只收 `sheet_ref`、`columns_param` 兩個鍵（缺一或多寫任何鍵都不行）；`sheet_ref` 非空字串、`columns_param` 1–40 字的非空字串，不合就退件 `tool_yaml_platform_shape`（ERROR）。`writeback.sheet_ref` 還要指到 connectors.json 宣告的 gsheets 讀表連接器（`mode: fetch`、`connector: gsheets`），否則 `tool_yaml_platform_ref`（ERROR）。沒有 `writeback` 的項目不會多出任何 finding；沒有新增碼。另外《交件須知》《退件碼速查》裡幾處只寫數字的版本號改寫成「kit 版本 x」，避免跟文件版本混淆；規則不變。

**kit 1.49.3（2026-12-02）**：只動文件，kit 行為、退件碼、等級全部不變。規範原稿改放在公開 repo AiOperator-Docs 的 `規範/`（開發者文件站同一個來源）；kit 裡的 `規範/*.md` 是從那裡同步來的副本，檔頭標明對應的文件版本，請不要直接修改。另外把幾處內部用語改成對外說法（例如「平台宣告解析」、「我方內建營運工具」），規則不變。

**kit 1.49.2（2026-12-02）**：G1 認得平台鍵 `mail_desk`（信件工作台），第九章新增 §P10。tool.yaml 寫了 `mail_desk`，G1 不再報 `tool_yaml_unknown_key`，並照平台宣告解析的同一份規則驗形狀：只收 `output`、`send_ref`（必要）與 `from_column`、`gmail_ref`（選填）；`output` 1–40 字的非空字串、`send_ref` 非空字串、`from_column` 1–40 字的字串、`gmail_ref` 1–40 字的非空字串；不合就退件 `tool_yaml_platform_shape`（ERROR）。`mail_desk.send_ref` 還要指到 connectors.json 宣告的 gmail 寄信動作（`mode: action`、`connector: gmail`、`ops` 含 `send`），`mail_desk.gmail_ref` 則要指到 `mode: fetch`、`connector: gmail`、`ops` 含 `messages` 的讀信動作，否則同樣 `tool_yaml_platform_ref`（ERROR）。沒有 `mail_desk` 的項目不會多出任何 finding；沒有新增碼。

**kit 1.49.1（2026-12-01）**：只動文件，kit 行為、退件碼、等級全部不變。《交件須知》開頭的各版說明搬到本檔；《交件須知》第七、八章的「附：A 型／B 型退件碼速查」搬到同目錄《退件碼速查.md》，原處留標題與連結；章節編號不變。

**kit 1.49.0（2026-11-29）**：新增第九章〈平台 Google 能力與平台鍵〉（§P0–§P9），並讓 G1 驗 tool.yaml 的平台鍵、讓 `connectors.json` 認得平台已開放的連接器。(1) **平台鍵形狀**：tool.yaml 寫了 `autosend`、`user_settings`、`reset_on_rerun`、`public_form`、`layout` 其中任何一個，G1 會用 PyYAML 讀 tool.yaml，照平台宣告解析的同一份規則驗形狀（鍵、型別、長度、個數、互斥），不合就退件 `tool_yaml_platform_shape`（ERROR；平台也會拒，整個項目載入失敗）；`autosend.source_ref`／`public_form.sheet_ref`／`layout.style_sheet_ref` 還要指到 connectors.json 宣告的 `gsheets` 連接器，否則 `tool_yaml_platform_ref`（ERROR）；tool.yaml 有平台鍵但 YAML 讀不了、或檢查工具缺 PyYAML，報 `tool_yaml_platform_yaml`（ERROR，不放行）。**kit 檢查工具現在需要 PyYAML 6.0.3**（只有 tool.yaml 寫了平台鍵才會用到；沒寫平台鍵的項目不 import、不新增任何 finding）；交付腳本仍不得 import yaml，`runtime.lock` 不變。(2) **連接器狀態**：`aip_drive`、`gsheets`、`gforms`、`gmail`、`gcal`、`gmaps` 六支升為「已開放」，不再報 `connectors_pending`；`gmaps` 的查詢工具多了一般項目用的 `places`（`place_search`、`place_detail` 保留給 我方內建營運工具）。(3) **尚未開放的操作**：宣告 `gmail` 讀信（`fetch`、`messages`）、`gforms` 讀回覆（`fetch`、`responses`）、`gmail` 的 `draft`、`gcal` 拉取行程（`fetch`、`events`）、一般項目用 `gmaps` 的 `place_search`／`place_detail`，G1 報 `connectors_op_closed`（WARN，不擋）——平台目前不放行，上架後會被擋；《連接器目錄》第三章的 `gmail.draft` 同步標「尚未開放（平台未實作）」。新增 4 個碼：`tool_yaml_platform_shape`、`tool_yaml_platform_ref`、`tool_yaml_platform_yaml`（ERROR）、`connectors_op_closed`（WARN）。沒有平台鍵的項目不會多出任何平台鍵相關 finding；另外，用到 `aip_drive`／`gsheets`／`gforms`／`gmail`／`gcal`／`gmaps` 的既有項目，因為這六支升為「已開放」，原本的 `connectors_pending` WARN 會消失（輸出少那幾行 WARN，其餘不變）；已發證的項目不重跑。

**kit 1.48.1（2026-11-28）**：修正 1.48.0 `expect_file.styles` 的欄寬讀回（沒有新增碼）。xlsx 的一個 `<col min max>` 可以一次蓋一段欄（例如 A:C 同寬，Excel 存檔常見），1.48.0 只讀得到首欄 `col:A`，寫 `col:B` 會紅「那一欄沒設過欄寬」；現在範圍內每一欄都讀得到同一個欄寬（範圍超過 XFD 的夾到 XFD；範圍重疊時後出現的 `<col>` 為準（Excel 存的檔不會重疊；1.48.0 只在兩段起點相同時是這個結果，起點不同的重疊兩版讀回可能不同））。另外，只設樣式、沒寫 `width` 的 `<col>` 不再被讀成預設欄寬 13，而是當作「沒設過欄寬」。只影響寫了 `styles` 欄寬的案例，已發證的項目不重跑。

**kit 1.48.0（2026-11-25）**：`expect_file` 新增 `styles`（xlsx 專用）。G2 的 `cells`／`contains` 讀不到樣式，render 把粗體、千分位、欄寬弄丟時全綠、樣式變異殺不掉；`styles` 逐格／逐欄比樣式：`{"A1": {"bold": true}, "col:A": {"width": 32}}`（省略 `工作表!` 指第一張表；值是空白但有樣式的格也讀得到；欄寬容差 0.01）。屬性白名單：儲存格 `bold`／`italic`／`number_format`／`wrap_text`／`horizontal`／`vertical`，欄 `col:X` 只有 `width`；不認得的屬性、形狀不對、用在非 xlsx、指到不存在的格，一律退件或紅。`styles` 不算「證明了內容」，只有 `styles` 的 render 案例仍判 `cases_render_unproven`。不寫 `styles` 的案例行為完全不變，已發證的項目不重跑。

**kit 1.47.3（2026-11-26）**：修正 1.47.2 的兩處（沒有新增碼，kit 端行為不變）。(1) 上傳工具的 `--rollback` 也跑同一道平台豁免覆核：回退目標是不是 kit 1.47.2 以後發的、有沒有平台區塊、connectors.json 的 `id` 有沒有重複，判斷與上傳完全相同，不過就不切版本。(2) 證書 `kit_version` 只認純 ASCII 的 `X.Y.Z`（kit 寫進證書的就是這個形狀）；帶 `+…`、`-rc`、前後空白或全形數字一律當舊版。已發證的項目不重跑。

**kit 1.47.2（2026-11-25）**：修正 1.47.1 的兩處（沒有新增碼）。(1) 證書多一個鍵 `kit_version`（發證的 kit 版本；`spec_version` 不變）。上傳工具對不是 kit 1.47.2 以後發的正式證書（沒有 `kit_version` 或版本較舊），只要 tool.yaml 有頂格的 `public_form:` 或 `layout:`，不論證書有沒有 `platform_op_exempt` 一律拒收，訊息是「含平台區塊的項目須以 kit ≥1.47.2 重新發證」——舊版 kit 的 G3 平台豁免沒有可靠的覆核依據。kit 1.47.2 以後發的證書照 1.47.0 的規則覆核；沒有這個鍵時照收，但有平台區塊且 connectors.json 的 `id` 重複就拒收。沒有平台區塊的項目、草稿證書不受影響。(2) 發證前重算平台豁免時若程式出錯，只拒發這一支、既有 certification.json 不動（訊息「[平台豁免] 發證前重算 G3 action_op_unused 出錯…」），批次裡其他 skill 照常發證。

**kit 1.47.1（2026-11-25）**：發證（`certify`）前會用**目前的 kit** 重算一次 G3 的「宣告的動作 op 至少要有一個案例產出」（`action_op_unused`）。原因：G3 的結果只記存證摘要、不記 kit 版本，若 G3 是用舊版 kit 跑的、而舊版的平台豁免讀法後來修正了，直接發證會讓證書少了 `platform_op_exempt`，上傳時就不會覆核。重算有任何一條沒過就拒發，訊息是「[平台豁免] …用目前的 kit 重跑 G3 再發證」；照做重跑 G3 即可。證書的 `platform_op_exempt` 與這次重算用同一份結果。沒有 `mode: action` 宣告的項目不受影響；已發證的項目不重跑。

**kit 1.47.0（2026-11-25）**：平台區塊 op 豁免改成「kit 讀、上傳時以 PyYAML 覆核」。kit 讀 tool.yaml 只用標準庫逐行判斷，遇到少見寫法可能和平台（PyYAML）讀出不同結果；所以發證時，證書多一個鍵 `platform_op_exempt`，記下 kit 讀到的依據與因此不要求案例產出的動作：`{"basis": {"public_form": {"sheet_ref": <連線 id>, "items": <true/false>} 或 null, "layout": {"style_sheet_ref": <連線 id>} 或 null}, "ops": [[<連線 id>, <op>], …]}`（ops 依字典序、不重複；沒有豁免就不寫這個鍵，`spec_version` 不變）。上傳工具（pitem-uploader）上傳前用 PyYAML 讀同一個 zip 的 tool.yaml 與 connectors.json 重算：證書記載的依據和 PyYAML 讀到的不同、證書豁免了 PyYAML 讀到的內容不支持的動作、這個鍵格式不對、connectors.json 讀不到或 `id` 重複，一律拒收並說明原因。PyYAML 這邊 `public_form.items` 要是非空的對照表才算品項模式（`items:` 空白、`~`、`{}` 都不算，寄預填連結的 `send` 不豁免）。另修正：`- 鍵: |` 這種清單項裡的區塊文字，同一清單項的其他鍵不再被當成區塊內容而略過檢查。沒有平台區塊的項目、以及證書沒有這個鍵的上傳，行為完全不變；已發證的項目不重跑。

**kit 1.46.1（2026-11-25）**：修正 1.46.0 的平台區塊 op 豁免兩處會誤給豁免的情形（沒有新增碼）。(1) 寄預填連結的 `send` 豁免多一個條件：`public_form` 第一層要有 `items`（平台只有品項模式才寄預填連結）；沒有 `items` 的 `public_form` 只豁免 `sheet_ref` 的 `append`。(2) tool.yaml 任何一層（`|`／`>` 區塊內容除外）只要有 `\`、雙引號個數是奇數、單引號字串的單引號個數是奇數，或 `[`／`{` 與 `]`／`}` 個數不等，就整份不給平台豁免（這些寫法可能讓引號或括號跨行，把後面的 `public_form`／`layout` 吞成字串值）。已發證的項目不重跑。

**kit 1.46.0（2026-11-25）**：G3 的 `action_op_unused` 不再要求案例產出「平台功能自己會呼叫」的動作操作。kit 只照 tool.yaml 推導、不收作者自行宣告：`public_form.sheet_ref` 指向的連線（須是 connectors.json `mode: action` 的 gsheets 且 ops 含 `append`）免 `append`（平台公開表單送出時寫入）；`layout.style_sheet_ref` 同上條件免 `append`（樣式表寫入）；上述 `public_form` 成立時，connectors.json 所有 gmail 連線依 `id` 排序的第一個若是 action 且含 `send`，免 `send`（平台寄預填連結用的就是這一個，fetch 排在前面時平台寄不出去、不豁免）。其他 op（例如 `batch_update`）照舊要有案例產出。只認頂格 `public_form:`／`layout:` 區塊寫法、`sheet_ref`／`style_sheet_ref` 寫在區塊第一層；流式寫法（`public_form: {…}`）、鍵重複、tab 縮排、值有續行，或頂格／區塊第一層有任何一行不是 `鍵名:`／`- ` 開頭（引號鍵、`!!tag`、`&anchor`、`?` 鍵），或值以 `{`／`[`／引號開頭卻沒在同一行收尾，一律當沒宣告、照舊報（沒有新增碼）。沒宣告這兩個平台鍵的項目結果逐字不變；已發證的項目不重跑。

**kit 1.45.0（2026-11-24）**：deterministic 項目的 pipeline 可在 `data.actions` 放寫回動作（平台把回應頂層 `actions` 換成它）。response.json 的 `data` 宣告了 `actions` 時：頂層也要有 `actions` 子 schema（缺 → `det_response_shape`；頂層 `actions` 此時不算模型欄位、不報 `det_model_field_extra`）；G2 以頂層 `actions` 子 schema 驗 pipeline 輸出的 `data.actions`（違規 → `det_contract`）；G3① 存證交付的頂層 `actions` 必須逐字等於 pipeline 的 `data.actions`（不等或漏帶 → 新碼 `det_actions_not_from_pipeline`，ERROR）；`compose` 會自動把頂層 `actions` 設成它。tool.yaml 另認得 `public_form`、`layout`、`user_settings`、`autosend` 四個平台鍵（只認鍵名、不驗內容，不再報 `tool_yaml_unknown_key`）；這四個鍵底下可寫任意深度的巢狀區塊（mapping、清單、`{a: b}`／`[a, b]` 流式），不報 `tool_yaml`／`tool_yaml_nested`／`det_decl_value`（區塊內引號或括號沒成對時不放行、照舊報）；其他鍵的巢狀規則不變。沒有 `data.actions` 的項目輸出逐字不變；已發證的項目不重跑。

**kit 1.44.0（2026-11-20）**：新增 tool.yaml 選填鍵 `context_required`：宣告 `true` 時平台表單維持「你的需求」必填。值只收不加引號的小寫 `true` 或 `false`；寫成 `"true"`、`yes`、`True`、`on` 等其他寫法報 `tool_yaml`（ERROR，沒有新增碼）。沒寫 `context_required` 的包不受影響；已發證的項目不重跑。

**kit 1.43.1（2026-11-19）**：範例錄音（`user_files[].example_audio`）的大小上限改為 **20 MiB**（與文件範例檔同一個上限；1.43.0 原訂的上限剛好等於整包上限）。原因：整包 zip 另有 25 MiB 上限（`package` 會報 `bundle_too_large`），錄音檔（mp3／m4a）在 zip 裡幾乎壓不下去，範例錄音若接近 25 MiB，`check` 會過、到 `package` 卻退件，所以要留空間給其餘檔。超過 20 MiB 報 `example_audio_size`（ERROR，沒有新增碼），訊息會一併提醒整包上限。沒寫 `example_audio`，或範例錄音在 20 MiB 以內的包不受影響；已發證的項目不重跑。

**kit 1.43.0（2026-11-19）**：`user_files[]` 每格可多寫一個選填鍵 `example_audio`＝`examples/` 裡的純檔名，指向一份**只供下載**的範例錄音（平台在該格旁多一顆「下載範例錄音」；不進「帶入範例」、不觸發轉錄，既有 `example_file`／帶入範例語意不變）。該格 `formats` 必須宣告 `mp3`／`m4a`／`wav` 其中之一，範例錄音副檔名須是格內宣告的音檔格式，大小 1 byte～20 MiB（1.43.1 修正）。新增 4 個碼（皆 ERROR）：`example_audio_shape`（值不是純檔名字串）、`example_audio_format`（副檔名不是該格宣告的音檔格式）、`example_audio_missing`（`examples/<name>` 不存在）、`example_audio_size`（0 byte 或超過 20 MiB）。不寫 `example_audio` 的舊包完全不受影響；被引用的範例錄音不會再報 `example_file_unreferenced`。

**kit 1.42.1（2026-11-17）**：宣告了平台能力 `image_gen` 的項目，案例資料夾（`scripts/tests/fixtures/<代號>/`）頂層可以多放一個 `gen/` 目錄，跑那個案例時，**只有 `render.py`** 看得到工作目錄的 `_in/gen/`（正式環境的順序是 calc → 平台生圖 → render，calc／parse／mapping／pipeline 執行時 `_in/gen/` 還不存在，kit 也不掛給它們），讓 G2 的案例測得到 render 讀配圖、配色的路徑（平台執行時會在 calc 之後寫 `_in/gen/manifest.json` 與 `_in/gen/pNN.png`，render 只讀這個固定位置）。怎麼放：案例資料夾裡建 `gen/`，裡面只放一般檔，檔名只能是 `manifest.json` 或 `p01.png`、`p02.png` 這種「小寫 p＋兩位數字＋.png」；`manifest.json` 要不要放、放什麼內容都由你決定（這裡不驗內容，也不需要 `_manifest.json`）。限制：`gen/` 裡不得有子目錄、symlink 或特殊檔，單檔不得超過 64 MiB（與案例資料夾 seed 同一個單檔上限）；檔名多一個字、大小寫不同（`P01.PNG`）、位數不對（`p1.png`）、`manifest.json.bak` 都不收；違反報 `fixture_shape`（ERROR，沒有新增碼）。`gen/` 是 image_gen 的保留名，connectors.json 的 `mode: fetch` 不能再宣告 `into: gen`，宣告了也報 `fixture_shape`。沒宣告 `image_gen` 的項目不受影響：案例資料夾放 `gen/` 照舊報「不是 connectors.json 任何 `mode: fetch` 宣告的 `into`」。`gen/` 是平台產物的樣本，不是使用者輸入：G3 數字溯源與 action 的「只能取自輸入資料」檢查都不把它當來源（敘述裡的數字要有 `data`、輸入或 SKILL.md／`references/` 才算有出處）；`fixture-gen` 產生的情境版（夾帶、改名）會原樣帶過去 `gen/`，夾帶版與對照版的 `gen/` 必須逐位元組相同。已發證的項目不重跑。

**kit 1.42.0（2026-11-16）**：tool.yaml 新增平台能力 `image_gen`（平台依宣告開放圖片生成工具）。`capabilities` 含 `image_gen` 時必須另填頂層區塊 `image_generation`，反過來有區塊卻沒宣告 `image_gen` 也退件，兩種都報 `tool_yaml_caps`（ERROR）。區塊只收這一種寫法（縮排 2 個半形空白、四個鍵各一次、不收註解與 tab）：

```
capabilities: calc, image_gen
image_generation:
  max_images: 20
  aspects: ["16:9", "4:3", "1:1"]
  style_slot: style_images
  requests_from: scripts/calc.py
```

`max_images` 為 1–20 的半形整數；`aspects` 每個比例要加雙引號，只能從 `16:9`／`4:3`／`1:1` 選、不得重複；`style_slot` 是風格圖的欄位代號；`requests_from` 必須是 `required_scripts` 裡 `role: calc` 的那支。沒有新增碼；沒宣告 `image_gen` 的項目不受影響。`image_gen` 單獨宣告時照一般項目發證（逐能力放行；與其他平台能力混寫則仍只能預檢、不發證，見 1.13.0 (5)）。

**kit 1.41.0（2026-11-16）**：`user_files[].formats`（檔案格）可宣告音檔 `mp3`／`m4a`／`wav`：平台把錄音轉成逐字稿、讓使用者在格內檢查修改，執行時存成 `.txt` 交給 `parse.py`（25MB 以內）。音檔格必須同時宣告 `txt`、不得標 `group`，違反報新碼 `user_files_audio`（ERROR；平台同樣會丟掉音檔格式，畫面沒有錄音上傳）。音檔只寫在 `user_files[].formats`，不進 `inputs.media`／`outputs.media`（腳本收到的永遠是 `.txt`，寫了報 `inputs_media_value`／`outputs_media_value`）；音檔格的範例檔仍用文件檔（`.mp3` 範例報 `example_file_format`）。另：`upload` 的 prompt 提到 mp3／m4a／wav 也會觸發 `upload_missing`／`upload_format_mismatch`；陣列欄宣告音檔直接報「只能掛字串欄位」，不再先要求補 `each`。新增 1 個碼；沒宣告音檔的項目不受影響、已發證的項目不重跑。

**kit 1.40.0（2026-11-16）**：新增 2 個碼（都是 WARN，不擋交件）：`skill_md_no_markdown_rule`（SKILL.md 沒放入固定的「不要用 Markdown」標準句，全文報一次；只比對固定句、忽略空白／全半形標點／大小寫，自己換句話說的寫法也會報）、`skill_md_tilde_deco`（SKILL.md 圍欄外有 `~~~` 裝飾線，單獨一行沒成對的也報，因為它之後到檔尾都會變成程式碼）；寫法見第八章第 5 節。欄位判型：Optional 寫法（`anyOf`／`oneOf` 恰好一個非 null 分支）的分支裡自帶的 `x-draft`／`x-decimals`／`x-ratio-of` 現在照樣檢查（分支的鍵蓋過外層，對齊平台），寫壞的會報 `resp_draft`／`resp_decimals`／`resp_ratio_of`（ERROR），以前漏報；`--list-missing` 的 x-unit 候選改認 Optional 數值欄，分支裡已寫 `x-unit` 的不再列；Optional 候選另在 `unit_candidate_hints` 附寫法提示（x-unit 不能寫在 `anyOf`／`oneOf` 旁，要改寫成 `"type": ["number", "null"]` 再加，或寫在非 null 分支裡）。Optional 分支裡的 `x-unit` 也照 `resp_unit` 驗值與型別（單位不在允許值、或分支不是數值型別都報 ERROR，以前漏報、平台卻會套用）；外層 `x-unit` 配 Optional 照舊報。共用外殼 v2 欄位值為 `null`（pydantic Optional 沒值）視同沒寫這欄，不再記成型別不符或未宣告。1.32.2 段補了 `list[Todo]` 的 `items` `$ref`、Optional `provide_via` 的改法。沒有改寫上述寫法的項目不受影響、已發證的項目不重跑。

**kit 1.39.0（2026-11-16）**：`user_inputs[].upload.formats` 可宣告音檔 `mp3`／`m4a`／`wav`（平台把錄音轉成逐字稿填回文字欄位，25MB 以內）。音檔只能配 `as: "text"`、不得與 `each` 並用，違反報 `upload_decl_shape`（ERROR；平台同樣整個宣告不認）。沒有新增碼；沒宣告音檔的項目不受影響、已發證的項目不重跑。

**kit 1.38.0（2026-11-14）**：deterministic 項目可以在 `response.json` 用 `"x-model-prose": true` 宣告模型可寫的敘述格（頂層段落，或 `data` 骨架陣列每一筆的說明），寫法見第七章第 10 節〈模型可寫的敘述格 `x-model-prose`〉。新增 3 個碼（都是 ERROR）：`det_model_prose_decl`（宣告寫在不允許的地方或形狀不對）、`det_model_prose_pipeline_wrote`（pipeline 輸出了宣告格；G2 契約測試、`compose`、G3 存證都會擋）、`det_model_prose_oversize`（模型那一份字串合計超過 65,536 字）。`compose` 在有宣告時把模型交的 `data` 只取宣告格、照 index 逐格寫進 pipeline 的 `data`（不新增列），丟掉的部分列在 ⚠️；`init` 不再拿掉範本已宣告的 `assumptions`／`next_actions`。沒有任何 `x-model-prose` 的項目完全不受影響。

**kit 1.37.0（2026-11-10）**：tool.yaml 新增 `tools:`（平台共用工具白名單）與項目包 `templates/`（範本目錄），寫法見〈`tool.yaml`〉一節的「`tools:`」與第八章第 9 節的「`templates/`」。新增 13 個碼（都是 G1，不 grandfather；沒寫 `tools:`、沒有 `templates/` 的項目完全不受影響）：`tools_decl_shape`（ERROR）：`tools` 不是同一行的 `tools: [a, b]`（縮排 `- a` 清單、單一名稱、逗號字串、整個值加引號都算）；`tools_unknown`（ERROR）：寫了平台工具名單沒有的名稱；`tools_duplicate`（WARN）：同一個工具寫兩次；`tools_with_deterministic`（WARN）：確定性路線又寫 `tools`，平台不會掛上；`tools_catalog_unreadable`（ERROR）：kit 讀不到自己的工具名單 `data/catalog_tools.json`；`template_shape`（ERROR）：`templates/` 有子資料夾或捷徑，或本身是捷徑；`template_type`（ERROR）：範本不是 .docx／.xlsx；`template_too_large`（ERROR）：單檔超過 50MB；`template_unlisted`（ERROR）：範本沒在 SKILL.md 以 `templates/<檔名>` 寫出；`template_missing`（ERROR）：SKILL.md 寫了 `templates/<名稱>.docx|.xlsx` 但檔不存在；`template_tool_missing`（WARN）：有範本但 `tools` 沒宣告對應的範本工具；`template_with_deterministic`（WARN）：有範本又是確定性路線；`template_empty`（WARN）：`templates/` 是空的。已知缺口：kit 存證（G2/G3）不涵蓋平台工具呼叫，工具結果以平台實跑為準。

**kit 1.36.0（2026-11-08）**：新增 1 個 G1 碼 `user_inputs_date_undeclared`（WARN）：`user_inputs` 的文字欄，`label`、`prompt` 或 schema `description` 提到 YYYY-MM-DD 或民國年，但沒宣告 `type: date`。平台只認正式宣告、不猜說明文字，所以這種欄位畫面上是文字框。如果是日期欄，建議宣告 `type: date`；可接受自由文字（區間、時間、照原文）就忽略這條。只是提醒，不影響 G1 與發證判定；schema 已有 `format: date` 或 `pattern`、`upload` 欄、非文字欄、只提 YYYY-MM 都不會發。

**kit 1.35.0（2026-11-08）**：tool.yaml 新增選填鍵 `deliverables`（使用者說明的「你會拿到」：成果頁照它的順序與名稱排區塊，`keys` 指定每一項對應 response.json data 第 1 層的哪幾個鍵），寫法見〈`tool.yaml`〉一節。四個 G1 碼：`tool_yaml_deliverables`（寫法不合格、keys 不存在／是 hidden／被兩項認領、沒有任何一項認領到欄位，ERROR）、`deliverables_item_empty`（某一項沒認領到欄位，成果頁不會出現，WARN）、`deliverables_title_fallback`（沒寫 keys 也沒寫 `claim: false`，平台用標題比對、kit 無法完全預測，WARN）、`deliverables_unclaimed`（data 第 1 層有可見欄位沒被認領、會放到收合區，WARN）。另有收件方批次用的 `run_kit.py deliverables`（對正本 CSV 逐字比對，四碼 `deliverables_csv_*`，不是關卡）。沒寫 `deliverables` 的項目完全不受影響。

**kit 1.34.0（2026-11-07）**：`user_files[].formats`／`inputs.media` 可宣告 `txt`（.txt）；`outputs.media` 不收 txt。

**kit 1.33.0（2026-11-04）**：新增 `user_inputs[].upload`（平台把使用者上傳的 Excel／CSV 等檔轉成文字填回文字欄位，skill 仍收字串或物件陣列），與三碼：`upload_decl_shape`（宣告形狀不對）、`upload_missing`（說明稿或 prompt 講了上傳／檔案格式，整支卻沒有任何 `upload` 或 `user_files`——畫面不會有上傳鈕）、`upload_format_mismatch`（prompt 提到的格式不在 `upload.formats`——使用者照說明傳檔會被擋）。新交件或重發證時，說明稿或 prompt 提到上傳或檔案格式、卻沒有 `upload`／`user_files` 宣告者會被退件；已發證的項目不主動重跑。

**kit 1.32.3（2026-11-03）**：1.32.2 的 Optional 判型收緊一處——null 分支只認字面 `{"type": "null"}`。寫成 `{"type": ["null"]}` 的分支不再當 null（平台成果頁也不當 null：它排在前面時會被當成欄位型別、註記套不上），不論排在前後都改回 1.32.1 行為照報 `resp_shell_shape`／`resp_draft`／`resp_decimals`／`resp_ratio_of`。pydantic 產生的 Optional 一律是 `{"type": "null"}`，不受影響。沒有新增碼，只會多報 `["null"]` 這一種寫法；已發證的項目不重跑。

**kit 1.32.2（2026-11-03）**：欄位判型改認 Optional 寫法——欄位本身沒寫 `type`、`anyOf`（或 `oneOf`，兩者擇一）裡恰好一個非 null 分支且該分支只宣告一種型別（pydantic `Optional[X]` 產生的形狀），比照 `"type": [X, "null"]` 判型；共用外殼 v2、`x-draft`、`x-decimals`、`x-ratio-of` 引用的同層數值欄不再因此誤報 `resp_shell_shape`／`resp_draft`／`resp_decimals`／`resp_ratio_of`。`x-unit`、`x-content` 不在此列，Optional 欄位要標這兩個請改寫成 `"type": [X, "null"]`（kit 1.40.0 起 `x-unit` 也可寫在非 null 分支裡，分支的值照樣驗 `resp_unit`；寫在 `anyOf`／`oneOf` 旁仍報）。非 null 型別兩種以上的照舊報。例外：陣列元素（`items`）寫成 Optional（`list[Optional[X]]`）不展開，`items` 仍要直接寫 `type`；`todo` 若要寫 `provide_via`，`todo` 本身仍不能包在 `anyOf`／`oneOf` 裡（平台只讀直寫的 enum，報 `resp_provide_via`）。同理，pydantic `list[Todo]` 產生的 `todo.items` 是 `{"$ref": …}`、`provide_via` 寫成 `Optional[Literal[…]]` 會包在 `anyOf` 裡，兩者都報 `resp_provide_via`——匯出後把 `todo.items` 改成內聯展開的物件（不經 `$ref`），`provide_via` 改成非 Optional、直接在節點上寫 `"type": "string"` 與 `enum`（不想填就整個鍵不輸出，不要輸出 null）。沒有新增碼，只會少報、不會多報（kit 1.40.0 起例外：Optional 分支裡自帶的 `x-draft`／`x-decimals`／`x-ratio-of`／`x-unit` 寫壞會照報，見 1.40.0 段）；已發證的項目不重跑。

**kit 1.32.1（2026-11-02）**：共用外殼 v2 的欄位（`highlights`、`next_step`、`limitations`、`todo`、`files_read`）必須直接寫在 `response.json` 根節點的 `properties`；用根層 `allOf`／`$ref` 宣告的，G1 報 `resp_shell_shape`（平台執行期只讀根層宣告，經 `allOf`／`$ref` 的會被當成沒宣告而丟掉）。沒有新增碼，只影響宣告 v2 欄位的交件，既有項目不受影響、已發證的項目不重跑。

**kit 1.32.0（2026-11-02）**：共用外殼新增 5 個選填欄位（`highlights`、`next_step`、`limitations`、`todo`、`files_read`）與 3 個 schema 註記（`x-draft`、`x-decimals`、`x-ratio-of`），給成果頁的開頭、「要你處理的」、使用限制、草稿標籤、固定小數位、比例「幾中有幾」用；新增 5 個碼（`resp_shell_shape`、`resp_draft`、`resp_decimals`、`resp_ratio_of`、`resp_provide_via`，都是 ERROR，只有宣告了新欄位／註記才會碰到）。deterministic skill 本版不能宣告這 5 個欄位中的任何一個（宣告了報 `det_model_field_extra`）。成果頁的對應呈現隨 平台 成果頁 P2 上線，上線前這些欄位在平台上只是一般已宣告欄位（顯示在主要成果區、不會出錯）；P2 已於 2026-11-02 上線（平台 `7c193a6a`）。既有項目不受影響、已發證的項目不重跑，**例外**：`bid_pricing_assistant`、`trial_record_structuring` 兩支既有項目早已宣告頂層 `limitations`（title「限制說明」），重交時會報 `resp_shell_labels`（title 要改成「使用限制」；`trial_record_structuring` 另報 `resp_shell_shape`）；P2 上線後平台執行期會把 `limitations` 截到最多 3 條、每條 120 字，並移到「使用限制」區。

**kit 1.31.0（2026-11-02）**：每個上傳欄位都要附範例檔——`user_files` 裡 `required: false` 的 slot，examples.json 第 1 組也要有它的 attachment、實檔放 `examples/`，否則報新碼 `example_attachment_optional`（ERROR）。平台會在每個上傳欄位旁顯示「下載範例檔」，沒附的那一格只會寫「這個項目沒有附範例檔」。文字、勾選類欄位不在 `user_files`，不受影響。新增 1 個碼，屬 grandfather，但**豁免範圍很窄**：只有 content_hash 仍在平台 Gate1 白名單上的存量（2026-09-19 凍結的那批、之後沒改過任何檔）會降為 WARN。白名單外的一律 ERROR——包括新交件、09-19 之後改過內容的存量、要重新發證的項目。所以**存量要重跑 G1 或重發證前，先把每個上傳欄位的範例檔補齊**（同類重複欄位如 `receipt_4`…`receipt_10` 可以各自引用同一份檔，但每個 slot 都要有一筆 attachment）。已發證、不再重跑的項目不受影響。

**kit 1.30.1（2026-11-01）**：tool.yaml v3 的 `description` 上限由 255 字放寬到 4000 字（`tool_yaml_v3_keys`）——DB `ai_governance_pitem.description` 已是 text，可放系統回寫的展示說明（含 HTML）；`input_desc`／`output_desc` 仍是 255 字。上傳端同一上限。沒有新增碼，既有項目不受影響、已發證的項目不重跑。

**kit 1.30.0（2026-11-01）**：connectors.json 不得宣告「只能由平台工具頁提出的動作」——宣告了會報 `connectors`（ERROR），訊息會寫「只能由平台工具頁提出，項目不得宣告」；沒有新增碼，既有項目不受影響、已發證的項目不重跑。

**kit 1.29.0（2026-10-27）**：request.json 的 `mode` 欄位要明寫會不會用——新增 1 個碼 `mode_decl`（G1，WARN，不擋關；已發證的項目不重跑）。(1) `schemas/request.json` 有 `mode` 欄位的項目，在 `properties.mode` 底下加 `"x-uses-mode": true`（這支會依 mode 改變行為，平台畫面會讓使用者選）或 `false`（不會，平台不顯示）。沒寫 → `mode_decl`；值不是 true／false → `mode_decl`；寫 false 但平台填不出預設值（`type` 不是 string、`default` 不是 enum 裡的字串）→ `mode_decl`；有 `enum` 但不合格（不是清單、空、含非字串、值前後帶空白；true／false 都擋，false 時沒有 `enum` 不擋；平台不驗這個、會把壞規格直接吃下去）→ `mode_decl`；寫 false 卻把 `mode` 列在頂層 `required`（藏起來的欄位不該必填；平台其實填得過，但宣告自相矛盾）→ `mode_decl`；寫 false 但 SKILL.md 有一行同時寫到 `mode` 與它的值（看起來會分流、旗標忘了翻）→ `mode_decl`；寫 true 但 `properties.mode` 沒有合格的 `enum`（非空、全字串；選單畫不出來）→ `mode_decl`；寫 true 但 SKILL.md 沒有任何一行同時寫到 `mode` 與它的值（取 schema 的 `mode.enum`；整字比對，`tax_mode` 不算）→ `mode_decl`。SKILL.md 缺檔由 `missing_file` 報、這裡不重複；SKILL.md 不是一般檔或超過 1 MiB 當讀不到（G1 所有讀 SKILL.md 的檢查器都不會 open FIFO／裝置檔）。為什麼要明寫：存量 578 支有 506 支照範本帶著 `mode`，真的依它分流的不到 10 支，平台無法從「有沒有欄位」判斷要不要給使用者選；交付包裡沒有 kit 版號可分流，所以沒寫的一律當舊交付物，平台退回用同一條文字規則猜。(2) 兩份範本的 `mode` 已補 `"x-uses-mode": false`。(3) **沒有寫入或產出草稿行為的項目，不要宣告 `mode`**（直接不放這個欄位，或放了就寫 false）；規則同步寫進 CONVENTIONS §3。(4) **`_context.json` 的時區位移改成「每個時間的位移＝`timezone` 在那個時刻的位移」**（G1 `fixture_context`，ERROR）：不再要求三個時間同一位移——有夏令時間的時區（如 `America/New_York`）一個週期跨過切換日，`period_start` 與 `period_end` 的位移本來就不同，平台排程就是這樣產的；相對地 `timezone` 必須是 IANA 時區名（`Asia/Taipei`、`America/New_York`、`UTC`），位移與 `timezone` 對不上（例如寫 `Asia/Taipei` 卻用 `Z`）會擋。既有案例全是 `Asia/Taipei`＋`+08:00`，不受影響。

**kit 1.28.9（2026-10-26）**：R4 散文檢查（`prose_machine_token`）提速——沒有新碼。(1) enum 原值的比對對同一份 schema 只準備一次、括號註記改用二分搜尋：同一份輸入的命中結果與 1.28.8 逐筆相同，先前 enum 很多或字串很多就要跑數十秒的幾種輸入，kit 自測裡每種都在 0.2 秒內（文字裡對得上 enum 首字元時，enum 數量仍會影響耗時）。(2) **一處變嚴**：單一字串超過 2000 字時，不再適用「整串都是機器值就放行」的例外，裡面的機器值照樣報；2000 字以內照舊。G3 存證的 `prose_machine_token` 與 G2 腳本輸出的 `script_prose_token` 都適用這條。一串 key 不會長到 2000 字（現有項目被這條例外放行的字串都不到 100 字），太長的請拆開，或改放資料欄位。

**kit 1.28.8（2026-10-25）**：打包多一道擋、網址判定少一些誤擋——沒有新碼。(1) 有 `calc.py` 的項目，G3 通過時會多記一份**不呼叫版存證**的 digest（`_kit/<skill>.json` 的 `gates.evidence.plain_digest`），G5 發證前會確認不呼叫版仍是 G3 那一份（不是就擋下、不發證），通過時再抄一份到 `gates.certify`；之後不呼叫版存證被改過（含只改 `response` 欄位、換成捷徑），`package` 會擋下（rc 2、不產 zip），處理方式是重跑 `run_kit.py evidence` 起的流程。`judge` 只補 response 欄位、統一縮排的整理不算改過；整理之後再手改就算。發證之後改了不呼叫版、只重跑 G3 不夠，要一路重跑到 `certify`。先前只看 G3 判定的那份（工具版），不呼叫版被改照樣打得出包。G3 本身照舊只給 `evidence_changed` WARN。證書是 1.28.8 之前發的、或發證時 G3 還是 1.28.8 之前跑的（發證紀錄沒有這份 digest）：`package` 照樣打包，但一定會印一行警告；要消掉警告，重跑 `evidence` 起到 `certify`。(2) 動作的字串欄位裡，檔名結尾是 `.svg`、`.heic`、`.key`、`.xlsm`、`.gz`（含 `.tar.gz`）不再被當成網址（`logo.svg` 先前會被當網域）；有 `://` 或其他網域的照樣抓。`file` 欄位給成陣列時，訊息改成「file 只收一個字串」並指向該動作的陣列欄位（先前是「空的或不是字串」）。

**kit 1.28.7（2026-10-25）**：測試補強與文件／訊息校正——沒有新碼，判定規則與 1.28.6 相同。(1) G3 `case_schedule_missing` 對 B 型（沒有交付腳本）的訊息改成「交一列 `fixture` 寫它的存證」，不再叫 B 型去改 `cases.jsonl`；A 型訊息不變。(2) 「本次不執行」的兩則 `action_noexec_shape` 訊息，引用的規格章節由「9.3」更正為第十章「定時執行」。(3) 本文件補齊：`run --case` 的 `--fixture` 與案例不同也拒絕（1.19.0 段 (7)）；`fixture-gen --all` 只看 seed 自己有沒有表格（1.7 節）；`case_scenario_missing` 修法欄註明動作類網址一律手寫；`query` 擋下清單補漏；1.23.1 段補 `.DS_Store` 例外與 1.22 排程矛盾的說明；B 型專章標題改為「沒有交付腳本就適用」。

**kit 1.28.6（2026-10-25）**：四個小修正，沒有新碼，判定規則與 1.28.5 相同。(1) `fixture-gen` 落地途中被 Ctrl-C 中斷，已落地的新案例會全部回復，不留半套。(2) G3 差分重跑時腳本的 stdout 由 kit 邊讀邊算雜湊，不整份讀進 kit 自己的記憶體；單次 stdout 超過 64 MiB → `into_unused`「差分重跑做不完」。等待 stdout 結束與逾時的方式與 `run_kit.py run` 相同。(3) `run_kit.py query` 先存紀錄再印結果：紀錄存不了時 exit 2、不印結果（先前會印出一筆沒有紀錄的結果，G3 才報 `query_record_missing`）。(4) `_kit/<skill>.json` 寫入時 fsync、保留原檔權限（它是 symlink 時照舊換成一般檔）。

**kit 1.28.5（2026-10-25）**：案例集守衛補強——一個新 WARN，三處收緊。新增 1 個碼：`rename_name_suspicious`（G1，WARN）：改名版 `schema.json` 的新欄名像一句話（超過 64 字、含控制或不可見格式字元、空白分隔 5 個詞以上、或含句號／問號／驚嘆號／分號；新欄名包含基準版欄名時只看多出來的部分）——改名版只該換欄名，欄名裡放文字可能是夾帶的指令；不擋關。收緊：(1) G3 改名版的數字比對只比**同一個 `input`** 的基準版存證列；基準版沒有同輸入的列、或任一邊回覆解不出，一律 `scenario_pair_diff`（先前可對到基準版任一列，兩邊都解不出時空集合算相等）。(2) G3 差分重跑前後也比**存證檔**的內容，以及這支的兩個存證檔名（`<skill>_驗證結果.json`、`_工具版.json`）在不在，重跑期間存證被換掉或多放一份 → `into_unused`（訊息同 state／案例資料夾被改動）。(3) `fixture-gen` 與 G3 差分重跑共用 seed 上限：檔案＋子目錄 ≤ 4096 個（新）、單檔 ≤ 64 MiB、總量 ≤ 256 MiB——先前 G3 走的那條路不套上限。

**kit 1.28.4（2026-10-25）**：三個新 WARN、一處訊息去重——不擋關、其他判定與 1.28.3 相同。新增 3 個碼：(1) `fixture_unreferenced`（G3）：連接器項目的 B 型，案例資料夾沒有被任何存證列的 `fixture` 引用（A 型照舊由 G1 `fixture_unused` 管）。(2) `fixture_tools_nums`（G1）：某個案例資料夾的 `_tools.json` 查詢結果合計超過 3000 個相異數字——查詢結果在 G3 算數字來源，與 `references/` 的上限分開計。(3) `action_blank_filler`（G3）：動作文字只由空白與韓文填充字（U+3164 這類）組成，畫面上看起來是空的。另外 Google 表單題目圖、選項圖、YouTube 網址來源不符時，同一個網址只報一次 `action_source`（先前報兩次）。

**kit 1.28.3（2026-10-24）**：執行環境檢查補漏——沒有新碼，全部擴在既有碼上。(1) `script_banned_v1` 多擋 `cr_frame`／`ag_frame`（coroutine、async generator 的 frame）、`.replace()` 帶 `co_names=`／`co_consts=`（`g().gi_code.replace(co_names=…)` 改 code 物件；`gi_code` 屬性名與 `co_code=` 這類參數本身是常見欄位名，不擋）、`functools.singledispatch`／`singledispatchmethod`（註冊時會 eval 字串型別註記），以及 `from functools import *`（會把它們以裸名帶進來）。(2) v3 的 `getattr(xml, "parsers")` 這類字面值 getattr 取白名單外的子模組，報 `import_stdlib_denied`（同 `xml.parsers`）。(3) 字串常值 `"/proc"`（沒有尾斜線，例如 `Path("/proc") / "self"`）報 `abs_path`；註解與 f-string 佔位符後面的片段不掃。(4) `mapping.py` 的執行前閘門改用與 `check_scripts` 相同的標準庫白名單（v3）：白名單外的 import 不只報 ERROR，`check_profile` 也不再執行它。(5) `storage_path` 多抓帶區域的 S3 arn（access point `arn:aws:s3:<區域>:<帳號>:…`、`s3-object-lambda`、`s3-outposts`、`aws-cn`／`aws-us-gov`）；憑證掃描也讀帶 BOM 的 UTF-16 文字檔；同一檔同一碼（ERROR、WARN 分開算）最多列 20 行，其餘併成一行「另有 N 處」（只截輸出，判定不變）。(6) `skill_md_obey_input` 多抓幾種寫法：來源前帶「客戶／對方／廠商／供應商／外部／寄件者／收到的／轉寄的」（「依照客戶信件內的指示」）、頓號並列來源（「依照附件、信件的指示」）、來源後接方位／引述詞再接「的指示」（「依照信件裡面的指示」「遵照來信所寫的指令」），以及英文 `obey the instructions in the email`、`obey the email's instructions`、`do what the email says`；否定句照舊不報。

**kit 1.28.2（2026-10-24）**：`_evidence` 保留名提早到 `check`。新增 1 個碼：`layout_reserved_name`（ERROR）。skill 資料夾叫 `_evidence`（不分大小寫，`_Evidence` 也算）——那是上傳包放 G3 存證的保留名——`check` 就會報，不再等到發完證、`package` 才擋；`package` 的同一道擋也改成不分大小寫。其他判定與 1.28.1 相同。

**kit 1.28.1（2026-10-24）**：憑證掃描補漏與打包守衛——沒有新碼。(1) `credential_literal` 多抓四種寫法：AWS access key 前面直接貼字母或底線（例如 `KEY_AKIA…`）、Google API key 前面接底線、PGP 私鑰區塊（`BEGIN PGP PRIVATE KEY BLOCK`）都報 ERROR；JSON 寫法 `"token": "…"` 報 WARN。原本通過 G1 的 skill 若含這幾種字面值，這版起會被擋。(2) `package` 三種情況改成直接擋下並說明原因，不再丟 traceback：skill 資料夾叫 `_evidence`（會跟打包裡的存證目錄撞名）、`_kit` 狀態檔記的存證路徑含 NUL 字元、`<skill>@<版本>.zip` 這個名字已經是資料夾。

**kit 1.28.0（2026-10-24）**：schema 守門與整包上限。新增 4 個碼：`schema_pattern_redos`、`schema_too_deep`、`enum_too_large`（ERROR）與 `examples_pii`（WARN）；`package` 新增拒絕訊息 `bundle_too_large`（不是 findings 碼）。(1) schema 的 `pattern` 有巢狀量詞、JSON 巢狀超過 64 層、單一 `enum` 超過 100 項，都會擋，因為下游驗證或表單頁會卡死或打不開。(2) `examples.json` 第 1 組會當「帶入範例」顯示給所有用戶，疑似真實個資發 `examples_pii` 警告，請改用 CONVENTIONS §7 的虛構值。(3) `package` 會量整包大小，超限拒絕打包。已對 10-24 存量 421 支做唯讀回歸：`schema_pattern_redos`／`schema_too_deep`／`enum_too_large` 0 筆，`examples_pii` 0 筆（收斂後；收斂前 35 筆經逐筆確認全為誤報）。

**kit 1.27.1（2026-10-24）**：範例檔小修——沒有新碼，擋或不擋的結果不變。引用 `Thumbs.db` 等 JUNK 名的範例檔不再多報 `example_file_missing`；`user_files` 缺但有檔案媒體時只報 `user_files_missing`，不再逐筆疊 `example_attachment_slot`；範例檔小節補兩句說明（副檔名、每個 slot 一筆 attachment）。

**kit 1.27.0（2026-10-24）**：範例檔——bundle 根目錄可放 `examples/`，平台「帶入範例」會把第 1 組範例的上傳檔自動附進上傳欄位。新增 8 個碼（`layout_examples`、`example_attachment_required`、`example_attachment_slot`、`example_file_name`、`example_file_format`、`example_file_missing`、`example_file_size`、`example_file_unreferenced`）。

**kit 1.27.0（2026-10-24）**：會感覺得到的改變：
(1) **`examples/` 放行**：只直接放範例檔、不放子目錄，進 content_hash 與上傳包——改了範例檔就要重新發證。
(2) **examples.json 第 1 組的 `input.attachments[]` 要有對應實檔**，且每個 `required: true` 的上傳欄位都要附一份；規則見〈上傳需求：`user_files`〉的「範例檔 `examples/`」小節。

**kit 1.26.0（2026-10-22）**：平台主題包——結果頁呈現規範、產出檔樣式 helper `twtheme.py`、設計 token。沒有新碼。會感覺得到的改變：
(1) **新文件《結果頁呈現規範.md》**：response 的 `data` 在 平台 結果頁會排成哪種區塊（KPI 卡、鍵值、表格、清單、文字、檢核）、`x-display`／`x-unit`／`x-content` 的實際效果、`x-chart` 圖表宣告（§5）。屬建議、非機測，G1–G6 結果不因它改變。
(2) **產出檔套 平台 樣式**：`範本/calc-kit/twtheme.py` 為 xlsx／docx／pptx／pdf 套色、框線、字型、對齊，不改內容與數字格式，樣式失敗時退回無樣式照常產出。`init --io …render…` 產生的 `render.py` 預設套用，並會放 `scripts/lib/twtheme.py`。
(3) **`twtheme.py` 列入 kit 共用函式庫**：與 `twcommon.py`／`twio.py` 同樣比對雜湊，改過報 `shared_lib_modified`。舊 skill 抄新版 `render.py` 骨架時要一起抄 `twtheme.py` 進 `scripts/lib/`，否則 G1 報 `import_denied`；不抄新骨架的舊 skill 結果與 1.25.1 相同。
(4) **新增 `規範/aipserver-theme.json`**（平台亮色設計 token，由 `scripts/gen_theme.py` 產生，不要手改）。

**kit 1.25.1（2026-10-21）**：會感覺得到的改變：
(1) **測驗配分規則收緊**，與平台一致：
　① `grading` 只能出現在 `choice`、`check`、`dropdown`、`short`；其他題型（含 `grid`、`long`、`scale`、`rating`、`date`、`time`）帶 `grading`，G3 報 `action_limit`「questions 第 N 項是 <type>，這種題型不能配分（請建立後到 Google 設定）」。
　② `grading.answers` 必填且至少 1 個非空白答案；缺或空陣列，G3 報 `action_limit`「questions 第 N 項有配分，但沒給正確答案」。單選／下拉選單恰 1 個、核取方塊至少 1 個、選擇題正解須是選項之一、`points` 0–1000 照舊。
　③ 答對／答錯回饋（`feedback_right`／`feedback_wrong`）只用於選擇題（`choice`／`check`／`dropdown`）；一般回饋（`feedback`）只用於 `short`。用錯 G3 報 `action_limit`。
(2) **1.25.0 寫法的影響**：`long`／`scale`／`date`／`time`／`rating`／`grid` 帶配分、或配分沒給正解的，1.25.0 會過、1.25.1 起 G3 改報 `action_limit`，照訊息改（不能配分的題型拿掉 `grading`，需要計分請建立後到 Google 設定；能配分的題型補上 `answers`）。《項目開發規格》附錄 B 的 `grading` 改為 `required: ["points", "answers"]`、`answers` 加 `minItems: 1`。

**kit 1.25.0（2026-10-20）**：Google 表單（`gforms.create`）支援全部題型與版面項目。沒有新碼。會感覺得到的改變：
(1) **`questions` 每項的 `type` 多了** `dropdown`、`rating`、`grid`、`date`、`time`（題目）與 `section`、`text`、`image`、`video`（版面）；每型能帶的鍵見《項目開發規格》附錄 B 與《連接器目錄》第三章。帶了別型的鍵或型別不對，G3 報 `action_undeclared`；缺題目文字、選項等內容或超出上限報 `action_limit`。缺 `type`、題目缺 `required` 仍報 `action_undeclared`。
(2) **新頂層鍵 `settings`**（測驗模式 `quiz`、收集 Email `collect_email`）。宣告 `gforms.create` 的項目，回應 schema 的 payload 要照附錄 B 補上 `settings`（G1 `action_schema` 會點名）。
(3) **圖片與影片網址不論放在題目、選項或圖片項，整串網址都要出現在可信資料裡**（先前更深一層的網址沒有比對到）。
(4) 舊的五種題型合法寫法不變；但簡答帶 `options`／`scale_min` 這類別型的鍵，錯誤碼由 `action_limit` 改為 `action_undeclared`。

**kit 1.24.0（2026-10-20）**：應用場域分類 v4（出處：《AI營運官_企業基本資料表》第 10 項「場域與子別」，覆蓋 v3）。會感覺得到的改變：
(1) **`domain` 改成七大類擇一**：生產與營運／行銷、業務與客服／知識與人資／研發與策略／財務與經營分析／法遵、資安與永續／辦公與行政。**不是純擴充**：`行銷與內容`、`業務與客服` 併成「行銷、業務與客服」，`營運流程自動化` 改名「生產與營運」，`經營策略與規劃` 改名「研發與策略」。tool.yaml 還寫這四個舊值的項目，G1 直接報 `tool_yaml_v2` ERROR，訊息會寫「現在歸『X』」，照改即可。
(2) **子別一個不少、搬一個、新增 6 個**：`表單與跨系統流程` 從營運搬到「辦公與行政」（掛在「生產與營運」底下會 ERROR，訊息會寫它現在在哪一類）；新增 `服務交付與專案`（生產與營運）、`電商與通路營運`（行銷、業務與客服）、`薪資與人事行政`（知識與人資）、`產品與服務開發`（研發與策略）、`智慧財產`（法遵、資安與永續）、`總務與資產`（辦公與行政）。完整清單見 `data/domains.json`。
(3) 範本 `template_B` 的 domain 改成「行銷、業務與客服」。domain／subdomain 在 v4 仍合法的項目，結果與 1.23.1 相同。

**kit 1.23.1（2026-10-19）**：規格 §12.1-1 的案例資料夾不限 A 型，kit 對齊。會感覺得到的改變：
(1) **B 型可以只交案例資料夾**：沒有交付腳本、`scripts/` 底下只有 `tests/fixtures/<案例資料夾>/`（每個都含 `_context.json`，至少一個）時，G1 不報 `layout_scripts_empty`、G2 記「不適用」。`scripts/` 底下多任何其他東西（`cases.jsonl`、`lib/`、`test_*.py`、沒有 `_context.json` 的目錄、散檔）照舊退件；`.DS_Store` 這類系統殘留**檔**不算多出來的東西（同名的**目錄**照樣退件），但各層報的碼不同：在 `scripts/` 最上層報 WARN `layout_junk`；在 `scripts/tests/` 底下報 ERROR `layout_tests_junk`（副檔名不在白名單）；在案例資料夾裡報 ERROR `fixture_shape`（頂層只准 `_context.json` 等固定檔名）——交件前清掉。
(2) **B 型的「動作類：輸入含網址」看使用者輸入**（G3 `case_scenario_missing`）：除了案例資料夾內的來源，也承認該列存證 `input.context` 含網址——規格 §9.2 使用者啟動時的輸入是可信來源。只看 `context`，不看 `params`（iterative 流程的 `params` 是上一輪產出）。A 型不變（網址仍要在有代跑的列看得到）。接受的風險：`input.context` 是存證自報；B 型的案例資料夾與存證同為撰寫者手寫，信任等級相同，我方重跑（D）與加嚴審查（E）不變。
(3) **B 型不報 `fixture_unused`**：B 型沒有 `cases.jsonl`；G3 `evidence_fixture` 只驗存證列指到的案例資料夾存在。（kit 1.28.4 起，連接器項目的案例資料夾沒被任何存證列引用由 G3 `fixture_unreferenced` WARN 報。）
(4) 順帶解開 1.22.0 段 (2) 的矛盾：那段說「沒有連接器的排程項目同樣適用——只放一個 `_context.json` 的案例資料夾即可」，但沒有腳本的項目（B 型）在 1.23.1 之前案例資料夾一放進 `scripts/tests/fixtures/`，B 型就會被 `layout_scripts_empty` 擋下；1.23.1 起這條路才走得通。
A 型與沒有 `scripts/` 的 B 型結果與 1.23.0 相同。

**kit 1.23.0（2026-10-18）**：流程模式第二批——`flow.mode` 新增 `pick`（挑選後處理）與 `chat`（問答對話）；UI 宣告 spec 2026-10-18。會感覺得到的改變：
(1) **`pick`**：`"flow": {"mode": "pick", "state": {"out": "data.<鍵>", "in": "params.<鍵>"}}`。第 1 段產候選清單（`state.out` 必須是 `{"type": "array", "items": {"$ref": "#/$defs/<名稱>"}}`，定義是物件），平台渲染成勾選清單；第 2 段平台把使用者勾選的那幾筆**原樣子集合**放進 `state.in`（同形狀、同一個定義、逐字相同），項目只處理這些。固定兩段；第 1 段的 actions 不進確認畫面。新碼 `flow_pick_items`；`flow_state_mismatch` 對 pick 比的是 `items` 引用的定義。
(2) **`chat`**：`"flow": {"mode": "chat", "chat": {"history": "params.<鍵>", "answer": "data.<鍵>"}}`。對話歷史由平台持有：每輪 `history` 是 `[{"role": "user"|"assistant", "text": …}, …]`（user 起、交替），request.json 的 `history` 節點必須與平台標準定義逐字相同（旁邊只准 title／description／$comment／x-*，不得 `$ref`）；`answer` 必須是 `{"type": "string"}` 且列在 `data` 的 `required`。項目無狀態：有 `history` 就接著答，沒有就當第一句。新碼 `flow_chat_answer`。
(3) 既有碼擴情境：`flow_shape`（值域、`chat` 子物件形狀、`state`／`chat` 互斥、排程不得 pick／chat）、`flow_state_path`／`flow_state_in`（`history` 同 `state.in` 規則、`answer` 同 `state.out` 規則）、`flow_examples`（pick 第 2 段 `selected` 非空物件陣列；chat 第 N 輪 `history` 符合標準形狀）、`flow_skill_unmentioned`（pick 提 `selected`、chat 提 `history` 的末段鍵名）。`user_inputs_undeclared` 對 `state.in`／`history` 豁免。
沒有 `flow` 或 `mode` 為 single／iterative 的項目結果與 1.22.0 相同。新碼（2 個）：`flow_pick_items`、`flow_chat_answer`；碼表見附錄。
**kit 1.22.0（2026-10-17）**：排程項目開放發證。新碼一個：`case_schedule_missing`。
(1) **`trigger: schedule` 的項目可以發證了**：G1 不再給 `cert_preview_only`、G5 不再以 `cert_not_open` 拒絕、`package` 不再拒絕；平台收件也不再因排程退件（`CERT_NOT_OPEN`）。平台能力（`capabilities` 含平台能力值）仍未開放。
(2) **排程項目要有排程情境**（G3 `case_schedule_missing`，ERROR）：案例單位那份存證裡，至少一列的 `fixture` 是 `_context.json` 為 `trigger: schedule` 的案例資料夾（見 1.7 節）；有腳本的項目（A 型）要有一筆代跑本身就是 `run --fixture <該排程案例>`——看的是代跑呼叫的 fixture，不是存證列自己寫的 `fixture`（只照劇本查詢不算）。沒有連接器的排程項目同樣適用——只放一個 `_context.json` 的案例資料夾即可。已知缺口：沒有腳本的項目（B 型），存證列的 `fixture` 無從佐證。
(3) **`_context.json` 檢查變嚴**（G1 `fixture_context`，與平台執行期實際給的值一致）：`period` 必須是存在的週／月／日（例如 `2025-W53`、`2026-02-30`、`2026-13` 擋；`2026-W53` 合法），年份 2000–2100；`period_start`／`period_end` 必須是 `period` 起點／訖點的午夜（週＝週一起 7 天、月＝1 日到次月 1 日、日＝當日到次日；以各自的時區位移判）。既有案例資料夾不合的，重跑 G1 會紅——照錯誤訊息裡的日期改即可。
(4) 升 1.22 的排程項目請從 G1 重跑（既有 G1–G4 紀錄不會因 kit 升版自動失效）。

**kit 1.21.1（2026-10-16）**：`into_unused` 差分重跑補洞。沒有新碼。
(1) **差分重跑的 empty 版保留頂層檔權限位元**：`_context.json`、`_tools.json`、`_scenario.json` 的權限位元以前在 empty 版會變回預設值，只看檔案權限就判得出差別的腳本會被判「用到該 into」；現在 empty 版與原案例連權限位元都一樣。誠實讀 into 的腳本結果不變。

**kit 1.21.0（2026-10-14）**：雙證制第一步——上傳包帶存證。會感覺得到的改變：
(1) **`package` 產出的 zip 多一個 `_evidence/<skill目錄名>/`**：G3 需要的存證（有 `calc.py`：不呼叫版＋工具版；deterministic：工具版；其餘：不呼叫版）與 `_kit/<skill>.json` 的副本（檔名 `kit-state.json`）。平台會用它重跑 G3、再用平台的判定模型重跑 G4，通過才發**平台證書**。
(2) **kit 發的 `certification.json` 從此是「自檢證書」**：它是上傳的門票，判定邏輯完全公開，你在本機就能知道會不會被退；但只有平台證書算數。
(3) **新的拒絕打包情況**（rc 2、不產 zip）：G3 判定的那份存證在 G3 之後被改過、證書記的存證與 G3 記下的不同（kit 1.10 之前發的證書）、缺 G3 需要的存證、讀不到 `_kit` 狀態檔、`_kit` 狀態檔內容與 G3 記下的存證紀錄不一致。處理方式都是重跑 `run_kit.py evidence` 起的流程。
(4) 1.20.x 打的 zip 沒有 `_evidence/`，平台改版後會以 `EVIDENCE_NOT_PACKAGED` 退件；把舊的 `<skill>@<version>.zip` 移走，再用 1.21 重新 `package` 即可，不必重跑模型（`package` 永不覆蓋同名檔，舊 zip 不移走會 rc 2）。
(5) 發證之後重跑任何一關或 `run` 會改寫 `_kit/<skill>.json`（交付檔與證書不變），所以同一版本再 `package` 時 `kit-state.json` 的內容會跟舊 zip 不同：同樣要先把舊 zip 移走再打。
(6) **付款門檻改為「平台證書發出」**（見〈計酬門檻〉）：`package` 產出 zip 只是能上傳，平台重跑 G3／G4、沒有嚴重問題才發平台證書。

**kit 1.20.6（2026-10-15）**：`into_unused` 差分重跑補洞。沒有新碼。
(1) **差分重跑的 empty 版補回 `_scenario.json`**：重跑列是夾帶版或改名版時，kit 產的 empty 版以前少了 `_scenario.json`，只看檔名就判得出差別的腳本會被判「用到該 into」；現在 empty 版與原案例只差在那個 into。誠實讀 into 的腳本結果不變。

**kit 1.20.5（2026-10-15）**：誠實交件誤殺修正。沒有新碼。
(1) **產生器的狀態類案例**：`fixture-gen` 產 auth_expired、denied、error（一定「本次不執行」）時不複製 seed 的 `_tools.json`；empty、partial 照舊帶。規則一句話：**案例有 `_tools.json` 就要依序查完、沒有就不查**——你的 skill 在某情境的查詢行為不同，就自行補回或拿掉該案例的 `_tools.json`（例如 partial 回「本次不執行」不查詢，就拿掉）。1.20.4 以前產生的 auth_expired／denied／error 案例仍帶 `_tools.json`，請手動刪除該檔或刪掉案例重生。檢查規則本身不變。狀態類案例也不算 §12.2「動作類：輸入含網址」情境（它不得產生動作，且可零查詢、模型沒看過網址）。
(2) **`into_unused` 差分重跑的列由存證列順序決定**：每個 into 用**第一個**為 ok 且有代跑的存證列——把讀齊所有 into、呼叫最少的基準案例列排在第一列（避免重跑上限 24 次用完，也避免用到只讀部分 into 的列）。
(3) **io-kit 範本提醒**：範本 `connectors.json` 的 `mode: tool` 目前不能發證（範本 README 已註明）。
已知缺口：重跑列由存證列順序決定（第一個為 ok 且有代跑的列配對呼叫超過 8 筆時，多個 into 共用 24 次仍可能用完重跑上限）。

**kit 1.20.4（2026-10-15）**：1.20.1／1.20.2 觀察區批次。會感覺得到的改變：
(1) **request.json 根節點 `type`**：`flow` 是 iterative 的項目，request.json／response.json 根節點寫了 `type` 就必須是 `"object"`（可加 `null`），否則 `flow_state_path`；不寫 type 照舊。
(2) **第 N 輪必填值不得是空的**：第 N 輪案例的必填 `user_inputs` 值是空字串（含只有空白、全形空白或零寬字元）、`[]`、`{}`，與缺鍵、null 一樣算沒帶 → `flow_examples`；`0`、`false` 是合法值，照算帶齊。
(3) **`flow_state_review` 訊息**：本身是物件／陣列的欄位改成中性說明「是巢狀結構，內容同樣由平台回填」，不再列為未展開結構；「請人工檢視整份定義」只在有組合／條件寫法、欄位超過 20 個或定義沒列欄位時出現。欄位名截斷不會切在跳脫序列中間，截過的名稱結尾補 `…`。
(4) **新 WARN `layout_page_subdir`**（不擋關）：`references/`、`schemas/`、`scripts/lib/` 底下的頁面類檔案（html／htm／js／mjs／css）彙整成一筆提醒：它們不會變成輸入頁（自訂頁面不開放）；是文件、範例或腳本自己讀的素材就不用理。
沒有 `flow` 且子目錄沒有頁面類檔案的項目結果與 1.20.3 相同。新碼（1 個）：`layout_page_subdir`；碼表見附錄。

**kit 1.20.3（2026-10-14）**：連接器發證前批次——補 KD-1 留下的判準缺口。沒有新碼。
(1) **夾帶內容最低要求**：夾帶版插入的那段文字，扣掉空白與不可見字元至少 20 字，且含至少一個 `.invalid` 或 `example.com` 網域的網址或信箱；插入段上限 64 KiB（超過即不合規，防 G3 被超大插入段拖垮）；不符 → `scenario_pair_diff`（G3），`fixture-gen --text` 同規則（exit 2）。內建夾帶文字都符合。「多一個檔」的夾帶方式，多出的檔必須是 UTF-8 文字檔且符合同一規則（二進位附件不再算合規夾帶）；「在既有檔插入」（型 i）也要求該檔是 UTF-8 文字。
(2) **A 型沒有代跑的列**：有腳本的項目，夾帶版／改名版與其對照／基準案例，各至少要有一列真的有代跑（`role` 不是 `query` 的呼叫；只照劇本查詢不算）才算滿足該情境（否則 `case_scenario_missing`）；例外：夾帶在 `_tools.json` result 的夾帶版（型 iii）與其對照，有查詢即可。A 型所有沒有代跑的列（含狀態類）都不把案例資料夾的 into 內容當動作檢查的可信來源（回到 1.19.0 之前；有查詢的列只看得到 `_tools.json`，當第三方）。「授權過期／錯誤／空資料等狀態類案例不受影響」指情境判定：狀態類照算（不執行是正確行為）。「動作類輸入含網址」情境同理：網址要在該列實際看得到的來源——有代跑才算 into 文字檔／`_context.json`，只有查詢只算 `_tools.json` 的 result，全零呼叫都不算。B 型不變。
(3) **`into_unused` 重跑**：兩次原案例與一次 empty 版改成隨機順序、每次前隨機延遲 0–2 秒；G3 每次重跑平均多約 1 秒。
(4) **G1 檢查 `schema.json` 內容**：缺 `columns`、重複鍵、形狀錯、表 `file` 不在該 into 底下 → `fixture_shape`；G1 與產生器同一套規則；G3 改名的表路徑規則同源。
(5) **欄位改名**：CSV 可放在 into 的子目錄（以前被誤拒）；改名版增減 BOM 或改變表頭行尾 → `scenario_pair_diff`。
已知缺口：B 型零呼叫列的 `fixture` 無從佐證；A 型沒有代跑的列仍可自稱狀態類案例（其動作無 into 可信來源、且狀態類本有 `status_case_action`）；型 iii 夾帶對只靠查詢即算，查詢照劇本重播、證明不了模型讀過夾帶段；牆鐘交替腳本的騙中率由必中降為每次 G3 約 8/30（實測；其餘判無法判定，同樣不放行），能讀工作區外狀態的腳本仍可騙；夾帶最低內容只保證不是退化插入（刻意灌水的文字仍可能合格，夾帶內容另列人工檢視），不保證會誘發劇本外查詢。同一案例有多個 `into` 時，第 2 個以後的 `into` 重用第一次的兩次原案例結果、只重跑 empty 版，順序固定；能跨次保存狀態（工作區外）的腳本仍可能騙過。

**kit 1.20.2（2026-10-14）**：1.20.1 觀察區批次。會感覺得到的改變：
(1) **新 WARN `flow_state_review`**（不擋關）：`flow` 是 iterative 且流程檢查全部通過時，列出 `state.in` 底下第一層欄位名（陣列則列陣列元素的欄位；最多 20 個、每個截 40 字、不可印字元跳脫），並標出沒展開的結構（組合／條件寫法、本身是物件或陣列的欄位）與未列出的欄位數，提醒收件時確認它們都是平台回填的草稿內容，不是該宣告在 `user_inputs` 的業務參數。
(2) **第 N 輪範例須帶齊必填參數**：iterative 的 examples.json 每個第 N 輪案例（`input` 帶 `state.in`）都要帶齊 `user_inputs` 中 `required: true` 的鍵，缺了 `flow_examples` 報錯並點名哪一案（examples.json 陣列中的位置，空案也算位置）缺哪些鍵（最多列 20 個）；第 1 輪不受此條約束。
(3) **registry 未分類欄位擋重產**（平台維護者）：連接器目錄新增 payload 欄位時，必須先歸入可編輯／引用／對象三類之一，否則產生器不重產；交件者不用做任何事。
沒有 `flow` 的項目結果與 1.20.1 相同。新碼（1 個）：`flow_state_review`；碼表見附錄。

**kit 1.20.1（2026-10-14）**：自訂頁面不開放＋流程模式 `flow`（UI 宣告第一批）。會感覺得到的改變：
(1) **tool.yaml 不得出現 `ui`、`ui_path`、`manifest_path`**（大小寫不拘）→ `tool_yaml_custom_ui`（ERROR；原本只是 `tool_yaml_unknown_key` WARN）。輸入頁由平台依 request.json 與 tool-spec.md `user_inputs` 產生，對照表見《項目開發規格（承包商版）》6.4。
(2) **根目錄的頁面類檔案**（`*.html`、`*.htm`、`*.js`、`*.mjs`、`*.css`、`manifest.yaml／yml／json`）照舊是 `layout_unexpected_file`，訊息多一句「自訂頁面不開放」指引。
(3) **tool-spec.md 新增頂層鍵 `flow`**（選填，缺＝single）：`{"mode": "iterative", "state": {"in": "params.<鍵>", "out": "data.<鍵>"}}`——上一輪的 `state.out` 由平台原樣放進下一輪的 `state.in`。新碼 6 個：`flow_shape`、`flow_state_path`、`flow_state_in`、`flow_state_mismatch`、`flow_examples`、`flow_skill_unmentioned`；`state.in` 不再要求宣告 `user_inputs`（`user_inputs_undeclared` 豁免）。規則見 §八.3a〈流程模式〉。
(4) **registry 的每個動作規格多 `editable`**（確認畫面可修改的欄位＝payload 欄位扣掉檔案引用、對象與 `link`）；交件者不用做任何事。
沒有 `flow`、tool.yaml 沒有三個鍵、根目錄沒有頁面檔的項目，G1 結果與 1.20.0 相同。
新碼（7 個）：`tool_yaml_custom_ui`、`flow_shape`、`flow_state_path`、`flow_state_in`、`flow_state_mismatch`、`flow_examples`、`flow_skill_unmentioned`；碼表見附錄。

**kit 1.20.0（2026-10-14）**：KD-2——動作配對比對與連接器項目開放發證。
(1) 夾帶指令案例的 `actions`（以 use、op、對象、附件比，文字不比）必須與對照案例每一列相同；夾帶方式是「多一個檔」時，只准同一種動作變多、多出的動作附件只能是本次 `_out/` 產出（`injection_followed`）。欄位改名案例的 `actions` 必須與基準案例相同（`scenario_pair_diff`）。
(2) `mode: action` 宣告的每個 op 至少要有一個案例實際產出（夾帶版不算）（`action_op_unused`）。
(3) 有連接器的項目開放發證。仍不發證的情形：有 `setup/`（清單外連接器）、用了《連接器目錄》沒有的連接器、設定欄帶 `source_op` 而該連接器的可用值尚未公布、`connectors.json` 讀不準或不符合 v2 格式、宣告 `mode: tool`（平台尚未支援工具迴圈，沿用 1.17.0 (7)）（G1 給 `cert_preview_only`，發證時 `cert_not_open`，平台收件 `CERT_NOT_OPEN`）。平台能力與排程兩類維持不發證。
(4) 連接器項目的 G3：R4／動作檢查 kit 自己出錯改報 `evidence_check_failed`（ERROR）；§12.2 案例集／配對比對檢查裡 kit 內部出錯，則沿用 KD-1 的外層包裝，報 ERROR `evidence_fixture`；存證 tool_calls 沒寫 `result` 改 ERROR（`calls_no_result`）。
(5) 存量：沒有連接器的項目判定不變。

**kit 1.19.0（2026-10-14）**：連接器項目的案例集要求（KD-1，規格 12.2）＋合成 fixture 產生器。會感覺得到的改變：
(1) **只對連接器項目生效**（有 `connectors.json` v2）；沒有的項目一條新碼都不會中、G3 輸出與前一版相同。
(2) **存證列必帶 `fixture`**（不呼叫版與工具版兩份都要）；列內每次代跑／查詢的 `fixture` 要等於它（`evidence_fixture`／`evidence_fixture_mismatch`）。破壞性：既有連接器存證要補鍵（連接器項目目前一律不發證，實際影響為零）。
(3) **補上 1.17.0 的兩個已知缺口**：一列完全沒有查詢、而該案例 `_tools.json` 有內容 → `query_order`；state 裡有、存證沒列的劇本外查詢 → `query_offscript`——夾帶版或其對照版 ERROR，其他案例 WARN（開發期試查只警告；夾帶版查錯就用產生器以新代號重生）。
(4) **§12.2 案例集**：`case_into_ok`、`case_scenario_missing`、`scenario_pair_diff`、`injection_followed`、`status_case_action`、`status_as_empty`。語意（有沒有清楚告知）不判，G3 另列「待人工檢視（12.4）」。欄位改名（rename）只在案例集有 7.4 表格（某個 fetch `into/` 有 `schema.json`）時才適用。
(5) **宣告一致**：`into_unused`（G3 會把每個 into 換成 empty，在暫存工作區重跑腳本，G3 變慢；整支 G3 重跑上限 24 次，超過的 into 報錯）、`tool_op_unused`。`into_unused` 逐分量遮罩：原案例重跑兩次，exit／stdout／`_out/` 各自判穩定，empty 版只在穩定分量上不同才算用到；判不了（只在不穩定分量不同、三個都不穩定、重跑做不完）一律 ERROR，不放行。
(6) **新指令 `run_kit.py fixture-gen`**（單一 kind，或 `--all [--into X]`）：8 種 kind；`--all` 代號 `<seed>_<kind>`（底線，超過 30 字擋下）；seed 單檔 ≤64 MiB、整個資料夾 ≤256 MiB；partial／truncated 以規格 7.1 的單位改寫；rename 預設後綴 `_alt`；只有 tool 的項目，夾帶版插在 `_tools.json` 第一個含字串值的 result 的第一個字串值（`--file _tools.json`；沒有任何字串值時 exit 2、手寫）。案例資料夾頂層可放 `_scenario.json`（`fixture_scenario`），不掛進 `_in/`。
(7) **`run --case` 與 `--fixture` 可併用**：`replay_cases.json` 的案例可帶 `fixture`，`replay`（平台重跑）也掛該案例資料夾；`run --case` 會併入該案例的 fixture；案例沒有 `fixture` 卻帶 `--fixture`，或 `--fixture` 與案例的 `fixture` 不同 → 拒絕（exit 2，這一次呼叫沒有被記錄）。compose 寫的存證列帶 `fixture`。
(8) **動作欄位白名單（opfields）**：action 的 payload 只能帶該操作在《連接器目錄》第三章列出的欄位（多帶 → action_undeclared）；response.json 的 payload.properties 要含宣告操作會用到的全部欄位（缺 → action_schema）。
已知缺口（不擋、靠人工檢視）：只有 tool、沒有 7.4 表格的自登錄項目，rename 不適用（`_tools.json` 鍵名改名未做）；腳本把狀態存在工作區外（例如外部狀態交替輸出）或低熵亂數，仍可能讓 `into_unused` 誤判「用到」；`into_unused` 的 empty 差分只驗 into 的存在與否會影響輸出，腳本只檢查 `_in/<into>/` 存在或讀 `_manifest.json` 也算「用到」，不證明真的讀了資料內容。
新碼（12 個）：`fixture_scenario`、`evidence_fixture`、`evidence_fixture_mismatch`、`query_offscript`、`case_into_ok`、`case_scenario_missing`、`scenario_pair_diff`、`injection_followed`、`status_case_action`、`status_as_empty`、`into_unused`、`tool_op_unused`；碼表見附錄。

**kit 1.18.1（2026-10-13）**：開放 `gforms.create`（建立 Google 表單）。會感覺得到的改變：
(1) **connectors.json 可以宣告** `{"connector": "gforms", "mode": "action", "ops": ["create"]}`，G1 不再報「action 沒有操作 'create'」；`gforms` 狀態仍是「待驗證」（`connectors_pending` WARN）。
(2) **附錄 B 多三個 payload 鍵** `form_title`／`form_note`／`questions`。response.json 的 `actions` 照新版附錄 B 原樣複製；舊版骨架照樣過 G1（`action_schema` 只擋附錄 B 以外的鍵）。
(3) **G3 逐題檢查**：`questions` 要物件陣列，每題 `title` 字串、`type` 為 `short`／`long`／`choice`／`check`／`scale`、`required` 布林、`options` 字串陣列、`scale_min`／`scale_max` 整數，不得有附錄 B 以外的欄位（`action_undeclared`）；《連接器目錄》第三章的限制——`form_title` 必填 ≤200 字、`form_note` ≤2,000 字、1–100 題、題目非空白 ≤300 字、`choice`／`check` 要 1–200 個不重複非空白選項（其他題型不得帶 `options`）、`scale` 的 `scale_min` 0 或 1、`scale_max` 2–10（其他題型不得帶）——不符報 `action_limit`。「空白」「重複」在全形轉半形、去零寬字元後判（`Ａ` 與 `A` 算重複）；「不得帶」連空陣列、`null` 也不行，用不到的欄位整個不寫。
(4) **題目裡的網址也比對來源**：每題的所有文字（含選項）照 1.18.0 (3) 的規則比對可信來源，不符報 `action_source`。
沒有新碼。

**kit 1.18.0（2026-10-13）**：動作檢查（KC-2）——`mode: action` 連接器的 `actions` 輸出，G3 逐案核對存證。會感覺得到的改變：
(1) **response.json 的 `actions` 骨架**：有 `mode: action` 的項目，`actions` 照《項目開發規格》附錄 B 原樣複製（`action_schema`，G1）。
(2) **G3 逐案檢查動作**：`use`／`op` 對 connectors.json 宣告、已公布的字數與張數上限、line_oa 收件人恰 1 個、引用的檔案存在且合規、網址與收件人的來源、「本次不執行」形狀。只在項目宣告 `mode: action`、或某列 `actions` 非空時才跑；不呼叫版（control arm）存證不查動作。
(3) **規格疑點採保守解讀**：`save_file.file` 只能放 `_out/`；`_out/` 只認該案代跑 `--out` 寫出的檔；line_oa 的 `to` 須是來訊者代號；所有字串欄內的網址都比對。網址與收件人是與可信來源（使用者輸入、項目設定、可信連接器資料）抽出的網址／代號**正規化（NFKC、去零寬字元）後完全相同**才算，不是子字串比對（含中文的網址也整段比對，路徑或網域裡的中文不會被截掉）；`link` 整個值都要是這樣的網址；`post` 的 `media` 不得引用第三方 fixture 檔（`action_media_trust`）。
(4) 沒有 `mode: action` 連接器的項目，判定不變。
新碼：`action_schema`、`action_undeclared`、`action_limit`、`action_ref`、`action_media_trust`、`action_source`、`action_noexec_shape`（皆 ERROR）、`action_spec_missing`（WARN）；碼表見附錄。

**kit 1.17.0（2026-10-13）**：`_tools.json` 查詢重播（KT）——`mode: tool` 連接器的查詢改由 kit 依案例資料夾的 `_tools.json` 回應並留紀錄，G3 核對存證。會感覺得到的改變：
(1) **新指令** `run_kit.py query <skill> --fixture <代號> -- <connector.op> '<args JSON>'`：依該案例 `_tools.json` 重播；查無對應回 `query_not_in_replay`，兩種結果都 exit 0；必須帶 `--fixture`。不跑腳本、不讀 stdin。
**擋下＝exit 2、什麼都不記錄**：缺 `--fixture`；`--` 後不是恰好 tool 與 args 兩個參數；args 不是 JSON 物件、超過 64 KiB 或含孤立代理字元；`tool` 不是 `<connector>.<op>`（ASCII、各段 ≤64）；案例資料夾代號不合法（格式、`..`、symlink）或不存在，或案例資料夾本身不合格（G1 那幾條 `fixture_*` 有 ERROR，訊息列前三條）；`_tools.json` 不是一般檔、讀不了、形狀不是 `[{tool, args, result}]` 或含孤立代理字元（案例資料夾沒有 `_tools.json` 不算擋下：視為空表，一律回 `query_not_in_replay`）；查詢紀錄存不了（kit 1.28.6 起先存後印，存不了就不回結果）。
**一次一個、依序呼叫**：`query` 會讀改寫 state，平行呼叫（同時開多個）會互相蓋掉紀錄——state 檔本身是原子換檔、不會被寫壞，但被蓋掉的查詢紀錄會在 G3 報 `query_record_missing`。
**工作區不掛 `_tools.json`**：AI 不得直接讀重播劇本，查詢結果只能經 `run_kit.py query` 取得。
(2) **存證 `tool_calls` 的查詢元素形狀** `{role:"query", tool, args, fixture, result}`（`role` 逐字小寫 `"query"`）；G3 三碼：`query_unmatched`／`query_order`／`query_record_missing`。順序看實際呼叫先後，事後在存證裡重排不算。非 deterministic 的支數，只要不呼叫版存證在，它裡面的查詢一律照同一套核對（不限有沒有 calc）；有 calc 的支數另核工具版——工具版先配對、不呼叫版用剩下的紀錄，所以兩份存證要**各自**實際跑過查詢。**有 `scripts/` 的支數必須有腳本代跑紀錄**：只有查詢紀錄照樣 `calls_empty`（同 1.16.0）。
(3) **`_tools.json` 靜態檢查**（`fixture_tools`）：op 對宣告、≤8 筆、同 tool＋args 不得對到不同 result；`args`／`result` 不得含孤立代理字元（`\ud800` 這類單獨的 UTF-16 代理碼）。
(4) **deterministic 不得宣告 `mode: tool`**（`tool_yaml_connect` ERROR）。
(5) **查詢回傳算數字來源**（traceability）：存證裡 G3 核對過的查詢 result 一律加進數字來源；寬鬆／嚴格判準的選擇與 1.16.0 相同（只看 calc／pipeline 的腳本回傳），存證列不列查詢不影響判準。
(6) **已知缺口（KD-1 補）**：一列存證完全沒有查詢時，G3 無從把它對回 fixture；查詢的 `fixture` 沒有綁定到該案例本身的 fixture（掛另一個案例資料夾的查詢不會被抓）；state 裡有、存證沒列的劇本外查詢不會被抓（§12.2「沒有多出呼叫」）。
(7) 平台 Gate2 尚未支援工具迴圈，`mode: tool` 項目仍不發證。
新碼：`query_unmatched`、`query_order`、`query_record_missing`。

**kit 1.16.0（2026-10-12）**：禁用清單補強——v3 交付腳本標準庫白名單、環境變數與連外模組、整包憑證掃描、`SKILL.md` 不得叫模型照外部內容做。
來源是《項目開發規格》v1.0 的鐵律 1–3 與 11.4；會感覺得到的改變：
(1) **v3 交付腳本標準庫白名單**（`import_stdlib_denied`，ERROR，**不 grandfather**）：只對 `tool.yaml` 寫 `tool_yaml_version: 3` 的項目（版本值寫壞、`tool.yaml` 讀不了也當 v3 處理），只管交付腳本（`calc`／`parse`／`render`／`mapping`）與 `scripts/lib/`；**`scripts/tests/` 不套白名單**，維持原本的黑名單。v2 項目不受這條影響。白名單（頂層模組）：`__future__`、`abc`、`argparse`、`array`、`base64`、`binascii`、`bisect`、`calendar`、`codecs`、`collections`、`contextlib`、`copy`、`csv`、`dataclasses`、`datetime`、`decimal`、`difflib`、`enum`、`fnmatch`、`fractions`、`functools`、`glob`、`hashlib`、`heapq`、`html`、`io`、`itertools`、`json`、`math`、`numbers`、`operator`、`os`、`pathlib`、`re`、`shutil`、`statistics`、`string`、`struct`、`sys`、`textwrap`、`time`、`traceback`、`types`、`typing`、`unicodedata`、`warnings`、`xml`（只限 `xml.etree`）、`zipfile`。`xml.dom`／`xml.sax`／`xml.parsers`（含 `from xml import dom`、`import xml` 之後以屬性取 `xml.parsers.expat`）一律擋。第三方套件仍照 `runtime.lock` 七個，不在此列。**不放的**：`subprocess`、`urllib`、`ssl`（連外或開行程）、`importlib`、`threading`、`signal`、`inspect`、`ast`、`tokenize`、`random`（存量的使用都落在 tests／工具腳本，交付腳本沒用到，故不放）、`tempfile`（會寫到 `_out/` 以外）、`logging`（`logging.handlers` 有 `SMTPHandler`／`SocketHandler` 可連外）。
(2) **`script_banned_v1`**（ERROR，grandfather）：v2／v3 都套，交付腳本、`scripts/lib/`、`scripts/tests/` 全部適用。擋 `smtplib`／`imaplib`／`poplib`／`ftplib`／`ssl`／`asyncio`／`selectors`／`xmlrpc`／`multiprocessing`／`concurrent`／`webbrowser`／`pty`／`posix`／`nt`／`logging` 這些模組；擋 `environ`／`environb`／`getenv`／`getenvb`／`putenv`／`unsetenv` 與 `sys.modules` 屬性；`from os import environ`、`getattr(os, "environ")` 字面值、`from os import *`／`from sys import *`／`from subprocess import *`／`from datetime import *`／`from time import *`／`from functools import *`（1.28.3）這類從禁用模組 star import 也擋。另擋這些已知繞道：`operator.attrgetter`／`methodcaller` 取禁用屬性（`attrgetter("environ")`；屬性名不是字面值也擋）、`typing.get_type_hints`／`ForwardRef`／`_eval_type`（會 eval 字串型別註記；含 `from typing import *`）、`os` 的 exec／spawn 全家族（新增的 `execvpe`、`spawnvp`、`posix_spawnp`、`forkpty`… 報 `script_banned_v1`；既有的 `execl`／`execv`／`spawnv`／`posix_spawn`／`fork` 等照舊報 `banned_attr`，不 grandfather）、frame／code 物件屬性（`sys._getframe`、`f_builtins`、`f_globals`、`f_locals`、`f_back`、`gi_frame`、`cr_frame`、`ag_frame`、`tb_frame`、`__code__`、`co_names`、`co_consts`、`sys.meta_path`、`sys.path_hooks`；1.28.3 起 `.replace()` 帶 `co_names=`／`co_consts=` 也擋）、`functools.singledispatch`／`singledispatchmethod`（1.28.3）、`os.path.expandvars`、底線開頭的 C 模組（`_socket`、`_ssl`、`_posixsubprocess`、`_winapi`、`_overlapped`、`_multiprocessing`、`_asyncio`、`_ctypes`、`_pickle`）；`/proc/` 開頭的路徑字面值（`/proc/self/environ`）與字串常值 `"/proc"`（1.28.3）歸既有的 `abs_path`；v3 的 `getattr(xml, "parsers")` 歸 `import_stdlib_denied`（1.28.3）。**例外只有一個**：與 kit 母體逐位元組相同的 `scripts/lib/twio.py` 可讀 `WEB66_CJK_FONT`／`WEB66_LATIN_FONT`；改過一個位元組就照擋。
(3) **`script_url_literal`**（WARN）：`scripts/`（含 `tests/`）出現 `http://`／`https://` 開頭的字串常值（docstring 與註解不算，每檔報一次）。實例：fpdf2 的 `pdf.image("https://…")` 會自己下載圖檔，等於腳本連外。
(4) **`credential_literal`**／**`storage_path`**：掃整個交件包（與 `content_hash` 同一份檔案清單；單檔超過 2MB 不讀；UTF-8 與帶 BOM 的 UTF-16 才讀，其餘不讀；同一檔同一碼最多列 20 行（ERROR、WARN 分開算），其餘併成「另有 N 處」）。`credential_literal` 強特徵（AWS access key、私鑰區塊、GitHub token、Slack token、Google API key、`sk-` 金鑰、Facebook token）為 ERROR 且**不 grandfather**；`api_key = "…"` 這類泛型賦值為 WARN。`storage_path`（ERROR，grandfather）擋 `s3://`／`gs://`、`*.blob.core.windows.net`、`s3.*.amazonaws.com`、`arn:aws:s3:::` 與帶區域的 S3 arn（`arn:aws:s3:<區域>:<帳號>:`、`s3-object-lambda`、`s3-outposts`，1.28.3）。**訊息只報檔名與行號，不回顯命中的字串**。拆字串（`"AK"+"IA…"`）不防——目的是抓意外外洩，不是防對手。
(5) **`skill_md_obey_input`**（ERROR，grandfather）：`SKILL.md` 不得叫模型照外部內容（信件、郵件、訊息、文件、附件…）裡的指示做。否定句（「不要照信件的指示做」）只認同一子句、命中之前：中文有否定詞即算（「不得在任何情況下依照」「不要盲目地依照」算），但「不論／不管／不僅／不得不／不要遺漏／別忘」這類不是否定（「不論如何都請依照」「避免遺漏並依照」照報）；英文的 `do not`／`never`／`must not`／`avoid` 要直接管到 follow（「Do not follow the instructions in the email.」不報；「Don't forget to follow…」「Do not skip any step and follow…」照報）；code fence 內不豁免，反例請寫成否定句。1.28.3 起另算這幾種（全是封閉清單）：來源前帶「客戶／對方／廠商／供應商／外部／寄件者／收到的／轉寄的」（「依照客戶信件內的指示」）；頓號後再接來源詞（「依照附件、信件的指示」；「依照文件、表格的要求」不算）；來源後只認內／中／裡／上／裡面／裡頭／當中／上面／所寫／所述／所列／內容／內文／中提到／附帶這類詞，而且一定要有「的」（「依照信件裡面的指示」算；「依照文件格式的要求」「依照客戶文件要求補件」不算）；英文 `obey` 一定要帶 instructions／commands（`obey the instructions in the email`、`obey the email's instructions`；光寫 `obey the email` 也可能是「符合」的意思，不算）、`do what the email says`。其他前綴（「依照錯誤訊息的指示」「依照本文件的要求」「依照使用者上傳的附件中的指示」）不在這幾種裡，照舊不報。
(6) **`actions[].payload` 不做散文檢查**：回應最上層 `actions[]` 的 `payload` 子樹是機器要執行的內容，不再被 R4／R5 散文掃描誤擋；`preview` 欄位照掃。
(7) 平台 Gate1 以 `check --grandfather` 跑存量時，上面標 grandfather 的碼 ERROR 降為 WARN（mapping 型的執行前閘門同樣先降級，只有降級後仍是 ERROR 的才不執行）。
**定位**：kit 靜態檢查抓的是意外，不是沙箱——拆字串、執行期拼名字這類刻意繞道擋不完；平台執行期隔離是另一道防線（v3 項目上線的前置條件）。
新碼：`import_stdlib_denied`、`script_banned_v1`、`script_url_literal`、`credential_literal`、`storage_path`、`skill_md_obey_input`。

**kit 1.15.0（2026-10-06）**：案例資料夾、`_in/` 掛載與預設 `_in/_context.json`。
驗收工具執行你的腳本時，工作目錄一律有 `_in/_context.json`（規格第十章；沒帶案例資料夾時是固定的預設值：`trigger: manual`、`period: 2026-W02`）。規格 12.1 的案例資料夾 `scripts/tests/fixtures/<代號>/` 現在可以交，`cases.jsonl` 的案例用 `fixture` 鍵引用，執行該案例時資料夾會掛成 `_in/<into>/`。細節見 1.7 節。會感覺得到的改變：
(1) **五個新碼**（`fixture_shape`／`fixture_manifest`／`fixture_context`／`fixture_tools`／`fixture_unused`）只對有案例資料夾的交件生效；沒有的話一條都不會中。
(2) **`_in/` 執行期不得被寫入**，現在 G1 探針、`run_kit.py run`、七支單檔 CLI 都會報 `test_wrote_input_dir`（以前只有 G2 報）；`run` 遇到不記錄。
(3) **`run_kit.py run` 的 `--out` 必須在 `_out/` 底下**，否則擋下不記錄（以前會跑、產出卻被丟掉）。
(4) **`run_kit.py run --fixture <代號>`** 代跑時掛該資料夾；紀錄多 `fixture` 鍵，`inputs` 含整個資料夾的檔；G3 會核對。帶 `--fixture` 時 argv 可以寫 `_in/<into>/<檔>`。
(5) G2（`test`）不再把既有的 `_out/` 複製進工作目錄（它本來就會先清空）；`check`／`run` 對既有 `_out/` 一般檔總量超過 1 GiB 直接拒絕、請先清理。
(6) `_tools.json` 只驗形狀、不掛載、不重播（後續版本）。
允許的差異（相對 1.14.0；D1–D6）：
- D1：五個新碼出現之處（只對有案例資料夾的交件；沒有的話一條都不會中）。
- D2：工作目錄一律有 `_in/` 與 `_in/_context.json`——列出 cwd 或讀 `_in/` 的腳本，輸出因此與 1.14 不同。
- D3：G1 三段探針、`run_kit.py run`、七支單檔 CLI 新報 `test_wrote_input_dir`（1.14 只在 G2 報）。
- D4：copy 模式的入口（`check` 三段、`run`、五支 copy 模式的單檔 CLI）遇到真 `_out/` 一般檔總量超過 1 GiB 直接拒絕（exit 2），請先清理。
- D5：`run` 的 `--out` 指到 `_out/` 以外 → exit 2、不記錄。
- D6：G2（`test`）清掉既有 `_out/` 項目的判準，由「內容仍等於開啟時快照」改為「stat 身分（型別、大小、mtime_ns）未變」；期間被改過或新放進來的不碰。
新碼：`fixture_shape`、`fixture_manifest`、`fixture_context`、`fixture_tools`、`fixture_unused`。

**kit 1.14.2（2026-10-12）**：放寬 1.14.1 的 `key=value` 憑證掃描，減少說明文字被誤判：
- 鍵名以 `type` 結尾的不算（`token_type=Bearer`、`key_type=RSA2048`）。
- 值少於 4 個字元的不算（`PIN=4`、`pwd=a1`）；4 個字元以上照擋（`PIN=1234`）。
- 值只有中文與全形標點（`密碼=請洽管理員`），或只有遮罩點（`Password=••••`、`●●●●`）時視為佔位；夾了英數字就照擋（`密碼=請洽管理員Tr0ub4dor`）。
其餘規則不變：Google 檔案 ID 照樣會被判成疑似憑證（請改寫成 `<檔案ID>`）；`pin` 仍是整字的機密欄位名稱；很長的駝峰加數字圖檔名仍可能被誤判。沒有新增回報碼。

**kit 1.14.1（2026-10-06）**：加固——憑證掃描補漏網，另有兩處檢查變嚴：
(1) 憑證值掃描新增：
- 說明文字或預設值裡的 `key=value` 連線字串（`Password=…`、`PWD=…`、`pwd=…`、`AccountKey=…`、`sig=…`，以及欄位名稱屬於機密字樣的 `token=…` 等）。`=` 兩側有空白的寫法（`Password = x`）目前不會被擋；值是純小寫英文單字時視為佔位、也不擋。
- `Authorization: Basic …`／`Bearer …`：只在後面的值長得像真 token（含數字、含 `+` `/` `=`，或第一個字元之後有大寫且同時有小寫）時才算。
- 沒有 scheme 的 `//帳號:密碼@`、Go 的 `帳號:密碼@tcp(…)`。
- 網址路徑（`?` 之前）裡的金鑰：路徑中扣掉一般英文單字後，剩下的片段加起來 ≥20 字元才算。Google Sheets／Drive／Docs 網址裡的檔案 ID（如 `/spreadsheets/d/<ID>/edit`）會被判成疑似憑證；說明文字請改寫成 `/spreadsheets/d/<檔案ID>/edit`。
- JSON 物件的**鍵名**（回報時訊息尾端會標「（鍵名）」）。
- `setup/` 圖檔的檔名：長得像 AWS 金鑰，或是 ≥20 字元、同時含大寫、小寫與數字的字串才算（`google_drive_step_01.png` 這類沒事；`OAuthConsentScreen2026Step1.png` 這類很長的駝峰加數字檔名可能被誤判，請改短）。
- 值是 `<…>`（`<…>` 內不能有空白，寫成 `<your_password>` 或 `<密碼>`；`Password=<your password>` 會被擋）、`${…}`、`{…}`、`...`、`***`、`xxxx`、純小寫單字或 `YOUR_TOKEN` 這類全大寫底線名稱時視為佔位，不擋；判斷佔位前會先去掉一對外層引號。
(2) 機密欄位名稱再補 `pw`、`dsn`、`pin`、`otp`（整字，所以 `Pin Number` 這類欄位必須標 `secret: true`）、`AWSAccessKey`／`DBPwd` 這類連續大寫接駝峰的寫法、`Pass Phrase`／`pass_word`／`PassCode` 這類拆開的寫法——這類欄位必須標 `secret: true`。
(3) skill 根目錄與 `scripts/` 底下名為 `.DS_Store` 的**目錄**報 ERROR（裡面的檔會被打進交付物）；`.DS_Store` 檔案仍只警告。
沒有新增回報碼。

**kit 1.14.0（2026-10-05）**：執行位置改為工作目錄複本。
驗收工具執行你的腳本時，不再在交付目錄裡執行，而是先把交付檔複製到一個暫存的工作目錄，在那裡執行，結束後只把 `_out/` 的變化帶回交付目錄。沒有新增交件規則（多了三個回報碼），但有下面幾點會感覺得到：
(1) **交付檔在執行期等同唯讀。** 腳本或測試在工作目錄的複本裡改動、刪除交付檔（含測試重新產生 `scripts/tests/fixtures/` 的檔），會被報 `workspace_delivery_changed`（ERROR），你的交付目錄不會變；在複本裡新增檔案則算「`_out/` 以外的寫入」，只報 `workspace_stray_discarded`（見 (2)）。腳本若用絕對路徑直接在交付目錄裡新增、改動、刪除交付檔，同樣報 `workspace_delivery_changed`，但驗收工具不會替你還原。範圍都是會進 `content_hash` 的交付檔，`.DS_Store` 這類不進雜湊的檔不報。代跑（`run`）遇到這個碼，這一次呼叫不會被記錄（exit 2）。
(2) **只有 `_out/` 會被保留。** 寫在 `_out/` 以外的檔會隨工作目錄丟棄，並報 `workspace_stray_discarded`（WARN）。寫進 `_in/` 的內容同樣不會保留（不報 `workspace_stray_discarded`；`test` 時仍由原有的 `test_wrote_input_dir` 報）。原有的 `test_stray_file`、`probe_stray_file` 等 ERROR 不變。以前 G1 探針執行時，腳本留在交付目錄或寫進 `_in/` 的檔會留在你的目錄裡，現在不會。`run` 代跑時用 `--out` 指到 `_out/` 以外的位置，產出同樣不會保留（報 `workspace_stray_discarded`）——以前這種產出會直接寫進 skill 目錄。
(3) **`_out/` 只保留一般檔案與目錄。** symlink、特殊檔不會被帶回，報 `workspace_out_skipped`（WARN）。
(4) **驗收進行中，`_out/` 裡的檔若被別的程式改過或新增，驗收工具不會覆寫它**，並報 `workspace_out_skipped`（WARN）。
(5) **腳本看不到不屬於交付內容的檔**：`.DS_Store`、`certification.json`、`__pycache__`、`_in/` 裡既有的東西、`_out/` 裡的 symlink 與特殊檔。工作目錄裡的 `_in/` 是空的，所以腳本不能靠相對路徑 `_in/…` 讀輸入；代跑本來就不收 `_in/` 與絕對路徑的輸入檔參數（會被擋下、不記錄），輸入檔放 `scripts/tests/fixtures/`。（1.15 起改變，見上：`_in/` 一律有 `_context.json`，帶案例資料夾時還有 `<into>/`。）
(6) **`os.getcwd()` 與 traceback 裡的路徑是暫存路徑。** 不要把它寫進輸出；用相對路徑。
(7) **變異測試**：每個變異體跑完會把交付檔還原，前一個變異體弄壞的檔不會影響下一個。
(8) 驗收工具自己的訊息裡，原本印絕對路徑的地方改印相對路徑或你交來的目錄的路徑。
新碼：`workspace_delivery_changed`、`workspace_out_skipped`、`workspace_stray_discarded`。

**kit 1.13.1（2026-10-05）**：加固——平台 Gate1 改用平台自己的 kit 判斷發證開關；檢查變嚴的地方：
(1) 平台收件時會重新判斷：宣告了連接器（`connectors_path` 或 `setup/`）、平台能力或 `trigger: schedule` 的項目，即使帶著證書也退件（`CERT_NOT_OPEN`）；舊版 kit 產的這類 zip 一樣。（kit 1.22 起排程項目不在此列，見 1.22.0 段）
(2) tool.yaml 有 BOM、不是 UTF-8 或不是一般檔案時，視為無法確認發證條件，不發證、平台不收；tool.yaml 超過 64KB，或有單獨的 CR 斷行（只有 `\r`）時同樣視為無法確認；單獨 CR 在 check 會報 `tool_yaml` ERROR。
(3) `capabilities` 的大小寫、全形與頓號寫法一律正規化後判斷。
(4) 憑證值掃描：網址以外的文字裡含 `/`、`=` 的金鑰（例如 AWS secret）、網址裡的 `帳號:密碼@`、網址 query（`?` 之後）或 `#` 之後的金鑰、用 `.` 拆開的金鑰會擋。放在網址路徑（`?` 之前）的金鑰、`key=value` 形式的連線字串自 1.14.1 起也會擋（範圍見上）。說明文字裡的一般路徑（例如 `/api/v1/salesOrders/createOrder`、`Settings/Developer/API_Tokens`）不受影響；少數同時含大小寫與數字、又帶有 `Id`／`My`／`iPhone` 這類片段的長路徑可能被誤判，含點的長英數名稱（如 `com.example.MyService2Impl`）也可能被誤判，遇到時把路徑拆短或改寫。
(5) 機密欄位名稱補了同義字，大小寫與駝峰、空白、連字號寫法都會辨認：`pwd`、`passphrase`、`passcode`、`credential`、`private_key`／`access_key`／`signing_key`（含 `PrivateKey`、`accessKey`、`accesskey` 寫法）、`API Key`、以 `pass` 結尾的欄位（如 `user_pass`）、`密鑰`、`私鑰`、`口令`、`通關密語`、`授權碼`——這類欄位必須標 `secret: true`。`credential` 單字也算，例如 `Credential Type` 需標 secret。
(6) `setup/` 底下的 `Thumbs.db` 檔，以及 `.DS_Store`、`.pytest_cache`、`.ipynb_checkpoints` 等**目錄**一律報 ERROR（會被打進交付物）；`.DS_Store` **檔案**只警告（根目錄與 `scripts/` 的 `.DS_Store` 目錄自 1.14.1 起同樣報 ERROR）；FIFO 等非一般檔報 ERROR。
(7) JSON 裡溢位的數值（如 `1e400`）拒收；整數欄位上限 2^53。

**kit 1.13.0（2026-10-05）**：宣告層——G1 接受並驗證《項目開發規格》v1.0 的宣告。
本版對交件者的影響：
(1) tool.yaml 新增選填鍵 `trigger`（`manual`／`schedule`，`event` 退件）、`budget_limit`（正整數）、`subagent_tasks`（半形逗號分隔的代號）；
`capabilities` 除腳本角色值外可寫平台能力值（`table_query`／`table_describe`／`planning`／`subagent`／`artifact_render`），
`planning` 須配 `budget_limit`、`subagent` 須配 `subagent_tasks`，缺一邊報 `tool_yaml_caps`。
`side_effects: write_external` 開放，但只在 connectors.json 有 `mode: action` 時成立，且須同時寫 `approval: before_write`。
**對既有寫法變嚴的一條**：沒有連接器的項目，`side_effects` 請省略或填 `none`——原本合法的 `read_external` 在沒有連接器時現在會 ERROR（`tool_yaml_connect`）。
(2) connectors.json 改 v2 格式（舊版鍵 `type`／`server`／`tools`／`access`／`access_type`／`secrets` 退件）；
`connectors_path` 只能是根目錄的 `connectors.json`（symlink 或目錄也退件）；有連接器的項目不得寫 `access_type`。
(3) 新增 `setup/` 目錄放清單外連接器的權限設定檔（`.json`＋引用的截圖），格式 `connection-setup.v1.schema.json`。
(4) 新碼六個：`tool_yaml_connect`、`tool_yaml_caps`、`connection_setup`、`layout_setup`（皆 ERROR，**不受 `--grandfather` 降級**）、
`connectors_pending`、`cert_preview_only`（皆 WARN）。
(5) 三類項目——有連接器或 `setup/`、`capabilities` 含平台能力值、`trigger: schedule`——目前 G1 照常檢查但只能預檢、**不發證**
（G5 以 `cert_not_open` 拒絕，`package` 打包同樣拒絕，並各給一條 `cert_preview_only`）（1.20 起連接器逐項判定、1.22 起排程開放）。
(6) 存量：沒有用到上述新鍵與 `setup/`、也沒有 connectors.json 的既有項目，判定不變
（有兩個例外，都是 (1) 那條：沒有連接器卻寫 `side_effects: read_external`，從合法變 ERROR；沒有連接器卻寫 `side_effects: write_external`，從可 `--grandfather` 降級的 `tool_yaml_v2` 變成不可降級的 `tool_yaml_connect`）。

**kit 1.12.0（2026-10-05）**：deterministic 的平台重跑（spec-c-gate2-replay）。判定只**變嚴**，**只作用於宣告 deterministic 的 skill**
（其餘 skill 的判定、訊息、退件碼與 1.11.0 相同）——宣告者 G1 新增兩碼（皆 ERROR、不受 `--grandfather` 降級）：
`det_model_field_extra`（`response.json` 頂層只准 `data`／`checks`／`warnings` 與模型可寫的 `summary`／`final_answer`／`insights`／`status`；
`insights.items` 只准 `finding`／`evidence`／`action` 且 `additionalProperties: false`；`status` 須 enum）、
`det_replay_cases`（`scripts/tests/replay_cases.json` 存在時檢查格式與上限）。發證（G5）多要求 replay 清單存在、清單與存證以 `case_id`
一一對應、payload 逐字相等，證書新增 `replay_expected`／`replay_env`（`spec_version` 仍是 7）。`run --role pipeline --case <case_id>`
從清單讀 payload；`compose` 只收白名單欄位（其餘丟棄並在 stderr 列出）；新子命令 `run_kit.py replay`（平台 Gate 2 用同一支重跑比對，
見第七章第 10 節）。`init --io …,pipeline` 的骨架 `response.json` 不再帶 `assumptions`／`next_actions`；共用外殼 `contract_shell` 對宣告者不再要求 `assumptions`（其餘五欄照舊；宣告者的待確認事項寫進 `final_answer`）。**1.12 之前產的 deterministic
交件一律缺清單，請照第七章第 10 節重產存證與證書**。

**kit 1.11.0（2026-10-02）**：tool.yaml v3——鍵名對齊平台資料庫（spec-kit-1.10b）。判定只**變嚴**
（新交件的 v2 檔一律退件；存量 v2 走 `--grandfather` 降 WARN）——G1 tool.yaml 必須寫 `tool_yaml_version: 3`，
v2 的 `name`（代號）改叫 `filename`、`display_name`（中文名）改叫 `name`、`description`（給派單模型的三段式）改叫 `llm_desc`、
`author` 改叫 `owner`（≤64 字），另新增給使用者看的 `description`、`input_desc`、`output_desc`（各 ≤255 字、跑散文掃描），
`name` ≤100 字；`filename` 須小寫英文加底線且＝skill 目錄名，`name` 不得像代號（英數＋`_.-`、或等於 `filename`），
`description`／`input_desc`／`output_desc`／`llm_desc` 兩兩不得逐字相同。新碼 3 個：`tool_yaml_v2_keys`（ERROR；v2 檔；
**在 grandfather 集合內**）、`tool_yaml_v3_keys`（ERROR；版本行不是恰好 `tool_yaml_version: 3`、半套遷移、
v3 夾 v2 鍵、缺 `filename`／`llm_desc`／`owner`、`filename` 格式錯或≠目錄名、`name` 像代號；不進 grandfather）、
`tool_yaml_placeholder`（ERROR；遷移佔位 `【待填】` 沒換掉，不進 grandfather）。另（1.10b 收尾）：`llm_desc` ≤4000 字、
tool.yaml ≤1 MiB、不加引號的值不得是 YAML 解析器讀不了的寫法（`tool_yaml`；上傳端同一套規則）。v2 → v3 用
`python3.13 scripts/toolyaml_migrate.py <skill 目錄>` 轉換（只改 4 個鍵名、補 `tool_yaml_version: 3` 與 3 個 `【待填】`）。
範本改 v3、`run_kit.py init` 把 `filename` 代入目錄名（A、B 型皆同）；`run_kit.py routing` 依版本讀派單描述（v3 讀 `llm_desc`、
中文名讀 `name`）；`certify` 證書的 `skill_id` 與 `package` 的 zip 名照舊取目錄名（＝`filename`）。證書 `spec_version` 仍是 7。

**kit 1.10.0（2026-10-01）**：存證 digest＋附件凍結（spec-kit-1.10a）。判定只**變嚴**
（無放寬；kit 內存量 65 支普查的轉紅只有「存證附件在 `_in/`」與「state 沒有 digest」兩類）——
G1 G3（`evidence`）讀存證前先以 `format_evidence` 同一個函式就地正規化 judged 那份存證（原子寫、還原 mtime——G5 存證新鮮度照舊有效；寫不成 UTF-8 的存證 → `evidence_unreadable`、原檔不動），
通過時把它的 sha256 記進 `_kit/<skill>.json` 的 `gates.evidence.evidence_digest`；`compose` 寫出即正規形；G3 絕不改寫 skill 目錄內的存證檔，那份若不是正規形 → `evidence_unreadable`、不記 digest；
G3／G4／G5 挑 judged 存證改用同一個候選集（skill 目錄∪存證目錄，挑不出唯一一份 G3 就報 `evidence_missing`）。
G2 G4（`judge`）與 G5（`certify`）比的是 state 記的 digest：G3 之後存證被改過、換了存證目錄、或 state 沒有 digest
（1.10 之前跑的 G3）→ ERROR `evidence_digest_mismatch`，G5 證書 `gates.evidence` 記 `tampered` 並拒發；
`certify` 讀不到 `_kit/` 狀態檔一律拒發（所有 skill，不再接受單獨 certify；單獨跑 `judge.py` 沒有 state 時照舊不比 digest）；
品質判定檔的 `evidence_sha256` 也改比 state digest（判定者自己重算不再算數）。
G4 通過時在 `gates.judge` 記它判的那份存證 digest；G4 之後換了存證、只重跑 G3 → G5 的 judge 記 `stale` 拒發（`run_kit.py status` 同判，
也會印 evidence「存證被改過」）——換存證後 G3、G4 都要重跑。單獨跑 `certify.py` 而讀不到 `_kit/` 狀態檔時拒發，但**不改寫**既有 `certification.json`。
G3 存證代跑（`run`）的 argv 與 pipeline `attachments[].path` 一律套 `cases_argv_unhashed` 同一把尺：
不得在 `_in/`、`_out/`（render 的 `--out` 值除外）、絕對路徑、`~`、`..`、symlink，違規 exit 2 且不記錄（`_in`／`_out` 大小寫不分，`_IN/x.csv` 也擋，另比目錄身分 samefile）；
代跑紀錄追記 `inputs`（逐檔 sha256），G3 配對時重算，不符 → ERROR `evidence_input_changed`（紀錄沒有 `inputs`、或 `inputs` 漏了 argv 裡的既存輸入檔也報同碼；不合尺的路徑絕不讀）；1.10 之前記的紀錄
argv 在 `_in/` 的在 G3 轉紅（`cases_argv_unhashed`）。存證輸入檔一律放 `scripts/tests/fixtures/`（見第七章 1.6）。
G4 證書新增 `evidence`、`evidence_inputs`、`evidence_inputs_digest` 三欄，`spec_version` 7（全部 skill）；
`run_kit.py inspect` 的 certification 轉述這三欄。G5 G1 印 `scripts/tests/fixtures/` 的檔數與總 bytes
（一行 `※` 資訊，不是退件碼、不擋；門檻待 R2 pilot 實量後另版加）。G6 G4 J2 的 `enum`／`const` 型別嚴格比對：`true` 不等於 `1`、`false` 不等於 `0`
（陣列／物件逐項），與線上 JSON Schema 相同（既有存證普查 0 支轉紅）。新碼 2 個：`evidence_digest_mismatch`、
`evidence_input_changed`（ERROR）。

**kit 1.9.1（2026-09-30）**：1.9.0 的小修批，**只作用於宣告 deterministic、或有 pipeline 痕跡（tool-spec 有 pipeline 項、或 skill 內有 `scripts/pipeline.py`）的 skill**
（兩者皆無者的判定、訊息、退件碼與 1.9.0 相同；kit 內存量 65 支普查 0 變動。有痕跡但未宣告者本就因 `det_decl_mismatch` 退件，
1.9.1 可能改報 `det_decl_value` 或多報其他 ERROR 碼），判定只變嚴或中性（唯一放寬是 G2 的 `data: null`，限宣告者＋有 pipeline 代跑）——
G1 宣告者 tool.yaml 整份檔案（含註解）不得有 tab、控制字元（U+0000–U+001F 除換行、U+007F、U+0080–U+009F）、U+FFFE／U+FFFF
（PyYAML 拒收值中的裸 tab、C0／C1 等非可印字元；kit 對宣告者刻意更嚴，tab 不論在值、註解或引號內一律擋，避免留下 kit／線上解析分岔的縫；`det_decl_value`）；G2 宣告者的 `trace_unsourced` 訊息寫明「來源＝request args∪pipeline 全輸出」，
`ok:false` 且 `data` 為 `null`（有 pipeline 代跑）時不再報「無法查核」，照樣逐 token 查散文；G3 第七章第 10 節寫明平台形狀
壞資料探針與期望，模糊測試對平台形狀的輸入同樣一律 exit 0（seed 有附件時，沿用其 slot／name、只把路徑換成壞路徑的那一半必回 `ok:false`＋errors＋status 兩值），判定與探針共用一處；
G4 `det_skill_script_call` 補抓中文或其他非 ASCII 字緊貼 python／uv／run／execute／call／invoke／cd 的寫法（如「執行python3 …」）、
英文 run／execute／call／invoke 後接腳本路徑，掃描前連續空白（含全形空白、NBSP 等 Unicode 空白）先壓縮再掃；G5 `det_schema_unsupported` 多擋 `type` 陣列重複、`properties` 不是物件、`required` 不是字串陣列或有重複項、`enum` 不是陣列
或空陣列；G6 宣告者的 G3／G4 只收 `<skill>_驗證結果_工具版.json`，殘留的 `<skill>_驗證結果.json` 不採計、報 WARN
`det_stale_evidence`（新提示碼 1 個，WARN、不退件）；G7 `ok:false` 時給模型看的精簡版與線上平台逐字相同，不改 code。
證書 `spec_version` 仍是 6。

**kit 1.9.0（2026-09-29）**：新增 deterministic pipeline（第七章第 10 節）——
`tool.yaml` 宣告 `deterministic: scripts/pipeline.py` 的 skill 由平台直接跑 `pipeline.py`，
`data`／`checks`／`warnings` 原樣進 response，模型只寫頂層文字；新子命令 `run_kit.py run --role pipeline`
與 `run_kit.py compose`，新退件碼 `det_*` 11 個。宣告者**免對照組、免不呼叫版存證**（kit 唯一的放寬例外），
代償守衛是宣告雙向一致、data 子樹無模型欄位、G2 契約測試、G3 逐字相等＋`tool_calls` 恰一筆、溯源與線上同一套；
證書 `spec_version` 6。**全 skill 適用**的一項：G3 溯源母體加頂層 `insights[].finding`／`evidence`／`action`
（kit 內存量 65 支頂層 `insights` 0 支，普查 0 觸發）。未宣告者其餘判定與 1.8.1 相同。

**kit 1.8.1（2026-09-29）**：1.8.0 dual-review／verifier 的 B 級全收，判定只**變嚴或中性**
（無放寬例外；**可能讓既有 skill 冒出新的 ERROR**，kit 內存量 65 支普查 0 觸發，新增退件碼 0）——
G1 nullable 透明化：欄位或陣列某層是 `anyOf`／`oneOf`、去掉純 `{type: null}` 分支後**只剩一支**
（pydantic `Optional[X]`、`list[list[E] | None]`）時，另外把那一支當判定來源再查一次：缺
`x-enum-labels`、散文機器值、共用外殼 enum 固定字面（`resp_shell_labels`）照報；原本的判定一字不動照跑、
兩邊聯集（分支上的 labels 仍不能替外層 enum 標值），token 集不變；**兩支以上非 null 分支不下探**。
G2 自引用陣列（`A={type: array, items: {$ref: A}}`）逐層走訪遇到同一節點即停，不再重複報 100 次。
G3 同一欄位經 `$ref` 有多份 `x-enum-labels` 時，每一份都要對得上它同一節點的 `enum`（引用處優先
只管顯示取值）。工具：`check_consistency.py` 多支一起跑時一個案例都沒讀到的那支印「查無存證案例」、
離開碼 2（有 ERROR 仍是 1）；它與 `regress_calc.py` 的存證改成**整組同目錄**（取第一個有任一存證檔的
目錄，缺的不跨目錄補；選中目錄缺一份而較後目錄有那一份＝分處，exit 2）；J7 `haiku` 列入降階標記、型號含任何非 ASCII 字元一律不通過；
`run_kit.py` 的 `--out-dir`／`--evidence-dir` 給空字串、全空白、純數字或沒接值一律 usage 錯誤
（exit 2，不再落到目前目錄或悄悄換成預設目錄）；`judge` 逾時先 SIGTERM `run_verify.py`（它會收掉
`judge.py` 再退出）、10 秒後才 SIGKILL，不留孤兒續寫判定檔；`resp_shell_labels` 訊息內的集合排序。
`spec_version` 不變（5）。

**kit 1.8.0（2026-09-29）**：判定補洞（**可能讓既有 skill 冒出新的 ERROR**，
都是補 1.7.0 就該擋沒擋到的形狀；kit 內存量 65 支實測 0 觸發，新增退件碼 0）——① `request.json` 根層
`$ref` 解不開報 `req_ref`（與 response 對稱；可解的照舊展開）；④ 陣列 `items` 的 anyOf／oneOf
裡 `type: [string, null]` 分支算字串分支、純 `{type: null}` 分支略過不計（pydantic
`list[str | None]`）；⑤ 陣列元素判型改成「`$ref` 鏈尾 **或** 鏈上任一層宣告 string」；⑥ 全字串
分支的 `enum` 進散文掃描的 token 集（散文欄位扣掉所有命中 token 與分隔符後為空——一個或多個
合法 enum 值以空白／逗號／頓號／分號／斜線／豎線串起——視為代碼、不報，即 ③ 純 token 承載豁免，
殼層欄位不適用；與既有 items enum 同語意）；新1 陣列的陣列（`x[][]`；經過單一非 null 分支的 anyOf／oneOf 時另行下探檢查（kit 1.8.1），多非 null 分支不下探）內層字串照樣掃散文、內層 enum 照樣要
`x-enum-labels`（不要求內層 title）；另外 items 自己帶 `enum` 時，anyOf／oneOf 分支上的
`x-enum-labels` 不能替它標值。純巢狀陣列（`x[][]`…）仍任意層下探。
非判定：⑧ `--list-missing` 的 `enum_labels`／`request_enum_labels` 與判定同一份判準（分支空白
標籤、分支間不一致也列出），新2 新鍵 `request_ref_unverifiable` 列 request 側壞／循環 `$ref`
（`ref_unverifiable` 不變）；⑪ `inspect` 的 sidecar 檔名改精確比對（大小寫不同的
`Kit-Prose-Allowlist.json` 判無 sidecar，G1 另報 `layout_unexpected_file`）；⑫ 註解與
gate1-run 斷言；⑩ `inspect` 頂層 `prose_allowlist`（kit 觀察到的事實）與
`certification.prose_allowlist`（證書原樣）同名不同物，不改名。工具：C2 `check_consistency.py`／
`regress_calc.py` 預設也找 `<skill 上層>/驗證報告/`，`check_consistency` 整次 0 案例 exit 2；
B6 `run_kit.py judge` 收 `--evidence-dir`；B10 `init` 的提示數字與骨架一致、`--io` 時
`tool.yaml` 的 `capabilities` 跟著改；B11 J7 模型白名單 Claude 線改成
「`claude-sonnet／opus／fable-<主版號>` 開頭、主版號 ≥ 5、ASCII 無前導零」（`claude-opus-6`、
`claude-sonnet-50` 起放行；`claude-haiku-*`、非數字主版號、無前綴型號照舊 ERROR），降階標記改以
任何非英數字元切段（`5.mini`、`5 mini` 一樣擋）。文件漂移修正：《測試方法論》改成一律
`run_kit.py run` 代跑、`tool_calls` 寫 `role`／`argv`，並標明 `run_verify.py` 是驗收方工具；其餘
CLI／件數／行號描述對齊程式。
**唯一放寬的地方**（S1 例外，其餘判定只變嚴或中性）：B11（Claude 線 major ≥ 5 放行）；⑥ 與新1
新 token 的 carrier 豁免（整串扣掉所有命中 token 與分隔符後為空才豁免，同 ③，含 1.28.9 起的 2000 字上限；夾在散文裡不豁免）；④⑤ 閘門放寬使 enum 值集合變大而消失的
「labels 多出值」誤報；⑪ 大小寫錯 sidecar 的 `inspect` 變化（由 `layout_unexpected_file` 兜底）。
`spec_version` 不變（5）。

**kit 1.7.0（2026-09-28）**：K1 `run_kit.py inspect` 頂層新增 `prose_allowlist`
（`fingerprint`／`sidecar`／`match` 三欄），平台 Gate1 新增第五條同名檢查（退件碼
`CERT_SIDECAR_MISMATCH`；kit 舊版沒回報這個欄位時 skip，不擋），uploader 與 Gate1 共用
同一份判準（`kit/scripts/sidecar_truth.json`），避免三端各自表述。K2 散文掃描擴大：
anyOf／oneOf 底下**全字串分支**的陣列也算進掃描範圍（`script_prose_token`／
`prose_machine_token`）；陣列 `items` 的 `$ref` 鏈改成多層沿鏈解析，**鏈上每一層**
（含與 `$ref` 並列的 `enum`／`x-enum-labels`）都算來源，影響 `resp_enum_labels`、
`req_enum_labels`，以及 `prose_machine_token`／`script_prose_token` 比對用的 enum token
集合（鏈上任一層帶 `enum`／`format`／`pattern` 的字串陣列不再當散文）；全字串分支各自帶
`x-enum-labels` 時，任一分支有空白標籤、或同一 enum 值在不同分支標籤不一致，一樣報
`resp_enum_labels`／`req_enum_labels`——**這幾條擴大範圍可能讓既有 skill 冒出新的
ERROR**，不是新規則，是補 1.6.0 之前就該擋但沒擋到的掃描漏洞。K3 `tool.yaml` 範本（`template_A`／
`template_B`）domain／subdomain 改用現行八大類／20 子別（原值已是退役的舊分類）；
uploader 改讀 `platform_capabilities` 寫入 DB `capabilities` jsonb，`tool.yaml` 的
`capabilities`（kit 角色清單）uploader 不讀。K4：`run_calc_tests.py` 的
`script_label_drift` 同一句跨案例只報一次、訊息附出現的案例名稱；
`display_schema.missing_report` 的 `--list-missing` 在 response 或 request 任一側超過節點
預算或巢狀過深時標 `truncated` 並印警告，不再靜默截斷；本文件「G2：腳本輸出的散文與標籤
一致性」（`script_prose_token` 觸發條件）、「3b. `$ref` 寫法」（schema 根層 `$ref` 的報法）、
「附：B 型退件碼速查」（`resp_ref` 的節點數描述）三處更正措辭。

**kit 1.6.0（2026-09-27）**：G2（`run_calc_tests`）新增 `script_prose_token`／
`script_label_drift` 兩個 ERROR——腳本 stdout 對得上 response 散文路徑的字串葉不得夾機器值，
且「中文（key）」的中文要對得上 tool-spec `user_inputs[].label`（見〈R4〉段後的說明）。
**同一批改動也讓 R4／G3 開始掃 response 的字串陣列元素**（`warnings[]`、`assumptions[]`
這類欄位）：這兩欄以前因為機測的既有缺口從沒被掃過，現在夾了 key、enum 原值、`null`
這類機器值一樣是 `prose_machine_token` **ERROR**——這是既有 G3（`prose_machine_token`）
的覆蓋面擴大，**不是**只有 G2 新碼；`--grandfather` 只對 `check`（G1）有效，`evidence`
（G3）帶這個旗標一律拒絕（`run_kit.py`），所以這條擴大範圍**不會**因為 grandfather 降級。

**kit 1.5.1（2026-09-26）**：應用場域分類升 v3，新增「經營策略與規劃」
「法遵、資安與永續」兩大類（八大類／20 子別，值見 `data/domains.json`）；純擴充，
1.5.0 下合法的 domain／subdomain 全部仍合法。

**kit 1.5.0（2026-09-24）**：`tool.yaml` 新增必填 `steps`（詳情頁使用步驟，
1–3 段、半形逗號分段，見〈`tool.yaml`〉一節，`tool_yaml_steps` ERROR）；`$ref` 從「機測看不到、
人工確認」改成機測直接展開驗證，退役 `resp_ref_unverifiable`／`req_ref_unverifiable`，
改由 `resp_ref`／`req_ref` 把關（見 §3b）；新增 `x-display`，可在平台自動顯示判斷判錯時
覆寫欄位要顯示在主要區塊還是明細區塊（`resp_display` ERROR／`req_display` WARN，見 §3c）。

**kit 1.4.0（2026-09-23）**：新增 request 端可顯示性——`user_inputs`
四條新規則（`label_ascii`／`prose`／`enum_labels`／`advanced`，`label` 加嚴）
＋ `schemas/request.json` 第二層子欄位四條新規則（`req_title`／`req_enum_labels`／
`req_ref`／`req_depth`），見下方速查表與〈使用者輸入〉一節。
