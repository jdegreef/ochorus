# Bot traffic: what it costs and how we keep it down

Written 2026-12-07. The site has two halves, and bots cost each one differently:

- **ochorus.com** (Render static site): every page, cover and share card a bot
  downloads is bandwidth Render bills ($0.15/GB past 25 GB on Pro; November's
  bill had $52.80 of bandwidth by the 20th, roughly 375 GB). Bots can't slow
  this half down, but they make it cost more.
- **api.ochorus.com** (one Standard instance: two workers of four threads each, 2 GB):
  a bot that runs JavaScript (Googlebot, Bingbot, the AI renderers) calls the API
  from every page it renders. This is the half that gets **slow** when bots are
  busy, and it is the one a burst can knock over (the 502s of 2026-11-29).

## What we know, and what we couldn't see

There were no request logs to read: gunicorn writes no access log, and Render's
dashboard shows totals, not who sent them. So the findings below come from the
code and from rendering live pages the way Googlebot does:

| Page Googlebot renders | API calls it made | Of those, useful to a crawler |
| --- | --- | --- |
| a chapter (`/books/a-hidden-fire/1/`) | 2 reads: the next chapter, the whole book | none |
| a Bible chapter (`/books/genesis/6/`) | the same 2 | none |
| a book page | 1 write: "sign-up prompt seen" | none |
| the home page | 4 reads + 1 write | the verse text only |

There are about 20,000 URLs in the sitemaps (each Bible language alone is
1,255), so a full crawl by one search engine used to mean tens of thousands of
API calls that served nobody, and wrote a fake "prompt seen" row per page.

The census added in this change (below) fills the gap from now on.

## The plan, ranked

**Done in code (this PR):**

1. **The reader stops calling the API for crawlers** (`frontend/src/lib/crawler.ts`).
   On a crawler's render it skips the next-chapter prefetch, the book fetch for
   progress figures (except on a book's last chapter, where that fetch draws the
   link on to the next book), and the sign-up prompt counter. Nothing indexable
   changes: the text, links and structured data are in the prerendered HTML. This is the
   biggest load cut, and it also stops bots inflating the prompt funnel.
2. **robots.txt turns away crawlers that send no readers** (`BLOCKED_AGENTS` in
   `frontend/src/lib/robots.ts`): SEO-tool bots (Ahrefs, Semrush, Majestic,
   DotBot, BLEXBot, DataForSeo…), a few dataset scrapers, and Bytespider
   (ByteDance's training crawler: blocked by founder decision, 2026-12-07).
   Every search engine and every other AI agent the founder welcomed
   (2026-11-16) stays in.
3. **A traffic census in the API logs** (`backend/common/traffic.py`). Every 200
   requests or 10 minutes the API logs one line counting callers by family
   (browser, googlebot, openai, seo-tool, script:python…) and the five busiest
   addresses. In Render → ochorus-api → Logs, search `traffic census`.
4. **A per-address cap on the API**, 600 requests a minute (`API_RATE_LIMIT`,
   0 turns it off). It follows `API_GUARD_MODE`: today ("report") it only logs
   `rate cap would refuse`; once the guard is enforced it answers 429. The web
   build (it sends its key), the health check, the search engines and the AI
   answer engines are never capped. Before enforcing, check that no "would
   refuse" line names a mobile carrier's address (many app readers can share
   one); raise the limit if one does.

**For James (these can't be done from code):**

5. **Read the census after a day.** Search the API logs for `traffic census`
   and `rate cap would refuse`, and paste a few lines into a thread. That tells
   us whether anything beyond the above is worth blocking.
6. **Switch the API guard to enforce** (docs/api-access.md): set the key on both
   services, deploy, check the logs, set `API_GUARD_MODE=enforce`. That turns
   away scripts calling the API directly AND switches the cap on.
7. **Move ochorus.com onto a free Cloudflare zone** (docs/seo-edge-rules.md §0).
   This is the one that unlocks the rest: Cloudflare's bot analytics (who is
   really crawling the static site, which the API census can't see), a cache
   rule for covers and share cards (docs/static-edge-cache.md, the bandwidth
   cut), and a WAF rule for the bots that ignore robots.txt. When it's on:
   - Security → Bots: turn on **Bot Fight Mode**, but leave **"Block AI
     bots"** OFF (the founder welcomed them), and don't challenge verified bots.
   - Security → WAF → custom rule: `http.user_agent contains "Bytespider" or
     http.user_agent contains "AhrefsBot" or http.user_agent contains
     "SemrushBot" or http.user_agent contains "MJ12bot"` → Block. Add any name the census or
     Cloudflare's analytics shows hammering the site.
8. **Put api.ochorus.com behind the same zone** (docs/egress-cloudflare.md):
   the cache rule makes the bot reads that remain edge hits, and the rate-limit
   rule is checked against the real client address before Render sees it.
   Remember the build carve-out in that doc, or deploys fail. (Done by
   2026-12-22. `NUM_PROXIES` stays 1: the API now reads the caller from
   `CF-Connecting-IP` when the hop is a Cloudflare edge — see below.)
9. **Check Google's crawl stats** (Search Console → Settings → Crawl stats):
   if "Image" is a large share, covers are the bandwidth, and step 7's cache
   rule is the fix, not blocking Googlebot-Image (cover thumbnails in image
   search bring readers).

**Not recommended:** blocking or slowing Googlebot, Bingbot, Yandex, Baidu,
Naver or the AI answer engines; the SEO and AEO work depends on them. A
`Crawl-delay` is ignored by Google and only slows Bing's pickup of new pages.

## Googlebot's own lane, and a robots.txt that never fails (2026-12-22)

Google recovery is the top priority, so Google's crawler gets first claim on
the site's capacity. What was wrong when this was written:

- **The API couldn't tell callers apart.** api.ochorus.com went behind
  Cloudflare, so the address the API saw was a Cloudflare edge: the census's
  "top addresses" were 172.68.x / 104.22.x edges, and the per-address cap and
  every DRF throttle (search, chapter batches…) counted all the readers near
  one edge as ONE caller. Enforcing the guard would have 429'd real readers.
- **"Googlebot" was taken on its word.** Any scraper writing that User-Agent
  was uncapped.
- **Nothing reserved capacity.** The API is one worker with four threads; four
  slow scraper requests in flight made Googlebot's render wait behind them.
- **robots.txt could fail with its host.** Its Cache-Control carried
  `s-maxage`, and on Cloudflare `s-maxage` turns `stale-if-error` and
  `stale-while-revalidate` off, so an origin 5xx went straight to Google. While
  robots.txt answers 5xx (or 429) Google stops crawling the whole host for 12
  hours, then falls back to its last good copy for up to 30 days. The API
  restarts on every deploy (502s for about a minute).

**Done in code:**

1. **The real caller's address** (`common/traffic.client_address`): when the
   hop in front of Render is in Cloudflare's published ranges, the caller is
   `CF-Connecting-IP` (Cloudflare overwrites any value a client sends). DRF's
   throttles use the same address (`common/throttling.py`).
2. **Verified Googlebot and Bingbot** (`common/crawlers.py`): a Google or Bing
   User-Agent counts only from that engine's published address ranges. The
   ranges ship as `common/crawler_ranges.json` and the API refreshes them from
   Google and Bing once a day. A fake one is `googlebot:unverified` in the
   census, and capped like any other caller.
3. **The crawler lane** (`CRAWLER_LANE_BULK_SLOTS`, default 2): at most two of
   the four threads can be running requests from bulk clients (scripts,
   unknown or unverified bots, missing User-Agent). A third gets an immediate
   503 with `Retry-After: 10` instead of a thread. Browsers, verified
   Google/Bing, the welcomed search and AI engines, the build (its key, or
   until the key is set its prerender Origin), the uptime probe and the health
   check never wait. Logged as `crawler lane shed`. 0 turns it off. A scraper
   that dresses as a browser or as a search engine we don't verify yet gets
   past it; that is the edge's job (step A–D below).
4. **robots.txt that never fails:** both hosts' robots.txt now say
   `stale-if-error=2592000` (30 days) with no `s-maxage`, so Cloudflare answers
   with its last good copy while the origin errors. A build test reads the
   shipped file the way Google does (`routes/robots.txt/robots.test.ts`):
   Googlebot must reach every content page and the file must stay small. The
   uptime check now fetches both robots.txt files every 15 minutes and opens an
   issue if either fails.

**For James, in Cloudflare (about 10 minutes, both hosts are in the ochorus.com zone):**

A. **Let verified crawlers past every rule.** Security → WAF → Custom rules →
   Create, name it "Verified crawlers first", expression `(cf.client.bot)`,
   action **Skip**: tick all remaining custom rules and rate limiting rules
   (and Super Bot Fight Mode / managed rules where your plan shows them).
   Drag it to the TOP of the list. Googlebot then can't be challenged or
   rate-limited by any rule we add later.
B. **Cache robots.txt so the stale copy exists.** Caching → Cache Rules →
   Create, expression `(http.request.uri.path eq "/robots.txt")`, Cache
   eligibility **Eligible for cache**, Edge TTL **Use cache-control header if
   present**, Browser TTL **Respect origin**. Also turn on Caching →
   Configuration → **Serve stale content while revalidating**.
C. **Turn Always Online OFF** (Caching → Configuration). When it is on,
   Cloudflare ignores `stale-if-error`, which is what keeps robots.txt up.
D. Optional, after a week of A: a Block rule for fakes,
   `(http.user_agent contains "Googlebot" and not cf.client.bot)`. The API
   already treats them as ordinary bots, so this only saves bandwidth; check
   Security → Events first that real Googlebot shows as a verified bot.
E. **Check it worked** in Search Console → Settings → Crawl stats → Host
   status: robots.txt fetch and server connectivity both green, and in Render's
   API logs the `traffic census` lines should now show real addresses and
   `googlebot=` (verified) rather than `googlebot:unverified=`.
