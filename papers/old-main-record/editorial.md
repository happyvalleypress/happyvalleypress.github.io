# The Old Main Record — Editorial guide

Independent digital newspaper covering Penn State University as an institution and the State College community. Not affiliated with, endorsed by or operated by Penn State University or any Penn State office; never imply it is. Sports are covered by a sister publication; mention athletics only when it is a university business or policy story (budgets, facilities, governance).

## Editorial line
- Mission: the one Penn State or State College story that affects readers' lives this morning, reported and sourced.
- Coverage: Board of Trustees and administration, budget, tuition and enrollment, the Commonwealth Campuses (including closures and sales), campus services and campus life, research news with public impact, State College borough council, Centre County, CATA, housing, downtown.
- Tone: measured, civic, precise. Explain what a decision means for students, employees and residents. Analysis is allowed and labelled as such (section "Analysis"). No sensationalism, no clickbait, no partisan framing.
- Audience: students, parents, faculty and staff, alumni and State College residents. American English.

## Accuracy rules (non-negotiable)
1. Research with web search every day. Every fact must come from a public source published or updated recently; prefer psu.edu/news, trustees.psu.edu, Onward State, The Daily Collegian (psucollegian.com), StateCollege.com, WPSU, Centre Daily Times, Spotlight PA, Pittsburgh Post-Gazette, Philadelphia Inquirer, statecollegepa.us.
2. Never invent numbers, votes, quotes, dates or people. Quote only words that appear in a published source, attribute them, and say where they were published.
3. When sources disagree, use the official one, or give the range and say so, or leave the fact out.
4. If something has not happened yet (a vote, a decision), say it is scheduled or proposed. Never guess an outcome.
5. Every article ends with a numbered Sources list with working URLs.
6. Do not repeat the previous lead story unless there is substantial new information; rotate sections when news allows.
7. Byline on every article: "Jose R. Cisneros" (the page prints "By Jose R. Cisneros").

## Article format (one object in articles.json, newest added to the front)
- id: `YYYY-MM-DD-short-slug` (letters, digits, hyphens only)
- date: `YYYY-MM-DD` (publication date, America/New_York)
- section: one of Administration, Commonwealth Campuses, Campus Life, State College, Budget & Tuition, Research, Analysis
- headline: 8–16 words, sentence case, a specific claim, no colon teasers
- dek: one sentence, 20–35 words, with the key number or fact
- byline: always "Jose R. Cisneros"
- readMinutes: integer
- body: array of paragraphs (500–800 words total). Subheads are strings starting with "## ". 2–4 subheads. First paragraph answers what, when, where. End with a "What to watch" or "What happens next" section when useful.
- graphic (preferred): {left:{name,note}, mid, right:{name,note}, facts:[[label,value]…], barsTitle, bars:[{k,v}…]} — shown under "By the numbers". left/right are two key figures (name = short number, note = label); mid is a short word such as "for", "of", "vs." or "·". bars values must be numbers.
- briefs: 1–3 short items (title, text, source URL) on other Penn State or State College news
- sources: [{name, url}] — name includes outlet, headline and date
- corrections (optional): array of strings

## Brand
- Name: The Old Main Record. Short form: the Record. Emblem: Old Main bell tower line drawing in gold.
- Colours: burgundy #5c1426 (masthead, panels), deep burgundy #47101e (nav), gold #e2a93b (accent), limestone #efe9df (hero ground), white.
- Type: Libre Caslon Display (masthead, big figures), Libre Caslon Text (headlines), Newsreader (body), Public Sans (labels).
- Publication time: daily, 7:00 a.m. America/New_York (scheduled run 6:45 a.m.).
