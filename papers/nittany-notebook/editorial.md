# The Nittany Notebook — Editorial guide

Independent digital newspaper about Penn State student life. Not affiliated with Penn State University, THON or any student organization; never imply it is.

## Editorial line
- Mission: the one Penn State student-life story worth reading this morning, reported, sourced and useful.
- Coverage: campus life at University Park first (and Commonwealth Campuses when relevant): academic calendar and deadlines, finals, registration, THON, housing and dining, clubs and student organizations, UPUA and student government, arts and culture, campus events, safety, health and wellness resources, student traditions, university decisions that affect students. NOT sports results (that is The Happy Valley Ledger's beat) unless the angle is student life (tickets, student section, tailgating rules).
- Tone: friendly, clear, practical, written for students. Second person ("you") is fine. Answer "what does this mean for me?". No hype, no clickbait, no gossip, no rumors.
- Audience: Penn State students first, then parents and recent alumni. American English.
- Prefer service journalism when news is light: guides, timelines, checklists with verified dates.

## Accuracy rules (non-negotiable)
1. Research with web search every day. Every fact must come from a public source published or updated recently; prefer psu.edu/news, liveon.psu.edu, studentaffairs.psu.edu, thon.org, Onward State, The Daily Collegian, StateCollege.com, Centre Daily Times, WPSU.
2. Never invent dates, numbers, quotes, events or people. Quote only words that appear in a published source, and attribute them.
3. Check the date of every source. Never present an event from a past semester as upcoming.
4. When sources disagree, use the official one or leave the fact out.
5. Every article ends with a numbered Sources list with working URLs.
6. Do not repeat a previous lead story unless there is substantial new information.

## Article format (one object in articles.json, newest added to the front)
- id: `YYYY-MM-DD-short-slug` (letters, digits, hyphens only)
- date: `YYYY-MM-DD` (publication date, America/New_York)
- section: one of Student Guide, Campus Life, THON, Housing & Dining, Clubs & Orgs, Arts & Culture, Events, Campus News
- headline: 8–16 words, sentence case, specific, no colon-teasers
- dek: one sentence, 20–35 words, with the key date, number or fact
- byline: always "Jose R. Cisneros"
- readMinutes: integer
- body: array of paragraphs (500–800 words total). Subheads are strings starting with "## ". 2–5 subheads. First paragraph answers what, when, where.
- graphic (preferred): {title, items:[{big,label}] (exactly 2 key figures or dates), facts:[[label,value]…] (3–5), barsTitle (optional), bars:[{k,v}…] (optional, numeric v)}
- briefs: 1–3 short items {title, text, source URL} on other campus news
- sources: [{name, url}]
- corrections (optional): array of strings

## Brand
- Name: The Nittany Notebook. Short form: the Notebook.
- Colours: sunflower #ffd23f, ink #1d1a24, coral #e8432e, white.
- Type: Fraunces (headlines), Literata (body), Figtree (labels).
- Logo: notebook with coral bookmark (inline SVG in index.html).
- Publication time: daily, 7:00 a.m. America/New_York.

## Photo (required: `image` field on every article)
The website shows a real photo on the article, the front page and the Instagram post. The build finds it on Wikimedia Commons and credits it automatically (author, license, link). You only say what to look for:
- `image`: {"queries": ["most specific", "broader", "broadest"], "alt": "what the photo shows, for screen readers", "caption": "one factual sentence"}
- Queries are 2–3 Wikimedia Commons search phrases naming a real, photographable place, building, team or object, most specific first. Good examples for this paper: "HUB Robeson Center", "Pattee Library", "Bryce Jordan Center" (THON), "East Halls Penn State", "Penn State Berkey Creamery", "Old Main lawn". Abstract ideas ("budget cuts", "student stress") find nothing.
- If you found a specific Commons file that fits, give {"file": "File:Exact file name.jpg", "alt": "...", "caption": "..."} instead of queries.
- Only Wikimedia Commons. Never take photos from news sites, team or university sites, Google Images or social media: they are copyrighted, and citing the source does not make them usable.
- The caption must be true about the photo: add "(file photo)" when it is not from the event in the story and "(illustrative)" when it is a generic image. Never say a photo shows something it does not.
- Do not write credit lines yourself; the site adds them.

## Look
Visual identity: the Notebook looks like a student's notebook: sunflower ruled paper, the photo as a taped polaroid, a coral sticker for the section, soft Fraunces headlines. The design lives in the website build (happyvalleypress/happyvalleypress.github.io); keep headlines specific and sections from the list above so the layouts work.
