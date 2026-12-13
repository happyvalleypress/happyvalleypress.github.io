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
