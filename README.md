# HireLens · Resume Intelligence

A local, editable resume-review application for job seekers, built with **Python, FastAPI, PyMuPDF, python-docx, scikit-learn, SQLite, HTML, CSS and JavaScript**. Optional generative AI uses a locally installed Ollama model. The visual system is editorial ivory, charcoal and violet, with a split document/evidence review rather than a conventional sidebar dashboard.

## Run on macOS (Apple Silicon or Intel)

1. Extract the ZIP and open the `HireLens` folder in VS Code.
2. Use Terminal > New Terminal. Check `python3 --version`. Python 3.10+ recommended; Python 3.11 or 3.12 is a good choice.
3. Install dependencies into an isolated virtual environment and launch:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

4. Open **http://127.0.0.1:8001** in your browser. Port 8001 avoids RetailPulse's port 8000. Keep the terminal running; Ctrl+C stops it. On later runs, activate the existing virtual environment and rerun the uvicorn command (no need to reinstall).
5. Click **Try a sample** on the home page to use the fictional resume and role. Or upload a PDF/DOCX/TXT and paste a real job description. Review extracted text (multi-column layouts can be misordered). Scanned image PDFs require OCR outside this version.

The core features work offline after installation. No Gemini/OpenAI account or API key is required. The frontend uses native HTML/CSS/JS rather than Next.js so that there is one server and no separate Node install or build.

## Optional: turn on local generative AI

The default analysis, structured questions and editing tips use a deterministic NLP pipeline, not an LLM. The **Draft with local AI** button sends the selected existing bullet (not the entire resume) to an Ollama process at `127.0.0.1:11434`.

1. Install Ollama for Mac from https://ollama.com/download.
2. Launch Ollama. In a separate Terminal, run:
   ```bash
   ollama pull qwen2.5:3b
   ```
3. Keep Ollama running; if needed, start it using the app or `ollama serve`.
4. In HireLens, analyze a resume, open **Resume editor**, then click **Draft with local AI** on a bullet.
5. Review and edit the output. A numeric-claim guard rejects drafts with new numbers; it does not verify all factual claims. Preserve actual qualifications, contributions and accomplishments.

The default model is a local downloadable model. Downloading the model requires internet access and storage. Use only locally installed models; cloud-tagged models are refused. No external model is called by the core app. The optional model endpoint catches connection errors and returns a helpful message if Ollama isn't running.

Ollama API documentation: https://docs.ollama.com/api/generate
Model listing: https://ollama.com/library/qwen2.5:3b

## What the application does

- **Documents:** PDF (selectable text), DOCX, UTF-8 TXT upload or paste. Job description text. Working fictional demo.
- **Analysis:** weighted skill coverage and character TF-IDF similarity; matched and missing skills; exact resume-line evidence; expandable score methodology.
- **Resume editor:** original lines, rule-based writing guidance, editable suggested revisions, optional local AI rewrite, export revised bullets. No automatic invention of stats or qualifications.
- **Interview studio:** technical/evidence, skill-gap, project, behavioral and role questions, practice answers, a simple structural check and text export. Not a real interview score.
- **History:** manually save score, counts and date/time only to SQLite. No resume text, filename, JD or answer is saved permanently. Clear history anytime.
- **Report:** download current skill match and editing guidance as a private text report.

## Project layout

```text
HireLens/
  backend/
    main.py         FastAPI routes, parsers, history, Ollama integration
    analysis.py     NLP scoring, evidence extraction and preparation logic
    skills.json     Editable skill vocabulary and aliases
  frontend/
    index.html      Landing and review workspaces
    styles.css      Editorial design, responsive layout, motion
    app.js          UI state, fetch requests, document and editor interactions
    favicon.svg     App icon
  samples/          Clearly fictional example documents
  tests/            API and analysis tests
  data/             Local SQLite history generated on demand
  requirements.txt
  requirements-dev.txt
  README.md
```

## How matching works

The job description is scanned using an editable skill catalog. Explicit preference headings are recognized heuristically; otherwise recognized terms are treated as required/contextual. Aliases map to canonical skills. A case-insensitive match uses token boundaries and returns the first matching line in the resume as evidence. Mention detection cannot determine actual experience, negation, proficiency or missing qualifications.

- Weighted recognized-skill coverage = matched skill weights / all recognized job skill weights. Required/contextual skills weight 2; preferred skills weight 1.
- Text similarity = cosine similarity of character n-gram TF-IDF vectors for the two documents.
- Compatibility heuristic = 70% weighted skill coverage + 30% text similarity (scaled to 0–100).
- If no catalog skills are recognized, use text similarity only and display coverage as N/A.

On the bundled fictional sample, the engine returns a score of 55/100, with 9 detected requirements and 6 not detected. **It is not a proprietary ATS score, hiring probability, or recruitment decision.** The score ignores numerous real-world factors such as work authorization, seniority context and domain depth. Matching skill mentions does not verify mastery; a missing mention does not prove a lack of skill.

## API routes

Run the server, open http://127.0.0.1:8001/docs for the interactive FastAPI API reference.
- GET /api/health, GET /api/sample
- POST /api/parse (multipart file)
- POST /api/analyze (resume, job_description)
- GET /api/history, POST /api/history (score, coverage, matched, missing), DELETE /api/history
- POST /api/ai/draft (bullet, model; requires local Ollama)

## Tests

```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

Tests check fictional sample matching, aliases, preference classification, PDF/DOCX/TXT parsing, validation, no-catalog scoring fallback, summary-only history, API assets, and rejection of AI drafts containing new numbers. The AI test uses a mocked response; an actual model must be installed to test live drafts.

## Customize your project

- Branding, copy and layout: `frontend/index.html`.
- Colors, fonts, breakpoints and motion: `frontend/styles.css`.
- Client-side events and interactions: `frontend/app.js`.
- Skill aliases: `backend/skills.json`; restart the server after changing catalog.
- Score weights and rules: `backend/analysis.py`; document any changed assumptions.
- Parser, routes and storage: `backend/main.py`.

## Privacy & deployment

This is a localhost, single-user educational prototype, not a production recruitment system. It contains no stored personal resume. Raw uploads are processed in memory; no resume is automatically persisted. Do not publicly deploy real-resume ingestion without authentication, upload security, retention/consent policies, rate limiting and a privacy review. If creating a public portfolio demo, use the included fictional sample only. Keep real resumes and history files out of Git.

## Interview / resume project entry

**HireLens — Resume Intelligence Workspace | Python, FastAPI, NLP, SQLite, HTML/CSS/JS**

- Developed a resume intelligence workflow supporting PDF/DOCX parsing, skill-alias normalization and evidence-linked skill gap analysis.
- Implemented a transparent compatibility heuristic using weighted skill coverage and TF-IDF cosine similarity, with role-specific interview practice and exportable review notes.
- Added an optional local LLM drafting integration with numeric-claim safeguards and user review; designed a privacy-conscious local history store.

Only claim the live model is tested after you confirm it works on your machine. Be prepared to explain why this does not replicate a real ATS. The backend and API were tested; browser visual verification could not be performed in the build environment.
