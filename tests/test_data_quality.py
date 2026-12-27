import json

import pytest

from codal_mcp import codal

pytestmark = pytest.mark.anyio


def test_numeric_zero_and_row_limit(monkeypatch):
    cells = [{"rowSequence": i, "value": v} for i, v in enumerate([0, "۱۲۳", "456"])]
    data = {"sheets": [{"tables": [{"cells": cells}]}]}
    html = "var datasource = " + json.dumps(data)
    monkeypatch.setattr(codal, "MAX_TEXT", 6)
    report = codal._report(html)
    assert report["tables"][0]["rows"] == ["0", "123"]
    assert report["truncated"]


@pytest.mark.parametrize("dates", [{"to_date": "۱۴۰۵/۰۷/۳۱"}, {"from_date": "1405-8-1", "to_date": "1405-07-30"}])
async def test_bad_date_range(client, api, dates):
    assert (await client.call_tool("cd_search_letters", dates)).is_error
    assert not api.calls


async def test_invalid_fiscal_years_not_cached(client, api):
    path = "/api/search/v1/financialYears"
    api[path] = [None]
    assert (await client.call_tool("cd_financial_years", {"symbol": "فولاد"})).is_error
    api[path] = ["۱۴۰۳/۱۲/۳۰"]
    r = await client.call_tool("cd_financial_years", {"symbol": "فولاد"})
    assert r.structured_content["year_ends"] == ["1403/12/30"]
