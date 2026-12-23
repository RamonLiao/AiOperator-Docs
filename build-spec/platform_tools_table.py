#!/usr/bin/env python3
"""由 platform-tools.json（平台匯出的複本）產生〈平台工具〉一節的三張表，寫回入門/平台介面.md 的標記之間。

用法：python3 build-spec/platform_tools_table.py
換版：覆蓋 platform-tools.json、重跑本腳本。新工具或新錯誤碼沒有在下面補說明時，本腳本直接失敗。
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(HERE, "platform-tools.json")
MD_PATH = os.path.join(os.path.dirname(HERE), "入門", "平台介面.md")

# 文件上的版號。平台匯出的 since 與文件版號不同時只改這裡；JSON 改成相同版號後這一條自然沒有作用。
SINCE = {"v3.9.0": "v3.10.0"}

# 每個工具回應 data 的欄位（platform-tools.json 沒有這一項）
DATA = {
    "aip_card_list": "`title`、`headers`（欄位名稱）、`rows`（各欄位；只有查自己的才另有 `_row`；看全公司時多一欄 `業務`）、`owner`、`editable`、`can_view_all`、`storage`",
    "aip_card_owners": "`owners`：`[{\"owner\", \"label\", \"me\"}]`",
    "aip_card_read_photos": "`cards`：每張照片一筆，欄位名稱 → 值；某張讀不出來時，那一筆只有 `備註` 寫原因",
    "aip_card_append": "`added`（存了幾筆）、`rows`（只有新增的列）",
    "aip_card_update_row": "`rows`（只有改完的那一列）",
    "aip_card_export_sheet": "`sheet_url`、`count`、`notice`",
    "aip_followup_settings": "`schedules`、`saved`、`sent`（最近寄出）、`book`",
    "aip_followup_save": "`schedules`",
    "aip_followup_recipients": "`recipients`、`detail`",
    "aip_followup_send_now": "`sent`（寄出幾封）、`remaining`、`failed`、`unknown`、`detail`",
}

GATE = "回應的 `message` 照實告訴使用者與模型；對話照常，只是這次用不了。不要自動重試"
FIX = "修正你的程式"
LATER = "稍後再試，不要自動連續重送"
RELINK = "請使用者依 `message` 到平台處理連線後，重新操作"
TOOL = "照實告訴使用者 `message`，請他重新操作；不要自動重做"

# 文件先寫、platform-tools.json 還沒匯出的錯誤碼 → 平台訊息。JSON 有了之後以 JSON 為準，這裡可以刪
PENDING_ERRORS = {"content_too_large": "內容太多"}
# 回應不附 message 的錯誤碼（表內的「意思」仍寫出來）
NO_MESSAGE = ("forbidden_source", "invalid_token")

# 錯誤碼 → (出現在哪裡, 你該怎麼做)。出現在哪裡：HTTP 狀態＝body 是 {"error","message"}；「結果」＝200 且 ok 為 false
HOW = {
    "access_unavailable": ("結果", LATER),
    "bad_image": ("結果", "請使用者換一張照片"),
    "body_timeout": ("408", "帶檔案的呼叫 30 秒內沒傳完；縮小照片後重送"),
    "body_too_large": ("413", "一次呼叫合計上限 64MB；分批送"),
    "busy": ("429", "開單時：稍後再試。帶 `confirm_id` 時：每 3 秒用同一個編號重查"),
    "call_limit": ("429", "一次請求叫得太多次；減少迴圈輪數"),
    "charge_confirm_required": ("結果", TOOL),
    "charge_unavailable": ("結果", LATER),
    "confirm_expired": ("410", "用固定文字請使用者先查看有沒有完成，再決定要不要重做"),
    "connection_contact": ("結果", RELINK),
    "connection_relink": ("結果", RELINK),
    "connection_retry": ("結果", LATER),
    "connection_unavailable": ("結果", LATER),
    "content_too_large": ("結果", "沒有開單。寄信時請使用者縮短內文或減少欄位；其他工具請分批（例如分幾次存）"),
    "content_changed": ("409", "沒有執行。請使用者重新操作（重新開單）"),
    "declined": ("409", "沒有執行。告訴模型使用者取消了，不要再叫一次"),
    "decode_blocked": ("結果", "停止重送，請使用者稍後再試"),
    "decode_busy": ("結果", LATER),
    "files_changed": ("409", "沒有執行。用同一個 `confirm_id` 帶開單時的同一批檔案重送"),
    "forbidden": ("結果", TOOL),
    "forbidden_request": ("結果", TOOL),
    "forbidden_source": ("403", "只能從項目的後端容器呼叫，不能從頁面或其他主機"),
    "google_auth_required": ("結果", RELINK),
    "in_progress": ("409", "每 3 秒用同一個 `confirm_id` 重查；不要重新開單"),
    "insufficient_points": ("結果", "開單前（不跳框）或確認後執行時回，都沒有執行。請使用者儲值後重新操作"),
    "invalid_args": ("結果", "把 `message` 交給模型修正參數。`message` 可能含英文技術訊息，給使用者只寫「參數不正確」"),
    "invalid_body": ("422", FIX + "：body 只能帶 `name`、`args`，或單獨的 `confirm_id`"),
    "invalid_token": ("401", "帶這次請求收到的 `X-Aip-Callback-Token`，不能跨請求保存"),
    "item_not_enabled": ("403", GATE + "。確認之後公司被取消開通時回這個；沒開通時直接呼叫回的是 `unknown_tool`"),
    "length_required": ("411", FIX + "：要帶 `Content-Length`"),
    "not_confirmed": ("409", "沒有執行。告訴模型使用者還沒確認，不要自動重叫"),
    "not_found": ("結果", "把 `message` 交給模型；重新查一次資料"),
    "nothing_to_do": ("結果", "照實告訴使用者，沒有東西要做"),
    "paid_in_flight": ("結果", "同一人同時只能跑一個會扣點的工具；依序呼叫"),
    "payload_too_large": ("結果", "分批送"),
    "pitem_unavailable": ("結果", LATER),
    "pricing_missing": ("結果", LATER),
    "request_closed": ("410", "使用者這次請求已經結束；下一次請求再呼叫"),
    "result_too_large": ("結果", "`ok` 是 `true` 但沒有 `data`：動作有執行。照 `summary` 告訴使用者，內容請到原本的地方查看，不要重做"),
    "result_unknown": ("結果", "不能說沒有執行，不能自動重做；請使用者自己查看"),
    "result_unreadable": ("結果", "同 `result_too_large`：結果沒有保留，請使用者到原本的地方查看，不要重做"),
    "review_not_supported": ("403", "審核身分（我方審核人員審核項目時用的身分）不執行平台工具，清單是空的；讓對話在沒有工具時照常"),
    "scope_not_allowed": ("403", "只有公司管理員能讀別人的資料；不要帶 `owner`"),
    "send_log_unavailable": ("結果", LATER),
    "timeout": ("結果", "只有讀取類會回：讀取逾時，可稍後再試"),
    "too_many_confirms": ("429", "不跳框；請使用者稍後再試"),
    "too_many_requests": ("結果", LATER),
    "too_many_rows": ("結果", "請使用者分批（一次最多 200 筆）"),
    "tool_failed": ("結果", TOOL),
    "tool_not_allowed_here": ("403", FIX + "：要確認的工具只能在 `POST`、`kind: write` 的端點呼叫"),
    "tools_disabled": ("403", GATE),
    "tools_not_declared": ("403", "在 `manifest.yaml` 宣告 `platform_tools`，出新版並通過審核"),
    "unavailable": ("503", "開單時：稍後再試。帶 `confirm_id` 時：每 3 秒用同一個編號重查"),
    "unknown_tool": ("404", "清單裡沒有這個工具（沒宣告、公司沒開通）：先看 `GET /v1/tools`"),
    "uploads_busy": ("結果", LATER),
}


def load():
    with open(JSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def since(tool):
    return SINCE.get(tool["since"], tool["since"])


def _cell(text):
    return text.replace("|", "\\|")


def _one_line(text):
    return _cell("".join(text.split("\n")))


def _type(schema):
    kind = schema.get("type")
    if kind == "array":
        return "清單，每項" + _type(schema["items"])
    if kind == "object":
        props = schema.get("properties")
        if not props:
            return "物件（欄位名稱 → 文字）"
        return "物件 { " + "、".join(_field(k, v, schema.get("required", [])) for k, v in props.items()) + " }"
    return {"string": "文字", "integer": "整數", "boolean": "布林"}[kind]


def _field(name, schema, required):
    return f"`{name}`（{'必填' if name in required else '選填'}）：{_type(schema)}"


def _params(schema):
    props = schema.get("properties", {})
    return "；".join(_field(k, v, schema.get("required", [])) for k, v in props.items()) or "`{}`"


def _table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def render(data):
    names = [t["name"] for item in data["items"].values() for t in item["tools"]]
    listed = {e["code"]: e["message"] for e in data["errors"]}
    listed = dict(sorted({**PENDING_ERRORS, **listed}.items()))
    codes = list(listed)
    for label, have, want in (("工具", DATA, names), ("錯誤碼", HOW, codes)):
        if set(have) != set(want):
            raise ValueError(f"{label}的說明對不上：缺 {sorted(set(want) - set(have))}、多 {sorted(set(have) - set(want))}")
    tools, params = [], []
    for code, item in data["items"].items():
        for t in item["tools"]:
            tools.append([f"`{t['name']}`", t["title"], _one_line(t["description"]),
                          "要" if t["confirm"] else "不用", "會" if t["paid"] else "不會", since(t)])
            how = "multipart（附檔案）" if t["input"] == "files" else "JSON"
            params.append([f"`{t['name']}`", f"`{code}`", _cell(_params(t["parameters"])), how, DATA[t["name"]]])
    errors = []
    for code, message in listed.items():
        where, action = HOW[code]
        if code in NO_MESSAGE:
            action += "（回應不附 `message`）"
        errors.append([f"`{code}`", "`ok: false`" if where == "結果" else where, _cell(message), action])
    return {
        "tools": _table(["工具名稱", "中文名", "做什麼", "要不要確認", "會不會扣點", "從哪一版起提供"], tools),
        "params": _table(["工具名稱", "宣告代號", "`args`", "送法", "成功時的 `data`"], params),
        "errors": _table(["`error`", "在哪裡", "意思", "你該怎麼做"], errors),
    }


def _marker(key):
    return re.compile(rf"(<!-- platform-tools:{key} -->\n\n)(.*?)(\n<!-- /platform-tools:{key} -->)", flags=re.S)


def current(md, key):
    return _marker(key).search(md).group(2)


def main():
    with open(MD_PATH, encoding="utf-8") as f:
        md = f.read()
    for key, block in render(load()).items():
        md, n = _marker(key).subn(lambda m: m.group(1) + block + m.group(3), md)
        if n != 1:
            raise SystemExit(f"{MD_PATH} 找不到 platform-tools:{key} 的標記")
    with open(MD_PATH, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"已更新 {MD_PATH}")


if __name__ == "__main__":
    main()
