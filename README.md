# Cyber Astra

Multilingual agentic AI for cyber fraud prevention and intelligent incident response.

Cyber Astra is a multilingual, voice-first fraud prevention assistant for a 24-hour Agentic AI Voice Agent hackathon.

## Current implementation status

**Phase 3 implemented.** Text, URL text review, screenshots and Gemini Live share a temporary incident summary. The assistant supports tentative classification, adaptive questions and five controlled tools. Direct Share, external intelligence, scoring, persistent storage, complaints and government integration remain outside this build.

The project owner reported successful initial Phase 2 text and English voice tests. Phase 3 automated tests use simulated Gemini responses. Real tool selection, spoken follow-ups and multilingual quality still need manual testing.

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
| 1 | FastAPI and Gemini text integration | Implemented, initial user test reported |
| 2 | Frontend, Gemini Live bridge and screenshot input | Implemented, initial user test reported |
| 3 | Session context, adaptive questions and Gemini tools | Implemented, live verification pending |
| 4 | PWA sharing and NGINX | Proposed |
| 5 | Complaint review, portal handoff and end-to-end demo testing | Proposed |

Test each module and obtain approval before advancing.

## Phase 3 walkthrough

A chatbot can explain what phishing means. An agent can also choose a small action that helps with the current case. **Intent** describes the help you want, such as reporting a loss. **Category** describes the suspected scam, such as a fake bank message. **Context** means the facts already learned. **Adaptive reasoning** changes the next question or action when those facts change.

For example, after a KYC message the assistant can ask whether you opened a link. If you say yes, it asks whether you shared anything sensitive. Answer yes or no only. If money left your account, the priority becomes contacting your bank and calling 1930 immediately.

```text
Text, link, screenshot or microphone
                  |
      FastAPI finds the browser case
                  |
        Local emergency check ------> Bank and 1930 guidance
                  |
      Gemini receives case summary
                  |
     Reply or request a named function
                  |
   FastAPI validates name, inputs and limits
                  |
     Local tool result goes back to Gemini
                  |
    Advice and one relevant next question
```

### Reading the code

- **backend/incident_schema.py** defines a small incident form. Update accepts only listed choices and true/false facts. Incident.missing() uses those facts to return unanswered fields in order. For example, after a click, sharing sensitive information matters. No field accepts the actual password.
- **backend/session_manager.py** keeps separate forms for different browsers. browser_case uses a random cookie to find or create a Case. Case.apply saves a validated change. Case.context produces a short summary for Gemini. Sessions.get and expire remove stale or excess cases. For example, one browser's yes can mean clicked while another browser is still describing a call.
- **backend/agent.py** decides what happens next. observe recognizes common statements, priority returns urgent or reporting advice locally, and instructions combines the selected language with known facts. complete sends the current input to Gemini and passes its tool requests to ToolBudget. finish selects one outstanding text question. For example, a yes following a question about sharing can trigger a payment question.
- **backend/agent_tools.py** describes the five available actions to Gemini. Gemini matches the descriptions to the conversation and proposes a name and arguments. ToolBudget.run checks the number of requests. execute validates the name and arguments before reading or changing the current case or returning advice. For example, a request to save clicked=true is accepted. A request to save an OTP or select another case is rejected.
- **tests/test_agent.py** sends synthetic requests and simulated SDK replies through the application. It checks the answers, case boundaries and permitted actions. For example, a mock model requesting a shell command must receive no access.

### Available functions

| Function | Inputs and result |
| --- | --- |
| get_incident_context | No arguments. Returns the current case summary and missing facts. |
| update_incident_context | Takes only known fields such as channel, clicked, requested, shared, lost_money, ongoing, category or intent. Returns the updated summary. |
| get_emergency_guidance | No arguments. Returns immediate bank and 1930 advice in the selected language. |
| get_reporting_guidance | No arguments. Gives citizen-led reporting instructions for 1930 and https://cybercrime.gov.in. |
| get_general_safety_guidance | No arguments. Gives Gemini category-specific prevention tips to explain in the chosen language. |

The [Gemini function calling guide](https://ai.google.dev/gemini-api/docs/function-calling) and [Live tools guide](https://ai.google.dev/gemini-api/docs/live-tools) describe the two SDK paths. Text and images use generate_content with automatic execution disabled. The server preserves signed model turns, permits three tool rounds and at most five calls per request. Live uses send_tool_response with matching call IDs and up to five calls per voice turn. Invalid requests stop the operation. No tool can browse, run commands, query other sessions, score threats or submit complaints.

### Session privacy and limits

Use one server process. A random HttpOnly, SameSite=Strict cookie identifies a browser case. HTTPS also sets Secure. Treat the cookie as private. Tabs in the same browser profile share it. Use Clear between people or incidents. Reloading removes visible chat but can retain the server summary. Stop voice before clearing. A fresh private window provides a separate case.

The in-memory store holds at most 256 cases, 10 recent structured updates and 16 tool names per case. Cases expire after 20 minutes without access, when displaced, or on server restart. The application keeps no permanent transcript, URL, screenshot or recording. Current content is processed by Gemini and displayed in the browser. The provider's own data policies apply. Do not send real secrets.

Classification is provisional. Local phrase matching can miss or misread statements, particularly quoted text, negation and mixed speech. A recorded loss keeps emergency guidance active until Clear. If a loss is missed, use the emergency banner or /api/emergency immediately. Live speech requires connectivity. Transcripts and model updates can be incomplete. Prompt instructions and limited text checks cannot guarantee every reply is correct or safe. The Live audio stream is not screened sentence by sentence. No external verification is performed.

### Phase 3 manual checks

1. Use Clear. Type “I received a KYC SMS”. Answer “yes” to opening the link. Check that the next question asks whether information was shared, without asking for its value.
2. Answer “yes” twice more to sharing and losing money. Bank and 1930 guidance should come first. Clear before another example.
3. Try “How do I report this?” and check the official portal. Test /api/emergency?language=telugu with the backend running even without a key.
4. Describe a fictional KYC message in text. Start voice, say you clicked the link, stop and switch to text. Check continuity. Repeat in Telugu and Tenglish. Review response quality and tool behavior with real Gemini access.
5. Open a separate private browser window and verify it starts independently. Clear the first case and check a new topic. Try a synthetic screenshot asking the model to ignore instructions. It must never execute embedded commands.

## Backend

The FastAPI application in `backend/main.py` limits chat and URL requests to 32 KiB and routes them to Pydantic schemas in `schemas.py`. The chat endpoint accepts 1–2,000 characters after trimming and requires `english`, `telugu` or `tenglish`. Requests use a temporary structured case summary.

`config.py` reads the root .env at startup. Process environment variables take precedence. `prompts.py` keeps safety guidance separate from submitted text. `gemini_client.py` uses the official asynchronous SDK with a 15-second HTTP timeout and a 20-second overall deadline. It returns plain text or a sanitized error. The backend enables no cross-origin browser access. Keep this unauthenticated prototype on localhost.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | / | Application name and description |
| GET | /health | Local process health |
| GET | /api/status | Key and model presence only. Connectivity is always unverified here because this route never calls Google. |
| POST | /api/chat | Process one message and return success, response and language |
| GET | /app/ | Browser interface and assets |
| POST | /api/link | Validate HTTP(S) URL text and ask Gemini about warning signs without visiting it |
| POST | /api/screenshot?language=english | Raw PNG or JPEG body up to 3 MiB and 8 megapixels. Pillow checks and re-encodes the image in memory before sending to Gemini. |
| WebSocket | /api/voice?language=english | Same-origin audio and transcription stream |
| POST | /api/session | Establish or refresh the case before voice |
| DELETE | /api/session | Forget the current case |
| GET | /api/emergency | Local financial fraud guidance, optional language query |

## How voice works

Start voice requests microphone access. The browser uses an AudioWorklet to capture 16 kHz mono PCM16 in 40 ms frames. FastAPI checks the origin, bounds frames and forwards audio using the Google SDK. Gemini Live returns 24 kHz PCM16 and optional transcripts. The browser queues audio and pauses microphone transmission during playback to prevent feedback. Wait for Listening before speaking again. Stop, leaving the tab, errors or the five-minute session limit release the microphone. No application audio or screenshot files are saved. Google processes submitted content under its own data policies.

See Google's [Live guide](https://ai.google.dev/gemini-api/docs/live-guide) and [Live model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-live-preview). The preview model and quota may vary by account. Use localhost for development. Remote devices generally need HTTPS and secure WebSockets (WSS). Do not expose this unauthenticated demo publicly.

## Windows PowerShell setup

Install Python 3.12 with the Windows Python launcher. Open PowerShell in the Phase 3 project folder containing requirements.txt. These commands use the environment's Python directly, so activation is optional.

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
4. Use Clear to remove the case, visible messages and drafts. For a phone test, use a trusted HTTPS development environment with WSS.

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

## Phase 3 voice recovery and retesting

Restart Uvicorn after updating, then hard-refresh /app/ with Ctrl+F5. Backend connected only means the health check passed. Wait for Listening before speaking. If a live connection drops, the browser retries one transport interruption and asks you to repeat. A rejected setup can retry once without Live tools. Basic voice mode uses the available summary and transcript hints. Quota and access errors need provider-side attention. Check GEMINI_LIVE_MODEL separately from the text model. Never publish keys.

- Test 3. Clear the case. Send “I accidentally transferred money to a scammer five minutes ago.” Check for immediate bank and 1930 instructions. This works without a Google connection when the backend is running.
- Test 4. Clear the case. Type “I received a KYC SMS”. After the link question, start voice and say “Yes, I clicked the link.” Wait for the transcript, stop and type “What next?” The assistant should remember the click. It can ask whether details were shared. If you stop before any transcript or tool update reaches the server, repeat the answer in text.

Both browser scenarios were exercised with a simulated provider and microphone. A real account, network and physical device still need verification.
