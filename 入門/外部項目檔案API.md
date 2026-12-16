---
title: 檔案 API（部署在外部）
slug: ext-files-api
group: 部署在外部
order: 2
summary: 部署在外部的項目替使用者存取檔案：上傳、下載、列出、刪除，含版本與容量
---

部署在外部的項目可以透過這組 API，把使用者的檔案存在平台，不用自己建儲存空間。檔案依「企業、項目、存放層」分開，每個項目只能存取自己存放的檔案。

> **目前狀態：測試環境與正式環境都已開放。**

適用對象是部署在外部的項目。部署在平台的項目長存的 JSON 資料用[平台介面](platform-interface.html#存放)的 KV，檔案用其中的[檔案存放](platform-interface.html#檔案存放)（見[目前開放狀態](status.html)）。

## 網址與功能

| 環境 | 網址 | 狀態 |
|---|---|---|
| 測試 | `https://testaipserver.tw66.com.tw` | 開放 |
| 正式 | `https://aipserver.tw66.com.tw` | 開放 |

四支 API 都是 `POST`，沒有查詢字串：

| 功能 | 路徑 | 請求內容 | 成功回應 |
|---|---|---|---|
| 上傳 | `/v1/ext/files/upload` | 檔案本體（原始位元組） | JSON：`file_id`、`path`、`size`、`created_at`、`version_count`（該路徑目前保留的版本數） |
| 下載 | `/v1/ext/files/download` | 無 | 檔案本體 |
| 列出 | `/v1/ext/files/list` | 無 | JSON：`items`（目前版本，含各舊版）、`truncated` |
| 刪除 | `/v1/ext/files/delete` | 無 | JSON：`deleted`（被刪除的 `file_id` 清單） |

除了上傳，其他三支沒有請求內容；參數都在加密標頭裡。回應不加密。

## 驗證：每個請求帶兩個標頭

| 標頭 | 內容 |
|---|---|
| `X-Pitem-Id` | SSO 傳入的 `pitem`（字串），與用量回報的 `pitemid` 是同一個值。測試與正式環境的值可能不同，每次登入從 payload 讀取，不能寫死（見[附錄 G.2.2](appendix-g.html#g-2-2)） |
| `X-Encrytext` | 下表的 JSON，以該項目的 API 金鑰加密後的字串 |

加密方式與[用量回報](appendix-g.html#g-4-2)相同：AES-GCM，金鑰是 SHA-256(API 金鑰)，IV 隨機 12 位元組，輸出 `Base64(IV + 密文 + Tag)`，Tag 16 位元組，沒有附加驗證資料（AAD）。Base64 用標準字母表、含結尾 `=`、不含換行。API 金鑰在上架平台的項目頁查看（見[部署在外部上架流程](external-flow.html)），測試與正式環境各一把。

每個標頭只能出現一次；重複或缺少回 400 `bad_request`。`X-Pitem-Id` 須是 1 到 10 位的數字字串、不以 0 開頭，格式不符也回 400 `bad_request`。

### 加密內容的欄位

| 欄位 | 用於 | 說明 |
|---|---|---|
| `staffid` | 全部 | 原樣帶回 SSO 收到的加密員工編號（附錄 G.2.2 的 `staffid`），不用解析 |
| `space` | 全部 | `personal`：使用者本人的檔案；`company`：同一企業的使用者共用 |
| `path` | 全部 | 檔案路徑，例：`報價/2026-12/a.xlsx`。列出時是資料夾，例：`報價/`，空字串代表全部 |
| `ts` | 全部 | Unix 時間（秒），整數 |
| `nonce` | 全部 | 每個請求不同的隨機字串，16–128 字元 |
| `mode` | 上傳 | `add`：路徑已有檔案就失敗；`overwrite`：上傳新版，舊版保留 |
| `size` | 上傳 | 檔案位元組數，整數，須等於 `Content-Length` |
| `sha256` | 上傳 | 檔案內容的 SHA-256，小寫十六進位 64 字元 |
| `file_id` | 下載、刪除（選填） | 指定版本；不填就是目前版本（下載）或該路徑全部版本（刪除）。有這個欄位但不是字串（包括 `null`）回 400 `bad_request` |

不認得的欄位會忽略。`staffid` 要屬於已加入這個項目的企業，否則回 403 `forbidden`；`space: personal` 的檔案只屬於這位使用者，其他使用者看不到。

### 防重送

- `ts` 與平台時間相差須在 5 分鐘內，伺服器要校時。
- 同一個項目的 `nonce` 在 10 分鐘內不能重複；每個請求都重新產生 `ts`、`nonce` 並重新加密，不要重送同一個 `X-Encrytext`。
- 不符回 401 `replay`。

## 上傳

```
POST /v1/ext/files/upload
X-Pitem-Id: <pitem>
X-Encrytext: <加密後的字串>
Content-Type: application/octet-stream
Content-Length: <檔案位元組數>

<檔案本體>
```

`X-Encrytext` 加密前的內容：

```json
{
  "staffid": "<SSO 收到的 staffid>",
  "space": "personal",
  "path": "報價/2026-12/a.xlsx",
  "mode": "overwrite",
  "size": 18432,
  "sha256": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
  "ts": 1781000000,
  "nonce": "3f0c9a7e5b2d4c1a8e6f7b9d0a1c2e34"
}
```

回應 200：

```json
{
  "file_id": "0194f5a2-7c3e-7b1a-9d2e-4f6a8c0b1d23",
  "path": "報價/2026-12/a.xlsx",
  "size": 18432,
  "created_at": "2026-12-15T06:30:00.123456+00:00",
  "version_count": 2
}
```

- 須帶 `Content-Length`，不接受分塊傳輸（缺少回 411 `length_required`）。
- 平台邊收邊算 SHA-256。實際收到的位元組數少於、或 SHA-256 與加密內容的 `size`、`sha256` 不符，回 422 `mismatch`；實際收到的位元組數**超過** `Content-Length` 宣告的大小，則回 413 `too_large`（不是 422）。兩者檔案都不會存入。
- `mode: add` 而路徑已有檔案，回 409 `exists`。`overwrite` 會把原本的目前版本變成舊版，新檔成為目前版本。
- 兩個請求同時寫同一個路徑，其中一個可能回 409 `conflict`，稍後重試。

## 下載

加密內容：`staffid`、`space`、`path`、`ts`、`nonce`，選填 `file_id`。

```json
{"staffid": "<SSO 收到的 staffid>", "space": "personal", "path": "報價/2026-12/a.xlsx", "ts": 1781000000, "nonce": "b81e0d44a7f2459c9e3a6d1f0c7b2a58"}
```

成功回 200，內容是檔案本體；`Content-Type: application/octet-stream`，`Content-Disposition` 帶路徑最後一段當檔名，並帶 `Content-Length`、`X-Content-Type-Options: nosniff`、`Cache-Control: no-store`。不帶 `file_id` 是目前版本；帶 `file_id` 是該路徑的指定版本（包括舊版），不屬於這個路徑的 `file_id` 回 404 `not_found`。`file_id` 只收小寫的 UUID（含連字號）；大寫或其他格式回 400 `bad_request`。下載另帶 `Content-Security-Policy: sandbox`，瀏覽器不會在你的網域執行檔案內容；仍請把下載的內容當不受信任的資料處理。

## 列出

加密內容：`staffid`、`space`、`path`（資料夾）、`ts`、`nonce`。`path` 是空字串或以 `/` 結尾，列出該資料夾以下所有層級的檔案。

```json
{
  "items": [
    {
      "path": "報價/2026-12/a.xlsx",
      "file_id": "0194f5a2-7c3e-7b1a-9d2e-4f6a8c0b1d23",
      "size": 18432,
      "created_at": "2026-12-15T06:30:00.123456+00:00",
      "versions": [
        {"file_id": "0194f5a0-1b2c-7d3e-8f40-5a6b7c8d9e01", "size": 17000, "created_at": "2026-12-14T03:00:00.000000+00:00"}
      ],
      "versions_truncated": false
    }
  ],
  "truncated": false
}
```

- `items` 依 `path` 排序，只列目前版本；`versions` 是舊版，由新到舊。
- 最多回 1,000 筆；超過時 `truncated` 為 `true`，縮小 `path` 範圍再查。
- 每個路徑最多回最近 20 個舊版；超過時該筆的 `versions_truncated` 為 `true`。

## 刪除

加密內容：`staffid`、`space`、`path`、`ts`、`nonce`，選填 `file_id`。

```json
{"deleted": ["0194f5a2-7c3e-7b1a-9d2e-4f6a8c0b1d23", "0194f5a0-1b2c-7d3e-8f40-5a6b7c8d9e01"]}
```

| 請求 | 效果 |
|---|---|
| 不帶 `file_id` | 刪除該路徑的目前版本與全部舊版 |
| 帶舊版的 `file_id` | 只刪該舊版 |
| 帶目前版本的 `file_id` | 回 400 `is_current`；要刪目前版本，不帶 `file_id` 刪整個路徑 |

路徑或版本不存在回 404 `not_found`。刪除後實體檔立即移除、無法復原，不再出現在列出與下載結果，也不再計入容量。

## 版本與保存

- 同一個路徑任何時候只有一個目前版本。用 `overwrite` 上傳新版，舊版保留，可用 `file_id` 下載或刪除。
- 檔案目前不會自動過期，由你的服務用刪除 API 管理。
- 平台不解析檔案內容；下載回應以 `attachment` 方式傳回，檔名取路徑最後一段。

## 路徑規則

路徑不符回 400 `bad_path`，平台不會幫你改寫：

- 以 `/` 分隔，不以 `/` 開頭，沒有空的段（不能有 `//`），檔案路徑不以 `/` 結尾；列出的資料夾則是空字串或以 `/` 結尾。
- 段不能是 `.` 或 `..`，不能含反斜線 `\` 與控制字元（包括不可見的格式字元）。
- 須是 Unicode NFC 正規化形式。macOS 檔名常是 NFD，送出前先轉換。
- 每一段 255 字元以內，全長 1,024 字元以內，且 UTF-8 不超過 2,048 位元組。

## 上限

| 項目 | 上限 | 超過時 |
|---|---|---|
| 單檔大小 | 50 MiB（52,428,800 位元組） | 413 `too_large` |
| 容量 | 每個企業在每個項目 1 GiB，含 personal 與 company 兩個空間、含舊版；每個檔案至少以 4 KiB 計入 | 413 `quota_exceeded` |
| 列出筆數 | 1,000 筆；每個路徑 20 個舊版 | `truncated`、`versions_truncated` 為 `true` |
| 請求頻率 | 每個項目每分鐘 120 個請求（檔案 API 與[連線 API](ext-connections-api.html)合計） | 429 `rate_limited` |
| 同時上傳 | 每個項目 4 個 | 429 `rate_limited` |
| 同時下載 | 每個項目 8 個 | 429 `rate_limited` |

429 都附 `Retry-After`（秒），照它等待再重試。短時間內驗證失敗太多次，平台也會暫時鎖定並回 429。

## 錯誤

錯誤的內容是 `{"error": "<代碼>"}`。

| HTTP | 代碼 | 說明 |
|---|---|---|
| 400 | `bad_request` | 標頭缺少或重複、`X-Pitem-Id` 格式不符、JSON 欄位缺少或型別錯誤、`space` 或 `mode` 不合法、`sha256` 格式不對、`file_id` 不是小寫 UUID、上傳中斷 |
| 400 | `bad_path` | 路徑不合規則 |
| 400 | `is_current` | 刪除指定的 `file_id` 是目前版本 |
| 401 | `bad_auth` | `X-Pitem-Id`、API 金鑰或加密有誤。常見原因：`pitem` 寫死，或測試與正式環境的值混用 |
| 401 | `replay` | `ts` 超出時窗，或 `nonce` 已使用 |
| 403 | `forbidden` | `staffid` 無效、使用者所屬企業未加入這個項目，或項目已停用 |
| 404 | `not_found` | 檔案或版本不存在 |
| 409 | `exists` | `mode: add` 而路徑已有檔案 |
| 409 | `conflict` | 並發寫入衝突，稍後重試 |
| 411 | `length_required` | 上傳缺少 `Content-Length` |
| 413 | `too_large` | 超過單檔上限，或實際收到的位元組超過 `Content-Length` 宣告的大小 |
| 413 | `quota_exceeded` | 超過容量上限 |
| 422 | `mismatch` | `Content-Length` 與 `size` 不一致、實際大小少於宣告、或 SHA-256 與加密內容不符 |
| 429 | `rate_limited` | 請求過於頻繁或同時數過多，依 `Retry-After` 等待 |
| 503 | `unavailable` | 平台暫時無法服務，稍後重試 |

`bad_auth` 不會區分是查無項目、金鑰錯或解密失敗；`forbidden` 不會區分是哪個原因。這是刻意的，避免被用來試探。

## 範例程式

以下用 Python 的 `cryptography` 與 `requests`。加密步驟與用量回報（附錄 G.4.2）輸出的格式相同。金鑰與網址從環境變數或秘密管理機制取得，不寫進原始碼。

共用函式：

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


def ext_post(path: str, session: dict, fields: dict, data: bytes | None = None, **kw):
    """session：登入時存下的 {"pitem": ..., "staffid": ...}，staffid 原樣帶回。"""
    headers = {
        "X-Pitem-Id": str(session["pitem"]),
        "X-Encrytext": encrypt_header({"staffid": session["staffid"], **fields}),
    }
    return requests.post(BASE_URL + path, headers=headers, data=data, timeout=60, **kw)
```

上傳、列出、下載、刪除：

```python
def upload(session, space, path, content: bytes, mode="overwrite"):
    r = ext_post(
        "/v1/ext/files/upload", session,
        {"space": space, "path": path, "mode": mode,
         "size": len(content), "sha256": hashlib.sha256(content).hexdigest()},
        data=content,  # requests 會自動帶 Content-Length
    )
    r.raise_for_status()
    return r.json()


def list_files(session, space, folder=""):
    r = ext_post("/v1/ext/files/list", session, {"space": space, "path": folder})
    r.raise_for_status()
    return r.json()


def download(session, space, path, file_id=None) -> bytes:
    fields = {"space": space, "path": path}
    if file_id is not None:
        fields["file_id"] = file_id
    r = ext_post("/v1/ext/files/download", session, fields)
    r.raise_for_status()
    return r.content


def delete(session, space, path, file_id=None):
    fields = {"space": space, "path": path}
    if file_id is not None:
        fields["file_id"] = file_id
    r = ext_post("/v1/ext/files/delete", session, fields)
    r.raise_for_status()
    return r.json()["deleted"]


# 用法
session = {"pitem": 10, "staffid": "<SSO 收到的 staffid>"}  # 實際從登入 session 讀取
info = upload(session, "personal", "報價/2026-12/a.xlsx", b"hello")
print(info["file_id"], info["version_count"])
print(list_files(session, "personal", "報價/")["items"])
print(download(session, "personal", "報價/2026-12/a.xlsx"))
print(delete(session, "personal", "報價/2026-12/a.xlsx"))
```

遇到 429 時讀 `Retry-After` 等待後重試（重試也要重新加密）。逾時或不確定上傳是否成功時，先用列出確認，再決定要不要重傳。

## 注意

- API 金鑰、`X-Encrytext` 與使用者的路徑、檔案內容不寫進 log。
- 這組 API 只存取你的項目自己存放的檔案；不能讀取平台上其他項目或平台自己的檔案。
- 平台的 log 只記項目、企業、動作與結果碼，不記路徑與金鑰。
