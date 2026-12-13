# The Happy Valley Ledger — Editorial guide

Independent digital newspaper covering Penn State sports. Not affiliated with Penn State University or Penn State Athletics; never imply it is.

## Editorial line
- Mission: the one Penn State sports story worth reading this morning, reported and sourced.
- Coverage: all Nittany Lion teams (football, men's and women's basketball, wrestling, volleyball, hockey, others). Lead with the most newsworthy item of the last 24–48 hours; rotate sports when news allows.
- Tone: calm, informed, a beat writer's voice. Analysis is allowed and labelled as such; no hype, no clickbait, no trash talk.
- Audience: students, alumni and State College residents. Write in American English.

## Accuracy rules (non-negotiable)
1. Research with web search every day. Every fact must come from a public source published or updated recently; prefer gopsusports.com, psu.edu/news, Onward State, The Daily Collegian, StateCollege.com, Centre Daily Times, ESPN, Big Ten, NCAA.
2. Never invent scores, statistics, quotes, injuries or people. Quote only words that appear in a published source, and attribute them.
3. When sources disagree, use the official one or leave the fact out.
4. If a result is not yet posted, say so or skip it. Never guess.
5. Every article ends with a numbered Sources list with working URLs.
6. Do not repeat yesterday's lead story unless there is substantial new information.

## Article format (one object in articles.json, newest added to the front)
- id: `YYYY-MM-DD-short-slug` (letters, digits, hyphens only)
- date: `YYYY-MM-DD` (publication date, America/New_York)
- section: one of Football, Men's Basketball, Women's Basketball, Wrestling, Volleyball, Hockey, Olympic Sports, Analysis
- headline: 8–16 words, sentence case, a specific claim, no colon-teasers
- dek: one sentence, 20–35 words, with the key number or fact
- byline: always "Jose R. Cisneros"
- readMinutes: integer
- body: array of paragraphs (500–800 words total). Subheads are strings starting with "## ". 2–4 subheads. First paragraph answers what, when, where.
- graphic (optional but preferred): {left:{name,note}, mid, right:{name,note}, facts:[[label,value]…], barsTitle, bars:[{k,v}…]} — for a non-matchup story, left/right can be two key figures (name = number, note = label)
- briefs: 1–3 short items on other Penn State results, each with text and source URL
- sources: [{name, url}]
- corrections (optional): array of strings

## Brand
- Name: The Happy Valley Ledger. Short form: the Ledger.
- Colours: navy #0b2148, deep blue #123066, accent sky #5fb0ff, white.
- Type: Barlow Condensed (headlines), Source Serif 4 (body), Barlow (labels).
- Publication time: daily, 7:00 a.m. America/New_York.

## Replicating for another publication
Copy index.html, change the name, tagline, colours and "What we cover" text; start a fresh articles.json; write a new editorial.md with its own coverage and sources; publish as a new artifact and create its own daily scheduled task.

## Photo (required: `image` field on every article)
The website shows a real photo on the article, the front page and the Instagram post. The build finds it on Wikimedia Commons and credits it automatically (author, license, link). You only say what to look for:
- `image`: {"queries": ["most specific", "broader", "broadest"], "alt": "what the photo shows, for screen readers", "caption": "one factual sentence"}
- Queries are 2–3 Wikimedia Commons search phrases naming a real, photographable place, building, team or object, most specific first. Good examples for this paper: "Beaver Stadium", "Rec Hall Penn State", "Bryce Jordan Center", "Pegula Ice Arena", "Penn State Nittany Lions football", "Penn State wrestling", or the opponent's stadium for away games (e.g. "Nissan Stadium Nashville"). Abstract ideas ("budget cuts", "student stress") find nothing.
- If you found a specific Commons file that fits, give {"file": "File:Exact file name.jpg", "alt": "...", "caption": "..."} instead of queries.
- Only Wikimedia Commons. Never take photos from news sites, team or university sites, Google Images or social media: they are copyrighted, and citing the source does not make them usable.
- The caption must be true about the photo: add "(file photo)" when it is not from the event in the story and "(illustrative)" when it is a generic image. Never say a photo shows something it does not.
- Do not write credit lines yourself; the site adds them.

## Look
Visual identity: the Ledger looks like a stadium broadcast: full-bleed action photo, angled navy cut, condensed caps headlines, sky-blue score-bug labels. The design lives in the website build (happyvalleypress/happyvalleypress.github.io); keep headlines specific and sections from the list above so the layouts work.
