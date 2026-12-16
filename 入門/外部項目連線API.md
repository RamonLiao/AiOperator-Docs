---
title: 連線 API（部署在外部）
slug: ext-connections-api
group: 部署在外部
order: 3
summary: 部署在外部的項目取得企業的 LINE、Google，或員工個人 Google、LINE 的憑證：列出連線、取得 token
---

部署在外部的項目可以透過這組 API，取得企業已在 AI 營運官連結的 LINE 官方帳號與 Google 帳號的憑證，或員工本人允許你使用的個人 Google、LINE 憑證，自己呼叫對方的 API；使用者不用在你的服務再輸入一次。

> **目前狀態：測試環境與正式環境都已開放。** 項目須先在 AI 營運官宣告要用的連線，見〈[怎麼宣告連線](#怎麼宣告連線)〉。
>
> **上架：**宣告了 LINE 或 Google 連線的項目可照常申請上架，核准後在正式環境生效。測試機可以測 Google 與 LINE；LINE 取得的是測試員工自己連結的個人 LINE。平台之後可能增加企業授權的確認流程，屆時會再通知。

適用對象是部署在外部的項目。部署在平台的項目不用這組 API，後端從 `X-Aip-Conn-*` 標頭取得連線，見[平台介面](platform-interface.html#連線)。

## 提供什麼、不提供什麼

| 項目 | 說明 |
|---|---|
| 提供（企業帳號） | 企業連結的 Google 帳號、企業的 LINE 官方帳號 |
| 提供（員工個人帳號） | 員工本人的 Google 帳號；員工本人的 LINE 官方帳號（15 分鐘短效 token）。都須由員工先允許這個項目使用，見〈[員工個人 Google](#員工個人-google)〉 |
| 不提供 | Google 的 refresh token；LINE 的 Channel secret；其他連線方式 |
| 範圍 | 只限項目已宣告的連線與 Google 權限，且企業已加入這個項目 |

兩個前提都成立才會發出 token：

1. **項目已宣告。** 項目須先宣告要用哪些連線：LINE，以及 Google 與它的權限範圍。未宣告的連線回 403 `not_declared`。宣告方式見下方〈怎麼宣告連線〉。
2. **企業已加入這個項目。** 企業沒有加入，回 403 `forbidden`。

取得員工個人 Google 另有第三個前提：員工本人已允許這個項目使用。

平台每次請求都重新檢查加入狀態、項目是否停用、宣告內容與員工的允許，不快取。

Google 可宣告與取得的權限範圍以[目前開放狀態](status.html#google-連線)的 `google_scopes` 為準；屬於 Google 受限範圍的權限（例如 `gmail.readonly`）不提供，回 403 `scope_not_allowed`。

## 怎麼宣告連線

宣告在 AI 營運官的項目資訊表單勾選，不用寫程式，也不用呼叫 API。

1. 新建項目時，在第 1 步「項目資訊」的表單填；已建立的項目，開啟項目，在項目資訊按「修改資訊／網址」（只有建立這個項目的帳號可以改，且只能改最新版次）。
2. 找到表單區塊「外部服務連線（選填）」，只勾用得到的項目（對應見下表）。
3. 儲存。有變更會產生新版次，要到第 3 步部署才會套用到測試機。
4. 測試機部署後即可測 Google 與 LINE；LINE 用的是測試員工自己的 LINE 官方帳號（表單選項下方寫著「測試機只能用測試員工自己的 LINE 官方帳號測試；公司的 LINE 要上架後才能取得」）。正式環境要申請上架，核准後才生效。

帳號由各公司與員工自己在平台連結，你不用設定。宣告不分企業或個人：勾選的 Google 權限，兩種帳號都適用。

| 表單選項 | 宣告的連線 | API 的 `scopes` 簡寫 | 完整網址（`list` 回傳的格式） |
|---|---|---|---|
| LINE 官方帳號 | `line` | （不適用） | — |
| Google：雲端硬碟（只限本服務建立或開啟的檔案） | `google` | `drive.file` | `https://www.googleapis.com/auth/drive.file` |
| Google：試算表 | `google` | `spreadsheets` | `https://www.googleapis.com/auth/spreadsheets` |
| Google：寄送 Gmail | `google` | `gmail.send` | `https://www.googleapis.com/auth/gmail.send` |
| Google：行事曆活動 | `google` | `calendar.events` | `https://www.googleapis.com/auth/calendar.events` |
| Google：表單 | `google` | `forms.body` | `https://www.googleapis.com/auth/forms.body` |

- 會在使用者的雲端硬碟建立檔案的服務，要勾「雲端硬碟」，並照〈[Google 檔案的存放位置](#google-檔案的存放位置)〉放進指定資料夾。
- 勾了 Google 底下任一項，就是宣告了 `google`，宣告的權限是勾選的那幾項。取得 token 時 `scopes` 填簡寫或完整網址都可以，須是勾選項目的子集；不填就是勾選的全部。
- 沒勾的連線，呼叫取得 token 回 403 `not_declared`；Google 權限沒勾，回 403 `scope_not_declared`。
- 這裡只宣告「你的服務要用什麼」；實際拿不拿得到 token，還要看企業是否加入項目、是否已連結帳號，個人帳號還要看員工是否允許（見〈409 的 `reason`〉）。

## 網址與功能

| 環境 | 網址 | 狀態 |
|---|---|---|
| 測試 | `https://testaipserver.tw66.com.tw` | 開放 |
| 正式 | `https://aipserver.tw66.com.tw` | 開放 |

| 功能 | 方法與路徑 | 成功回應 |
|---|---|---|
| 列出連線 | `POST /v1/ext/connections/list` | JSON：`connections`，項目已宣告的連線，各自是否可用 |
| 取得 token | `POST /v1/ext/connections/token` | JSON：`access_token`、`expires_in`，Google 另有 `scope` |

兩支都沒有請求內容，參數在加密標頭裡。回應不加密，成功與錯誤都帶 `Cache-Control: no-store`。

## 驗證：每個請求帶兩個標頭

| 標頭 | 內容 |
|---|---|
| `X-Pitem-Id` | SSO 傳入的 `pitem`（字串），與用量回報的 `pitemid` 是同一個值。測試與正式環境的值可能不同，每次登入從 payload 讀取，不能寫死（見[附錄 G.2.2](appendix-g.html#g-2-2)） |
| `X-Encrytext` | 下表的 JSON，以該項目的 API 金鑰加密後的字串 |

加密方式與[用量回報](appendix-g.html#g-4-2)相同：AES-GCM，金鑰是 SHA-256(API 金鑰)，IV 隨機 12 位元組，輸出 `Base64(IV + 密文 + Tag)`，Tag 16 位元組，沒有附加驗證資料（AAD）。Base64 用標準字母表、含結尾 `=`、不含換行。API 金鑰在上架平台的項目頁查看（見[部署在外部上架流程](external-flow.html)），測試與正式環境各一把。每個標頭只能出現一次，重複或缺少回 400 `bad_request`；`X-Pitem-Id` 須是 1 到 10 位的數字字串、不以 0 開頭，格式不符也回 400 `bad_request`。這個驗證方式與[檔案 API](ext-files-api.html)相同。

### 加密內容的欄位

| 欄位 | 用於 | 說明 |
|---|---|---|
| `staffid` | 全部 | 原樣帶回 SSO 收到的加密員工編號（附錄 G.2.2 的 `staffid`），不用解析 |
| `ts` | 全部 | Unix 時間（秒），整數 |
| `nonce` | 全部 | 每個請求不同的隨機字串，16–128 字元 |
| `connector` | 取得 token | `google` 或 `line`；`account` 可為 `company` 或 `personal` |
| `account` | 全部（選填） | 用哪一種帳號：`company`（企業帳號）或 `personal`（員工個人 Google 或 LINE）。不填就是 `company`；有這個欄位但是其他值（包括 `null`）回 400 `bad_request` |
| `scopes` | 取得 token（選填，只用於 Google） | Google 權限的清單，例：`["spreadsheets"]`；須是項目宣告的子集，不填就是宣告的全部。可寫簡寫（`drive.file`）或完整網址。請明列這次要用的權限，理由見〈[明列 `scopes`](#明列-scopes)〉 |

不認得的欄位會忽略。

### 防重送

- `ts` 與平台時間相差須在 5 分鐘內，伺服器要校時。
- 同一個項目的 `nonce` 在 10 分鐘內不能重複；每個請求都重新產生 `ts`、`nonce` 並重新加密，不要重送同一個 `X-Encrytext`。
- 不符回 401 `replay`。

## 列出連線

```
POST /v1/ext/connections/list
X-Pitem-Id: <pitem>
X-Encrytext: <加密後的字串>
```

加密前的內容：

```json
{"staffid": "<SSO 收到的 staffid>", "ts": 1781000000, "nonce": "3f0c9a7e5b2d4c1a8e6f7b9d0a1c2e34"}
```

回應 200：

```json
{
  "connections": [
    {
      "connector": "google",
      "connected": true,
      "scopes": ["https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/spreadsheets"]
    },
    {"connector": "line", "connected": false, "reason": "no_connection"}
  ]
}
```

- 只列項目已宣告的連線，依 `connector` 排序；沒有宣告就是空清單。
- `connected` 為 `true` 表示現在可以取得 token。`false` 時 `reason` 說明原因，值同下方〈409 的 `reason`〉，另外 Google 權限平台不開放時是 `scope_not_allowed`。LINE 的 `true` 只代表企業設定過 LINE 官方帳號，平台不會每次向 LINE 確認 token 是否仍有效。`account: personal` 時，LINE 的 `true` 代表員工已連結並允許；員工還沒允許時是 `false`、`reason` 為 `consent_required`；個人連線失效時是 `false`、`reason` 為 `needs_setup`。
- Google 的 `scopes` 是項目宣告的權限，以完整網址表示。LINE 連線可用時帶 `name`（LINE 官方帳號名稱）。
- 加密內容帶 `"account": "personal"` 時，改列這位員工的個人連線：`google`、`line` 各一項（項目沒有宣告的就不列），不可用時的 `reason` 見〈[個人帳號的 `reason`](#個人帳號的-reason)〉，員工可以自己處理的原因另帶 `setup_url`。判斷的是項目宣告的全部權限。
- 不含帳號 email、連線編號與任何憑證。

## 取得 token

```
POST /v1/ext/connections/token
X-Pitem-Id: <pitem>
X-Encrytext: <加密後的字串>
```

Google：

```json
{"staffid": "<SSO 收到的 staffid>", "connector": "google", "scopes": ["spreadsheets"], "ts": 1781000000, "nonce": "b81e0d44a7f2459c9e3a6d1f0c7b2a58"}
```

```json
{
  "access_token": "<Google access token>",
  "expires_in": 3300,
  "scope": "https://www.googleapis.com/auth/spreadsheets"
}
```

- 是短效 access token，不提供 refresh token。`expires_in` 是可以放心使用的秒數，到期再取即可。
- `expires_in` 可能比 token 實際的剩餘時間短，也可能很小（例如 39）：平台會在約 5 分鐘內重用同一個 token，這時回的是重用期的剩餘秒數。這是正常情況，不代表 token 有問題；不要用固定的 3600 秒代替，也不要因為數字小就連續重取。
- `scope` 是這個 token 的權限，以空格分隔、完整網址。
- `scopes` 須是項目宣告的子集（否則 403 `scope_not_declared`），且是平台開放的權限（否則 403 `scope_not_allowed`）；這兩項在呼叫 Google 之前檢查。
- 企業連結的 Google 授權範圍不涵蓋要求的權限，回 409 `needs_setup`，`reason` 是 `scope_insufficient`。
- 以上企業與個人帳號都適用；個人帳號的取得方式見〈[員工個人 Google](#員工個人-google)〉。
- 企業有多個 Google 帳號時，用平台為這個項目指定的那個；沒有指定而剛好只有一個可用帳號就用它；沒有指定又有兩個以上，回 409 `needs_setup`，`reason` 是 `multiple_corporation_unassigned`。

LINE：

```json
{"staffid": "<SSO 收到的 staffid>", "connector": "line", "ts": 1781000000, "nonce": "0d7a5c19e3b84f26a1c8e9f0b3d57a64"}
```

```json
{"access_token": "<LINE channel access token>", "expires_in": null}
```

同一支呼叫要能處理兩種 `expires_in`，不要假設它一定是數字或一定是 `null`：

- 企業 LINE（`account` 省略或 `company`）：`"expires_in": null`。取得的是企業在平台設定的 LINE channel access token，**平台不另外給到期時間**，發出後平台無法收回（行為不變）。
- 員工個人 LINE（`account: personal`）：`"expires_in"` 是數字，**不大於 900 秒**，平台每次換發新的；過期要重新呼叫這支 API 取得，不要長期保存。

只提供 token，不提供 Channel secret。請妥善保存，並注意：

- 只存在你的伺服器端，不傳到瀏覽器、手機 App 或前端程式，不轉給第三方。
- 不寫進 log、錯誤回報、監控系統與截圖；除錯時只記有沒有取得，不記內容。
- 企業可能隨時在 LINE 後台撤銷或重新發行 token，舊的就會失效。收到 LINE 回應授權錯誤（token 無效）時，重新呼叫這支 API 取得目前的 token；用不到就不要長期保存。員工個人的 token 每次換發、最長 15 分鐘就失效，同樣是過期就重取。
- **重新取得後 LINE 仍然回應授權錯誤**，代表企業在 LINE 後台換過 token，但還沒更新到 AI 營運官。這時平台照樣回 200 與舊的 token，再取幾次都一樣：停止重試，在畫面提示「請企業管理者到 AI 營運官重新設定 LINE 官方帳號」。這一條只適用企業 token；員工個人 LINE 失效時，平台回 409（見〈[個人帳號的 `reason`](#個人帳號的-reason)〉），請員工自己重新連結。

每次成功取得 token，平台都留下紀錄（項目、企業、連線種類與權限範圍，不含 token；個人帳號另記是哪位員工）。

## 員工個人 Google

要用員工本人的 Google（例如以員工自己的信箱寄信、寫進員工自己的行事曆）時，在加密內容加上 `"account": "personal"`。平台依 `staffid` 找到這位員工，員工本人允許過這個項目才會發出 token。`connector` 是 `line` 且帶 `personal` 時，員工要先在「我的連線」連結自己的 LINE 並允許這個項目；LINE 沒有權限範圍，帶 `scopes` 會被忽略。

```json
{"staffid": "<SSO 收到的 staffid>", "connector": "google", "account": "personal", "scopes": ["gmail.send"], "ts": 1781000000, "nonce": "5c2e8b71d9f04a63b7e1c0a4f6d83b19"}
```

成功的回應與企業帳號相同。企業與個人兩種帳號不會互相代替：個人拿不到時不會改給企業的 token，反過來也不會。要用哪一種由你指定。

### 員工怎麼允許

```
你的後端取 token（account: personal）
      │ 409 needs_setup，reason=consent_required，附 setup_url
      ▼
你的頁面顯示按鈕 ──► 另開 setup_url（AI 營運官的「我的連線」）
      │                 1. 還沒連結過個人 Google：先連結，並勾選全部權限
      │                 2. 在「外部項目使用我的 Google」對這個項目按「允許」
      ▼
員工回到你的頁面重試 ──► 200，取得 token
```

收到的 409：

```json
{
  "error": "needs_setup",
  "reason": "consent_required",
  "setup_url": "https://aipserver.tw66.com.tw/#/connections?item=10"
}
```

- `setup_url` 直接用回應裡的值，不要自己組，也不要寫死；測試與正式環境的網址不同。它不含員工的身分，也不能代替員工按允許。
- 用新分頁開啟，不要放進 iframe：在 iframe 裡不能按允許。
- 員工還沒登入 AI 營運官時，頁面會請員工先從 AI 營運官登入；10 分鐘內在同一個瀏覽器登入，會自動回到這一頁。
- 員工允許一次，之後進入你的服務就能直接取得，不會再看到授權畫面。下列情況須重新允許，在那之前回 `consent_required`：員工解除 Google 連結後再連結（包括換成另一個帳號）、項目更換供應商、企業退出項目後再加入、要求了員工沒有允許過的權限。
- 沒有允許之前，不論員工有沒有連結 Google，都回同一個 `consent_required`。

### 明列 `scopes`

不填 `scopes` 等於要求項目宣告的全部權限。之後你在項目新增一項 Google 權限，已經允許過的員工還沒同意新權限，不填 `scopes` 的請求會立刻變成 409 `consent_required`；只列舊權限的請求不受影響。個人帳號的請求請明列這次要用的權限。

### 取消與失效

員工可以隨時在「我的連線」取消允許或解除 Google 連結。取消後，下一次請求就拿不到 token（409 `consent_required`）；**已經發出的 token 無法收回，最長約 1 小時後失效**。員工取消、解除或更換個人 LINE 後同理，已發出的 token 最長約 15 分鐘後失效。

員工在企業的帳號被停用後，回 403 `forbidden`。

## Google 檔案的存放位置

你的服務用這組憑證在 Google 雲端硬碟**建立**檔案時（試算表、文件、表單、上傳的檔案都算），要放在這個位置，不能散放在「我的雲端硬碟」最外層：

```
AI營運官/<項目名稱>/<檔案>
```

| 部分 | 說明 |
|---|---|
| `AI營運官` | 最上層資料夾，固定這個名稱，中間沒有空格。已經有就用現有的，沒有才建立 |
| `<項目名稱>` | 項目的顯示名稱，與使用者在 AI 營運官看到的相同，例：`報價助手` |
| `<檔案>` | 由你命名；需要時可以在項目資料夾底下再分資料夾 |

- 企業帳號與員工個人帳號都適用，資料夾建在該憑證所屬帳號的雲端硬碟。
- **要宣告「雲端硬碟」（`drive.file`）。**建立資料夾、把檔案放進資料夾都需要它；只宣告「試算表」或「表單」時，建立的檔案只會留在最外層。
- 只讀寫你自己建立的試算表或表單時，`drive.file` 就夠用，不用再宣告「試算表」或「表單」。要讀寫使用者原有的試算表才需要 `spreadsheets`。
- 只能讀寫自己項目資料夾內的檔案，不能讀取、移動或刪除 `AI營運官` 底下其他項目的資料夾。
- 不在雲端硬碟建立檔案的用途（寄信、行事曆、讀寫使用者指定的現有試算表）不受這條規則影響，也不用為此宣告 `drive.file`。

平台只提供憑證，不會代你建立資料夾或搬移檔案，位置由你的程式負責。審核時會查看實際建立的檔案位置，不符合會退回（15.6）。**已經上架的項目也適用：**下次更新項目、送出新版次申請上架前要改好，之後建立的檔案都放在這個位置。程式寫法見〈[把檔案放進項目資料夾](#把檔案放進項目資料夾)〉。

已宣告其他 Google 權限的項目要加上 `drive.file` 時：先改宣告；企業或員工原本的 Google 授權沒有涵蓋「雲端硬碟」時，要重新連結並勾選（409 `scope_insufficient`）；員工個人帳號還要重新按一次允許（見〈[明列 `scopes`](#明列-scopes)〉）。

## 測試環境與正式環境的差異

| | 測試環境（測試模式） | 正式環境 |
|---|---|---|
| 對象 | 從測試入口進入的測試員工本人（見[上架流程](external-flow.html)步驟 5） | 已加入項目的企業；項目申請上架、核准後才生效 |
| Google（企業帳號，`account` 不填或 `company`） | 以測試員工本人連結的 Google 帳號代替，不需要按允許；沒有連結就回 409 `no_connection` | 企業連結的 Google 帳號 |
| Google（個人帳號，`account: personal`） | 測試員工本人的 Google 帳號，同樣要先連結並允許；沒有允許就回 409 `consent_required` 與 `setup_url` | 員工本人的 Google 帳號，須先允許 |
| LINE（企業，`account` 省略或 `company`） | 以測試員工本人連結的個人 LINE 代替，不需要按允許；沒有連結回 409，`error` 是 `needs_setup`、`reason` 是 `no_connection` | 企業的 LINE 官方帳號 |
| LINE（個人，`account: personal`） | 測試員工本人的 LINE，要先連結並允許；沒有連結回 409，`error` 是 `needs_setup`、`reason` 是 `no_connection`；沒有允許回 409，`error` 是 `needs_setup`、`reason` 是 `consent_required`（附 `setup_url`） | 員工本人的 LINE，須先允許 |
| 企業層連線 | 不提供；測試公司由各廠商共用，不會交出企業層的 token | 提供 |
| 項目宣告 | 同樣要先宣告；測試機部署後即可測 Google 與 LINE | 同樣要先宣告；核准後才生效 |

測試模式只服務該項目登記的測試員工；用測試公司裡其他員工的身分呼叫，回 403 `forbidden`。測試環境能驗證的是流程、欄位與錯誤處理；企業層 Google 與企業層 LINE 的實際取得只在正式環境（核准後）。

個人 Google 的整個流程（未允許、允許、取得、取消）在測試環境就能走完：在項目頁按「到測試機實測」進入你的服務，再用同一個瀏覽器開啟 `setup_url`，連結 Google 並按允許。部署後第一次進入會清除測試員工先前連結的帳號，所以要先進入、再連結；之後重複進入不會清除。經測試入口進入時，平台已同時讓測試員工登入測試環境的 AI 營運官；登入過期就再按一次「到測試機實測」。

## 上限

| 項目 | 上限 | 超過時 |
|---|---|---|
| 取得 token 的頻率 | 每個項目每分鐘 60 次 | 429 `rate_limited` |
| 請求頻率 | 每個項目每分鐘 120 個請求（連線 API 與[檔案 API](ext-files-api.html)合計） | 429 `rate_limited` |

429 附 `Retry-After`（秒），照它等待再重試。短時間內驗證失敗太多次，平台也會暫時鎖定並回 429。列出連線不計入 token 的頻率。

撤銷時效：企業退出項目、項目停用、宣告更改，或員工取消允許，下一次請求就會被擋；但已發出的 Google token 在到期前仍然有效（最長約 1 小時）。員工個人 LINE 的 token 最長約 15 分鐘後失效，已發出的無法收回；企業 LINE token 發出後沒有到期時間。

## 錯誤

錯誤的內容是 `{"error": "<代碼>"}`；409 另帶 `"reason"`，個人帳號的部分原因再帶 `"setup_url"`。

| HTTP | 代碼 | 說明 |
|---|---|---|
| 400 | `bad_request` | 標頭缺少或重複、`X-Pitem-Id` 格式不符、JSON 欄位缺少或型別錯誤、`connector` 不是 `google` 或 `line`、`account` 不是 `company` 或 `personal`、`scopes` 不是非空的字串清單 |
| 401 | `bad_auth` | `X-Pitem-Id`、API 金鑰或加密有誤。常見原因：`pitem` 寫死，或測試與正式環境的值混用 |
| 401 | `replay` | `ts` 超出時窗，或 `nonce` 已使用 |
| 403 | `forbidden` | `staffid` 無效、企業未加入這個項目、項目已停用，或測試模式的身分不是該項目的測試員工；要求個人帳號時，員工的帳號已停用 |
| 403 | `not_declared` | 項目沒有宣告這個連線 |
| 403 | `scope_not_declared` | 要求的 Google 權限不在項目宣告內 |
| 403 | `scope_not_allowed` | 要求的 Google 權限平台不開放 |
| 404 | — | 網址或路徑不存在（內容不是上述格式） |
| 409 | `needs_setup` | 現在拿不到憑證，依 `reason` 處理（見下） |
| 429 | `rate_limited` | 請求過於頻繁，依 `Retry-After` 等待 |
| 500 | `internal` | 平台沒能寫入取得紀錄，因此沒有發出 token；稍後重試 |
| 502 | `upstream_unavailable` | Google 或 LINE 暫時連不上（故障、限流、逾時、連線失敗，或回應內容損壞），沒有取得 token。稍後重試即可，不用請企業或員工重新連結 |
| 503 | `unavailable` | 平台暫時無法服務，稍後重試 |

### 409 的 `reason`

企業帳號（`account` 不填或 `company`）：

| `reason` | 意思 | 誰處理 |
|---|---|---|
| `no_connection` | 企業（測試模式是測試員工）沒有可用的連線 | 企業在 AI 營運官連結 |
| `multiple_corporation_unassigned` | 企業有兩個以上 Google 帳號，這個項目沒有指定用哪一個 | 企業在 AI 營運官指定 |
| `assigned_inactive` | 為這個項目指定的 Google 連線已失效 | 企業重新連結或改指定 |
| `scope_insufficient` | 連線已授權的範圍不涵蓋要求的權限 | 企業重新授權 |
| `needs_setup` | 連線授權已失效，需要重新連結 | 企業重新連結 |

收到企業帳號的 409 時，你的服務顯示「請企業管理者先到 AI 營運官設定連線」之類的訊息，不要反覆重試。

企業 LINE 沒有連結時是 `no_connection`；`account: personal` 時，員工沒有連結個人 LINE 或沒有允許這個項目，是 `consent_required`。

#### 個人帳號的 `reason`

`account` 是 `personal` 時，`error` 同樣是 `needs_setup`，`reason` 是下列五種：

| `reason` | 意思 | 帶 `setup_url` | 怎麼處理 |
|---|---|---|---|
| `consent_required` | 員工還沒允許這個項目、已取消、沒有連結個人 Google，或先前的允許已不適用（見〈[員工怎麼允許](#員工怎麼允許)〉） | 是 | 請員工開啟 `setup_url`，連結並允許 |
| `scope_insufficient` | 員工已允許，但連結 Google 時沒有勾選這次要用的權限 | 是 | 請員工開啟 `setup_url`，重新連結並勾選全部權限 |
| `needs_setup` | 員工已允許，但 Google 授權已失效 | 是 | 請員工開啟 `setup_url`，重新連結 |
| `personal_unavailable` | 這位使用者以企業管理者身分登入，沒有個人帳號 | 否 | 改用員工帳號登入，或改用企業帳號（`company`） |
| `personal_not_enabled` | 平台目前沒有開放個人帳號 | 否 | 稍後再試；持續發生時聯繫我方 |

個人 LINE 同樣使用上表的 `reason`（LINE 沒有權限範圍，所以沒有 `scope_insufficient`）。員工個人 LINE 的 Channel secret 被重設或不正確時，是 `needs_setup`，**不會退回改用企業帳號**：你的服務顯示「請員工到 AI 營運官重新連結 LINE」，不要反覆重試。個人 LINE 的 409 一律請員工處理，不是「請企業管理者…」。

只有 409 才需要企業或員工處理；502（`upstream_unavailable`，LINE 暫時連不上）、503（`unavailable`，平台暫時無法使用）是暫時的問題，稍後重試，不要引導使用者重新連結。

## 範例程式

以下用 Python 的 `cryptography` 與 `requests`。加密步驟與用量回報（附錄 G.4.2）輸出的格式相同。金鑰與網址從環境變數或秘密管理機制取得，不寫進原始碼。

共用函式（與[檔案 API](ext-files-api.html)的相同）：

```python
import base64
import hashlib
import json
import os
import time
import uuid

import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE_URL = os.environ["EXT_API_BASE"]        # 測試：https://testaipserver.tw66.com.tw
API_KEY = os.environ["ITEM_API_KEY"]          # 項目的 API 金鑰，與 SSO、用量回報用同一把


def encrypt_header(fields: dict) -> str:
    """加密內容 → X-Encrytext：Base64(IV 12 + 密文 + Tag 16)，金鑰 = SHA-256(API 金鑰)。"""
    body = dict(fields, ts=int(time.time()), nonce=uuid.uuid4().hex)  # 每個請求都重新產生
    key = hashlib.sha256(API_KEY.encode("utf-8")).digest()
    iv = os.urandom(12)
    sealed = AESGCM(key).encrypt(iv, json.dumps(body, ensure_ascii=False).encode("utf-8"), None)  # 密文 + Tag
    return base64.b64encode(iv + sealed).decode("ascii")


def ext_post(path: str, session: dict, fields: dict):
    """session：登入時存下的 {"pitem": ..., "staffid": ...}，staffid 原樣帶回。"""
    headers = {
        "X-Pitem-Id": str(session["pitem"]),
        "X-Encrytext": encrypt_header({"staffid": session["staffid"], **fields}),
    }
    return requests.post(BASE_URL + path, headers=headers, timeout=30)
```

列出連線、取得 token：

```python
class NeedsSetup(Exception):
    def __init__(self, reason, setup_url=None):
        super().__init__(reason)
        self.reason = reason
        self.setup_url = setup_url  # 只有個人帳號的部分原因才有（Google、LINE 都是）


def list_connections(session, account: str = "company") -> list[dict]:
    r = ext_post("/v1/ext/connections/list", session, {"account": account})
    r.raise_for_status()
    return r.json()["connections"]


def get_token(session, connector: str, scopes: list[str] | None = None, account: str = "company") -> dict:
    fields = {"connector": connector, "account": account}
    if scopes is not None:
        fields["scopes"] = scopes
    r = ext_post("/v1/ext/connections/token", session, fields)
    if r.status_code == 409:
        body = r.json()
        raise NeedsSetup(body.get("reason"), body.get("setup_url"))  # 企業帳號：請企業管理者設定；個人帳號：請員工開啟 setup_url
    r.raise_for_status()
    return r.json()  # 不要把整個回應寫進 log


# 用法
session = {"pitem": 10, "staffid": "<SSO 收到的 staffid>"}  # 實際從登入 session 讀取
for c in list_connections(session):
    print(c["connector"], c["connected"], c.get("reason"))

try:
    g = get_token(session, "google", ["spreadsheets"])
    headers = {"Authorization": f"Bearer {g['access_token']}"}  # 自己呼叫 Google API，過期（expires_in 秒後）再取
except NeedsSetup as e:
    print("需要設定連線：", e.reason)

try:
    mine = get_token(session, "google", ["gmail.send"], account="personal")  # 員工本人的 Google；明列這次要用的權限
except NeedsSetup as e:
    print("請員工處理：", e.reason, e.setup_url)  # 有 setup_url 就在頁面放按鈕，用新分頁開啟

try:
    t = get_token(session, "line")  # 企業 LINE
    line_token = t["access_token"]  # 只放在伺服器端；不寫進 log
    # expires_in：企業 LINE 是 None（沒有到期時間）；員工個人 LINE（account="personal"）是不大於 900 的秒數，過期要重取
    ttl = t["expires_in"]
except NeedsSetup as e:
    print("需要設定連線：", e.reason)  # 企業：請企業管理者設定

try:
    mine_line = get_token(session, "line", account="personal")  # 員工本人的 LINE；要先連結並允許
    ttl = mine_line["expires_in"]  # 數字，不大於 900；到期前重取，不要長期保存
except NeedsSetup as e:
    print("請員工到 AI 營運官連結或重新連結 LINE：", e.reason, e.setup_url)
```

遇到 429 時讀 `Retry-After` 等待後重試（重試也要重新加密）。

### 把檔案放進項目資料夾

位置規則見〈[Google 檔案的存放位置](#google-檔案的存放位置)〉。先找資料夾，找不到才建立，不要每次都新建：

```python
DRIVE = "https://www.googleapis.com/drive/v3/files"
FOLDER = "application/vnd.google-apps.folder"
SHEET = "application/vnd.google-apps.spreadsheet"


def _drive(method: str, token: str, url: str = DRIVE, **kw) -> dict:
    r = requests.request(method, url, headers={"Authorization": f"Bearer {token}"}, timeout=30, **kw)
    r.raise_for_status()
    return r.json()


def ensure_folder(token: str, name: str, parent: str = "") -> str:
    """回資料夾 id：同名的取最早建立的，沒有才建立。"""
    safe = name.replace("\\", "\\\\").replace("'", "\\'")
    q = f"name = '{safe}' and mimeType = '{FOLDER}' and trashed = false and 'me' in owners"
    if parent:
        q += f" and '{parent}' in parents"
    found = _drive("GET", token, params={"q": q, "orderBy": "createdTime", "pageSize": 1, "fields": "files(id)"})["files"]
    if found:
        return found[0]["id"]
    meta = {"name": name, "mimeType": FOLDER}
    if parent:
        meta["parents"] = [parent]
    return _drive("POST", token, params={"fields": "id"}, json=meta)["id"]


def item_folder(token: str, item_name: str) -> str:
    """AI營運官/<項目名稱> 的資料夾 id。"""
    return ensure_folder(token, item_name, ensure_folder(token, "AI營運官"))


def create_sheet(token: str, item_name: str, title: str) -> dict:
    """直接在項目資料夾裡建立試算表，回 id 與網址。"""
    body = {"name": title, "mimeType": SHEET, "parents": [item_folder(token, item_name)]}
    return _drive("POST", token, params={"fields": "id,webViewLink"}, json=body)


def move_to_item_folder(token: str, item_name: str, file_id: str) -> None:
    """已經建在別處的檔案（例如用 Forms API 建立的表單）搬進項目資料夾。"""
    url, folder = f"{DRIVE}/{file_id}", item_folder(token, item_name)
    old = _drive("GET", token, url, params={"fields": "parents"}).get("parents", [])
    if old != [folder]:
        others = ",".join(p for p in old if p != folder)
        _drive("PATCH", token, url, params={"addParents": folder, "removeParents": others, "fields": "id"}, json={})


# 用法
g = get_token(session, "google", ["drive.file"], account="personal")
print(create_sheet(g["access_token"], "報價助手", "2026-12 報價紀錄")["webViewLink"])
```

檔案建好後，用回傳的 `id` 呼叫 Google 試算表 API 寫入內容，同一個 token 就可以。
