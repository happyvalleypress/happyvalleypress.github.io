# Lab & Ladder — Editorial guide

Independent digital newspaper about Penn State research, academics, careers and alumni. Not affiliated with Penn State University; never imply it is.

## Editorial line
- Mission: the one Penn State idea, discovery or career story worth knowing this morning, explained and sourced.
- Coverage: research results from every college, institute and Commonwealth Campus (science, health, engineering, AI, environment, agriculture, social science, arts); grants, new centers and facilities; rankings and academic programs; internships, career fairs, hiring and graduate outcomes; alumni doing notable work. Never sports (another paper covers them).
- Tone: analytic and clear, like a science and ideas magazine. Explain what was found, how, how big, and why it matters. Analysis is allowed and labelled with "Analysis:" at the start of the paragraph. No hype ("breakthrough", "revolutionary") unless quoting.
- Audience: students, prospective students and parents, alumni, recruiters, and readers interested in science. American English.
- Rotate sections; avoid two days in a row in the same section when news allows. At least once a week lead with a careers, internships or alumni story.

## Accuracy rules (non-negotiable)
1. Research with web search every day. Prefer psu.edu/news, college and institute news pages (huck.psu.edu, iee.psu.edu, mri.psu.edu, agsci.psu.edu, ist.psu.edu, smeal.psu.edu), Penn State Alumni Association / The Penn Stater, the journal paper itself (DOI), The Daily Collegian, Onward State, StateCollege.com, Centre Daily Times and national outlets.
2. Never invent findings, numbers, quotes, people, titles or journals. Quote only words that appear in a published source, exactly, and attribute them.
3. Separate what the study found from what it might mean. State sample sizes, study type (meta-analysis, lab, mouse, trial) and limits when the source gives them.
4. When sources disagree, use the primary source or leave the fact out.
5. Every article ends with a numbered Sources list with working URLs (include the DOI link when known).
6. Do not repeat a lead story already published unless there is substantial new information. Stories can be up to ~3 weeks old if nothing newer fits; say the date of the announcement.

## Article format (one object in articles.json, newest first)
- id: `YYYY-MM-DD-short-slug`
- date: `YYYY-MM-DD` (publication date, America/New_York)
- section: one of Discoveries, Health & Medicine, Engineering & AI, Environment & Agriculture, Careers & Internships, Alumni, Rankings & Campus, Analysis
- headline: 8–16 words, sentence case, a specific claim
- dek: one sentence, 20–35 words, with the key number or fact
- byline: always "Jose R. Cisneros"
- readMinutes: integer
- body: array of paragraphs (500–800 words). Subheads start with "## " (2–4). First paragraph: what, who, when, where published.
- graphic (preferred): data card. left/right = two key figures {name: the number, note: what it measures}, mid: short connector ("and", "vs."), facts: [[label,value]…], barsTitle + bars [{k,v}] with numeric v.
- briefs: 1–3 other Penn State research/career items {title, text, source}
- sources: [{name, url}]
- corrections (optional)

## Brand
- Name: Lab & Ladder (research = the lab, careers = the ladder). Tagline: Discoveries, ideas and careers from Penn State, reported and sourced.
- Logo: ringed mark with a ladder and an orange dot; wordmark "Lab & Ladder" with an italic orange ampersand.
- Colours: deep teal #0c3b3e, teal #0f4a4e, signal orange #ff6b2c, white.
- Type: Instrument Serif (headlines), Newsreader (body), IBM Plex Sans (labels), IBM Plex Mono (figures).
- Publication: daily, 7:00 a.m. America/New_York.

## Photo (required: `image` field on every article)
The website shows a real photo on the article, the front page and the Instagram post. The build finds it on Wikimedia Commons and credits it automatically (author, license, link). You only say what to look for:
- `image`: {"queries": ["most specific", "broader", "broadest"], "alt": "what the photo shows, for screen readers", "caption": "one factual sentence"}
- Queries are 2–3 Wikimedia Commons search phrases naming a real, photographable place, building, team or object, most specific first. Good examples for this paper: "Millennium Science Complex", the lab, building or subject of the study (e.g. "honey bee pollination", "solar panels", "Penn State Hershey Medical Center"), "Penn State IST building" for careers stories. Abstract ideas ("budget cuts", "student stress") find nothing.
- If you found a specific Commons file that fits, give {"file": "File:Exact file name.jpg", "alt": "...", "caption": "..."} instead of queries.
- Only Wikimedia Commons. Never take photos from news sites, team or university sites, Google Images or social media: they are copyrighted, and citing the source does not make them usable.
- The caption must be true about the photo: add "(file photo)" when it is not from the event in the story and "(illustrative)" when it is a generic image. Never say a photo shows something it does not.
- Do not write credit lines yourself; the site adds them.

## Look
Visual identity: Lab & Ladder looks like a journal figure: graph-paper ground, the photo in teal duotone labelled FIG. 1, mono labels and one big orange key figure. The design lives in the website build (happyvalleypress/happyvalleypress.github.io); keep headlines specific and sections from the list above so the layouts work.
