import {refreshRisk, clearRisk} from "./risk.js";
import {voiceSession} from "./voice.js";

const $ = id => document.getElementById(id);
const language = $("language"), message = $("message"), log = $("log");
const modes = document.querySelectorAll("[data-mode]");
let mode = "chat", busy = false, stopVoice, file, previewURL;
let current = {};
const notice = text => $("notice").textContent = text;

for (let i = 0; i < 89; i++) {
  const bar = document.createElement("i");
  const x = Math.min(i, 88-i);
  bar.style.height = (6 + (Math.sin(x * .19) ** 4 * 86 + 16) *
    (.56 + .41 * Math.cos(x * 1.84))) + "px";
  $("waves").append(bar);
}
async function health() {
  let online = false;
  try { online = (await fetch("/health", {signal:AbortSignal.timeout(5000)})).ok; }
  catch { /* Text and voice actions offer a retry. */ }
  $("connection").textContent = online ? "Backend connected" : "Backend offline";
  $("connection").classList.toggle("online", online);
}
health();
setInterval(health, 30000);

function add(role, text) {
  const entry = document.createElement("div");
  entry.className = "entry " + role;
  if (role === "assistant") entry.append(log.querySelector("svg").cloneNode(true));
  const box = document.createElement("div"), title = document.createElement("strong");
  title.textContent = role === "user" ? "You" : "Cyber Astra";
  const p = document.createElement("p");
  p.lang = language.value === "telugu" ? "te" : "en";
  p.textContent = text;
  box.append(title, p);
  entry.append(box);
  log.append(entry);
  log.scrollTop = log.scrollHeight;
  return p;
}
function transcript({type, text}) {
  if (type === "turn") { current = {}; refreshRisk(); return; }
  if (!["user","assistant"].includes(type) || !text) return;
  current[type] ??= add(type, "");
  current[type].textContent += text;
  log.scrollTop = log.scrollHeight;
}
$("clear").onclick = async () => {
  message.value = "";
  resetConsent();
  busy = true;
  lock(true);
  try {
    const result = await fetch("/api/session", {method:"DELETE", signal:AbortSignal.timeout(5000)});
    if (!result.ok) throw Error();
  } catch {
    return notice("Unable to clear the server session. Check the connection and retry.");
  } finally {
    busy = false;
    lock(false);
  }
  clearRisk();
  $("domain").value = ""; $("publish").checked = false; $("reports").replaceChildren();
  log.replaceChildren(log.firstElementChild);
  current = {};
  resetFile();
  message.value = "";
  notice("");
};
function lock(value) {
  language.disabled = value;
  for (const node of [...modes, $("consent"), message, $("file"), $("send"), $("clear")]) node.disabled = value;
  $("start").disabled = $("orb").disabled = busy;
}
function status(label, hint) {
  $("state").textContent = label;
  $("hint").textContent = hint;
  $("ready").textContent = label === "Mic off" ? "Tap to speak" : label;
}
function voiceUI(active) {
  lock(active);
  document.querySelector(".voice").classList.toggle("active", active);
  const label = active ? "Stop voice session" : "Start voice session";
  $("start").querySelector("span").textContent = label;
  $("orb").setAttribute("aria-label", label);
}
$("start").onclick = $("orb").onclick = () => {
  if (stopVoice) return stopVoice();
  current = {};
  voiceUI(true);
  const stop = voiceSession(language.value, status, transcript, reason => {
    stopVoice = null;
    voiceUI(false);
    refreshRisk();
    status("Mic off", reason || "Describe what happened in your own words.");
  });
  if (language.disabled) stopVoice = stop;
};
window.addEventListener("pagehide", () => stopVoice?.());
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stopVoice?.("Voice stopped when you left the page.");
});

// The checkbox applies to one exact input. Never put a submitted URL in the log.
const copy = {
  english: ["I agree to share this public URL with configured reputation services (VirusTotal and optionally Google Safe Browsing), and the findings with Gemini. No private links.",
    "Approve sharing first.", "Checking existing reports…", "Provider evidence", "AI explanation", "Safety steps",
    "Malicious indicators", "Suspicious indicators", "No known threat found", "Not enough data", "Provider unavailable",
    "Report unavailable", "Report available", "Checked", "Analyzed", "Harmless", "Undetected"],
  telugu: ["ఈ పబ్లిక్ లింక్‌ను VirusTotal, అవసరమైతే Google Safe Browsingతో, ఫలితాలను Geminiతో పంచుకోవడానికి అంగీకరిస్తున్నాను. వ్యక్తిగత లింకులు వద్దు.",
    "ముందుగా అనుమతి ఇవ్వండి.", "నివేదికలు చూస్తున్నాం…", "సేవల ఫలితాలు", "AI వివరణ", "రక్షణ చర్యలు",
    "హానికర సంకేతాలు", "అనుమానాస్పద సంకేతాలు", "తెలిసిన ముప్పు కనిపించలేదు", "సమాచారం సరిపోలేదు", "సేవ అందుబాటులో లేదు",
    "నివేదిక లేదు", "నివేదిక ఉంది", "తనిఖీ", "విశ్లేషణ", "హాని లేదన్నవి", "గుర్తించనివి"],
  tenglish: ["Ee public link ni VirusTotal, optional Google Safe Browsing tho, results ni Gemini tho share cheyadaniki oppukuntunnanu. Private links vaddu.",
    "Munduga permission ivvandi.", "Reports check chestunnam…", "Provider results", "AI vivarana", "Safety steps",
    "Haani signals", "Suspicious signals", "Known threat kanapadaledu", "Data saripoledu", "Service available ledu",
    "Report ledu", "Report undi", "Check time", "Analysis time", "Harmless", "Detect kaaledu"]
};
const statuses = ["MALICIOUS_INDICATORS_FOUND", "SUSPICIOUS_INDICATORS_FOUND",
  "NO_KNOWN_THREAT_FOUND", "INSUFFICIENT_DATA", "PROVIDER_UNAVAILABLE"];
function resetConsent() {
  $("consent").checked = false;
  $("consentText").textContent = copy[language.value][0];
}
language.addEventListener("change", () => { resetConsent(); refreshRisk(); });
message.addEventListener("input", resetConsent);
function evidenceCard(data) {
  const words = copy[data.language];
  const label = status => words[6 + statuses.indexOf(status)];
  const time = stamp => new Date(stamp).toLocaleString();
  const heading = add("assistant", data.masked_url + "\n" + words[3] + " · " +
    label(data.evidence.status) + "\n" + words[5] + " · " + data.response);
  for (const row of data.evidence.findings) {
    const lines = [row.provider + " — " + label(row.status)];
    if (row.error) {
      const errors = {
        NOT_CONFIGURED: ["No API key configured", "API కీ లేదు", "API key ledu"],
        RATE_LIMITED: ["Request limit reached", "అభ్యర్థనల పరిమితి చేరింది", "Request limit ayyindi"],
        ACCESS_DENIED: ["Check API permissions", "API అనుమతులు చూడండి", "API permissions check cheyandi"],
        TIMEOUT: ["Request timed out", "సమయం ముగిసింది", "Time ayipoyindi"]
      };
      lines.push((errors[row.error] || ["No usable reply", "సమాధానం అందలేదు", "Reply raledu"])
        [["english","telugu","tenglish"].indexOf(data.language)]);
    }
    if (row.report_available != null) lines.push(words[row.report_available ? 12 : 11]);
    if (row.counts) {
      const c = row.counts;
      lines.push(words[6]+" "+c.malicious+" · "+words[7]+" "+c.suspicious,
        words[15]+" "+c.harmless+" · "+words[16]+" "+c.undetected);
    }
    if (row.categories?.length) lines.push(row.categories.join(", ").replaceAll("_"," "));
    if (row.analysis_at) lines.push(words[14]+" "+time(row.analysis_at));
    lines.push(words[13]+" "+time(row.checked_at));
    const item = add("assistant", lines.join("\n"));
    item.className = "evidence" + (statuses.indexOf(row.status) < 2 ? " alert" : "");
    if (row.categories?.length) item.append(document.createElement("br"), ...Array.from(
      $("attribution").childNodes, node => node.cloneNode(true)));
  }
  if (data.explanation) add("assistant", words[4]+"\n"+data.explanation);
  log.scrollTop += heading.closest(".entry").getBoundingClientRect().top - log.getBoundingClientRect().top - 10;
}

function resetFile() {
  resetConsent();
  if (previewURL) URL.revokeObjectURL(previewURL);
  file = previewURL = null;
  $("file").value = "";
  $("preview").hidden = true;
  $("preview").removeAttribute("src");
}
for (const button of modes) button.onclick = () => {
  if (mode === button.dataset.mode) return;
  mode = button.dataset.mode;
  for (const tab of modes) tab.setAttribute("aria-pressed", tab === button);
  resetFile();
  message.value = "";
  $("permission").hidden = mode !== "link";
  if (mode === "link") {
    $("attribution").hidden = false;
    fetch("/api/reputation/providers").then(r => r.json()).then(p => {
      $("attribution").hidden = !p.google;
    }).catch(() => {});
  }
  notice(
    mode === "screenshot" ? "Hide personal details before sending to Gemini." : "");
  $("upload").hidden = mode !== "screenshot";
  message.hidden = !$("upload").hidden;
  message.placeholder = mode === "link" ? "Paste an https:// or http:// link" : "Type your message here…";
  message.setAttribute("aria-label", mode === "link" ? "Suspicious URL" : "Your message");
  if (!message.hidden) message.focus();
};
$("file").onchange = async () => {
  const selected = $("file").files[0];
  resetFile();
  if (!selected) return;
  if (!["image/jpeg","image/png"].includes(selected.type) || selected.size > 3145728)
    return notice("Choose a PNG or JPEG up to 3 MB.");
  const url = previewURL = URL.createObjectURL(selected);
  const image = $("preview");
  image.src = url;
  try {
    await image.decode();
    if (previewURL !== url) return;
    if (image.naturalWidth * image.naturalHeight > 8000000) throw Error();
    image.hidden = false;
    file = selected;
    notice("Check for personal details before sending to Gemini.");
  } catch {
    if (previewURL === url) { resetFile(); notice("Choose a valid image up to 8 megapixels."); }
  }
};
message.onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    $("form").requestSubmit();
  }
};
$("form").onsubmit = async event => {
  event.preventDefault();
  if (busy || stopVoice) return;
  const text = message.value.trim();
  if (mode === "screenshot" && !file) return notice("Select a screenshot first.");
  if (mode !== "screenshot" && !text) return notice("Enter a message or link first.");
  if (mode === "link") {
    if (!$("consent").checked) return notice(copy[language.value][1]);
    if (message.value !== text) return notice("Remove spaces around the URL.");
    try {
      const url = new URL(text);
      if (!/^https?:\/\/\S+$/i.test(text) || url.username || url.password || text.length > 1800) throw Error();
    } catch { return notice("Use a full HTTP or HTTPS link without credentials or spaces."); }
  }
  busy = true;
  lock(true);
  notice(mode === "link" ? copy[language.value][2] : "Waiting for Gemini…");
  try {
    const path = "/api/" + mode + (file ? "?language=" + language.value : "");
    const res = await fetch(path, {
      method:"POST", headers:{"Content-Type":file?.type || "application/json"},
      body:file || JSON.stringify({message:text, language:language.value, consent:mode === "link" ? $("consent").checked : undefined}),
      signal:AbortSignal.timeout(30000)
    });
    const data = await res.json();
    if (!res.ok || !data.response) return notice(data.detail || "No reply. Please retry.");
    if (data.evidence) evidenceCard(data);
    else {
      add("user", file ? "Screenshot sent" : mode === "link" ? "URL" : text);
      add("assistant", data.response);
    }
    message.value = "";
    resetFile();
    notice("");
  } catch { notice("No reply. Check the backend connection and retry."); }
  finally { resetConsent(); busy = false; lock(false); refreshRisk(); }
};

import "./community.js";
const shared = document.documentElement.dataset.shared;
if (shared) {
  delete document.documentElement.dataset.shared;
  const value = decodeURIComponent(shared);
  if (/^https?:\/\//i.test(value)) document.querySelector('[data-mode="link"]').click();
  message.value = value;
  message.focus();
  notice("Review shared content and remove private details. Press Send to confirm or Clear to discard.");
}
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => notice("Offline mode unavailable. Paste links in URL mode."));
}
