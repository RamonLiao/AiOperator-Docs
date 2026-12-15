---
title: 連線 API（部署在外部）
slug: ext-connections-api
group: 部署在外部
order: 3
summary: 部署在外部的項目取得企業在平台連結的 LINE、Google 憑證：列出連線、取得 token
---

部署在外部的項目可以透過這組 API，取得企業已在 AI 營運官連結的 LINE 官方帳號與 Google 帳號的憑證，自己呼叫對方的 API；使用者不用在你的服務再輸入一次。

> **目前狀態：測試環境與正式環境都已開放。** 項目須先在 AI 營運官宣告要用的連線，見〈[怎麼宣告連線](#怎麼宣告連線)〉。
>
> **審核現況：**宣告了 LINE 或 Google 連線的項目，正式版目前暫不核准上架，開放時會再通知；平台正在完善企業授權的告知與確認流程。測試環境可以照常宣告、部署與測試 Google。沒有宣告連線的項目不受影響，[檔案 API](ext-files-api.html) 也不受影響。

適用對象是部署在外部的項目。部署在平台的項目不用這組 API，後端從 `X-Aip-Conn-*` 標頭取得連線，見[平台介面](platform-interface.html#連線)。

## 提供什麼、不提供什麼

| 項目 | 說明 |
|---|---|
| 提供 | 企業帳號的連線：企業連結的 Google 帳號、企業的 LINE 官方帳號 |
| 不提供 | 員工個人帳號的連線；Google 的 refresh token；LINE 的 channel secret；其他連線方式 |
| 範圍 | 只限項目已宣告的連線與 Google 權限，且企業已加入這個項目 |

兩個前提都成立才會發出 token：

1. **項目已宣告。** 項目須先宣告要用哪些連線：LINE，以及 Google 與它的權限範圍。未宣告的連線回 403 `not_declared`。宣告方式見下方〈怎麼宣告連線〉。
2. **企業已加入這個項目。** 企業沒有加入，回 403 `forbidden`。

平台每次請求都重新檢查加入狀態、項目是否停用與宣告內容，不快取。

Google 可宣告與取得的權限範圍以[目前開放狀態](status.html#google-連線)的 `google_scopes` 為準；屬於 Google 受限範圍的權限（例如 `gmail.readonly`）不提供，回 403 `scope_not_allowed`。

## 怎麼宣告連線

宣告在 AI 營運官的項目資訊表單勾選，不用寫程式，也不用呼叫 API。

1. 新建項目時，在第 1 步「項目資訊」的表單填；已建立的項目，開啟項目，在項目資訊按「修改資訊／網址」（只有建立這個項目的帳號可以改，且只能改最新版次）。
2. 找到表單區塊「外部服務連線（選填）」，只勾用得到的項目（對應見下表）。
3. 儲存。有變更會產生新版次，要到第 3 步部署才會套用到測試機。
4. 測試機部署後即可測 Google；LINE 在測試機無法測（表單選項下方寫著「測試機無法測 LINE，上架後才能取得」）。正式環境要申請上架，核准後才生效；目前宣告了連線的項目暫不核准上架，開放時會再通知；平台正在完善企業授權的告知與確認流程。

帳號由各公司自己在平台連結，你不用設定。

| 表單選項 | 宣告的連線 | API 的 `scopes` 簡寫 | 完整網址（`list` 回傳的格式） |
|---|---|---|---|
| LINE 官方帳號 | `line` | （不適用） | — |
| Google：雲端硬碟（只限本服務建立或開啟的檔案） | `google` | `drive.file` | `https://www.googleapis.com/auth/drive.file` |
| Google：試算表 | `google` | `spreadsheets` | `https://www.googleapis.com/auth/spreadsheets` |
| Google：寄送 Gmail | `google` | `gmail.send` | `https://www.googleapis.com/auth/gmail.send` |
| Google：行事曆活動 | `google` | `calendar.events` | `https://www.googleapis.com/auth/calendar.events` |
| Google：表單 | `google` | `forms.body` | `https://www.googleapis.com/auth/forms.body` |

- 勾了 Google 底下任一項，就是宣告了 `google`，宣告的權限是勾選的那幾項。取得 token 時 `scopes` 填簡寫或完整網址都可以，須是勾選項目的子集；不填就是勾選的全部。
- 沒勾的連線，呼叫取得 token 回 403 `not_declared`；Google 權限沒勾，回 403 `scope_not_declared`。
- 這裡只宣告「你的服務要用什麼」；實際拿不拿得到 token，還要看企業是否加入項目、是否已連結帳號（見〈409 的 `reason`〉）。
- 目前不提供員工個人帳號。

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

加密方式與[用量回報](appendix-g.html#g-4-2)相同：AES-GCM，金鑰是 SHA-256(API 金鑰)，IV 隨機 12 位元組，輸出 `Base64(IV + 密文 + Tag)`，Tag 16 位元組，沒有附加驗證資料（AAD）。Base64 用標準字母表、含結尾 `=`、不含換行。API 金鑰是[取得金鑰](external-flow.html)那一步的那一把，測試與正式環境各一把。每個標頭只能出現一次，重複或缺少回 400 `bad_request`；`X-Pitem-Id` 須是 1 到 10 位的數字字串、不以 0 開頭，格式不符也回 400 `bad_request`。這個驗證方式與[檔案 API](ext-files-api.html)相同。

### 加密內容的欄位

| 欄位 | 用於 | 說明 |
|---|---|---|
| `staffid` | 全部 | 原樣帶回 SSO 收到的加密員工編號（附錄 G.2.2 的 `staffid`），不用解析 |
| `ts` | 全部 | Unix 時間（秒），整數 |
| `nonce` | 全部 | 每個請求不同的隨機字串，16–128 字元 |
| `connector` | 取得 token | `google` 或 `line` |
| `scopes` | 取得 token（選填，只用於 Google） | Google 權限的清單，例：`["spreadsheets"]`；須是項目宣告的子集，不填就是宣告的全部。可寫簡寫（`drive.file`）或完整網址 |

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
- `connected` 為 `true` 表示現在可以取得 token。`false` 時 `reason` 說明原因，值同下方〈409 的 `reason`〉，另外 Google 權限平台不開放時是 `scope_not_allowed`。
- Google 的 `scopes` 是項目宣告的權限，以完整網址表示。LINE 連線可用時帶 `name`（LINE 官方帳號名稱）。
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

- 是短效 access token，`expires_in` 是剩餘秒數；過期再取。平台可能在短時間內回同一個還沒過期的 token。不提供 refresh token。
- `scope` 是這個 token 的權限，以空格分隔、完整網址。
- `scopes` 須是項目宣告的子集（否則 403 `scope_not_declared`），且是平台開放的權限（否則 403 `scope_not_allowed`）；這兩項在呼叫 Google 之前檢查。
- 企業連結的 Google 授權範圍不涵蓋要求的權限，回 409 `needs_setup`，`reason` 是 `scope_insufficient`。
- 企業有多個 Google 帳號時，用平台為這個項目指定的那個；沒有指定而剛好只有一個可用帳號就用它；沒有指定又有兩個以上，回 409 `needs_setup`，`reason` 是 `multiple_corporation_unassigned`。

LINE：

```json
{"staffid": "<SSO 收到的 staffid>", "connector": "line", "ts": 1781000000, "nonce": "0d7a5c19e3b84f26a1c8e9f0b3d57a64"}
```

```json
{"access_token": "<LINE channel access token>", "expires_in": null}
```

取得的是企業在平台設定的 LINE channel access token，**平台不另外給到期時間**（`expires_in` 是 `null`），發出後平台無法收回。只提供 token，不提供 channel secret。請妥善保存，並注意：

- 只存在你的伺服器端，不傳到瀏覽器、手機 App 或前端程式，不轉給第三方。
- 不寫進 log、錯誤回報、監控系統與截圖；除錯時只記有沒有取得，不記內容。
- 企業可能隨時在 LINE 後台撤銷或重新發行 token，舊的就會失效。收到 LINE 回應授權錯誤（token 無效）時，重新呼叫這支 API 取得目前的 token；用不到就不要長期保存。

每次成功取得 token，平台都留下紀錄（項目、企業、連線種類與權限範圍，不含 token）。

## 測試環境與正式環境的差異

| | 測試環境（測試模式） | 正式環境 |
|---|---|---|
| 對象 | 從測試入口進入的測試員工本人（見[上架流程](external-flow.html)步驟 5） | 已加入項目的企業；項目申請上架、核准後才生效 |
| Google | 測試員工本人連結的 Google 帳號；沒有就回 409 `no_connection` | 企業連結的 Google 帳號 |
| LINE | 不提供，回 409 `needs_setup`，`reason` 是 `not_available_in_test`；LINE 請用自己的測試頻道 | 企業的 LINE 官方帳號 |
| 企業層連線 | 不提供；測試公司由各廠商共用，不會交出企業層的 token | 提供 |
| 項目宣告 | 同樣要先宣告；測試機部署後即可測 Google | 同樣要先宣告；核准後才生效 |

測試模式只服務該項目登記的測試員工；用測試公司裡其他員工的身分呼叫，回 403 `forbidden`。測試環境能驗證的是流程、欄位與錯誤處理；LINE 與企業層 Google 的實際取得只在正式環境（核准後）。

## 上限

| 項目 | 上限 | 超過時 |
|---|---|---|
| 取得 token 的頻率 | 每個項目每分鐘 60 次 | 429 `rate_limited` |
| 請求頻率 | 每個項目每分鐘 120 個請求（連線 API 與[檔案 API](ext-files-api.html)合計） | 429 `rate_limited` |

429 附 `Retry-After`（秒），照它等待再重試。短時間內驗證失敗太多次，平台也會暫時鎖定並回 429。列出連線不計入 token 的頻率。

撤銷時效：企業退出項目、項目停用或宣告更改，下一次請求就會被擋；但已發出的 Google token 在到期前仍然有效，平台也可能在 5 分鐘內重用快取的 token。LINE token 發出後沒有到期時間。

## 錯誤

錯誤的內容是 `{"error": "<代碼>"}`；409 另帶 `"reason"`。

| HTTP | 代碼 | 說明 |
|---|---|---|
| 400 | `bad_request` | 標頭缺少或重複、`X-Pitem-Id` 格式不符、JSON 欄位缺少或型別錯誤、`connector` 不是 `google` 或 `line`、`scopes` 不是非空的字串清單 |
| 401 | `bad_auth` | `X-Pitem-Id`、API 金鑰或加密有誤。常見原因：`pitem` 寫死，或測試與正式環境的值混用 |
| 401 | `replay` | `ts` 超出時窗，或 `nonce` 已使用 |
| 403 | `forbidden` | `staffid` 無效、企業未加入這個項目、項目已停用，或測試模式的身分不是該項目的測試員工 |
| 403 | `not_declared` | 項目沒有宣告這個連線 |
| 403 | `scope_not_declared` | 要求的 Google 權限不在項目宣告內 |
| 403 | `scope_not_allowed` | 要求的 Google 權限平台不開放 |
| 404 | — | 網址或路徑不存在（內容不是上述格式） |
| 409 | `needs_setup` | 現在拿不到憑證，依 `reason` 處理（見下） |
| 429 | `rate_limited` | 請求過於頻繁，依 `Retry-After` 等待 |
| 500 | `internal` | 平台沒能寫入取得紀錄，因此沒有發出 token；稍後重試 |
| 502 | `upstream_unavailable` | Google 故障、限流（5xx 或 429）、連線失敗，或回應內容損壞，沒有取得 token。稍後重試即可，不用請企業重新連結 |
| 503 | `unavailable` | 平台暫時無法服務，稍後重試 |

### 409 的 `reason`

| `reason` | 意思 | 誰處理 |
|---|---|---|
| `no_connection` | 企業（測試模式是測試員工）沒有可用的連線 | 企業在 AI 營運官連結 |
| `multiple_corporation_unassigned` | 企業有兩個以上 Google 帳號，這個項目沒有指定用哪一個 | 企業在 AI 營運官指定 |
| `assigned_inactive` | 為這個項目指定的 Google 連線已失效 | 企業重新連結或改指定 |
| `scope_insufficient` | 連線已授權的範圍不涵蓋要求的權限 | 企業重新授權 |
| `needs_setup` | 連線授權已失效，需要重新連結 | 企業重新連結 |
| `not_available_in_test` | 測試環境不提供這個連線 | 改用自己的測試頻道 |

只有 409 `needs_setup` 才需要企業處理；502、503 是暫時的問題，不要引導使用者重新連結。收到 409 時，你的服務顯示「請企業管理者先到 AI 營運官設定連線」之類的訊息，不要反覆重試。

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
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def list_connections(session) -> list[dict]:
    r = ext_post("/v1/ext/connections/list", session, {})
    r.raise_for_status()
    return r.json()["connections"]


def get_token(session, connector: str, scopes: list[str] | None = None) -> dict:
    fields = {"connector": connector}
    if scopes is not None:
        fields["scopes"] = scopes
    r = ext_post("/v1/ext/connections/token", session, fields)
    if r.status_code == 409:
        raise NeedsSetup(r.json().get("reason"))  # 請企業管理者先到 AI 營運官設定連線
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
    line_token = get_token(session, "line")["access_token"]  # 只放在伺服器端；不寫進 log
except NeedsSetup as e:
    print("需要設定連線：", e.reason)
```

遇到 429 時讀 `Retry-After` 等待後重試（重試也要重新加密）。
