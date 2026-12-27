import httpx
import pytest
from conftest import fixture, page

from codal_mcp import http

pytestmark = pytest.mark.anyio
decision = "/Reports/Decision.aspx"
monthly = "/Reports/MonthlyActivity.aspx"
search = "/api/search/v2/q"


async def test_redirect_cache_and_query(client, api):
    api[search] = fixture("search_tracing_1612323.json")
    api[search]["Letters"][0]["HasAttachment"] = False
    api[decision] = lambda r: httpx.Response(302, headers={"Location": "MonthlyActivity.aspx?LetterSerial=x%2By%3D"})
    api[monthly] = page("decision_1612323.html")
    for _ in range(2):
        result = await client.call_tool("cd_letter", {"tracing_no": 1612323})
        assert not result.is_error
        assert any("2509422184" in row for row in result.structured_content["tables"][0]["rows"])
    assert [r.url.path for r in api.calls] == [search, decision, monthly]
    assert dict(api.calls[-1].url.params) == {"LetterSerial": "x+y="}


@pytest.mark.parametrize(
    "location",
    [
        "https://www.codal.ir.example.org/Reports/x",
        "//search.codal.ir/Reports/x",
        "http://www.codal.ir/Reports/x",
        "https://user@www.codal.ir/Reports/x",
        "https://www.codal.ir:8443/Reports/x",
        decision,
        "/login",
        "",
    ],
)
async def test_refused_redirects(api, location):
    api[decision] = lambda r: httpx.Response(302, headers={"Location": location})
    with pytest.raises(http.ApiError):
        await http.fetch(http.WWW + decision, text=True)
    assert len(api.calls) == 1 and not http._cache


async def test_hop_limit(api):
    api[decision] = lambda r: httpx.Response(307, headers={"Location": f"?n={len(api.calls)}"})
    with pytest.raises(http.ApiError):
        await http.fetch(http.WWW + decision, text=True)
    assert len(api.calls) == 4 and not http._cache


@pytest.mark.parametrize(
    "status,html",
    [
        (200, "<html>Object moved to here.</html>"),
        (200, "<html>Server Error</html>"),
        (200, "<html>lblCompany"),
        (200, "<html>lblCompany var datasource = {</html>"),
        (206, "<html>lblCompany</html>"),
        (304, ""),
        (500, "<html>Error</html>"),
    ],
)
async def test_bad_pages_not_cached(client, api, status, html):
    api[search] = fixture("search_tracing_1612323.json")
    api[search]["Letters"][0]["HasAttachment"] = False
    api[decision] = lambda r: httpx.Response(status, text=html)
    assert (await client.call_tool("cd_letter", {"tracing_no": 1612323})).is_error
    api[decision] = page("decision_1612323.html")
    assert not (await client.call_tool("cd_letter", {"tracing_no": 1612323})).is_error


async def test_http_200_server_error_retries_destination_only(client, api):
    api[search] = fixture("search_tracing_1612323.json")
    api[search]["Letters"][0]["HasAttachment"] = False
    api[decision] = lambda r: httpx.Response(302, headers={"Location": monthly})
    responses = iter(
        [
            httpx.Response(200, text="<html>عملیات با اشکال مواجه گردید</html>"),
            page("decision_1612323.html")(None),
        ]
    )
    api[monthly] = lambda r: next(responses)
    result = await client.call_tool("cd_letter", {"tracing_no": 1612323})
    assert result.structured_content["tables"][0]["rows"]
    assert [r.url.path for r in api.calls] == [search, decision, monthly, monthly]


async def test_redirect_captcha_stops_requests(api):
    api[decision] = lambda r: httpx.Response(302, headers={"Location": monthly})
    api[monthly] = page("decision_captcha_wall.html")
    for _ in range(2):
        with pytest.raises(http.ApiError) as error:
            await http.fetch(http.WWW + decision, text=True)
        assert error.value.status == 429
    assert len(api.calls) == 2 and not http._cache


async def test_bad_search_not_cached(client, api):
    api[search] = {"IsAttacker": True, "Letters": []}
    assert (await client.call_tool("cd_letter", {"tracing_no": 1612323})).is_error
    assert not http._cache
