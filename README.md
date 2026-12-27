# Codal MCP | کدال

Read Persian disclosures, monthly reports, financial statements and meeting decisions through five read-only MCP tools. This fork of [Sepehr Radmard's codal-mcp v0.2.6](https://github.com/sepehr071/codal-mcp/tree/v0.2.6) follows report redirects and validates extracted content before caching it.

## Run this fork

Install [uv](https://docs.astral.sh/uv/) and use a direct Iranian connection. From a terminal run

```sh
git clone https://github.com/Morteza561/codal-mcp.git
cd codal-mcp
uv sync --locked
uv run --locked codal-mcp
```

For a local stdio client, replace the path below with the checkout directory.

```json
{
  "mcpServers": {
    "codal": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/codal-mcp", "run", "--locked", "codal-mcp"],
      "env": {"CODAL_MCP_SLOW_LETTERS": "1"}
    }
  }
}
```

The optional slow mode allows 90 seconds for page reads and 180 seconds for a letter call. Set the client timeout above 180 seconds when using it. Without this setting the server keeps the 15-second tool deadline. Running plain `uvx codal-mcp` installs the upstream PyPI release.

## Serve HTTP with a shared cache

Set `CODAL_MCP_HTTP_HOST` to the public hostname without the scheme or path, then run `codal-mcp` directly. This enables the SDK's Streamable HTTP endpoint at `/mcp` on port 8000, listening on all container interfaces. Keep it behind a reverse proxy that preserves the Host header. Restrict access at the proxy. The service has no built-in authentication.

Use one persistent process. Separate HTTP clients share its bounded in-memory cache, request limiter and CAPTCHA cooldown. Simultaneous identical requests wait for the first successful result. Restarting clears the cache. Leave the host variable unset for stdio.

## Portainer deployment

Use a Git stack with this repository, reference `refs/heads/main`, and `docker-compose.yml`. Set `CODAL_HOST` to the public hostname. The external network `nginx_default` must exist. The defaults are `CODAL_CONTAINER=codal-mcp` and `CODAL_PORT=18080` on loopback. Use distinct values for a staging instance.

After reviewing changes, use **Pull and redeploy**. Compose rebuilds from the checked-out source and locked dependencies. Verify the reported MCP version, the health check and an actual report. For rollback, select the last verified Git tag or revert the change in Git and redeploy. Keep any older external Compose job disabled. Nginx configurations with a static upstream hostname may need a reload if the container IP changes.

### Metrics

Filter the container logs for `codal_metrics`. Each tool invocation emits a JSON record. `response_ms` measures server execution including queue time, upstream retries and result formatting. Client and proxy latency are outside this measurement. `success` indicates completion. Cache hits, misses and `codal_requests` are cumulative per process and reset on restart. The hit percentage counts individual fetches, including lookups and attachments. It is null before the first lookup. Each actual HTTP attempt counts separately, including redirects and retries. The metrics contain no tool arguments or report data.

## Check a report

Call `cd_letter` with `{"tracing_no":1645701}`. The captured monthly report for فولاد contained five tables and 72 rows. Look for سنگ آهن in خرید مواد اولیه. For audited statements, inspect `sheets` before selecting the income statement. The first page may be the auditor's opinion.

The server follows up to three HTTPS redirects within the report directory on www.codal.ir. Each hop uses the same rate limiter. An empty or invalid report raises a tool error. A known Codal server-error page can be retried once even when its HTTP status is 200.

## راهنمای فارسی

برای خواندن گزارش، شماره پیگیری را به `cd_letter` بدهید. اگر صفحه نخست حاوی نظر حسابرس است، شناسه صورت سود و زیان را از `sheets` انتخاب کنید و همان شماره پیگیری را همراه با `sheet` بفرستید. در صورت مشاهده `truncated` برای بررسی کل گزارش به فایل اصلی مراجعه کنید.

## Tools

Pass the trading symbol in Persian (`فولاد`, `خودرو`). Dates are Jalali `YYYY/MM/DD`; Persian digits are accepted.

| Tool | What it does |
|---|---|
| `cd_search_letters` | Search codal.ir disclosures (letters) of Iranian listed companies, newest first, 20 per page |
| `cd_letter` | Read one codal.ir letter: its text or tables, plus links to its page, PDF, Excel and attachments |
| `cd_company` | Find companies and funds on codal.ir by symbol or name, with their market, industry and type |
| `cd_letter_types` | List codal.ir letter groups, or the letter types of one group with the ids `cd_search_letters` takes |
| `cd_financial_years` | List the fiscal year-end dates codal.ir knows for one company, newest first (Jalali) |

All 5 tools are annotated `readOnlyHint: true`.

## Good to know

- **Rate limit.** codal.ir answers HTTP 429 and shows a captcha after a burst of requests, then blocks the IP for up to an hour. The server sends one request at a time, at least 2 seconds apart, keeps the company list and letter types for 12 hours, letters for an hour and searches for 2 minutes, and never retries a 429. A 429 or captcha pauses queued and new upstream requests for at least 60 seconds, or longer if Codal sends a `Retry-After` header. The server reports the wait time and can still serve cached answers.
- **Iranian connection.** The server connects directly to codal.ir and ignores proxy settings. Run it on a machine with direct internet access from Iran.
- **Units.** Statement and report amounts are as published, usually million Rial; `unit_note` quotes the page. EPS is in Rial. Divide Rial by 10 for Toman.
- **Tables are text.** Each table row is one line with cells separated by ` | `. Numbers have no thousands separators, and negatives are `-N` where the site shows `(N)`. Income statements have two «درصد تغيير» columns: change against the same period last year and against the last full year.
- **One sheet at a time.** Financial statements are split into sheets; `cd_letter` returns the list of `sheets` and takes `sheet` to read another one (for example `0` for the balance sheet).
- **Attachments are listed, not read.** Explanation letters often carry their content in an attached image or PDF. `cd_letter` returns the links.
- **Long letters** are cut at 16,000 characters (`truncated`); the PDF link has the whole letter.
- **Search tips.** `period_months=12` finds annual reports, `6` half-year and `3` quarterly; `title` matches words in the letter title. `cd_letter_types` lists letter type ids (6 financial statements, 58 monthly activity report, 20 annual general meeting decisions).
- **Persian text.** Letter text is returned as the company wrote it, including Arabic ي/ك. Digits are converted to ASCII.
- **What it does not do:** no share prices (see tsetmc-mcp), no XBRL parsing, no reading of attached files, no login and no captcha solving.

## Development

Run `uv run pytest -q`, `uv run ruff check .` and `uv run ruff format --check .`. The default tests use recorded responses. Use `uv run pytest -m live` only with direct Codal access and observe cooldowns.

## Disclaimer

Unofficial and not affiliated with or endorsed by Codal or the Securities and Exchange Organization of Iran (SEO).
It is read-only and uses the search API and pages of the codal.ir website, which can change without
notice. Data is informational. Nothing here is financial advice.

## Author

<a href="https://www.linkedin.com/in/sepehr-radmard"><img src="https://raw.githubusercontent.com/sepehr071/iran-mcp/main/assets/author-banner.png" alt="Sepehr Radmard: open-source MCP servers for the Iranian web. LinkedIn: linkedin.com/in/sepehr-radmard" width="100%"></a>

Original project by **Sepehr Radmard** (سپهر رادمرد). Connect on [LinkedIn](https://www.linkedin.com/in/sepehr-radmard) or follow [@sepehr071 on GitHub](https://github.com/sepehr071) for more MCP servers for Iranian websites, all listed in [iran-mcp](https://github.com/sepehr071/iran-mcp). If this saves you time, a star on the repo helps other people find it.

## مجوز استفاده (License)

<a href="https://www.linkedin.com/in/sepehr-radmard"><img src="https://raw.githubusercontent.com/sepehr071/iran-mcp/main/assets/license-banner.png" alt="استفادهٔ شخصی و غیرتجاری رایگان است؛ برای استفادهٔ تجاری با سپهر رادمرد تماس بگیرید. Free for personal and non-commercial use; commercial use needs a license." width="100%"></a>

**استفادهٔ شخصی و غیرتجاری رایگان است.** استفاده در شرکت، محصول پولی یا پروژهٔ مشتری به مجوز تجاری نیاز دارد؛ از راه [لینکدین](https://www.linkedin.com/in/sepehr-radmard) یا [گیت&zwnj;هاب](https://github.com/sepehr071) با سپهر رادمرد تماس بگیرید. متن کامل: [PolyForm Noncommercial 1.0.0](https://github.com/sepehr071/codal-mcp/blob/main/LICENSE). نسخه&zwnj;های پیش از 0.2.2 با مجوز MIT منتشر شده&zwnj;اند و همان مجوز را دارند.

Free for personal and non-commercial use under the [PolyForm Noncommercial License 1.0.0](https://github.com/sepehr071/codal-mcp/blob/main/LICENSE). Using it in a company, a paid product or a client project needs a commercial license: contact Sepehr Radmard on [LinkedIn](https://www.linkedin.com/in/sepehr-radmard) or [GitHub](https://github.com/sepehr071). Versions before 0.2.2 were released under MIT and stay under it.
