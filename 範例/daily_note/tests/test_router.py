import asyncio

import httpx
from starlette.requests import Request

from backend import kv as kv_mod
from backend.kv import KV, KVError

H = {
    "X-Aip-Mid": "1001",
    "X-Aip-Staffid": "7",
    "X-Aip-Request-Id": "r1",
    "X-Aip-Callback-Token": "tok-1",
}


def _save(client, day="2026-12-06", text="今天完成報價單"):
    return client.put("/note", json={"day": day, "text": text}, headers=H)


def test_save_then_list(client):
    # 為什麼重要：存下去的日期要能被列出來，前端靠它知道哪天有記事
    assert _save(client).json() == {"ok": True}
    r = client.get("/notes", headers=H)
    assert r.status_code == 200
    assert r.json() == {"days": ["2026-12-06"]}


def test_save_bad_day(client):
    r = _save(client, day="12/06")
    assert r.status_code == 400
    assert any("一" <= ch <= "鿿" for ch in r.json()["detail"])


def test_save_too_large(client, fake_kv):
    fake_kv.fail_put_code = "value_too_large"
    r = _save(client)
    assert r.status_code == 413
    assert "太長" in r.json()["detail"]


def test_list_kv_error(client, fake_kv):
    # 為什麼重要：token 過期時要回對應的 4xx 與中文原因，不能讓前端看到 500 或英文錯誤碼
    fake_kv.fail_keys_code = "invalid_token"
    r = client.get("/notes", headers=H)
    assert 400 <= r.status_code < 500
    assert any("一" <= ch <= "鿿" for ch in r.json()["detail"])
    assert "invalid_token" not in r.text


def test_summary_ok(client):
    _save(client)
    r = client.post("/summary", json={"day": "2026-12-06"}, headers=H)
    assert r.status_code == 200
    assert r.json() == {"summary": "固定摘要"}


def test_summary_missing_note(client, llm):
    # 為什麼重要：沒有內容就不該呼叫 LLM（會產生費用，也不該回成功而被扣點）
    r = client.post("/summary", json={"day": "2026-12-06"}, headers=H)
    assert r.status_code == 404
    assert any("一" <= ch <= "鿿" for ch in r.json()["detail"])
    assert llm.calls == []


def test_summary_llm_fail(client, llm):
    # 為什麼重要：非 2xx 不扣點；且例外文字（可能含金鑰或內部網址）不能外洩
    _save(client)
    llm.error = RuntimeError("secret-internal-detail")
    r = client.post("/summary", json={"day": "2026-12-06"}, headers=H)
    assert r.status_code == 502
    assert "secret-internal-detail" not in r.text


def _request(token="tok-1"):
    headers = [(b"x-aip-callback-token", token.encode())] if token else []
    return Request({"type": "http", "headers": headers})


def _patch_transport(monkeypatch, handler):
    real = httpx.AsyncClient
    monkeypatch.setattr(
        kv_mod.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(handler), **kw),
    )


def test_kv_uses_request_token(monkeypatch):
    # 為什麼重要：資料範圍只看這次請求的 token，不能用容器自己的身分
    monkeypatch.setenv("AIP_CALLBACK_URL", "http://callback.test/cb")
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(204)

    _patch_transport(monkeypatch, handler)
    asyncio.run(KV(_request()).put("note:2026-12-06", "內容"))
    assert seen[0].headers["X-Aip-Callback-Token"] == "tok-1"
    assert str(seen[0].url).startswith("http://callback.test/cb/kv/")


def test_kv_get_404_is_none(monkeypatch):
    monkeypatch.setenv("AIP_CALLBACK_URL", "http://callback.test/cb")
    _patch_transport(monkeypatch, lambda r: httpx.Response(404, json={"error": "not_found"}))
    assert asyncio.run(KV(_request()).get("note:2026-12-06")) is None
