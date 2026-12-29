# Cyber Astra

Multilingual agentic AI for cyber fraud prevention and intelligent incident response.

Cyber Astra is a multilingual, voice-first fraud prevention assistant for a 24-hour Agentic AI Voice Agent hackathon.

## Current implementation status

**Conditionally ready for a supervised local demo.** See the [jury guide](JURY_GUIDE.md) for exact inputs, expected behavior, the offline fallback, timed scripts and 20 questions. Preserve the working local .env. The public static preview cannot run the agent.

The presenter confirmed both Google Live setup checks, microphone capture and audible playback. Earlier Gemini text connectivity was reported. Rehearse language switching, live tool selection and provider access on the presentation laptop. [Live startup diagnostic](#live-startup-diagnostic)

**Final regression** — 185 automated tests passed, 0 failed, 0 skipped. External APIs were mocked. Additional Chromium checks covered the dashboard, clipboard, downloads, community reports, sharing, offline reload and mobile layout. With local FastAPI running and no provider credentials, the synthetic UPI loss produced CRITICAL at 30 points and a review draft.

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
| Browser | HTML, CSS, JavaScript, Web Audio and microphone capture, installable PWA on compatible browsers |
| Web server | Uvicorn locally, NGINX planned |
| Backend | Python and FastAPI |
| AI | Google Gemini API via the google-genai SDK |
| Storage | SQLite for community reports |
| Threat intelligence | VirusTotal v3 and optional Google Safe Browsing v5 |
| Version control | Git and GitHub |

## Implemented system architecture

1. The browser accepts citizen-initiated input. Offer text whenever voice or language support is unavailable.
2. Uvicorn runs FastAPI, serving /app/, HTTP APIs and the voice WebSocket. NGINX is not configured.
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
| 4 | Consented URL reputation lookups | Implemented, live verification pending |
| 5 | Explainable risk assessment | Implemented, synthetic tests |
| 6 | Incident response and review drafts | Implemented |
| 7 | Community reports and PWA | Implemented, device testing pending |
| 8 | Live setup, shared tools and diagnostics | Team confirmed both setup checks and working audio |



## Phase 8 — Final demo checks

FastAPI serves the PWA and owns the case cookie, tools, SQLite access and provider credentials. Both text and Live use the same allowlist. The [Google SDK setup](https://aistudio.google.com/docs/live-api/get-started-sdk) uses v1beta. For gemini-live-1 and gemini-4-live, [blocking calls](https://aistudio.google.com/docs/live-api/tools) wait for validated results before speaking. Use English (en-IN) or Telugu (te-IN). Tenglish uses Telugu conditioning plus a mixed-language instruction. Quality requires a listening test. Older models retain their default settings.

**Upgrade** — Follow Windows setup below. Existing .env files are preserved. Set GEMINI_LIVE_MODEL=gemini-live-1 if available to your project and run the Live startup diagnostic before starting Uvicorn. The old preview ID alone does not prove a shutdown. If the old error persists, check the running Git revision, close other app tabs and refresh twice for the updated worker. An HTTPS proxy must preserve Host, forward WebSocket upgrades and pass the original scheme from a trusted proxy. Allow outbound TLS/WebSocket traffic to generativelanguage.googleapis.com on 443.

**Trusted mobile demo** — On private Wi-Fi with a trusted certificate covering the computer's LAN IP, replace the example IP and certificate paths. Keep private keys outside the repository and allow inbound traffic only from the test phone. Never forward the port publicly.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 192.168.1.20 --port 8443 --ssl-certfile C:\certs\demo.pem --ssl-keyfile C:\certs\demo-key.pem --no-access-log --ws-max-size 8192
```

Open https://192.168.1.20:8443/app/ on the phone. Resolve certificate warnings before granting microphone access. The earlier public static device preview has server actions disabled.

**Demo** — Allow the microphone, wait for Listening, say “I got a suspicious KYC call” and answer one follow-up. Stop, review the dashboard and continue by text with “I lost money”. Check bank and 1930 guidance and copy the review draft. Clear between cases. Repeat in Telugu and Tenglish, checking playback, restart and that the mic indicator turns off. Use fictional details only.

**Verification** — 183 Python and 2 Node automated checks passed, zero failed or skipped. The installed SDK serialized both setups against a local WebSocket stub. Chromium checked localhost, offline reload, sharing, community, clipboard, downloads and a 375px HTTPS layout with a temporary certificate. WSS reached the missing-key response. The presenter separately confirmed Google handshakes and working audio. Real provider responses and physical phone installation remain unverified.

## Phase 7 — Community and installation

In **Community reports**, look up a bare public domain or view ten recent entries. Publishing requires checking consent and pressing Publish. Only enter public domains without personal identifiers. Filters cannot identify every sensitive label. No Gemini tool publishes reports. Community counts are unverified and do not affect risk scores.

`backend/community.py` creates SQLite on first use at DATABASE_PATH (default `data/cyber_astra.db`). One row per normalized host keeps its first category, bounded count, first and last UTC timestamps and unverified status. The prototype limits each client address to five reports and 60 requests per minute, rejects repeat reports for the same domain within that minute and caps storage at 10,000 hosts. Limits reset on restart and apply per server process. Shared networks can share limits.

**PowerShell** from the project folder with the existing virtual environment. Node 18+ is optional for worker tests.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node --test tests/share_target.cjs
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log --ws-max-size 8192
```

Open http://127.0.0.1:8000/app/ online first. Choose Install app or Add to Home Screen in a supported browser. Installation, service workers and microphone access generally require HTTPS or localhost. A phone needs its own secure deployment. Offline mode keeps only the static interface and emergency contacts. Gemini and external checks require internet. Bump the cache version in sw.js when changing static assets.

On supported installed PWAs, share plain text or one public HTTP(S) link to Cyber Astra. The worker previews the POST locally. Review before Send and approve URL checks separately. Files, mixed fields and complex links may be rejected. If unavailable, paste in Text or URL mode. No message monitoring.

**Earlier Phase 7 regression** — 179 Python and two Node checks completed with zero failures or skips using synthetic data, mocks and local connections. Automated Chromium checks covered community actions, simulated share POSTs, static cache, offline reload and complaint copy/download. Physical installation, OS sharing and real provider calls remain unverified. See Phase 8 for final results.

## Phase 6 — Incident assistance

`backend/incident_response.py` adds a local plan and an English review draft to the risk dashboard. The plan uses the selected language, session answers and current provider findings. Emergency guidance works without Gemini. The two new tools let Gemini explain the results. Live now uses the same tools when available.

**Try it** at `/app/`. Send “I lost money via UPI after an SMS” in text mode. Check that the bank and 1930 come first. Expand the complaint, copy it and compare the downloaded text with the preview. Clear the case before another test. Run `python -m pytest -q tests/test_incident_response.py` for synthetic checks of emergency advice, evidence expiry, draft accuracy and tool validation.

**Limits** — Check the detected facts yourself. Complete missing dates, amounts and prior actions privately in the downloaded file. Clipboard access may require HTTPS or localhost. Clear does not erase downloads or clipboard contents. The official portal opens only on click. Cyber Astra sends no complaint.

## Phase 5 — Understanding the dashboard

Fraud assessment asks how urgently to protect an account. A risk factor is a clue, such as sharing a secret. Weighting means assigning more points to stronger clues. Deterministic means the same facts and current reports give the same result. Gemini can explain the rules but cannot choose points. These are prototype rules, not statistical probabilities. A low level is never a guarantee of safety.

```text
Citizen answers and recognized statements ─┐
Consented Phase 4 provider evidence ───────┼─> risk_engine.assess → dashboard and agent tool
Model suggestions (unconfirmed, 0 points) ┘          │
                                            emergency override
```

| Bucket | Rule | Maximum |
| --- | --- | ---: |
| Link reputation | One strongest current match. Malicious 20, suspicious 10. No match, expired, missing or unavailable 0 and unresolved when applicable. | 20 |
| Sensitive exposure | Shared sensitive information or account takeover. Both together still count once. | 25 |
| Money | Reported loss, debit or unauthorized transaction | 30 |
| Suspicious request | Payment, installation or credential demand, or impersonation. Multiple signals count once. | 15 |
| Ongoing | Citizen is still in contact with the suspected fraudster | 10 |

LOW covers 0–24, MEDIUM 25–49, HIGH 50–74 and CRITICAL 75–100. A reported loss, unauthorized transaction or account takeover forces CRITICAL even when the sum is lower. For example, a reported loss alone displays 30/100 and CRITICAL, with immediate bank and 1930 advice. It does not inflate the sum to 75. Use Clear to begin another incident after an emergency.

Below 25, unresolved inputs suppress both the score and the level. The status becomes INSUFFICIENT_DATA. At 25 or above, the score counts the evidence available so far and can change. Completeness counts answered fields out of the five citizen questions, plus relevant link evidence when applicable. It does not measure statistical confidence. No detection does not confirm absence of fraud. A later non-match cannot erase a positive result from another provider in the same lookup. The latest approved lookup replaces the previous one.

### Modules and data flow

- **backend/risk_schema.py** defines Facts (yes, no or unknown), Confirmation (user answers), Factor (source, evidence, points) and Assessment (the output). It rejects extra fields and non-boolean answers so a posted score cannot enter the engine.
- **backend/risk_rules.py** holds WEIGHTS and BANDS. The band function maps a validated integer to a level. For example 49 is Medium and 50 is High. Tune the constants here and rerun the boundary tests.
- **backend/risk_engine.py** reads the temporary case and recent Phase 4 reports. assess counts each bucket once, identifies gaps, applies the emergency rule and returns localized advice. It never calls Gemini or a reputation service. For example shared details, impersonation and ongoing contact total 50.
- **frontend/risk.js** requests the assessment after interactions and creates text labels and color indicators. Confirm incident details sends only changed yes/no answers. The browser does no scoring. Clear removes the panel and the case.
- **tests/test_risk_engine.py** feeds synthetic cases into the calculator and API, including conflicting evidence and a simulated Live tool request. The tests compare results with expected levels and check isolation.

GET /api/risk returns the current assessment. POST /api/risk takes a language and a facts object with shared, lost_money, request, ongoing or takeover booleans. The no-argument assess_fraud_risk tool reads only the active session. Gemini suggestions remain unconfirmed and receive zero points. A possible loss reported by the model can still prompt precautionary advice. Only citizen answers, recognized direct reports and validated provider evidence contribute points. No supporting quote or actual password is required.

### Manual verification

1. Open /app/, use Clear and send a synthetic KYC message. Review the missing details. Select **Confirm incident details** and answer all five questions No for a scenario without a link. Expect Low, 0 points.
2. Change shared details to Yes. Expect Medium, 25. Add an impersonation request and ongoing contact. Expect High, 50. A repeated answer should not add more points.
3. Clear and type “I noticed an unauthorized transaction”. Expect urgent advice and Critical, 30, even without a Gemini key. Clear again.
4. Test another browser profile, English, Telugu and Tenglish. Start a voice turn after text and ask what factors matter. Compare the spoken explanation with the backend panel.
5. Recheck a consented public example link. Missing provider evidence should be visible. Reports are checked for expiry when the assessment is requested. Refresh through another interaction.

Direct statement matching is conservative and can misread quotations, negation or mixed speech. Always review the facts. Voice recognition can be wrong. Browser tabs in the same profile share a case. All scoring runs in memory. No real account, bank transaction, compromise or identity is verified. Use synthetic cases only.

## Phase 4 — Checking a public link

Threat intelligence is evidence collected by security services. A possible clue, such as a suspicious URL, is an **indicator of compromise** (IOC). Its reputation describes what those services have observed. A false positive flags a legitimate site. A false negative misses a harmful one. A new fraud site may have no report at all.

An API request is a question sent to a service. Its response supplies facts or an error. A quota limits how many questions you can ask. Gemini explains these facts and suggests precautions. The backend alone fills the evidence panel.

```text
URL mode → explicit consent → FastAPI validates original public URL
                           → check short-lived cache
                           → VirusTotal report + optional Google Safe Browsing
                           → normalized evidence and masked URL → browser
                           → temporary evidence → Gemini explanation or Live follow-up
```

### Provider setup

Use only for an eligible non-commercial educational demo. Check current account conditions before enabling either service. If eligibility is uncertain leave the corresponding key blank. Do not use a personal key for a business deployment.

1. For VirusTotal, go to the [official account page](https://www.virustotal.com/gui/join-us), sign in, open your profile and select API key. Put the key after VIRUSTOTAL_API_KEY= in the local .env file. The [public API](https://docs.virustotal.com/reference/public-vs-premium-api) is free and limited to 4 requests per minute and 500 per day. It excludes commercial products and business workflows that do not contribute new files. Premium access requires separate terms. The app reads existing reports only and never submits scans.
2. Optional Google Safe Browsing is for [non-commercial use](https://developers.google.com/safe-browsing/terms). In [Google Cloud Console](https://console.cloud.google.com/), choose an eligible project, enable Safe Browsing API in APIs & Services → Library, then choose Credentials → Create credentials → API key. Restrict it to Safe Browsing API and where practical the server IP. Put it after GOOGLE_SAFE_BROWSING_API_KEY= in .env. Review [usage rules and quota](https://developers.google.com/safe-browsing/v4/usage-limits) and your project's Quotas page. No universal quota is assumed. Commercial use requires a different service such as paid Web Risk, which is outside this project.
3. Keep GEMINI_API_KEY, GEMINI_MODEL and GEMINI_LIVE_MODEL unchanged. The old generic THREAT_INTEL_* placeholders are unused. Restart Uvicorn. Opening /api/reputation/providers shows which keys are present, without verifying access. No keys means no external reputation calls. The rest of the app still works with its existing configuration.

### Code guide

| File | Input, work and result | Example |
| --- | --- | --- |
| backend/threat_intel/__init__.py | Marks the directory as an importable Python package. It does no network work. | FastAPI imports the service. |
| backend/threat_intel/schemas.py | Lookup validates the request. Counts, Finding and Evidence give both clients a shared response shape. | An invalid count cannot become a detection. |
| backend/threat_intel/virustotal.py | request encodes the exact URL with unpadded URL-safe base64. parse reads engine counts and analysis time from an existing report. | A missing report remains unknown. |
| backend/threat_intel/safe_browsing.py | request asks Google's v5 service about one URL. parse returns categories and Google's cache lifetime. | SOCIAL_ENGINEERING may indicate phishing. |
| backend/threat_intel/service.py | validate rejects unsafe input. lookup checks consent, calls configured providers concurrently and combines findings. fetch sends only fixed GET requests using HTTPX. | One timeout cannot erase a detection from the other provider. |
| tests/test_threat_intel.py | Uses synthetic requests and simulated HTTP responses to check safety, limits, caching and Gemini tool arguments. | An unauthorized second URL cannot trigger a lookup. |

The browser sends POST /api/link with message, language and consent=true. The checkbox resets after edits and submissions. Earlier clients must add consent. Even a reversible base64 identifier reveals the URL to VirusTotal. Google receives the full indicator if enabled. Providers may retain lookups. The app does not browse the submitted destination, follow redirects, resolve its host or submit unknown links for scanning. Server-side request forgery (SSRF) would mean tricking the backend into fetching an arbitrary location. Only the two fixed service hosts are contacted for reputation checks.

Use public URLs only. The app intentionally rejects IP literals, single-label and common local or reserved names, credentials, ports, query strings, fragments, percent escapes, common secret markers and long opaque segments. Some valid links will be refused. Pattern checks cannot identify every secret or private DNS name. Never remove security checks or truncate a private URL to force a result. Never say private links aloud or include them in screenshots. Voice and images already go to Gemini, with no automatic reputation submission. Ordinary chat redirects recognized URLs to URL mode.

### Reading the evidence

- MALICIOUS_INDICATORS_FOUND means a malicious detection or Google threat match. SUSPICIOUS_INDICATORS_FOUND means a suspicious engine finding without a stronger indicator.
- NO_KNOWN_THREAT_FOUND means at least one usable response had no detections and none reported a threat. Other providers may still be unavailable. Check each row.
- INSUFFICIENT_DATA includes missing reports and empty analysis. PROVIDER_UNAVAILABLE means no usable service response. No status guarantees safety.
- Checked is the lookup result time. Analyzed is the provider's analysis time when available. Old reports can be stale. Google warnings are attributed separately and can be incomplete or incorrect.
- HTTPX uses a six-second deadline per provider and zero automatic retries. A 429 rate limit starts a cooldown. VirusTotal calls are also capped at four per rolling minute per process. Daily quotas apply across clients. Up to 256 results are cached in memory by a digest of the key and indicator. VirusTotal reports expire after three minutes, missing reports after one minute. Google matches and misses use cacheDuration. Restart clears memory.
- check_url_reputation takes no arguments. It returns only the latest approved case evidence for at most three minutes and no longer than its cache lifetime. A new link requires fresh approval. The UI never takes provider fields from Gemini. AI wording may be wrong or omitted. Live tools require a compatible model. Basic voice fallback cannot call tools. The separate Phase 5 engine can use these results.

### Manual checks

1. Open /app/ and select URL. Enter the reserved example https://example.com/kyc. Confirm that Send without consent does not run a lookup. Approve only if you accept the disclosure. With both keys blank expect provider unavailable. With a key the actual outcome depends on provider records.
2. Enter https://example.com/kyc?token=synthetic or http://127.0.0.1 and verify rejection without a provider request. Do not click test indicators.
3. After an approved lookup ask “What did the last report mean?” in text or voice. Repeat in Telugu and Tenglish. Clear the case, then check that the tool cannot read the previous result.
4. Use synthetic tests for positive detections. No dangerous URL is needed. Gemini and provider accounts, live voice quality and real quotas still require manual verification.

Provider references include [VirusTotal URL identifiers](https://docs.virustotal.com/reference/url), [GET URL report](https://docs.virustotal.com/reference/url-info), [report fields](https://docs.virustotal.com/reference/url-object), [Google v5 URL search](https://developers.google.com/safe-browsing/reference/rest/v5/urls/search) and the [Google advisory](https://developers.google.com/safe-browsing/v4/advisory).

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
- **backend/agent_tools.py** describes the ten shared actions to Gemini. Gemini matches the descriptions to the conversation and proposes a name and arguments. ToolBudget.run checks the number of requests. execute validates the name and arguments before reading or changing the current case or returning advice. For example, a request to save clicked=true is accepted. A request to save an OTP or select another case is rejected.
- **tests/test_agent.py** sends synthetic requests and simulated SDK replies through the application. It checks the answers, case boundaries and permitted actions. For example, a mock model requesting a shell command must receive no access.

### Available functions

| Function | Inputs and result |
| --- | --- |
| lookup_community | No arguments. Read only the last manual community lookup count for three minutes. Never publish. |
| generate_action_plan | No arguments. Read immediate steps, evidence and reporting advice for this case. |
| generate_complaint_draft | No arguments. Return the review-only draft. |
| assess_fraud_risk | No arguments. Return the backend assessment for the current case. |
| check_url_reputation | No arguments. Read only the latest approved evidence for this session. |
| get_incident_context | No arguments. Returns the current case summary and missing facts. |
| update_incident_context | Takes only known fields such as channel, clicked, requested, shared, lost_money, ongoing, category or intent. Returns the updated summary. |
| get_emergency_guidance | No arguments. Returns immediate bank and 1930 advice in the selected language. |
| get_reporting_guidance | No arguments. Gives citizen-led reporting instructions for 1930 and https://cybercrime.gov.in. |
| get_general_safety_guidance | No arguments. Gives Gemini category-specific prevention tips to explain in the chosen language. |

The [Gemini function calling guide](https://ai.google.dev/gemini-api/docs/function-calling) and [Live tools guide](https://ai.google.dev/gemini-api/docs/live-tools) describe the two SDK paths. Text and images use generate_content with automatic execution disabled. The server preserves signed model turns, permits three tool rounds and at most five calls per request. Live uses send_tool_response with matching call IDs and up to five calls per voice turn. Invalid requests stop the operation. No tool can browse, run commands, query other sessions, score threats or submit complaints.

### Session privacy and limits

Use one server process. A random HttpOnly, SameSite=Strict cookie identifies a browser case. HTTPS also sets Secure. Treat the cookie as private. Tabs in the same browser profile share it. Use Clear between people or incidents. Reloading removes visible chat but can retain the server summary. Stop voice before clearing. A fresh private window provides a separate case.

The in-memory store holds at most 256 cases, 10 recent structured updates and 16 tool names per case. Cases expire after 20 minutes without access, when displaced, or on server restart. The application keeps no permanent transcript, URL, screenshot or recording. Current content is processed by Gemini and displayed in the browser. The provider's own data policies apply. Do not send real secrets.

Classification is provisional. Local phrase matching can miss or misread statements, particularly quoted text, negation and mixed speech. A recorded loss keeps emergency guidance active until Clear. If a loss is missed, use the emergency banner or /api/emergency immediately. Live speech requires connectivity. Transcripts and model updates can be incomplete. Prompt instructions and limited text checks cannot guarantee every reply is correct or safe. The Live audio stream is not screened sentence by sentence. Only consented URL lookups use external reputation sources.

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
| POST | /api/link | Check a public HTTP(S) URL with explicit consent |
| POST | /api/screenshot?language=english | Raw PNG or JPEG body up to 3 MiB and 8 megapixels. Pillow checks and re-encodes the image in memory before sending to Gemini. |
| WebSocket | /api/voice?language=english | Same-origin audio and transcription stream |
| POST | /api/session | Establish or refresh the case before voice |
| DELETE | /api/session | Forget the current case |
| GET | /api/emergency | Local financial fraud guidance, optional language query |

## How voice works

Start voice requests microphone access. The browser uses an AudioWorklet to capture 16 kHz mono PCM16 in 40 ms frames. FastAPI checks the origin, bounds frames and forwards audio using the Google SDK. Gemini Live returns 24 kHz PCM16 and optional transcripts. The browser queues audio and pauses microphone transmission during playback to prevent feedback. Wait for Listening before speaking again. Stop, leaving the tab, errors or the five-minute session limit release the microphone. No application audio or screenshot files are saved. Google processes submitted content under its own data policies.

See Google's [Live guide](https://ai.google.dev/gemini-api/docs/live-guide) and [Live model](https://ai.google.dev/gemini-api/docs/models/gemini-live-1). The Live model and quota may vary by account. Use localhost for development. Remote devices generally need HTTPS and secure WebSockets (WSS). Do not expose this unauthenticated demo publicly.

## Windows PowerShell setup

Install Python 3.12 with the Windows Python launcher. Open PowerShell in the project folder containing requirements.txt. These commands use the environment's Python directly, so activation is optional.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pytest -q
notepad .env
```

For live testing, create a key in [Google AI Studio](https://aistudio.google.com/apikey) with an eligible account. Enter it only after GEMINI_API_KEY= in your local .env. Keep GEMINI_MODEL=gemini-3.1-flash-lite or select another [supported text model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite). If upgrading from Phase 0, fill in the existing blank model field and set GEMINI_LIVE_MODEL=gemini-live-1. If upgrading from Phase 1, replace the old blank Live setting too. Configure reputation keys as described above if eligible. SQLite initializes automatically. Save, close and run the following command.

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
3. In URL mode reject plain text and follow the Phase 4 manual checks. No link is fetched. In Screenshot mode use a synthetic image without personal details. Check the preview, then send. Try an invalid type too.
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

## Live startup diagnostic

The previous “Gemini Live could not start” message came from the **client creation or provider handshake** branch, after FastAPI accepted the browser socket and before microphone frames were forwarded. It hid the exception type. It does not establish an internet outage. Phase 3 added Live tool declarations and Phase 4 extended them. The [documented Live model](https://ai.google.dev/gemini-api/docs/models/gemini-live-1) supports synchronous function calls. Access, quotas and availability can change. Both handshakes and audio subsequently worked on the presenter’s computer. The original cause was never established.

In PowerShell in your project folder, use the same shell as Uvicorn. Existing process variables take precedence over the root .env. Save .env as UTF-8, with or without a BOM. Restart after changes.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m backend.live_check
```

backend/live_check.py reads the configured key and model locally and opens two real Gemini Live sessions, first audio alone, then the app configuration with transcripts and tools. It sends no microphone recording. This can use provider quota. Two READY lines verify setup only. One READY isolates failure to the second request, which may also hit a quota. No READY means check the first error. AUTH means check the key, PERMISSION means check project restrictions, MODEL or POLICY means verify model access, QUOTA means check Live limits in AI Studio, CONFIG means check supported options, SDK means reinstall the pinned versions, DNS/TLS/TRANSPORT/TIMEOUT means check the named connection stage. Never send credentials or raw logs.

backend/live.py shares the configuration and error mapping with the diagnostic. Setup has a seven-second deadline per attempt, one retry for temporary transport errors or one basic-mode fallback for rejected settings. The browser can reconnect once during streaming. The backend logs only stage, category and exception class. The microphone uses 16 kHz PCM input and queues 24 kHz output. After two READY lines, hard refresh /app/ in Chrome or Edge on localhost, allow the microphone, speak after Listening, check transcripts and audible playback, then stop and restart. Check Windows microphone privacy settings and the browser's audio output if needed.

tests/test_live_check.py uses the real installed SDK with a local simulated WebSocket server. It checks both setup messages and sanitized errors. This does not verify a Google account or physical audio.
