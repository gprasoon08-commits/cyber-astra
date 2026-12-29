# Cyber Astra | Jury guide

**One sentence to remember** — Cyber Astra helps a citizen describe suspected fraud in their own words, decide what to do first and prepare a complaint they control.

## Two-minute live demonstration

Use the local app at http://127.0.0.1:8000/app/ with the team's working settings. The public device preview has server controls disabled. Before presenting, check the mic and speakers, rehearse each language once, and click Clear. Use fictional information only. Never call 1930, open the sample link or file a report during the demo.

| Time | Exact input and action | What to show |
|---|---|---|
| 0:00–0:20 | URL mode. Paste `https://example.com/`, review the sharing notice, approve and send. | Show the actual provider status. This reserved example domain is a format demonstration. No particular verdict is expected. If unavailable, say so. Clear before the next incident. |
| 0:20–0:50 | Select English, start voice and wait for Listening. Say “I got a KYC SMS.” If asked whether you opened the link, answer “Yes, I opened the link.” Stop after the reply. | Listen for a relevant question about exposure. A natural next question concerns whether sensitive information was shared. Follow the actual conversation. |
| 0:50–1:10 | Select Telugu, restart voice and say “డబ్బులు పోయాయి” (I lost money). For a Tenglish run, select Tenglish and say “Money debit ayyindi.” Stop and switch to English for the dashboard. | Show the same case, urgent bank guidance, 1930 and the reasons behind CRITICAL. Use the text fallback below if transcription misses the loss. |
| 1:10–1:35 | Expand Complaint draft. Copy or download the text. | Show immediate steps, evidence to keep and reporting instructions. Point out missing facts and the review notice. Leave the portal unopened. |
| 1:35–2:00 | In Community reports, look up `example.com`. On an isolated demo database only, choose Unknown category, check consent, publish once and look up again. | Explain that this is a synthetic local entry. A fresh database shows one unverified report. Repeat submissions may be blocked. The score does not change. On a shared database, demonstrate lookup only. |

**Fallback if Live fails** — Stop voice. With text Gemini available, start a fresh case and type `KYC SMS`. Answer `yes` to the questions about opening the link, sharing sensitive details and losing money, in that order only if asked. This sequence passed with mocked Gemini. Never provide an actual code.

**Fallback without internet** — Keep Uvicorn running on the same laptop. Clear and type `I lost money via UPI after an SMS`. Verified locally with empty provider settings. Expect 30 points, CRITICAL, bank and 1930 advice, UPI and SMS in the draft, and placeholders for date and amount. Select Telugu or Tenglish to show translated dashboard guidance. General Gemini chat, Live and external checks require connectivity. If FastAPI is also down, only the previously cached interface and emergency contacts remain.

## What problem are we solving?

A senior citizen may receive a message threatening to suspend a bank account. They may struggle to explain the incident in English or decide whether to call a bank, save evidence or complete a form. We designed the prototype for people with limited digital literacy, including Telugu speakers and families helping them.

**What distinguishes it** — The citizen can start by speaking, answer a short follow-up, see how a decision was reached and leave with a reviewable draft. A reported loss triggers urgent action even with little evidence or no AI connection.

## How the system fits together

~~~text
Browser PWA    text / URL / image via HTTP     microphone via WebSocket
                └──────────────────────┬────────────────────────┘
                              Uvicorn + FastAPI
                     validation and temporary case
          ┌───────────────┬───────────────┬───────────────────┐
      Gemini SDK     approved URL     local risk rules    community API
      text / Live    provider APIs    plan and draft     SQLite counts
          └───────────────┴───────────────┴───────────────────┘
                   Dashboard, speech and citizen review
              Citizen may open the official portal separately
~~~

| Module | Technology and purpose |
|---|---|
| Browser interface | HTML, CSS and JavaScript in frontend. app.js handles input and consent. risk.js renders factors, corrections, plan and draft. community.js handles manual lookup and publication. |
| Installable web app | The manifest defines icons, scope and share target. sw.js caches listed static assets and previews supported shared text or links. Paste is the fallback. |
| Voice | voice.js and capture.js use Web Audio and AudioWorklet. live.py bridges WebSockets. live_check.py isolates startup failures. |
| Web service | Uvicorn runs Python FastAPI. main.py serves the app and APIs. Pydantic schemas validate inputs. Pillow checks JPEG/PNG uploads. config.py reads server settings. NGINX is optional future deployment work. |
| Agent | gemini_client.py uses Google's google-genai SDK. prompts.py, agent.py and agent_tools.py provide instructions, follow-ups, tool permissions and local emergency checks. |
| Case memory | session_manager.py uses an opaque HttpOnly cookie and bounded in-memory case history. incident_schema.py defines the allowed facts and missing questions. |
| External intelligence | threat_intel/service.py validates links and limits requests. HTTPX calls fixed VirusTotal and optional Google Safe Browsing APIs. Provider adapters normalize results. |
| Decisions | risk_rules.py defines weights. risk_engine.py calculates factors, unknowns and urgency. incident_response.py creates localized steps and a structured English draft. |
| Community and verification | community.py uses Python sqlite3 for domain counts. GitHub tracks code. pytest and Node tests check the backend and share worker. |

### Voice and agent decisions

The browser requests permission and sends 40 ms chunks of mono 16-bit PCM at 16 kHz after Live confirms setup. FastAPI forwards them through the Google SDK. It routes transcripts, tool requests and 24 kHz audio back through the session. The browser queues playback and pauses microphone transmission while speaking. Stop or leaving the page releases capture. The session has a five-minute limit. HTTPS uses WSS. Remote microphone access requires a secure origin.

The agent chooses an allowed operation, receives a result and can change its next question. For example, a click makes credential exposure relevant. A reported loss moves emergency action ahead of further questioning. FastAPI validates the name and arguments, executes the function and returns the result with the call ID. The budget is five calls per text request or voice turn. Text allows three tool rounds. Voice can fall back to basic conversation without tools if setup rejects the tool configuration.

| Allowed functions | Scope |
|---|---|
| get_incident_context, update_incident_context | Read the current case or propose constrained fields. Model suggestions alone earn no risk points. |
| check_url_reputation, lookup_community | Read recent evidence or the latest manual community count for this session. Neither accepts a domain or starts an external check. |
| assess_fraud_risk, generate_action_plan, generate_complaint_draft | Read the server calculation, protective steps or review draft. |
| get_emergency_guidance, get_reporting_guidance, get_general_safety_guidance | Return predefined advice. |

### Scoring and evidence

Add 25 for credential exposure or takeover (once), 30 for loss, 15 for a suspicious request or impersonation and 10 for ongoing contact. Count only the strongest current provider evidence, 20 for malicious indicators or 10 for suspicious indicators. An unknown result never proves safety. Community votes add zero.

Bands are LOW 0–24, MEDIUM 25–49, HIGH 50–74 and CRITICAL 75–100. Below 25 with missing evidence the app withholds the score and band. Reported loss or takeover overrides the band to CRITICAL while keeping the points visible. The number is a policy score, not a percentage chance of fraud. Phrase recognition can misread context. Review the answers on screen.

An approved URL goes to configured reputation services for existing findings. The app never browses the destination. It masks the displayed link, distinguishes unavailable services from missing evidence and limits case evidence to at most three minutes. Community results come from a separate manual lookup. The database retains the domain, first category, count, first and last timestamps and unverified status.

### Privacy and boundaries

Keep keys in the server environment. Use one browser profile per participant and Clear between incidents. Tabs in the same profile share cookies. Cases expire after 20 minutes of inactivity and disappear on restart. The app does not save raw conversations, audio or screenshots to its database. Google processes submitted content. Redact screenshots and never supply passwords, PINs, OTPs or private links. Filtering cannot catch every secret. API responses use no-store. Clear cannot erase downloads, clipboard contents or published counts.

No monitoring, automatic community publication, bank contact, government integration or official submission occurs. The citizen can open https://cybercrime.gov.in/ separately. Never imply recovery is guaranteed.

## Evidence and limitations

- **Automated** — 183 Python and 2 Node checks passed, 0 failed, 0 skipped. Coverage includes validation, languages, adaptive questions, session isolation, tool calls and rejection, local SDK WebSocket setup, provider errors, image input, risk boundaries, drafts, community controls and share handling. External responses were mocked.
- **Additional automated Chromium checks** — Localhost, clipboard and file equality, Clear, community controls, simulated share POSTs, offline shell, HTTPS at 375 pixels and WSS reaching a configuration error. These are outside the 185.
- **Team-confirmed** — Both Google Live setup checks passed on the team's computer. The presenter confirmed working microphone and playback. Earlier Gemini text connectivity was reported. No new paid request was needed in the final audit.
- **Rehearse separately** — Real model choice of tools, spoken quality in each language, a real provider response, physical phone installation and OS sharing. Tenglish uses Telugu conditioning plus prompting. Responses vary.
- **Future scope** — Validate scoring with labeled cases, test accessibility with seniors, improve multilingual evaluation, moderate community abuse and add authenticated deployment with a retention policy. Current limits are per process. This is a supervised prototype.

## Three-minute presentation script

**0:00–0:40 | The citizen**

“Imagine a caller says your bank account will be frozen unless you confirm a code immediately. You hang up, but you have already clicked a link. What should you do first? For a person under pressure, especially someone who finds English forms difficult, even describing the problem can take too long. Cyber Astra lets that person begin with a sentence in English, Telugu or a mix of both.”

**0:40–1:20 | The conversation**

“Suppose I say I received a KYC message. KYC means the identity checks banks use. The assistant can ask whether I opened the link. If I did, it can ask whether I shared sensitive information. It only needs a yes or no. Our server keeps a short case summary so I can stop speaking and continue by typing. Gemini can ask for specific tools, but our server decides which requests are allowed. The model has no function that submits a complaint.”

**1:20–2:00 | The decision**

“Here is the design choice that matters most. If I say money has left my account, I should not wait for a website check. Our Python rules immediately prioritize contacting the bank through its official number and calling India's financial cyber fraud helpline, 1930. A loss alone adds 30 points. You will still see CRITICAL because delay matters. We show the reasons so the person helping me can understand that decision. Those points are a way to prioritize action, not a prediction.”

**2:00–2:35 | The evidence**

“With permission, the app checks existing reputation reports without visiting the suspicious destination. If a service is unavailable, the app says so. Citizens can also choose to report a public domain locally. A count shows what people have reported. It cannot prove wrongdoing, and it never increases the score. We keep the sources separate so the jury can see exactly what each contributes.”

**2:35–3:00 | The handoff**

“The result is a short action plan, a list of evidence worth keeping and a complaint draft. Unknown details stay blank. The citizen checks it and decides whether to proceed. We have tested the local emergency path without cloud credentials. Let us show how a short conversation can turn into practical help.”

## Twenty likely jury questions

1. **Who benefits most?** People who prefer speaking to filling forms, including seniors and Telugu-speaking families.
2. **What makes this agentic?** Gemini chooses tools and adapts follow-ups from their results within server-enforced limits.
3. **Can Gemini invent a score?** Only the Python calculation populates the dashboard. Treat generated speech as guidance.
4. **What if the model requests a forbidden action?** FastAPI rejects unknown names and invalid arguments. There is no arbitrary execution tool.
5. **Why use Gemini Live?** It supports streamed speech, transcripts and function calls in one session.
6. **Is Tenglish a separate model?** No. A language instruction asks for natural Telugu mixed with English.
7. **Can I switch from voice to typing?** Yes, stop voice first and use the same browser session.
8. **What happens if internet access fails?** With the local server running, recognized loss reports still trigger guidance. General AI and provider queries require connectivity.
9. **Why is 30 critical?** A reported loss overrides the usual band because further transfers may be preventable.
10. **How accurate is the score?** The rules are repeatable. Real-world accuracy has not been measured on a labeled population.
11. **What if two providers flag one URL?** Only the strongest result contributes points.
12. **Does a clean lookup prove safety?** No. A new scam may have no existing report.
13. **Can attackers inflate community counts?** They can try. Rate limits and duplicate checks reduce abuse. Counts remain unverified and outside scoring.
14. **What leaves the device?** Submitted inputs reach FastAPI. AI requests may reach Google. Approved links may reach configured reputation providers.
15. **How are secrets protected?** Keys stay server-side and local settings are ignored by Git. Citizens should redact private data before sharing.
16. **Can it read incoming messages?** No. The citizen must type, speak, upload or explicitly share content.
17. **Does it file an official complaint?** No. It prepares a draft. The citizen reviews and submits independently.
18. **Why SQLite?** It gives this single-server demo persistent counts without another database service.
19. **What has actually been proven?** Automated software checks, local browser flows and team-confirmed Live startup and audio. Real-world fraud prevention outcomes remain unmeasured.
20. **Would you launch publicly today?** No. We would first add access controls, operational monitoring, abuse moderation and independent privacy and accessibility reviews.
