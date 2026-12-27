import asyncio
import json

import httpx
import pytest

from codal_mcp import http, server


@pytest.mark.anyio
async def test_http_clients_share_cache_and_concurrent_misses(monkeypatch, caplog):
    caplog.set_level("INFO", logger="codal_mcp.server")
    settings = {}
    monkeypatch.setenv("CODAL_MCP_HTTP_HOST", "reports.example")
    monkeypatch.setattr(server.mcp, "run", lambda transport, **kwargs: settings.update(kwargs))
    server.main()
    app = server.mcp.streamable_http_app(
        stateless_http=settings["stateless_http"], transport_security=settings["transport_security"]
    )
    calls = []

    async def upstream(request):
        calls.append(request)
        await asyncio.sleep(0.02)
        return httpx.Response(200, json=["1403/12/30"])

    http.set_transport(httpx.MockTransport(upstream))

    async def call():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app)) as client:
            response = await client.post(
                "https://reports.example/mcp",
                headers={"Accept": "application/json, text/event-stream"},
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "cd_financial_years", "arguments": {"symbol": "فولاد"}},
                },
            )
            response.raise_for_status()
            data = next(line[6:] for line in response.text.splitlines() if line.startswith("data: "))
            result = json.loads(data)["result"]
            assert not result["isError"]
            assert json.loads(result["content"][0]["text"])["year_ends"] == ["1403/12/30"]

    async with app.router.lifespan_context(app):
        await asyncio.gather(call(), call(), call())
        await call()
        assert len(calls) == 1
        assert not http._fills

    logs = [
        json.loads(r.message.removeprefix("codal_metrics "))
        for r in caplog.records
        if r.message.startswith("codal_metrics ")
    ]
    assert len(logs) == 4
    assert logs[-1]["cache_hit_pct"] == 75
    assert logs[-1]["codal_requests"] == 1
    assert all(row["success"] and row["response_ms"] >= 0 for row in logs)
    assert "فولاد" not in str(logs)
