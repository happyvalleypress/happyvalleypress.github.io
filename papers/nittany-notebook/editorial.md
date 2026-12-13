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
