# AI-Powered Interview Assistant

**Aria**, an AI interviewer built with RAG · LangChain · LangGraph · FAISS · OpenAI GPT-4o · FastAPI · MySQL · React.js · Docker

Shortlisted candidates log in and are interviewed by **Aria**, a realistic talking face, with **no HR person present**.
Aria asks questions based on the candidate's **resume** and the **job**, grades every answer, asks follow-ups on weak
answers, and finishes with **graphical feedback**. Every question has a **model answer**. HR adds roles, uploads resumes,
and sees a ranked list with Shortlist / Hold / Reject.

## Tech stack

| Layer | Technology |
|---|---|
| LLM | **OpenAI GPT-4o** (or GPT-4) through **LangChain** (`langchain-openai`), ChatPromptTemplates, typed outputs with Pydantic |
| Memory | LangChain chat-message history (conversation buffer) rebuilt from MySQL for every call |
| Agent | **LangGraph** state graph: retrieve → evaluate answer → route → retrieve → ask question / final report |
| RAG | **FAISS** vector index per candidate (resume + job description + interview knowledge base), OpenAI embeddings (`text-embedding-3-small`, or `text-embedding-ada-002`) |
| Backend | **FastAPI** (Python), JWT in httpOnly cookie, bcrypt passwords |
| Database | **MySQL 8** (SQLAlchemy 2 + PyMySQL) – users, jobs, interviews, per-answer turns |
| Frontend | **React 18** (Vite), React Router, **Recharts** graphs, HTML/CSS |
| Avatar | Realistic AI-generated portrait animated on a canvas (jaw moves with every syllable, blinks, natural movement) |
| Voice | edge-tts free neural voice for Aria (browser voice as backup); browser speech-to-text for answers |
| Video avatar | Optional **Anam** live avatar (real-time human video), or free SadTalker / LivePortrait on Google Colab (`avatar-service/`) |

## Key features

- **Resume-grounded questions (RAG):** resumes are chunked, embedded with OpenAI embeddings and indexed in **FAISS**; the top-k most relevant resume chunks are retrieved for every question.
- **14 job domains:** Software Engineering, Data Science, Machine Learning / AI, Product Management, DevOps / Cloud, QA / Testing,
  Cybersecurity, Data Analytics, Frontend, Mobile, UI / UX, SAP / ERP, Human Resources, Sales & Marketing. Each has default skills,
  its own knowledge-base section and its own **evaluation rubric** (`backend/app/domains.py`).
- **Multi-turn conversation memory:** LangChain **ChatPromptTemplate** + a conversation buffer rebuilt from MySQL on every call,
  so Aria remembers earlier answers and asks **adaptive follow-up questions**.
- **Rubric-based scoring engine:** every answer gets a verdict, correctness %, a 1–5 score per rubric criterion, grammar corrections and fluency;
  the final report adds strengths, concerns and **prioritized improvement suggestions**.
- **Session management:** interview state (pending question, turns, scores) lives in MySQL, so a candidate can close the browser and continue later.
- **Graphical feedback:** correctness bar chart, skill radar, rubric bar chart, answer-results donut, grammar and fluency bars.
- **Realistic talking face**, voice answers, candidate sign-up / login, HR dashboard, Docker deployment.

## How the AI works

```
                 ┌──────────── candidate submits an answer ────────────┐
START ─► retrieve_for_answer (FAISS) ─► evaluate_answer (GPT-4o) ─► route
                                                                     ├─► retrieve_for_question (FAISS) ─► ask_question (GPT-4o) ─► END
                                                                     └─► final_report (GPT-4o) ─► END
START (first question) ─► retrieve_for_question ─► ask_question ─► END
```

- **Shortlisting:** HR uploads the resume (PDF / DOCX / TXT). The backend extracts the text, splits it into chunks (LangChain
  `RecursiveCharacterTextSplitter`), adds the job description and the matching sections of `knowledge/interview_kb.md`,
  embeds everything and saves a **FAISS** index for that candidate.
- **Each question:** the agent retrieves the most relevant chunks for the next skill (for example the candidate's FastAPI project),
  and GPT-4o writes a natural question **plus its model answer**.
- **Each answer:** the agent retrieves context for that answer and grades it: verdict (Correct / Partly / Incorrect),
  **correctness %**, feedback, model answer, **grammar mistakes with corrections**, fluency, and whether a follow-up is needed.
- **End:** overall score, decision, skill scores, grammar and fluency scores, strengths, concerns, next-round focus.
- Candidates see their feedback and graphs; **only HR** sees the hiring decision and notes.

Code: `backend/app/graph.py` (LangGraph), `backend/app/prompts.py` (prompt templates + memory), `backend/app/rag.py` (FAISS),
`backend/app/llm.py` (GPT-4o + schemas), `backend/app/domains.py` (domains + rubrics).

**Models:** defaults are `gpt-4o` and `text-embedding-3-small`. To use GPT-4 and ada-002 instead, set `LLM_MODEL=gpt-4` and
`EMBEDDING_MODEL=text-embedding-ada-002` in `backend/.env` (check OpenAI still offers them on your account).

## Run with Docker (easiest)

```bash
cp backend/.env.example backend/.env      # add OPENAI_API_KEY, HR_EMAIL, HR_PASSWORD, JWT_SECRET
docker compose up --build
```
Open http://localhost:8000. MySQL starts automatically.

## Run locally (development)

**1. MySQL**
```sql
CREATE DATABASE aria CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'aria'@'localhost' IDENTIFIED BY 'aria_pass';
GRANT ALL ON aria.* TO 'aria'@'localhost';
```
Tables are created automatically on first start. `backend/schema.sql` has the full DDL.

**2. Backend** (Python 3.10+)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # fill in your keys
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

**3. Frontend** (Node 18+)
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 in **Chrome or Edge** (voice answers need them).

**Try it without an OpenAI key:** set `MOCK_AI=1` in `backend/.env` to get fake questions and scores.


## Live human avatar with Anam (most realistic)

[Anam](https://anam.ai) streams a real-time video of a human-looking face (head movement, expressions, lip-sync).
Aria's questions still come from **our** GPT-4o / LangGraph interviewer: Anam's own LLM is switched off (`CUSTOMER_CLIENT_V1`)
and the app tells the avatar exactly what to say with `talk()`. The candidate's answers still use the browser's speech-to-text
and the Submit button, so Anam never asks for the microphone.

**Free plan:** 30 minutes a month, no card (roughly 3–4 interviews). After that, paid plans charge per minute.

**Set it up**
1. Sign up at https://lab.anam.ai → **API Keys → New Key** → copy the key.
2. **Avatars** → upload `frontend/public/avatars/aria-face.jpg` (or any AI-generated face you own) → copy its **Avatar ID**.
3. Optional: pick a voice in the voice gallery and copy its **Voice ID**.
4. Add them to `backend/.env` (never put the key in frontend code):
   ```
   ANAM_API_KEY=...
   ANAM_AVATAR_ID=...
   ANAM_VOICE_ID=...
   ```
5. Restart the backend. In the interview, Aria now appears as the live avatar. If Anam is unreachable or the free minutes run out,
   the app falls back automatically to the SadTalker video (if running), then to the animated photo with the edge-tts voice.

How it works: `POST /api/media/anam/session` (backend, `routers/media.py`) swaps the secret key for a short-lived session token;
`frontend/src/components/anam.js` connects with `@anam-ai/js-sdk`, streams the avatar into the interview video, and speaks each line.

## Free talking video avatar (no paid API)

Aria can also appear as a **full talking video** (SadTalker moves her whole face and head), using only free tools:

| Part | Free tool | Where it runs |
|---|---|---|
| Voice | **edge-tts** (Microsoft Edge neural voices, default `en-IN-NeerjaNeural`) | your backend, no key |
| Talking face | **SadTalker** (open source, Apache-2.0): one portrait photo + audio → video | Google Colab free T4 GPU |
| Public link to Colab | **Cloudflare quick tunnel** | no account |

**Set it up**
1. Open `avatar-service/Aria_Avatar_Colab.ipynb` in Google Colab (File → Upload notebook).
2. `Runtime → Change runtime type → T4 GPU`, then run all cells. Step 7 plays a test video.
3. Copy the two lines it prints into `backend/.env`:
   ```
   AVATAR_SERVICE_URL=https://xxxx.trycloudflare.com
   AVATAR_KEY=xxxxxxxx
   ```
4. Restart the backend. In the interview, Aria's questions now play as talking videos.

**How it behaves**
- For each question the backend makes the voice (edge-tts) and asks Colab for the video. The app shows "Aria is getting ready…"
  for up to `AVATAR_MAX_WAIT` seconds (default 25). If the video isn't ready, Aria asks with the animated photo and the same voice, so the interview never stalls.
- Same sentence = same file (cached), so repeats are instant.
- If Colab disconnects (free sessions do), the app falls back automatically. Re-run notebook steps 5–6 and paste the new URL.
- Speed on a free T4 at size 256: roughly 10–30 s per question. `AVATAR_SIZE=512` or `AVATAR_ENHANCER=gfpgan` in the notebook looks sharper but is slower.

**Portrait.** `backend/assets/aria_portrait.png` (for the video) and `frontend/public/avatars/aria-face.jpg` (for the in-browser face) are the
AI-generated portrait you supplied. To change her face, replace both files with another **AI-generated face you own** or a photo of a person
who **agreed** to be used, and update the face coordinates `Aria.M` in `frontend/src/components/aria.js`. Don't animate photos of real people without consent.
Set a different file with `AVATAR_PORTRAIT=/path/to/face.png`.

**Other free options** if you have your own GPU: Wav2Lip (lip-sync on a short base video), MuseTalk (near real-time lip-sync), LivePortrait (expressions).
The service API (`POST /talk` with audio → mp4) stays the same, so you can swap the engine inside `avatar-service/server.py`.

## Using it

1. Log in as HR with `HR_EMAIL` / `HR_PASSWORD`.
2. **Add a role**: pick a domain (skills fill in automatically), title, job description, difficulty, number of questions.
3. **Shortlist a candidate**: name, email, resume file.
4. The candidate **signs up** (full name, username, email, password) with that same email, and starts the interview.
5. After the interview the candidate sees their graphs; HR sees the full report in **Candidates**.

## Project structure

```
backend/
  app/main.py            FastAPI app, startup (tables + HR admin), serves the built React app
  app/config.py          settings from .env
  app/db.py, models.py   MySQL connection and tables
  app/auth.py            bcrypt + JWT cookie, role checks
  app/llm.py             GPT-4o via LangChain, Pydantic output schemas, demo mode
  app/prompts.py         ChatPromptTemplates + conversation memory
  app/domains.py         14 job domains with skills and rubrics
  app/rag.py             FAISS index build / search
  app/graph.py           LangGraph interview agent
  app/service.py         runs the graph for each step and saves to MySQL
  app/resume.py          PDF / DOCX / TXT text extraction
  app/routers/           auth, hr, candidate endpoints
  knowledge/interview_kb.md   interview knowledge base (add your own skills)
  schema.sql             MySQL DDL
frontend/
  src/pages/             AuthPage, CandidateHome, InterviewRoom, ReportPage, HRDashboard
  src/components/aria.js       photo avatar: talking mouth, blinks, voice
  src/components/ReportView.jsx   Recharts graphs and per-question feedback
  public/avatars/        aria-face.jpg (Aria's portrait)
```

## API

| Method | Route | Who |
|---|---|---|
| POST | `/api/auth/signup` · `/api/auth/login` · `/api/auth/logout` · GET `/api/auth/me` | everyone |
| GET | `/api/hr/domains` | HR |
| GET/POST | `/api/hr/jobs` | HR |
| GET/POST | `/api/hr/interviews` (POST is multipart with the resume file) · DELETE `/api/hr/interviews/{id}` | HR |
| GET | `/api/hr/interviews/{id}/report` | HR |
| GET | `/api/my/interviews` | candidate |
| POST | `/api/my/interviews/{id}/start` · `/api/my/interviews/{id}/answer` | candidate |
| GET | `/api/my/interviews/{id}/report` | candidate |

## Notes before going live

- **Aria's portrait** is AI-generated. Make sure you have the rights to whatever face you use.
- **HTTPS** is required for the microphone on a real domain. Set `COOKIE_SECURE=1`.
- **Pronunciation** is judged from the speech-to-text transcript. For sound-level scoring add Azure Speech Pronunciation Assessment.
- Long GPT-4o calls run inside the request; for many simultaneous candidates, move them to a task queue (Celery / RQ).
