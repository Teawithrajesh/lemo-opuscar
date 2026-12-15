---
name: reddit-researcher
description: Research what real people say on Reddit about a topic, product, brand, tool, place, career or idea, then write a sourced summary of the opinions, common complaints, recommendations and disagreements, with a link to every thread cited. Use this whenever the user asks what Reddit thinks, wants "real user opinions", honest reviews, community sentiment, pain points, "is X worth it", "X vs Y what do people prefer", or asks to dig through subreddits or threads, even if they don't say the word Reddit but clearly want unfiltered community opinion. Also use for customer or market research built on forum discussions. Not for posting, voting or messaging on Reddit.
---

# Reddit Researcher

Find the Reddit threads that matter for a question, read the posts **and the comments** (that is where the real opinions are), and turn them into a short, honest, sourced answer.

## 1. Pin down the question

From the request, work out:
- **Topic and angle**: what exactly they want to know (worth buying? common problems? best alternative? how people feel about a change?).
- **Time window**: default to the last 1–2 years for products, software, prices or anything that changes; all time for evergreen topics. Say which you used.
- **Subreddits**: guess the 2–5 most relevant ones (e.g. r/BuyItForLife, r/personalfinance, r/india, the product's own sub). Searching all of Reddit as well catches what you'd miss.

Only ask the user a question if the topic is truly ambiguous (e.g. "Apollo" — the app, the program, the brand?). Otherwise start.

## 2. Find threads

Use the tools you have, in this order of preference:

1. **Firecrawl Alexandria Reddit providers** (structured, includes scores and comment counts), via `alexandria_library_read`:
   - `scrapecreators` / `reddit/search-posts` — `{"query": "...", "sort": "relevance"|"top"|"comment_count"|"new", "timeframe": "year"|"month"|"all"}`. Run 2–4 query variations (synonyms, "X vs Y", "X review", "X problems", "regret buying X").
   - `scrapecreators` / `reddit/subreddit-posts` — top posts of a specific subreddit (`sort: "top"`, `timeframe`).
   - Several lookups can go in one call (`calls` takes up to 20).
   - Prefer `sort: "relevance"` for whole-Reddit search. `comment_count` and `top` across all of Reddit pull in viral but unrelated posts (story and drama subs that mention the word once); use them only inside a topic subreddit, or add `subreddit:<name>` to the query.
   - Results are big. When the response is kept in a workspace, don't read it whole: follow its `nextTool` and pull only what you need, e.g. `jq -c '.data.alexandria[0].data.posts[] | {title, subreddit, score, num_comments, created_utc, url}' response.json`. Each provider call is charged, so never rerun one just to see more rows.
   - Drop results whose title and subreddit are clearly off-topic before choosing threads.
2. **Web search** with `site:reddit.com <query>` (`firecrawl_search` or `WebSearch`). Search engines are often better than Reddit's own search at finding the canonical "megathread".
3. Reading a thread directly: `scrapecreators` / `reddit/post-comments` with the post URL. If that is unavailable, scrape `https://old.reddit.com/r/<sub>/comments/<id>/` with `firecrawl_scrape`, or append `.json` to the thread URL. The sandbox network usually blocks reddit.com, so go through these tools rather than curl.

Pick **5–12 threads** to read: favour high comment counts, recent dates, and a spread of subreddits and viewpoints. Skip pure memes, deleted posts and obvious ads.

## 3. Read the comments

For each chosen thread, read the post and the top comments (and replies under highly upvoted comments, where the pushback usually is). Note:
- the claim or experience, in a few words;
- its score (upvotes) as a rough signal of how many agree;
- concrete details: prices, durations, model numbers, failure modes, alternatives named;
- whether the person says they actually used/owned/did the thing.

Keep a running tally of recurring points. A point that comes up independently in several threads matters far more than one viral comment.

## 4. Write the answer

Reply in the user's language. Use this structure, trimming sections that have nothing in them:

```
## Short answer
2–4 sentences: the overall verdict of the community, and how strong the agreement is.

## What people like
- Point — how often it came up, a short quote or paraphrase [link]

## Common complaints
- Point — ... [link]

## Where people disagree
- Side A vs side B, and what seems to explain the split (use case, budget, region, version).

## Alternatives people recommend   (if relevant)

## Sources
Numbered list: thread title — r/subreddit — date — score/comment count — URL
```

Guidelines that make the summary trustworthy:
- **Cite every claim** with the thread link (and comment link when you have it). Never invent a quote; paraphrase when unsure of exact wording.
- **Say how common** something is ("came up in 6 of 9 threads", "one highly upvoted comment"), not just that someone said it.
- **Separate experience from opinion**: "owners report…" vs "people who haven't tried it think…".
- **Flag biases**: Reddit skews toward certain demographics and toward complaints; brand subreddits skew positive; old threads may describe old versions. Mention it when it affects the answer.
- **Dates matter**: note when the main threads are from, and if opinion changed over time.
- Don't include usernames unless the user asks; they add nothing and expose people.

If the user asked for a file or report to share, also save the summary as a Markdown file in the working directory and tell them the path.

## 5. When little is found

If searches return few or no relevant threads, say so plainly, list the queries and subreddits you tried, and suggest better angles (other terms, a broader topic, other communities). Don't pad the answer with general knowledge presented as Reddit opinion — if you add your own background knowledge, label it as such.
