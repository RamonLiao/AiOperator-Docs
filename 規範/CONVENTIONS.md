# AI ERP Skill 共用慣例

這份文件是 `web66-erp-skills/` 底下 100 個 skill 的共同約定。任何一個 skill 的 `schemas/request.json`、`schemas/response.json`、`SKILL.md` 都依照這裡的規則具體化。第二階段把這些 skill 包成 MCP 工具時，這份慣例就是 API 設計稿，不需要重來一次。

本檔本身不是 skill，不會被打包進任何 zip。

---

## 1. 為什麼先訂慣例

100 個 skill 各自為政的話，會發生三件事：AI 每呼叫一個 skill 就要重新學一套回傳格式；跨 skill 串成 workflow 時欄位對不起來；第二階段做 MCP server 時得回頭重寫合約。先把「所有 ERP 單據長得差不多」這件事寫死，後面三件事都省掉。

ERP 單據本質上只有兩種形狀：**主檔（master）** 與 **單據（document，主檔 + 明細）**。100 個 skill 幾乎都在對這兩種形狀做 CRUD 或做判斷，所以合約可以高度統一。

---

## 2. 下游 API 路徑慣例

```
POST /api/v1/{module}/{resource}/{action}
```

- `module`：`sales` `purchase` `inventory` `finance` `hr` `mfg` `retail` `service` `compliance` `analytics` `core`
- `resource`：複數名詞，如 `quotations`、`purchase-orders`、`stock-counts`
- `action`：`draft` `validate` `create` `update` `submit` `approve` `void` `analyze` `advise` `report`

每個 skill 在 `SKILL.md` 的「輸出格式」段落註明它對應的路徑。第一階段沒有真實 API，這個路徑是**設計約定**，讓 AI 在對話中產生的建議可以直接對上未來的端點。

---

## 3. request 共用欄位

每個 skill 的 `schemas/request.json` 都以這組欄位為底，再加上該 skill 的領域欄位。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `tenant_id` | string | 是 | 企業租戶代碼，多公司架構下的隔離鍵 |
| `actor_role` | string | 是 | 發動者角色，決定可執行的動作與可見欄位。列舉：`owner` `finance` `sales` `purchasing` `warehouse` `store_manager` `hr` `production` `service` `viewer` `pm` `consultant` |
| `mode` | string | 否 | `advise`（只給建議，不改資料，預設）／`draft`（產生單據草稿）／`validate`（檢核既有資料）。放了就要在 `properties.mode` 底下明寫 `"x-uses-mode": true`（會依 mode 改變行為，平台讓使用者選）或 `false`（不會，平台不顯示、自己填 `default`，所以 `type` 要恰好是 string、`default` 要是 enum 裡的字串、不列必填）。`mode_decl`（WARN，kit 1.29.0）：缺、不是布林、false 卻填不出預設值（`type`／`default` 對不上）、有 `enum` 但不合格（不是清單、空、含非字串、值帶空白；true／false 都擋）、false 卻把 `mode` 列在頂層 `required`、false 但 SKILL.md 有一行同時寫到 `mode` 與它的值（旗標忘了翻）、true 卻沒有 `enum`（選單畫不出來）、true 但 SKILL.md 沒有任何一行同時寫到 `mode` 與它的值 |
| `context` | string | 是 | 使用者那句話：路由模式是他打的原話，選單模式是 `intent_prompt` 問到的回答 |
| `attachments` | array | 否 | 上傳檔指標 {name, path, slot?}，見交件須知 §八.3a |

`mode` 預設 `advise` 是刻意的：中小企業導入初期最怕系統亂改資料，先讓 AI 只讀只建議，建立信任後再開 `draft`。這條規則在每個涉及寫入的 skill 都要重申。**沒有寫入或產出草稿行為的 skill，不要宣告 `mode`**（不放這個欄位；放了就寫 `"x-uses-mode": false`）——欄位在而行為不變，平台只會多問使用者一個沒意義的選項。

### 不可跨越的護欄：對外送出一律由人執行

**任何 skill 都不得提供「送出」動作**，包括但不限於：

| 禁止的動作 | 涉及的 skill |
|---|---|
| 稅務申報送件 | `vat_filing`、`withholding_tax_filing` |
| 電子發票開立與上傳、作廢上傳 | `einvoice_management` |
| 匯款、付款執行 | `accounts_payable_process`、`supplier_payment_schedule` |
| 勞健保加退保申報 | `labor_insurance_filing` |
| 資遣通報、勞動契約終止 | `offboarding_severance` |
| 出貨放行、庫存實體異動確認 | `inbound_outbound_operations` |

AI 的職責到「備妥、檢核、提示、告訴你哪裡有問題」為止，最後那一下由人按。對應到合約上，`status` 最高只能到 `ok`（代表可送出），不存在 `submitted` 這種狀態。

這條寫在共用層而不是散在各 skill，是因為**護欄如果只存在於個別檔案裡，會隨著時間與人員更迭流失**。第二階段做 MCP server 時，這條同樣適用：不得建立任何自動送件的工具端點。

## 4. response 共用外殼

每個 skill 的 `schemas/response.json` 都是這個外殼，差別只在 `data` 裡面裝什麼。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `status` | string | 是 | `ok`（可直接採用）／`needs_review`（有需人工確認之處）／`rejected`（違反紅線，不得執行） |
| `summary` | string | 是 | 一句話結論，直接可貼給老闆看 |
| `final_answer` | string | 是 | 給使用者看的最終回覆，繁體中文、可直接貼給老闆，不是 JSON dump |
| `data` | object | 是 | skill 專屬結果（單據草稿、分析結果、設定建議） |
| `checks` | array | 是 | 檢核項目。每筆 `{ "item": 檢核名, "result": "pass"\|"warn"\|"fail", "detail": 說明 }` |
| `assumptions` | array | 是 | 字串陣列。輸出裡**不是**使用者／上游／法規包給的每一筆資料，各記一條 |
| `warnings` | array | 否 | 字串陣列，提醒但不阻擋 |
| `next_actions` | array | 否 | 建議的下一步。每筆 `{ "action": 動作, "skill": 下一個 skill 名稱, "reason": 理由 }` |
| `highlights` | array | 否 | 字串陣列，最多 3 條、每條 ≤60 字：成果頁開頭的要點（kit 1.32） |
| `next_step` | string | 否 | 一句話（≤80 字）的下一步總結；細項放 `todo`／`next_actions`（kit 1.32） |
| `limitations` | array | 否 | 字串陣列，最多 3 條、每條 ≤120 字：結果不能怎麼解讀、系統沒有做什麼（kit 1.32） |
| `todo` | array | 否 | 要使用者處理的事。每筆 `{ "target": 哪一筆, "reason": 為什麼, "action": 要做什麼, "provide_via"?: request 欄位路徑 }`；同一件事不要同時寫進 `warnings`／`next_actions`（kit 1.32） |
| `files_read` | array | 否 | 讀檔結果。每筆 `{ "name": 檔名, "status": "read"\|"failed"\|"skipped", "reason"?: 原因（非 read 必填）, "action"?: 補救方式 }`；有使用者上傳輸入的項目應宣告，每個看到的上傳檔一筆（kit 1.32） |

**deterministic skill 的例外（kit 1.12）**：宣告 `deterministic: scripts/pipeline.py` 的 skill，模型只能寫
`summary`／`final_answer`／`insights`（每筆只有 `finding`／`evidence`／`action`）／`status`，`data`／`checks`／`warnings`
由平台跑 pipeline 原樣填入。其他頂層欄位（含 `assumptions`、`next_actions`）**沒有用 `x-model-prose` 宣告就不得出現**（G1 `det_model_field_extra`；kit 1.38 起的宣告寫法見下段），外殼必填也不要求
`assumptions`；待確認事項寫進 `final_answer`。共用外殼 v2 的 5 個欄位（`highlights`／`next_step`／`limitations`／`todo`／`files_read`）同樣**沒宣告就不開放**給 deterministic skill，寫了報 `det_model_field_extra`：它們不在 `check_traceability.PROSE_FIELDS` 溯源母體裡，模型在那裡寫數字沒有一關查（spec 2026-11-02 D5 r0.1.4）。其中 `highlights`／`next_step`／`limitations` 是 string／字串陣列，可以用 `x-model-prose` 宣告；`todo`／`files_read` 的元素是 object，不能宣告（宣告了報 `det_model_prose_decl`，仍照報 `det_model_field_extra`），deterministic skill 不得使用。
kit 1.38 起可在 `response.json` 用 `"x-model-prose": true` 宣告模型可寫的敘述格（形狀限 string／字串陣列／不含數字的字串 enum），宣告位置有兩種：
頂層鍵（例 `assumptions`、`report_intro`），或 `data` 底下的欄位——路徑上只經過 object（例 `data.meta.note`），
或經過一層「骨架陣列」、宣告在每一筆裡（例 `data.risk_item_analysis[].reasoning`；骨架陣列的 items 要 `additionalProperties: false`、`maxItems` ≤ 50，不准陣列套陣列）。
宣告了的格不再報 `det_model_field_extra`，而且一律進溯源；
寫法與退件碼（`det_model_prose_decl`／`det_model_prose_pipeline_wrote`／`det_model_prose_oversize`）見 `交件須知.md` 第七章第 10 節。

### 4.1 可顯示性（2026-09-17 起）

平台把 response 直接畫成報告，所以每個欄位除了英文 key，還要帶給人看的中文：

- 每個 property（含陣列元素的子欄位）都要有 `title`：繁中、≤12 字、不等於 key。
- 有 `enum` 的欄位要有 `x-enum-labels`，涵蓋每個值（`null` 除外）。
- 數值欄位可加 `x-unit`：`ratio`（0–1）、`percent`（0–100）、`count`、`days`，或幣別代碼 `TWD USD EUR JPY CNY HKD GBP KRW SGD AUD CAD CHF THB VND MYR PHP IDR INR`。`x-unit-ref`（指向存幣別的欄位）**目前不生效**：結果頁只讀 `x-unit`、不讀 `x-unit-ref`，只寫 `x-unit-ref` 的欄位畫面上沒有單位（見 `結果頁呈現規範.md` §4.2）；kit 只檢查它指向的欄位存在（`resp_unit` WARN）。
- `x-draft: true`（string／object／array 欄位）：成果頁加「草稿」徽章與「草稿，需人工確認後才能使用」。
- `x-decimals: 0–4`（數值欄位）：固定小數位，蓋過平台的自動對齊。
- `x-ratio-of: {"numerator": 同層 key, "denominator": 同層 key, "unit"?: ≤4 字}`（只能標在 `x-unit: ratio` 欄位）：成果頁顯示「8 筆中有 5 筆（62.5 %）」。
- 成果頁的區名（要你處理的、使用限制…）由平台決定，與本表 title 是兩回事；既有殼層 title（完整回覆、提醒、建議下一步、假設與補值）不改。

共用外殼 v2 的欄位必須直接寫在 `response.json` 根節點的 `properties`（不經根層 `allOf`／`$ref`；平台執行期只讀根層宣告，違反報 `resp_shell_shape`）。

共用外殼的標題與標籤全平台固定，照抄即可：

| 欄位 | title | 標籤 |
|---|---|---|
| `status` | 狀態 | ok＝可採用、needs_review＝需人工確認、rejected＝已擋下 |
| `summary` | 摘要 | |
| `final_answer` | 完整回覆 | |
| `data` | 分析結果 | |
| `checks` | 檢核 | |
| `checks[].item`／`result`／`detail` | 項目／結果／說明 | result：pass＝通過、warn＝注意、fail＝未通過 |
| `assumptions` | 假設與補值 | |
| `warnings` | 提醒 | |
| `next_actions` | 建議下一步 | |
| `next_actions[].action`／`skill`／`reason` | 動作／建議工具／理由 | |
| `highlights` | 要點 | |
| `next_step` | 下一步 | |
| `limitations` | 使用限制 | |
| `todo` | 要你處理的 | |
| `todo[].target`／`reason`／`action`／`provide_via` | 對象／原因／要做什麼／從哪裡補 | `provide_via` 是 enum，值為 request.json 欄位路徑，標籤寫該欄位的中文名 |
| `files_read` | 讀取的檔案 | |
| `files_read[].name`／`status`／`reason`／`action` | 檔名／讀取結果／原因／補救方式 | status：read＝讀取成功、failed＝讀取失敗、skipped＝未使用 |

`status`／`checks[].result` 的 `enum` 可以只用表中值的子集，標籤照表抄那幾個值即可；表外的值會被擋。

機測：`check_b_skill.py`（`resp_title`／`resp_enum_labels`／`resp_shell_labels`／`resp_unit`／`resp_freeform`／`resp_depth`／`resp_ref`／`resp_shell_shape`／`resp_draft`／`resp_decimals`／`resp_ratio_of`／`resp_provide_via`）。

**這六欄由 `scripts/check_b_skill.py` 強制**（2026-08-26 起，ERROR）：`required` 缺任一
欄就退件，`schemas/request.json` 缺 `tenant_id`／`actor_role` 同樣退件。加檢查前量過
存量——`web66-erp-skills` 132 支、`release/可上傳` 114 支全部合格，所以它只擋新寫的。

**散文不夾機器值（R4，2026-09 起 ERROR）**：`summary`、`final_answer` 與沒有 `enum`／`format`／`pattern` 的字串欄位，
值裡不得出現 key、enum 原值或 `null` 類字面值。機測：G3 掃存證 `response`（ERROR `prose_machine_token`；
存量走 grandfather 降為 WARN，見交件須知 R4 段）；G1 另外掃 `tool.yaml` 的 `short_desc` 與
`issue` 兩欄（同樣是 ERROR `prose_machine_token`，grandfather 開關是全域的，一樣受影響）。
白名單 `規範/prose-allowlist.json`
（`{"version": 2, "terms": [...]}`，不分大小寫），平台執行期共用同一份（`scripts/sync_allowlist.py` 同步）。
同一支檢查器另外驗「必填且有 `enum` 的欄位，SKILL.md 有沒有寫這些值什麼時候用」，
一個值都沒提到就退件（最常漏的是 `status` 的 `needs_review`）。
**本節定義過語意的 enum 不重複要求**：`checks[].result` 的 `pass`／`warn`／`fail`
以本節為權威，個別 SKILL.md 不必重述。`status` 例外——本節給的是三個值的語意，
「這一支什麼情況該回 `needs_review`」是各 skill 自己的判準，必須寫在自己的 SKILL.md。

#### 殼層固定欄位（`SHELL_PROSE_PATHS`）與 R4 的關係（2026-09-21 R1）

以下 18 個欄位是本節定義的共用外殼裡「給人看的散文」部分，是 `SHELL_PROSE_PATHS` 的完整
成員清單——這份清單決定的是**「不准用 ③⑤ 豁免」的資格**（見下表），**不等於這 18 欄
R4 實際都掃得到**：

```
summary, final_answer, status,
checks[].item, checks[].detail, checks[].result,
next_actions[].action, next_actions[].reason,
warnings[], assumptions[],
highlights[], next_step, limitations[],
todo[].target, todo[].reason, todo[].action,
files_read[].reason, files_read[].action
```

**R4 實際會掃的有 16 欄**：`summary`／`final_answer`／`checks[].item`／`checks[].detail`／
`next_actions[].action`／`next_actions[].reason`／`warnings[]`／`assumptions[]`／
`highlights[]`／`next_step`／`limitations[]`／`todo[].target`／`todo[].reason`／`todo[].action`／
`files_read[].reason`／`files_read[].action`。
其餘 2 欄（`status`／`checks[].result`）掃不到，是刻意設計：它們是 enum 欄位，
`prose_scan._prose_paths()` 只收沒有 `enum`／`format`／`pattern` 的 string 欄位，
enum 欄位本來就被排除在散文掃描之外。

**`actions[].payload` 不掃（kit 1.16.0，2026-10-12）**：回應最上層 `actions[]` 的 `payload` 子樹是給機器執行的內容，
不做散文檢查（只認最上層 `actions`，巢狀的不算）；同一個 action 的 `preview` 照掃。

**字串陣列元素同樣是散文（2026-09-27 K1 補洞）**：`warnings[]`／`assumptions[]` 在
2026-09-27 之前**確實掃不到**——`display_schema.collect()` 只從 `properties` 展開 path，
`items` 是純量（`{"type":"array","items":{"type":"string"}}`）時不會產生這兩個 path，
`_prose_paths()` 收不到、`scan_response()` 也就掃不到（56/56 支存量普查證實，
`SHELL_PROSE_PATHS` 列了這兩欄卻從沒真的被掃過）。`_prose_paths()` 現在額外收
`items` 是無 enum／format／pattern 的 string 的陣列欄位，元素路徑記成 `path[]`
（與 `_strings()` 對陣列元素的路徑格式一致）。**字串陣列不提供 x-content 豁免**
（修訂 09-27，K3 外部輪 S2：原本想「比照純量」，但陣列節點標 `x-content` 會被
`check_display` 判 `resp_content_type` ERROR（它只認 string 欄位），標在 `items`
上 `collect()` 又看不到（純量 `items` 不展開成 path）——兩邊沒有一致的合法寫法，
承諾了一個交件者用不到的豁免。要 markdown 請改用純量 `string` 欄位）。這件事不只
影響 `scan_response`：K2 的 `scan_script_output`／`label_drift`（見交件須知 R4 段後
說明）走的是同一份 `_prose_paths()`，字串陣列元素路徑一樣是這樣收進來的——但
`checks[].detail`／`checks[].item` 這類「物件陣列裡的欄位」不是這條新分支收的，
它一向是 `collect()` 沿 `items.properties` 展開收進來的（跟這裡新加的「陣列本身是
純量 string」分支是兩回事，K3 外部輪 nit6：先前這段文字把兩者的因果講反了）。

**紅隊 3 的已知邊界（K2，spec-kit-rules-final §4.6）**：K2 只掃腳本輸出裡「路徑對得上
response 散文路徑」的字串葉（`p` 本身或 `data.` + `p`）。如果腳本把散文寫到 response
schema 沒有定義的路徑（例如改了欄位名逃避掃描），K2 在那個路徑上對不到就不掃——
這不是漏洞，是設計邊界：模型如果照抄那段散文進真正的 response 散文路徑，G3 的
R4（`scan_response`）仍會在存證階段接住。反過來，腳本刻意把散文放在 response
完全用不到的路徑上（模型也不會照抄），那本來就不影響使用者看到的畫面，不在
R4／K2 的管轄範圍內。

**這份清單是 `kit/scripts/display_schema.py` 的 `SHELL_PROSE_PATHS` 常數的文件對應，兩邊必須逐字一致**
（`codes_selftest.py` 有斷言比對）——這條對帳驗的是**成員資格**（豁免規則表），不是掃描覆蓋率。
不含交件者自訂欄位（`data` 底下的欄位不算殼層）。

R4 的五條降噪規則對殼層欄位的處置**不是同一套**：

| 規則 | 對殼層欄位是否生效 |
|---|---|
| ③ 純 token 承載欄位豁免 | **不生效**——殼層一律不准用這條洗白 |
| ④ 中文（key）括號註記豁免 | **生效**（2026-09-21 起，使用者裁示）——理由見交件須知 R4 段 |
| ⑤ `x-content: markdown` 宣告豁免 | **不生效**——殼層欄位標了也無效，並會被判 ERROR `resp_content_type` |

不要把這三條混為一談寫成「殼層不享 ③④⑤ 任何豁免」——那是 2026-09-20 的舊版定義，
④ 已於 2026-09-21 R1 修訂為對殼層也生效（詳細規則文字與正反例見交件須知 R4 段）。

既有的 `SHELL_NON_PROSE`（目前只有 `next_actions[].skill`；另 `files_read[].name`（檔名）、`todo[].provide_via`（機器路徑）同樣不是散文、不掃）語意相反、不要混用：
`SHELL_PROSE_PATHS` 是「這些欄位是散文、要掃、只是豁免規則不同」，
`SHELL_NON_PROSE` 是「這個欄位本來就不是散文（裡面放的是下一個 skill 的機器名稱），完全不掃」。

`next_actions.skill` 是 100 個 skill 能串成 workflow 的關鍵——每個 skill 都知道自己的下游是誰，AI 就能自己把流程接下去，不必人工編排。

`status` 用三值而不是布林，是因為 ERP 場景裡「檢核沒過」跟「碰到法規紅線」的處理方式完全不同：前者提示人補資料，後者必須擋下來。

### `checks[].result` 的語意（2026-08-12 定案）

**`checks` 講的是「客戶的作業與資料有沒有問題」，`status` 講的是「本次輸出能不能採用」，兩者是兩件事。**

| 值 | 意思 |
|---|---|
| `pass` | 這個檢核項目通過 |
| `warn` | 有疑慮或需留意，但不影響結論 |
| `fail` | **這個檢核項目不通過——客戶端有問題須處理**，不代表本次輸出不可採用 |

所以 `status: ok` 配上含 `fail` 的 `checks` 是**正常且常見的**：AI 把問題查清楚、講明白，這份輸出就是可用的（現有 300 筆範例中有 26 筆屬此）。反過來，`status: rejected` 時 `checks` **必須至少有一筆 `fail`**——被擋下來的理由要看得見，這條由 `validate.py`（web66-erp-skills 舊包的檔，位於 AIERP 的 `Skills/_archive/web66-erp-skills/`，不隨 kit 發行）強制。

這一條會定案，是因為 2026-08-11 的盲測判定端把「`status: ok` 但 `checks` 有 `fail`」列為缺陷，而範例裡本來就有 26 筆這樣寫。語意沒定義時，判定端與資料各讀各的。

### 哪一類事實進 `fail`、哪一類進 `warn`、哪一類進 `gaps`（2026-08-30 定案）

**本節不推翻上一節。** 上一節說的是 `checks` 與 `status` 是兩件事、`fail` 不等於本次輸出
不可採用；那條仍然成立。本節只回答另一個問題：**哪一類事實該被放進哪個管道**。
至於「這一支 skill 要不要讓 `fail` 升 `status`」，依舊是各 skill 自己的判準、寫在自己的
SKILL.md（見上節最後一段）。兩支補了 `calc.py` 的 A 類 skill 都採「任一 `fail` →
`needs_review`」，那是它們的選擇，不是通則；A 類以外「`status: ok` 配含 `fail`」照舊正常。

會需要這一節，是因為上節定義了三個值的語意，卻沒說「經營結果難看」算不算 `fail`。
兩支 A 類 skill 因此長出兩種答案：`financial_ratio_checkup` 讓淨損 −45%／ROE −112.5%
的公司照回 `ok`，`cost_structure_profit_sensitivity` 讓營業利益 −1 元就 `needs_review`。
兩支各自的 SKILL.md 都寫清楚了，所以單審任何一支都合理——放在一起才看得出對外的
`status` 不是同一把尺。判準線定在這裡：

| 類別 | 例 | 進 |
|---|---|---|
| 輸入互相矛盾 | 銷量×單價≠營收、資產≠負債＋權益、產能上限低於現況銷量、同一數字兩式互驗對不上 | `fail` |
| 使用者**有給**資料，但核心欄位算不出來（分母本身不合法） | 營收為 0 算不出邊際貢獻率、邊際貢獻不為正沒有損益兩平點、權益為負使報酬率無意義 | `fail` |
| 算得出來，只是結論難看 | 現況虧損、損益兩平銷量超過產能、情境轉虧、達成目標所需銷量做不到 | `warn` |
| 使用者**沒給**某項輸入，導致衍生欄位是 `null` | 沒給 `unit_price`／`volume` 所以沒有損益兩平**銷量**、沒有上期財報所以沒有跨期變化 | `gaps`，不進 `checks` |

一句話：**`fail` ＝ 這份輸出本身不宜直接採用（輸入互相矛盾，或核心欄位算不出來）；
`warn` ＝ 輸出可用，只是內容不好看；`gaps` ＝ 缺料，去跟人要。**
虧損是腳本正確算出來的正確結論，不需要人來覆核計算；把它升成 `needs_review`
只會讓真正的資料錯誤被淹在同一個訊號裡。

**第二列與第四列的差別是「誰造成的」，不是「是不是 null」。** 兩者都會產生 `null` 欄位：
分母不合法是使用者給了資料但這份資料算不出東西（要出聲），沒給輸入是本來就沒有這一段
（要跟人要）。搞混會讓每個沒填選填欄位的客戶都收到 `needs_review`。

三條配套，缺一這個判準就漏出去：

- **難看的結論不靠 `status` 傳遞。** 每一條 `warn` 都必須同時寫進 `warnings[]`（給下游機器讀）
  與 `decision_notes` 或 `final_answer`（給人讀）。這條要寫進各支 SKILL.md 的規則段。
  `warn` 不升 `status`，只認 `status` 的下游會直接放行，所以結構化出口不能只有散文。
- **不要繞過 `checks` 直接升 `status`。** `cost_structure` 曾經把「情境超產能」
  記成 `warn`，同時又拿同一個變數把 `status` 拉到 `needs_review`——同一件事在同一支
  裡兩種待遇，而且從 `checks` 看不出 `status` 為什麼是那個值。`status` 的來源
  只能是 `checks` 與紅線。
- **同一件事在基準期與情境列要同一個管道。** 基準期「邊際貢獻不為正」記 `fail`、
  情境列同一件事只記 `gaps`，就是本節要消滅的那種兩把尺。

### `gaps` 這個管道長什麼樣（2026-08-30 定案）

上一節把「使用者沒給某項輸入」判給 `gaps`，**卻沒有任何地方定義 `gaps` 是什麼**——
它不在本節開頭那張共用外殼表裡，八個欄位沒有它。結果是三支 skill 各寫各的：
`data.basis_and_gaps.gaps`、`data.breakeven.gaps`、`data.gaps`，
定案當下只有一支的 schema 真的列了元素長什麼樣。一個被判準線指名的管道，形狀是空的。

**`gaps` 不進共用外殼，它是 `data` 裡面的東西。** 大多數 skill 沒有「缺料」這個概念，
拉到頂層等於逼 248 支全部宣告一個永遠是 `[]` 的欄位。定的是**用到它的時候**長什麼樣：

| 位置 | 型別 | 元素 |
|---|---|---|
| `data` 底下，一支 skill 只放一處 | array | `{ "item": 缺什麼, "reason": 為什麼缺, "ask_whom": 去跟誰要, "cause": 成因 }`，四個都是字串、都必填 |

`cause` 只有兩個值，**寫成 schema 的 `enum`**：

| `cause` | 什麼情況 | `ask_whom` 怎麼寫 |
|---|---|---|
| `"missing"` | 使用者沒給這項輸入 | 真的去跟誰要（`"財務"`、`"客戶或財務"`） |
| `"unusable"` | 給了，但拿它算不出來（分母 ≤0、邊際貢獻不為正） | **一律以「不必補，」開頭**，後面接要確認什麼（`"不必補，確認金額無誤即可"`、`"不必補，確認售價與變動成本無誤即可"`）。**不要叫人去要已經在手上的數字** |

兩種都產生 `null` 欄位，但一個要跟人要資料、一個是資料本身本來就長這樣。
分不出來會讓無借款的公司收到「請向財務索取利息費用」——那個數字已經給了，
0 就是正確答案（2026-08-30 外部審 C2 的實例）。
`reason` 也要跟著分（同一個 `cause` 不同科目仍可共用一句話），`ask_whom` 不要留空。

**「不必補，」開頭是可檢查的形狀，請在腳本裡寫成守衛**（`cost_structure` 的
`gap()` 就是這樣做的：`cause == "unusable"` 而 `ask_whom` 不是這個開頭就 `raise`）。
寫成守衛而不是靠案例斷言，是因為呼叫點有幾處就要幾條斷言，而新增第 N+1 處時
沒有任何東西會紅。

**`cause` 進不進機測，取決於你怎麼宣告它**——這一條容易誤會，寫清楚：

- 下面那三道 `gaps_*` WARN **不看 `cause`**，只看 `{item, reason, ask_whom}` 三欄。
  理由是機測不判語意：兩支存量例外（見下段）的 `gaps` 不是缺料，`cause` 對它們
  沒有意義，而機器分不出這兩種 `gaps`。
- **但只要你把 `cause` 宣告成 `enum` 而且一路必填**（每一層都在自己父層的 `required` 裡），
  另一道檢查就會要求 SKILL.md 出現 `missing` 與 `unusable` 這兩個字——契約寫進 schema
  卻沒寫進模型讀得到的地方，就是沒有告訴它什麼時候填哪一個。**分三段**：
  兩個字都沒出現 → `criteria_missing` **ERROR**；只出現一個 → `criteria_partial` **WARN**；
  兩個都出現才乾淨。（頂層 `status` 是唯一的例外：`criteria_partial` 對它豁免，
  `criteria_missing` 照擋。實測數字與理由見 `規範/交件須知.md` 第八章第 4 節。）
  2026-08-30 這件事實際發生過（ledger Ruling 13：`financial_ratio` 當場 G1 ERROR 1）。

一句話：**`gaps` 的形狀檢查不看 `cause`，但 `cause` 的 enum 值必須寫進 SKILL.md。**

**⚠ 同名不同義的存量例外。** `business_model_canvas_review` 與
`internal_control_approval_limits` 也有 `data.gaps`，但那是「經營缺口」與
「控制缺口」——分析結論，不是缺料。**上面那張表的「元素四欄」不適用於它們**
（本節 2026-08-30 才定，它們早於此且已發證）。**新交件不要再用 `gaps` 表達那類概念**，
改叫 `findings`／`deficiencies`／`issues`，把 `gaps` 留給缺料。

**但機測不豁免 `business_model_canvas_review` 與 `internal_control_approval_limits`，
也不該豁免**：機測擋的是「陣列元素沒有任何約束」，那件事對兩種語意都成立
（一個 `items: {"type": "object"}` 的陣列，下游拿到什麼都不知道）。
這兩支跑 G1 會各收一條 WARN，那是正確的訊號，不是誤報。

**⚠ 反過來的存量例外：缺料被叫成別的名字，而且不只一支。**
欄位名不叫 `gaps` 時，`gaps_sites()` 找不到它（那支機測只認叫 `gaps` 的欄位），
跑 G1 **不會**收到任何 `gaps_*` WARN——**形狀錯了也沒有東西會紅**。
**已知同型的有** `business_health_check`、`kpi_dashboard_design`、
`price_comparison_history`（都叫 `data_gaps`），另有 `statement_gaps`
（`financial_statements_plain_reading`）、`missing_inputs`（`business_case_writing`）
等同義異名，2026-08-31 掃到 20 個以上的類似欄位，**本輪未逐一清點**。
**新交件請直接用 `gaps` 與上表的四欄**，不要再造第 N 套名字；
既有的要改名得重跑存證重發證，列為未結清 TODO。

**2026-09-03：`cashflow_pnl_simulation` 已改完，不再是例外。**
`data.data_gaps`（元素 `{missing, ask_upstream, why}`）→ `data.gaps`（元素四欄），
`cause` 的 enum 是 `{missing, unauthorized}`——**沒有 `unusable`**，因為那支的同類情形
在 `parse_*()` 就 `raise InputError` 擋掉了，走不到缺料清單。產不出來的值不寫進 enum。
改名之後 `gaps_*` 三道 WARN 才第一次掃得到它（實測：把 schema 的 `ask_whom` 拿掉會紅 1 條，
改名前拿掉什麼都不會紅）。這一輪連同重發證一起做，是因為改名本來就要重跑存證。

機測共三道 WARN（`check_b_skill`／G1）：

| code | 什麼情況 |
|---|---|
| `gaps_items_open` | `items` 沒有列出 `item`／`reason`／`ask_whom`（含完全沒寫 `items`、或寫成 `{"type": "object"}` 這種自由物件） |
| `gaps_shape` | `gaps` 的 `type` 不含 `array` |
| `gaps_multiple` | 一份 response schema 裡有兩處以上的 `gaps` |

**它們沒有牙齒也不該有**——看得到「schema 有沒有約束元素」，看不到「這一筆 `gaps`
該不該存在」，`gaps: []` 永遠可以繞過。真正判斷缺料寫得對不對的是 G4 品質判定與人。
元素宣告在 `$defs` 裡用 `$ref` 指過去時，機測不解引用，改印 `contract_unverifiable`
（判不了就明說，不要誤報）。

### `gaps` 與 `assumptions` 的分工（2026-08-30 定案）

下一節（2026-08-14）要求「拿不到資料的三種寫法都必須在 `assumptions` 記一條」，
而上一節把缺料判給 `gaps`。兩條都還在，界線是這樣：

```
缺料一筆
 ├─ assumptions[]  必填，一句話給人讀        ← 2026-08-14 那條，不變
 └─ gaps[]         選填，同一件事的結構化版   ← 給機器讀，可分派、可統計
```

**`gaps` 是 `assumptions` 的子集，不是它的替代品。** 有 `gaps[]` 的 skill，
每一筆 `gaps[]` 都要在 `assumptions` 有對應的一條；反過來不要求——
沒有結構化細目的缺料，只記 `assumptions` 就夠了。

為什麼不擇一：`assumptions` 是**全部 248 支**共通的必填欄位，`validate.py`（web66-erp-skills 舊包的檔，位於 AIERP 的 `Skills/_archive/web66-erp-skills/`，不隨 kit 發行）在守它，
下游與人都靠它；把缺料抽去 `gaps` 會讓只有 4 支 skill 有的欄位變成唯一出口。
反過來只留 `assumptions` 也不行——字串陣列沒有 `ask_whom`，就沒有「去跟誰要」這個
可分派的欄位。**一句話：`assumptions` 是總帳，`gaps` 是其中缺料那幾筆的明細。**

### 拿不到資料時怎麼填（2026-08-14 定案）

輸出紀律第 2 條要求「缺資料就在該欄位標『待補』」。**但「待補」是字串，塞進 boolean 或 number 欄位就是型別違規**——JSON 仍然合法、必填仍然齊全、機測仍然全綠，下游拿到 `"待補"` 去做數值運算才炸。目前 `data` 層有 323 個非字串欄位，全都是這條規則會撞上型別的位置。

| 欄位型別 | 拿不到資料時填 |
|---|---|
| `string` | `"待補"` |
| `number` / `integer` / `boolean` | `null` |
| `array` | `[]` |
| `object` | `{}` |

**三種寫法都必須在 `assumptions` 記一條**，寫明缺什麼、要向誰要。型別是給機器讀的，`assumptions` 是給人讀的，缺一邊就有一邊看不見。

**不得為了塞得下「待補」而把數值欄位宣告成 string。** 欄位型別依它本來的語意訂，缺值用上表的空值表示。

這一條由 `validate.py`（web66-erp-skills 舊包的檔，位於 AIERP 的 `Skills/_archive/web66-erp-skills/`，不隨 kit 發行）強制：範例裡只要有非字串欄位被填成含「待補」的字串，就 FAIL。它會紅過——2026-08-14 的實測當場就出現 `is_inventory_site: "待補"`（boolean 欄位）。

---

## 5. 通用欄位命名

跨 skill 一致的命名，避免同一個概念在不同 skill 叫不同名字。

| 概念 | 欄位名 | 型別 | 範例 |
|---|---|---|---|
| 單號 | `doc_no` | string | `QT-2026-0001` |
| 單據日期 | `doc_date` | string(date) | `2026-07-28` |
| 交易對象 | `partner_id` / `partner_name` | string | `C0001` / `範例企業股份有限公司` |
| 幣別 | `currency` | string | `TWD` `USD` `JPY` |
| 匯率 | `fx_rate` | number | `31.5` |
| 未稅金額 | `amount_untaxed` | number | `100000` |
| 稅額 | `tax_amount` | number | `5000` |
| 含稅總額 | `amount_total` | number | `105000` |
| 明細 | `lines` | array | 見下 |
| 狀態 | `doc_status` | string | `draft` `pending` `approved` `closed` `void` |
| 負責人 | `owner_id` | string | `U0007` |
| 備註 | `remark` | string | — |

明細列（`lines[]`）通用欄位：

```json
{
  "line_no": 1,
  "item_code": "P-1001",
  "item_name": "不鏽鋼管 1 吋",
  "spec": "304 / 6M",
  "qty": 100,
  "uom": "支",
  "unit_price": 250,
  "amount": 25000,
  "remark": ""
}
```

### 跨模組共用欄位（三個以上 skill 會用到，不得各自定義）

這些欄位原本散在各模組被個別發明，實作時發現同一個概念被算成不同數字，因此升到共用層。

| 概念 | 欄位名 | 型別 | 說明 | 為什麼要共用 |
|---|---|---|---|---|
| 付款條件起算基準 | `terms_start_basis` | string | `invoice_date`（發票日）／`delivery_date`（交貨日）／`acceptance_date`（驗收日）／`statement_date`（對帳單日） | `payment_terms` 只說了「月結 45 天」，沒說從哪天起算。採購端與應付端各用一套，`due_date` 就會不一致 |
| 帳上到期日 | `due_date` | string(date) | 依 `payment_terms` + `terms_start_basis` 推算 | — |
| 票據到期日 | `instrument_due_date` | string(date) | 支票或票據的實際兌現日，通常晚於 `due_date` | 現金流預測必須用這個，用 `due_date` 會高估手上現金 |
| 進料總成本 | `landed_cost` | number | 貨款 + 運費 + 關稅 + 保險 + 報關規費，**不含可扣抵的進項稅額** | 成本計算若直接吃採購單金額，進口料的成本會系統性偏低 |
| 所有權歸屬 | `ownership_party` | string | `self`（本公司）／`partner`（對方）／`consigned_in`／`consigned_out` | 委外加工、寄售、寄倉都是「實體位置與所有權分離」，若各自設計會出現兩套不相容模型 |
| 實體持有方 | `custody_party_id` | string | 目前實際持有貨品的對象，可為加工廠或客戶 | 同上 |

`ownership_party` + `custody_party_id` 這一組是通用解法：委外在外加工、寄售在客戶端、寄倉在物流商，三種情境用同一組欄位描述，不需要三套模型。

### 「信用額度佔用」的權威定義

橫跨客戶信用管理、詢價到收款、報價建議、應收帳款、帳齡分析五個 skill。定義差一項，同一個客戶在不同畫面會顯示不同的可用額度。

```
credit_used = 已請款未收款
            + 已出貨未請款
            + 已接單未出貨
credit_available = credit_limit − credit_used
```

第三項（已接單未出貨）最容易被漏掉。漏掉的後果是：客戶下了一張大單還沒出貨，系統顯示額度充足，於是又接了第二張——等兩張都出貨時已經爆額。

權威定義在 `customer_tier_credit_limit`，其餘 skill 引用不得自行計算。

### 產品主檔的兩個必要欄位

| 欄位 | 型別 | 為什麼是必要的 |
|---|---|---|
| `aliases` | array of string | 客戶慣用語陣列。「白鐵管／不鏽鋼管／25A／一吋」指的是同一個料號，這件事通用字典完全無效，只能靠該公司自己的歷史詢價養出來。**詢價文字解析的準確度天花板就在這個欄位** |
| `unit_conversion` | object | 支↔公斤、箱↔個、才↔坪的換算。少了它，報價與毛利分析會在不同單位之間算錯，而且錯得不明顯 |

這兩個欄位不是「產品主檔可以加的欄位」，是**下游好幾個 skill 能不能運作的前提**，一開始就要留。

### 「可用庫存」的權威定義

這個數字被 D、C、G 三個模組各自用到，定義差一項就會出現「系統說有料、現場說沒料」。統一定義如下：

```
available_qty = on_hand_qty
              − reserved_qty        （他張單據已預留）
              − pending_inspection  （待驗，尚未判定合格）
              − quarantine_qty      （隔離中的不良品或待處理品）
              − consigned_in_qty    （客戶寄放，所有權非本公司）
```

- `on_hand_qty`（帳面在庫）與 `available_qty`（可用）是兩個不同欄位，**任何 skill 都不得混用**。
- 排程、MRP 展料、接單可承諾量一律用 `available_qty`；盤點與財務估值用 `on_hand_qty`。
- 在外加工的料（`ownership_party = self` 但 `custody_party_id` 是加工廠）**算在 `on_hand_qty` 內、不算在 `available_qty` 內**，因為它人不在自己手上。

### 金額門檻一律不得預設數字

任何需要金額門檻的地方——核決權限、信用額度、大額付款覆核、折扣授權、報廢金額、交際費上限——**都不得在 skill 裡寫死數字**，一律以 `門檻A`／`授權級距A` 這類參數符號表示，實際數值由客戶設定。

理由有兩層：

1. **預設數字會讓客戶誤以為那是法規要求**。內控門檻是公司自己的風險胃納，不是法定義務，一家 20 人的貿易商跟一家 200 人的製造廠差一個數量級。
2. 寫死之後跨 skill 一定不一致。A 類寫 10 萬、J 類寫 50 萬，客戶看到兩套答案。

例外：法規本身明定的門檻（例如大額通貨交易申報門檻）放 `locale_tw`，仍不進骨架。

### 職責分工：門檻值與流程機制要分開

同一件事被兩個 skill 定義，是這批內容最大的一致性風險。已裁定的分工：

| 主題 | 誰定義 | 其他 skill 怎麼做 |
|---|---|---|
| 誰有核准權（角色） | `role_permission_matrix` | 引用 |
| 幾關、什麼順序、退回怎麼走（流程機制） | `approval_workflow_design` | 引用 |
| 金額門檻與級距數值 | `internal_control_approval_limits` | 引用，不得自行定義 |
| 文件與憑證的法定保存年限 | `document_retention_policy` | 引用，不得各自寫一套年限 |
| 可用庫存的計算 | `inbound_outbound_operations` | 引用本文件 §5 的定義 |
| 負庫存是否允許 | `inbound_outbound_operations` | 引用，不得另立規則 |
| 退貨與折讓的庫存連動 | `sales_return_rma`（銷）、`purchase_return_claim`（購） | 財務類引用 |
| 稅務憑證的作廢／折讓判準 | `einvoice_management` | 銷購兩端引用，不得各自寫一份 |
| 信用額度佔用的計算 | `customer_tier_credit_limit` | 引用 |

一句話原則：**一個規則只能有一個可以改的地方。**

### 角色的兩個補充

- **`store_manager`（店長）不可用 `owner` 代替**。零售的核決幾乎都卡在店長——改價、作廢發票、盤差調整、超賣取消。用 `owner` 代表店長會造成過度授權：店長拿到的是老闆的權限。這一層在有門市的客戶一定要獨立。
- **角色不符時不要直接拒絕**，改為產出建議並在 `checks` 標記需要有權限者覆核。中小企業常一人身兼多職，硬擋會讓人繞過系統改用 Excel，反而失去所有紀錄。

### 損耗率的定義

`scrap_rate` 只含**比例性損耗**（做愈多、損耗愈多，例如裁切邊料、不良率）。

**固定性用料**（試模、首件、換線調機）不得塞進 `scrap_rate`，另設 `setup_qty` 一次性計算。混在一起的後果是：小批量訂單的物料需求被嚴重高估，客戶會發現系統算出來的料永遠比實際多。

### 地區相關欄位（欄位名通用，值由地區法規包決定）

| 概念 | 欄位名 | 說明 |
|---|---|---|
| 稅籍編號 | `tax_id` | 台灣為 8 碼統一編號；其他地區為當地稅籍號（日本法人番号、新加坡 UEN、越南 MST）。範例一律用 `00000000` |
| 稅務憑證號碼 | `tax_document_no` | 台灣為統一發票號碼（2 碼英文 + 8 碼數字，如 `AB12345678`）；其他地區為當地 invoice / receipt 編號 |
| 稅務憑證類別 | `tax_document_type` | 值由地區法規包定義。台灣：`triplicate`（三聯式）`duplicate`（二聯式）`donate`（捐贈） |
| 稅別 | `tax_type` | `taxable` `zero_rated` `exempt`；**稅率不寫死在欄位裡**，由地區法規包提供 |
| 稅率 | `tax_rate` | 數值由地區法規包帶入，不得在 skill 內硬編。台灣營業稅 5%、日本消費稅 10%、新加坡 GST 9% |
| 付款條件 | `payment_terms` | `cash` `net30` `net60` `monthly_settlement`（月結）`eom45`（月結 45 天） |

兩個容易踩的坑：

- 台灣中小企業最常見的付款條件是「月結 30／45／60 天」，不是歐美的 `net30`。`payment_terms` 一定要含 `monthly_settlement` 這一類，否則現金流預測會全錯。
- **稅率不可硬編在 skill 裡**。寫死 5% 的 skill 到日本就是錯的，遇到台灣稅率調整也要改 100 個檔。一律從地區法規包讀。

---

## 9. 國際化與地區法規掛載

這 100 個 skill 未來要賣到台灣以外的市場，所以從第一天就分兩層寫，不是先寫台灣版之後再翻譯。

### 兩層架構

| 層 | 放什麼 | 存放位置 | 換國家時 |
|---|---|---|---|
| **流程骨架層**（locale-neutral） | 流程步驟、角色權限、資料欄位、單據狀態機、檢核邏輯、上下游組合、常見錯誤 | `SKILL.md` 本體 | **不動** |
| **地區法規包層**（locale pack） | 稅率、申報期限、憑證格式、勞動法規、保存年限、主管機關名稱、在地慣例 | `references/locale-tw.md`（未來 `locale-jp.md`、`locale-sg.md`…） | **只換這一層** |

判斷一條規則該放哪層，用一個測試：**把它搬到日本還成立嗎？**

- 「報價單必須先核准才能轉訂單」→ 到哪都成立 → 骨架層。
- 「營業稅每兩個月申報一次，期限為次期第 15 日」→ 只有台灣 → 法規包。
- 「應收帳款超過信用額度要擋下」→ 骨架層；「超過額度多少要老闆核」→ 骨架層寫成參數，實際門檻值由客戶設定。

### SKILL.md 的掛載點

每個涉及法規的 skill，在 SKILL.md 裡放一段固定格式的掛載點，而不是把台灣規則寫進正文：

```markdown
## 地區法規掛載點

本流程的骨架適用於各地區。以下項目由地區法規包提供，**不得寫死在流程中**：

| 掛載項目 | 台灣（`references/locale-tw.md`） | 換國家時要重新確認 |
|---|---|---|
| 營業稅稅率 | 5% | 稅率、是否分級 |
| 申報頻率與期限 | 每 2 個月，次期 15 日前 | 頻率、期限、電子申報方式 |
| 憑證保存年限 | 5 年 | 年限、保存形式 |

目前僅提供 `locale-tw`。導入其他地區時，複製 `references/locale-tw.md` 為 `locale-<國碼>.md`，逐項替換，SKILL.md 本體不需修改。
```

### skill.json 的 locale 參數

所有涉及法規的 skill，`input_schema` 加一個 `locale` 欄位：

```json
"locale": {
  "type": "string",
  "description": "地區法規包代碼，決定稅率、申報期限、憑證格式等在地規則。目前僅實作 TW。",
  "enum": ["TW"],
  "default": "TW"
}
```

`enum` 目前只有 `TW` 是刻意的——列出未實作的國家會讓 AI 以為自己知道日本規則然後開始編。等真的做了 `locale-jp.md` 再加進 enum。

### 法規敏感度分級

每個 skill 在 `manifest.json`（web66-erp-skills 舊包的檔，位於 AIERP 的 `Skills/_archive/web66-erp-skills/`，不隨 kit 發行）標一個 `locale_sensitivity`：

| 等級 | 意義 | 換國家的工作量 | 典型 skill |
|---|---|---|---|
| `none` | 純流程，無地區差異 | 0 | 商機漏斗、庫存調撥、供應商評分 |
| `low` | 僅慣例差異（幣別、日期格式、稱謂） | 改 locale pack 少數欄位 | 報價流程、產品主檔 |
| `medium` | 有法規約束但非核心 | 改 locale pack | 合約管理、個資保護、內控核決 |
| `high` | 法規即流程本身 | 需當地會計師／律師重寫 locale pack | 營業稅申報、電子發票、扣繳、勞健保、資遣費 |

`high` 的 skill 一律在 SKILL.md 開頭標警語：規則以主管機關最新公告為準，導入前須經當地會計師／人資確認。這不是免責話術——ERP 給錯稅務建議會讓客戶被罰，AI 一定要把「我不是最終權威」講清楚。

### 語言

第一階段 100 個 skill 以**臺灣用語的繁體中文**撰寫。國際化時的語言策略：

- `name`（kebab-case 英文）與所有欄位名維持英文，**跨語言不變**，這是能翻譯而不重寫的前提。
- `SKILL.md` 正文翻譯成目標語言，結構與段落標題一一對應。
- 建議未來建立 `SKILL.md`（zh-TW，預設）＋ `SKILL.en.md` / `SKILL.ja.md` 的並列結構；Web66 目前一個 zip 只吃一個 `SKILL.md`，所以實務上是各語言各打一包，靠 `name` 後綴（`-en`）區分。

### 用語疑義的定案（2026-07-28 拍板）

決策報告 §4.2 列出 15 個「兩岸皆有人用、語境決定對錯」的詞，處理方式定案如下。
下表共 19 個詞——15 個來自決策報告，另 4 個（登錄、沉澱、打法、菜單）是檢核器
原本就列為疑義的，一併在此收攏，避免同一件事有兩份清單。

**這裡是權威**，
`_tools/validate.py`（web66-erp-skills 舊包的檔，位於 AIERP 的 `Skills/_archive/web66-erp-skills/`，不隨 kit 發行）是它的可執行版本，`_tools/AUTHORING-GUIDE.md` 是給撰寫者的摘要。
三者若不一致，以本節為準並修正另外兩處。

**一律改（六詞，validate 硬擋）**

| 詞 | 改成 | 放行的例外語境 |
|---|---|---|
| 質量 | 品質 | 質量測定、品質量化（物理與構詞） |
| 智能 | 智慧 | 智能障礙／不足／測驗（醫療與特教法定用語）；心智能力、才智能力 |
| 核算 | 計算／結算 | 「核」屬前一個詞時：審核／稽核／查核／覆核／簽核／初核／驗核／考核 ＋ 算出、算式 |
| 打通 | 串接／整合 | 撥打通知（跨詞邊界）；打通了…、才打通（不及物，接語尾或標點）；打通電話 |
| 落地 | 實際導入／上線 | 落地窗／式／型／燈／扇／電扇／鏡／櫃、落地簽（證）、落地配（送）、落地生根；降落、起落、著落、班機落地（跨詞邊界） |
| 掃碼 | 掃描條碼／掃 QR code | 無——這個詞沒有正當的臺灣語境 |

例外一律用**負向斷言**實作，不用字串比對。原因見 lessons L1：中文相鄰字必然造成
子字串誤判，且誤判的代價是撰寫者把正確用語扭曲成不自然的替代詞。上表的例外清單
不是憑想像列的——外部 review 對每一條實測構造反例，第一版有四條（打通、落地、
智能、核算）會誤擋「撥打通知電話」「降落地點」「心智能力評估」「覆核算出的金額」。

寫負向斷言有兩條硬規則，都是實際踩過才寫下來的：

1. **lookbehind 與 lookahead 管不同的事，不可互換。** lookbehind 管「前一個詞把字
   吃走了」（降落＋地點、撥打＋通知），lookahead 管「後面接的是合法後綴」（落地窗）。
   第二版曾把「地點／地面」塞進 lookahead 的「點／面」，等於為了保護「降落地點」
   而放行「落地點」「落地面談」。
2. **後綴用完整詞比對，不用單字元。** 用「生」保護「落地生根」會放行「落地生效」，
   用「電」保護「打通電話」會放行「打通電商平台」，用「知」會放行「打通知識庫」。
3. **但完整詞也會反向出事**：常用簡稱（落地配、落地簽）會被完整詞的斷言誤擋，
   而更長的複合名詞（打通電話**銷售**、打通電話**會議**）會被完整詞整串放行。
   這兩種都要靠巢狀斷言處理——`簽(?![核准署])`、`配(?![置合套備方])`、
   `電話(?![會銷客業務])`。寫完務必兩個方向都補測試案例。

比對前會先移除 markdown 強調記號與字面 `\n`，否則 `落地**窗**` 會擊穿 lookahead。
反之亦然：`**代碼**` 的星號不再能掩護裸用的「代碼」。

**依語境判斷（13 詞，validate 只提示不擋）**

| 詞 | 台灣標準用法 | 判準 |
|---|---|---|
| 用戶 | 使用者 | 系統使用者一律「使用者」；電信／水電語境的「用戶」可用 |
| 支持 | 支援 | 技術支援用「支援」，立場支持用「支持」 |
| 優化 | 最佳化 | **接受「優化」**，業界已通用，正式文書才用最佳化 |
| 項目 | 專案 | 專案語境用「專案」，單一品項語境用「項目」 |
| 通過 | 透過 | 「審核通過」正確；「通過某方式」應為「透過」 |
| 水平 | 水準 | 「水平線」正確；程度用「水準」 |
| 數據 | 資料 | **資料庫欄位語境用「資料」，分析語境可用「數據」** |
| 計劃 | 計畫 | 名詞「計畫」，動詞「計劃」 |
| 工資 | 薪資 | 法定名詞保留「工資」（基本工資），其餘用「薪資」 |

加上登錄、沉澱、打法、菜單（食品業者登錄、沉澱成本、餐飲菜單都是正確用法），
`SUSPECT_TERMS` 共 13 條。

檢核器若擋下你認為正確的臺灣用語，**不要扭曲文字閃避，回報並修工具**（lessons L2）。
改 `validate.py`（web66-erp-skills 舊包的檔，位於 AIERP 的 `Skills/_archive/web66-erp-skills/`，不隨 kit 發行）的用語規則前必跑 `python3 _tools/test_terms.py`。
（案例數刻意不寫在這裡——它已經被複製到兩處且兩處都沒跟上更新。
數字以該指令的輸出為準。）
新增或放寬負向斷言時，**正例與反例都要補**：正例涵蓋「合法後綴」與「跨詞邊界」兩類，
反例涵蓋「放寬後可能漏擋的陸用語」。第一版只寫了前者的一半，四條誤擋全部漏測；
第二版補了正例卻沒補反例，於是放寬造成的九條漏擋又全部漏測。

---

## 6. examples.json 撰寫規範

每個 skill 恰好 3 筆，覆蓋三種情境，這是刻意的分工：

1. **標準情境**：最典型的用法，`status` 為 `ok`。
2. **需人工確認情境**：資料有缺、金額異常、超出額度，`status` 為 `needs_review`。
3. **紅線／例外情境**：違反法規或內控，`status` 為 `rejected`；若該 skill 無明確紅線，改放跨模組串接情境（`next_actions` 指向下游 skill）。

`final_answer` 必須是**可以直接貼給中小企業老闆看的繁體中文**，不是 JSON dump。老闆要看的是「這張單有什麼問題、我該做什麼」，不是欄位。

---

## 7. 假資料規範

所有範例一律虛構，不得出現真實客戶資料：

- 公司：`範例企業股份有限公司`、`大同五金行`、`永昌實業`
- 統編：`00000000`
- Email：`sales@example.com`
- 電話：`02-0000-0000`
- 手機：`0900-000-000`
- 身分證字號：`A123456789`
- 人名：`王小明`、`陳美玲`、`林建宏`
- 金額：整數，避免看起來像真實成交價

---

## 8. 客製化與組合

這 100 個 skill 是**通用骨架**，不是成品。每家中小企業的實際流程一定要調整。每個 `SKILL.md` 都有兩個段落服務這件事：

- **客製化調整點**：列出這個流程最常被客戶改動的地方（審核關卡數、欄位增減、計價邏輯、法規版本），以及改動時要連帶檢查什麼。
- **流程組合**：列出上游與下游 skill，讓多個 skill 能串成一條 workflow。

組合的三種典型型態：

| 型態 | 說明 | 例子 |
|---|---|---|
| 串接（chain） | A 的輸出是 B 的輸入 | 詢價解析 → 報價建議 → 訂單建立 → 出貨 → 請款 |
| 檢核（gate） | B 在 A 之前擋一道 | 客戶信用額度 → 訂單建立 |
| 匯總（fan-in） | 多個 A 匯進一個 B | 應收帳款 + 應付帳款 + 訂單 → 現金流模擬 |

`MANIFEST.md`（web66-erp-skills 舊包的檔，位於 AIERP 的 `Skills/_archive/web66-erp-skills/`，不隨 kit 發行）有完整的組合圖與建議的 workflow 範本。
