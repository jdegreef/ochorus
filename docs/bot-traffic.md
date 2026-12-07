# Bot traffic: what it costs and how we keep it down

Written 2026-12-07. The site has two halves, and bots cost each one differently:

- **ochorus.com** (Render static site): every page, cover and share card a bot
  downloads is bandwidth Render bills ($0.15/GB past 25 GB on Pro; November's
  bill had $52.80 of bandwidth by the 20th, roughly 375 GB). Bots can't slow
  this half down, but they make it cost more.
- **api.ochorus.com** (one Starter instance: one worker, four threads, 512 MB):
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
   DotBot, BLEXBot, DataForSeo…) and a few dataset scrapers. Every search
   engine and every AI agent the founder welcomed (2026-11-16) stays in.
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
   - **Your call: Bytespider** (ByteDance's training crawler). It is allowed
     today under the 2026-11-16 decision to welcome training crawlers, but it
     is known for heavy volume. If the census or Cloudflare shows it high, add
     it to `BLOCKED_AGENTS` in `frontend/src/lib/robots.ts` (and the WAF rule
     below, since it often ignores robots.txt).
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
   - Security → WAF → custom rule: `http.user_agent contains "AhrefsBot" or
     http.user_agent contains "SemrushBot" or http.user_agent contains
     "MJ12bot"` → Block. Add any name the census or
     Cloudflare's analytics shows hammering the site.
8. **Put api.ochorus.com behind the same zone** (docs/egress-cloudflare.md):
   the cache rule makes the bot reads that remain edge hits, and the rate-limit
   rule is checked against the real client address before Render sees it.
   Remember the build carve-out in that doc, or deploys fail, and change
   `NUM_PROXIES` from 1 to 2 in `backend/config/settings.py` first (ask a
   thread to do it): otherwise the API's cap and throttles see every reader as
   Cloudflare's address.
9. **Check Google's crawl stats** (Search Console → Settings → Crawl stats):
   if "Image" is a large share, covers are the bandwidth, and step 7's cache
   rule is the fix, not blocking Googlebot-Image (cover thumbnails in image
   search bring readers).

**Not recommended:** blocking or slowing Googlebot, Bingbot, Yandex, Baidu,
Naver or the AI answer engines; the SEO and AEO work depends on them. A
`Crawl-delay` is ignored by Google and only slows Bing's pickup of new pages.
