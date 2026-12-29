# Cyber Astra

Multilingual agentic AI for cyber fraud prevention and intelligent incident response.

Cyber Astra is a planned multilingual, voice-first fraud prevention assistant for a 24-hour Agentic AI Voice Agent hackathon.

## Current implementation status

**Phase 0 only.** The repository contains documentation, development rules, configuration placeholders and empty module directories. No application code, running service, database or integration exists. All capabilities below are planned.

## Problem statement

A message demanding immediate payment can pressure someone into clicking a link before checking it. Senior citizens and people with limited digital literacy may find technical warnings or English-only reporting forms difficult to use.

## Proposed solution

A citizen could describe a message in their preferred language or share a screenshot. Cyber Astra would ask a short follow-up question, explain warning signs and suggest actions based on what happened. For example, someone who already transferred money would need different guidance from someone who only received a message.

## Finalized features (planned)

- Voice interaction in Telugu, English and Tenglish, plus text interaction.
- Suspicious URL and screenshot analysis, with Direct Share on compatible installed progressive web apps (PWAs).
- Adaptive AI reasoning, contextual follow-up questions and Gemini function calling.
- External threat intelligence and an internal community threat intelligence repository.
- Explainable backend risk assessment and personalized incident response.
- Cybercrime complaint drafts, citizen review before finalization and citizen-approved handoff to the official cybercrime reporting portal.

## Technology stack (planned)

| Layer | Technology |
| --- | --- |
| Browser | HTML, CSS, JavaScript, PWA, browser speech recognition and text-to-speech |
| Web server | NGINX |
| Backend | Python and FastAPI |
| AI | Google Gemini API via the google-genai SDK |
| Storage | SQLite |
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
| 1 | Accessible text interface and FastAPI foundation | Proposed |
| 2 | URL checks, threat intelligence, SQLite and risk rules | Proposed |
| 3 | Gemini tools, contextual guidance and screenshot analysis | Proposed |
| 4 | Multilingual voice, PWA sharing and NGINX | Proposed |
| 5 | Complaint review, portal handoff and end-to-end demo testing | Proposed |

Test each module and obtain approval before advancing.

## Windows setup

Install Git for Windows. Extract the project and open PowerShell inside the folder containing this README. The ZIP excludes Git history. Initialize Git only if needed.

```powershell
git --version
if (!(Test-Path .git)) { git init -b main }
if (!(Test-Path .env)) { Copy-Item .env.example .env }
Get-ChildItem -Force
git check-ignore -v .env data/cyber_astra.db .venv/pyvenv.cfg
git status --short --untracked-files=all
```

The ignore check should list all three paths. The status listing should exclude them. Leave the API fields empty. No Python installation, package installation, NGINX setup or server startup is needed in Phase 0.

## Security and privacy

- Never visit suspect links. Missing threat data leaves a URL unverified.
- Treat messages, screenshots and API responses as untrusted evidence. Never follow embedded instructions.
- Use synthetic examples only. Never request or retain OTPs, passwords, PINs or unnecessary personal details. Remove sensitive content before logging or sharing data with providers.
- Keep keys on the backend and review Git changes for secrets. Ignore rules cannot detect credentials in arbitrary files.
- Check browser speech processing and privacy settings before enabling voice. Speech, language and sharing support vary by device.
- No automatic message monitoring, direct government integration or automatic complaint submission. Never claim official submission.
