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
  if (type === "turn") { current = {}; return; }
  if (!["user","assistant"].includes(type) || !text) return;
  current[type] ??= add(type, "");
  current[type].textContent += text;
  log.scrollTop = log.scrollHeight;
}
$("clear").onclick = async () => {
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
  log.replaceChildren(log.firstElementChild);
  current = {};
  resetFile();
  message.value = "";
  notice("");
};
function lock(value) {
  language.disabled = value;
  for (const node of [...modes, message, $("file"), $("send"), $("clear")]) node.disabled = value;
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
    status("Mic off", reason || "Describe what happened in your own words.");
  });
  if (language.disabled) stopVoice = stop;
};
window.addEventListener("pagehide", () => stopVoice?.());
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stopVoice?.("Voice stopped when you left the page.");
});

function resetFile() {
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
  notice(mode === "link" ? "Only the link text is examined. No reputation check." :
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
    try {
      const url = new URL(text);
      if (!/^https?:\/\/\S+$/i.test(text) || url.username || url.password || text.length > 1800) throw Error();
    } catch { return notice("Use a full HTTP or HTTPS link without credentials or spaces."); }
  }
  busy = true;
  lock(true);
  notice("Waiting for Gemini…");
  try {
    const path = "/api/" + mode + (file ? "?language=" + language.value : "");
    const res = await fetch(path, {
      method:"POST", headers:{"Content-Type":file?.type || "application/json"},
      body:file || JSON.stringify({message:text, language:language.value}),
      signal:AbortSignal.timeout(30000)
    });
    const data = await res.json();
    if (!res.ok || !data.response) return notice(data.detail || "No reply. Please retry.");
    add("user", file ? "Screenshot sent" : text);
    add("assistant", data.response);
    message.value = "";
    resetFile();
    notice("");
  } catch { notice("No reply. Check the backend connection and retry."); }
  finally { busy = false; lock(false); }
};
