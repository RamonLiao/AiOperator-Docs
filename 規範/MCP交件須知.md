# MCP Skill 交件須知

<!-- CODE-COUNT: 9 -->

MCP Skill 與 A／B 型 skill 是**兩種不同的交付物**：它交的是一支 `server.py`
（MCP server），不走 `run_kit.py` 的五道關卡，改跑 `scripts/check_mcp_skill.py`。
A／B 型的退件碼對 MCP Skill 不適用，反之亦然。

## 交付形狀

    <skill目錄>/
    ├── server.py          必要。MCP server 本體
    └── schemas/           選用。每支 tool 的 inputSchema／outputSchema 各存一個 JSON 檔

`schemas/` 不是強制的：schema 也可以直接內嵌在 `server.py` 回傳的 tool 定義裡。
沒有 `schemas/` 目錄只會中 WARN（`schemas_dir`），不會被擋關。

## 怎麼跑

    python3 scripts/check_mcp_skill.py <skill目錄或上層目錄> [--out-dir 報告輸出目錄]

上層目錄會自動掃描底下含 `server.py` 的子目錄。輸出兩份報告：
`MCP機械檢查_報告.md`（人讀）與 `MCP機械檢查_報告.json`（LLM 檢查階段直接吃）。

## 退件碼速查

| code | 等級 | 什麼情況會中 | 怎麼修 |
|---|---|---|---|
| `syntax` | ERROR | `server.py` 存在，但 `compile()` 編譯失敗（`SyntaxError`）。注意：檔案整個不存在中的是 `missing_file`（交件須知.md 共通碼），不是這條 | 本機先跑 `python3 -c "compile(open('server.py').read(),'server.py','exec')"` 自行複現錯誤位置，修完再交 |
| `tools_list` | ERROR | 呼叫 `tools/list` 時三種情況之一：server 沒有任何回應（crash、掛住逾時 15 秒、無 stdout）、回傳的 JSON-RPC 信封帶 `error` 欄位、或 `result.tools` 是空陣列 | 確認 `python3 server.py` 起得來、能吃 stdin 的 JSON-RPC 請求；`tools/list` 至少要回一支 tool，且不是錯誤信封 |
| `tool_def` | ERROR | 某支 tool 缺 `name`、缺 `description`、缺 `inputSchema`、`inputSchema` 不是物件、缺 `outputSchema`（MCP 規格選填，我們要求必填），或 `outputSchema` 不是物件 | 四個欄位（`name`／`description`／`inputSchema`／`outputSchema`）逐支補齊；`inputSchema`／`outputSchema` 都要是 JSON 物件 `{...}`，不能缺漏或寫成字串 |
| `tool_name` | ERROR | tool name 不符合 MCP 規格的命名正則 `^[A-Za-z0-9][A-Za-z0-9_.\-]{0,127}$`（例如含空格、中文，或開頭是符號） | 把 name 改成只用英數字、`_`、`.`、`-`，且開頭是英數字。**這條跟撞名無關**——跟本批次內其他 tool 撞名中的是另一個碼 `name_dup`（WARN，見下方） |
| `schema` | ERROR／WARN | ERROR：`inputSchema.type` 不是 `"object"`。WARN：`inputSchema.type=="object"` 但沒有 `properties`；或 `outputSchema.type` 不是 `"object"`（例如寫成 `array`） | `inputSchema` 一定要 `type: object`；有了就順手補上 `properties`。`outputSchema` 目前只有型別不對會提醒，仍建議一併改成 `type: object` |
| `schemas_dir` | WARN | skill 目錄底下沒有 `schemas/` 子目錄 | 純建議：schema 可以內嵌在 `server.py` 的 tool 定義裡，不強制外部檔案；想消掉這條就建 `schemas/` 目錄，每支 tool 的 schema 存一個 JSON 檔 |
| `schema_file` | ERROR | `schemas/` 目錄裡某個既有的 `.json` 檔案內容不是合法 JSON（`json.load` 解析失敗） | 修正 JSON 語法（多逗號、缺引號、未跳脫字元等）。這條只驗「已存在的檔案能不能被解析」，不驗每支 tool 是否都有對應檔案 |
| `tools_call` | ERROR／WARN | ERROR：給空物件 `{}` 當 `arguments` 呼叫 `tools/call` 時，server crash 或逾時拿不到回應。WARN：有回應，但既沒有 `content` 也沒有 `structuredContent`、也沒標 `isError`（JSON-RPC 層級的 `error` 欄位本身不算，會被忽略不計分） | 至少要能吞下空 `arguments`，回一個結構化結果或錯誤，不要讓例外冒出 process 外層；就算是「缺必要參數」也要回 `content`／`structuredContent`／`isError` 三者之一 |
| `annotations` | WARN | 某支 tool 完全沒有 `annotations`，或 `annotations` 裡缺 `readOnlyHint`、缺 `destructiveHint` | 補上 `annotations: {readOnlyHint: bool, destructiveHint: bool}`，兩個欄位都要有 |

## 共用碼（登錄在別處，MCP Skill 一樣會中）

以下碼不屬於上面 9 個 MCP 專屬碼（`doc` 欄位登錄在 `交件須知.md`），但
`check_mcp_skill.py` 一樣會發，交件時照樣要處理：

- `missing_file`（ERROR）：`server.py` 整個不存在。
- `name_dup`（WARN，MCP 情境下只會是 WARN）：tool name 與**本批次內**另一支
  MCP tool 撞名（`main()` 逐批次比對，不跨批次、不比對「已完成的 MCP
  Skills」）。改名即可。
- `simplified`（ERROR）／`deid`（ERROR）：簡體字掃描與去識別化，掃描範圍是
  `server.py` 原始碼、每支 tool 的 `description`，以及 `schemas/` 底下能解析
  成功的 JSON 內容。措辭與修法見 `交件須知.md` 的同名碼。
