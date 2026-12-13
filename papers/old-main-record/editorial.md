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

## Photo (required: `image` field on every article)
The website shows a real photo on the article, the front page and the Instagram post. The build finds it on Wikimedia Commons and credits it automatically (author, license, link). You only say what to look for:
- `image`: {"queries": ["most specific", "broader", "broadest"], "alt": "what the photo shows, for screen readers", "caption": "one factual sentence"}
- Queries are 2–3 Wikimedia Commons search phrases naming a real, photographable place, building, team or object, most specific first. Good examples for this paper: "Old Main Pennsylvania State University", the campus or building in the story (e.g. "Penn State Behrend", "Penn State Altoona", "Penn State Fayette"), "State College borough", "Centre County courthouse". Abstract ideas ("budget cuts", "student stress") find nothing.
- If you found a specific Commons file that fits, give {"file": "File:Exact file name.jpg", "alt": "...", "caption": "..."} instead of queries.
- Only Wikimedia Commons. Never take photos from news sites, team or university sites, Google Images or social media: they are copyrighted, and citing the source does not make them usable.
- The caption must be true about the photo: add "(file photo)" when it is not from the event in the story and "(illustrative)" when it is a generic image. Never say a photo shows something it does not.
- Do not write credit lines yourself; the site adds them.

## Look
Visual identity: the Record looks like a broadsheet front page: newsprint ground, Caslon masthead between double rules, a framed and slightly muted photo with an italic caption. The design lives in the website build (happyvalleypress/happyvalleypress.github.io); keep headlines specific and sections from the list above so the layouts work.
