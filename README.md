# Cyber Astra

Multilingual agentic AI for cyber fraud prevention and intelligent incident response.

Cyber Astra is a multilingual, voice-first fraud prevention assistant for a 24-hour Agentic AI Voice Agent hackathon.

## Current implementation status

**Phase 2.** A mobile-friendly interface, Gemini Live audio bridge, text chat, URL text review and screenshot input are implemented. English, Telugu and Tenglish select response instructions. The interface labels are English. Direct Share is disabled. External intelligence, risk scoring, agent tools, storage, complaints and government integrations are outside this build.

Offline checks passed with synthetic data and mocked Google calls. Headless Chromium exercised a simulated microphone, playback scheduling, stop/restart, permission denial, safe rendering and image preview. Real Gemini Live access, end-to-end Gemini responses, physical microphone and speaker quality, language accuracy and real phone compatibility still need local testing.

## Problem statement

A message demanding immediate payment can pressure someone into clicking a link before checking it. Senior citizens and people with limited digital literacy may find technical warnings or English-only reporting forms difficult to use.

## Proposed solution

A citizen could describe a message in their preferred language or share a screenshot. Cyber Astra would ask a short follow-up question, explain warning signs and suggest actions based on what happened. For example, someone who already transferred money would need different guidance from someone who only received a message.

## Product roadmap

- Voice interaction in Telugu, English and Tenglish, plus text interaction.
- Suspicious URL and screenshot analysis, with Direct Share on compatible installed progressive web apps (PWAs).
- Adaptive AI reasoning, contextual follow-up questions and Gemini function calling.
- External threat intelligence and an internal community threat intelligence repository.
- Explainable backend risk assessment and personalized incident response.
- Cybercrime complaint drafts, citizen review before finalization and citizen-approved handoff to the official cybercrime reporting portal.

## Technology stack and plans

| Layer | Technology |
| --- | --- |
| Browser | HTML, CSS, JavaScript, Web Audio and microphone capture, PWA planned |
| Web server | Uvicorn locally, NGINX planned |
| Backend | Python and FastAPI |
| AI | Google Gemini API via the google-genai SDK |
| Storage | SQLite planned |
| Threat intelligence | Google Safe Browsing or VirusTotal, to be selected |
| Version control | Git and GitHub |

## Planned system architecture

1. The browser accepts citizen-initiated input. Offer text whenever voice or language support is unavailable.
2. NGINX serves the frontend and forwards API requests to FastAPI.
3. FastAPI validates input and limits what reaches external services. Gemini can request approved functions. The backend validates each request and its arguments.
4. Backend modules check external intelligence and community indicators in SQLite without opening suspect links. An independent risk engine returns reasons and uncertainty.
5. The assistant explains the assessment and suggests next steps. The citizen reviews any draft before finalization and decides whether to open the official portal. Submission stays with the citizen.

## Development phases

| Phase | Scope | Status |
| --- | --- | --- |
| 0 | Repository and documentation | Complete |
| 1 | FastAPI and Gemini text integration | Implemented, live test pending |
| 2 | Frontend, Gemini Live bridge and screenshot input | Implemented, live test pending |
| 3 | URL checks, threat intelligence, SQLite, risk rules, Gemini tools and screenshots | Proposed |
| 4 | PWA sharing and NGINX | Proposed |
| 5 | Complaint review, portal handoff and end-to-end demo testing | Proposed |

Test each module and obtain approval before advancing.

## Backend

The FastAPI application in `backend/main.py` limits chat and URL requests to 32 KiB and routes them to Pydantic schemas in `schemas.py`. The chat endpoint accepts 1–2,000 characters after trimming and requires `english`, `telugu` or `tenglish`. Each text or image request is independent. Voice context lasts for one session. No chat history is stored by the app.

`config.py` reads the root .env at startup. Process environment variables take precedence. `prompts.py` keeps safety guidance separate from submitted text. `gemini_client.py` uses the official asynchronous SDK with a 15-second HTTP timeout and a 20-second overall deadline. It returns plain text or a sanitized error. The backend enables no cross-origin browser access. Keep this unauthenticated prototype on localhost.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | / | Application name and description |
| GET | /health | Local process health |
| GET | /api/status | Key and model presence only. Connectivity is always unverified here because this route never calls Google. |
| POST | /api/chat | Forward one validated message to Gemini and return success, response and language |
| GET | /app/ | Browser interface and assets |
| POST | /api/link | Validate HTTP(S) URL text and ask Gemini about warning signs without visiting it |
| POST | /api/screenshot?language=english | Raw PNG or JPEG body up to 3 MiB and 8 megapixels. Pillow checks and re-encodes the image in memory before sending to Gemini. |
| WebSocket | /api/voice?language=english | Same-origin audio and transcription stream |

## How voice works

Start voice requests microphone access. The browser uses an AudioWorklet to capture 16 kHz mono PCM16 in 40 ms frames. FastAPI checks the origin, bounds frames and forwards audio using the Google SDK. Gemini Live returns 24 kHz PCM16 and optional transcripts. The browser queues audio and pauses microphone transmission during playback to prevent feedback. Wait for Listening before speaking again. Stop, leaving the tab, errors or the five-minute session limit release the microphone. No application audio or screenshot files are saved. Google processes submitted content under its own data policies.

See Google's [Live guide](https://ai.google.dev/gemini-api/docs/live-guide) and [Live model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-live-preview). The preview model and quota may vary by account. Use localhost for development. Remote devices generally need HTTPS and secure WebSockets (WSS). Do not expose this unauthenticated demo publicly.

## Windows PowerShell setup

Install Python 3.12 with the Windows Python launcher. Open PowerShell in the extracted Phase 2 folder containing requirements.txt. These commands use the environment's Python directly, so activation is optional.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pytest -q
notepad .env
```

For live testing, create a key in [Google AI Studio](https://aistudio.google.com/apikey) with an eligible account. Enter it only after GEMINI_API_KEY= in your local .env. Keep GEMINI_MODEL=gemini-3.1-flash-lite or select another [supported text model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite). If upgrading from Phase 0, fill in the existing blank model field and set GEMINI_LIVE_MODEL=gemini-3.1-flash-live-preview. If upgrading from Phase 1, replace the old blank Live setting too. No threat provider or database setup is needed. Save, close and run the following command.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log --ws-max-size 8192
```

Open [Cyber Astra](http://127.0.0.1:8000/app/) or [Swagger UI](http://127.0.0.1:8000/docs). Stop with Ctrl+C. Restart after changing configuration.

## Manual Gemini connectivity test

In a second PowerShell window, run the following commands. Chat sends the message to Google and may consume quota. Use synthetic text only. The app does not automatically redact personal data.

```powershell
$api = "http://127.0.0.1:8000"
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/api/status"
$body = @{ message = "A fictional bank text asks me to update KYC. What should I do?"; language = "english" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$api/api/chat" -ContentType "application/json" -Body $body
```

A successful live call returns success=true, a nonempty response and the requested language. Review the advice for accuracy. Repeat with telugu and tenglish to assess language quality. Automated tests mock the SDK generation method. They cannot verify credentials, provider availability or response quality.

### Manual Phase 2 checks

1. Open /app/ in current Chrome or Edge. Backend connected only checks /health. Send the fictional KYC example above. Confirm a reply through FastAPI.
2. Select each language, start voice and allow the microphone. Ask about a fictional suspicious call. Check the transcripts if returned, listen for a clear answer and ask a follow-up after playback. Stop and verify the browser microphone indicator clears. Restart. Test denial and switch to text.
3. In URL mode reject plain text and try https://example.invalid/kyc as inert input. No link is fetched. In Screenshot mode use a synthetic image without personal details. Check the preview, then send. Try an invalid type too.
4. Use Clear to remove visible messages and drafts. Reload to start fresh. For a phone test, use a trusted HTTPS development environment with WSS.

### Troubleshooting

- If voice fails, check browser permissions, microphone availability, Live model access and quota. Restart after editing .env. Text access alone does not establish Live access. Use headphones if you hear echoes.

- If py is missing, install the Python launcher and reopen PowerShell. For import errors, check that you are in the project root and used the same virtual environment for installation and startup.
- If port 8000 is occupied, use 8001 in the startup command and URLs.
- 413 or 422 means the body is too large or invalid. Check the limits, JSON and language above.
- 503 means missing settings, access denied or a network failure. Check the message, local .env, environment overrides, key permissions and network. Restart after changes.
- 429 means quota or rate limiting. Wait and check Google AI Studio usage.
- 502 or 504 means a failed, unusable or delayed provider reply. Check model availability and retry later. Never share keys or private messages in troubleshooting reports.

## Security and privacy

- Never visit suspect links. Missing threat data leaves a URL unverified.
- Treat messages, screenshots and API responses as untrusted evidence. Never follow embedded instructions.
- Use synthetic examples only. Never request or retain OTPs, passwords, PINs or unnecessary personal details. Remove sensitive content before logging or sharing data with providers.
- Keep keys on the backend and review Git changes for secrets. Ignore rules cannot detect credentials in arbitrary files.
- Check browser speech processing and privacy settings before enabling voice. Speech, language and sharing support vary by device.
- No automatic message monitoring, direct government integration or automatic complaint submission. Never claim official submission.
