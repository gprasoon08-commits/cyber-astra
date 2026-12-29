// Only FastAPI calculates points. The browser presents facts and collects confirmations.
const panel = document.getElementById("risk");
const language = document.getElementById("language");
const labels = {
  english: {
    title:"Fraud risk assessment", levels:["Low","Medium","High","Critical","More information needed"],
    completeness:"Evidence available", urgent:"Act now", edit:"Confirm incident details", save:"Update assessment",
    fields:["Sensitive details shared","Money lost or unauthorized transaction","Suspicious request or impersonation",
      "Still in contact","Account taken over","Link reputation"],
    yes:"Yes", no:"No", unknown:"Unknown", citizen:"Your report", AI:"AI suggestion · confirm first",
    missing:"Missing", provider:"Provider", error:"Assessment unavailable. Try again after the current turn."
  },
  telugu: {
    title:"మోసం ప్రమాద అంచనా", levels:["తక్కువ","మధ్యస్థం","ఎక్కువ","అత్యవసరం","మరిన్ని వివరాలు అవసరం"],
    completeness:"లభించిన ఆధారాలు", urgent:"వెంటనే చర్య తీసుకోండి", edit:"వివరాలు నిర్ధారించండి", save:"అంచనా మార్చండి",
    fields:["రహస్య వివరాలు ఇచ్చారా","డబ్బు పోయిందా లేదా అనుమతి లేకుండా లావాదేవీ జరిగిందా","అనుమానాస్పద అభ్యర్థన లేదా వేషధారణ",
      "ఇంకా మాట్లాడుతున్నారా","ఖాతా ఇతరుల చేతిలో ఉందా","లింక్ సమాచారం"],
    yes:"అవును", no:"కాదు", unknown:"తెలియదు", citizen:"మీ సమాచారం", AI:"AI అంచనా · నిర్ధారించండి",
    missing:"తెలియనివి", provider:"సేవ", error:"అంచనా అందుబాటులో లేదు. మళ్లీ ప్రయత్నించండి."
  },
  tenglish: {
    title:"Fraud risk anchana", levels:["Takkuva","Madhyamam","Ekkuva","Atyavasaram","Inka details kavali"],
    completeness:"Dorikina evidence", urgent:"Ventane action teesukondi", edit:"Details confirm cheyandi", save:"Assessment update cheyandi",
    fields:["Private details share chesara","Money poyinda leda unauthorized transaction jariginda","Suspicious request leda impersonation",
      "Inka contact lo unnara","Account vere valla control lo unda","Link reputation"],
    yes:"Avunu", no:"Kaadu", unknown:"Teliyadu", citizen:"Mee report", AI:"AI anchana · confirm cheyandi",
    missing:"Kavalsina details", provider:"Provider", error:"Assessment raledu. Malli try cheyandi."
  }
};
const keys = ["shared","lost_money","request","ongoing","takeover","reputation"];
let revision = 0;
function node(tag, text, parent) {
  const element = document.createElement(tag);
  element.textContent = text;
  parent.append(element);
  return element;
}
export function clearRisk() {
  revision++;
  panel.replaceChildren();
  panel.hidden = true;
}
export async function refreshRisk(facts = null) {
  const id = ++revision;
  const lang = language.value, words = labels[lang];
  const field = key => words.fields[keys.indexOf(key)];
  try {
    const res = await fetch("/api/risk?language="+lang, facts ? {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({language:lang, facts})
    } : {cache:"no-store"});
    if (!res.ok) throw Error();
    const data = await res.json();
    if (id !== revision) return;
    panel.replaceChildren();
    panel.hidden = false;
    panel.lang = lang === "telugu" ? "te" : "en";
    panel.className = data.level || "unknown";
    panel.classList.toggle("urgent", data.emergency_override);
    const head = node("div","",panel);
    head.className = "riskHead";
    node("h2",words.title,head);
    const level = words.levels[["LOW","MEDIUM","HIGH","CRITICAL",null].indexOf(data.level)];
    node("strong",level + (data.score === null ? "" : " · "+data.score+"/100"),head);
    if (data.emergency_override) node("strong",words.urgent+" — "+data.plan.immediate[0],panel).setAttribute("role","alert");
    node("p",data.explanation,panel);
    showAssistance(data, lang);
    node("strong",words.completeness+" · "+data.completeness,panel);
    const rows = node("div","",panel);
    rows.className = "riskRows";
    for (const f of data.factors) {
      if (f.source === "unknown") continue;
      const row = node("div","",rows);
      const detail = f.source === "provider" ? f.evidence.replaceAll("_"," ") :
        f.source === "AI" ? words.AI : words.citizen+" · "+words[f.evidence];
      node("span",field(f.key)+" · "+detail,row);
      node("b","+"+f.points,row);
    }
    if (data.missing.length) node("p",words.missing+" · "+data.missing.map(field).join(", "),panel);
    const details = node("details","",panel);
    node("summary",words.edit,details);
    const form = node("form","",details);
    for (const [key, value] of Object.entries(data.answers)) {
      const label = node("label",field(key),form);
      const select = node("select","",label);
      select.name = key;
      select.add(new Option(words.unknown,""));
      select.add(new Option(words.yes,"yes"));
      select.add(new Option(words.no,"no"));
      select.value = value === null ? "" : value ? "yes" : "no";
      if (value === true && ["takeover","lost_money"].includes(key)) select.disabled = true;
      else if (value !== null) select.options[0].disabled = true;
    }
    const save = node("button",words.save,form);
    form.onsubmit = event => {
      event.preventDefault();
      const changes = {};
      for (const [key, answer] of new FormData(form)) {
        if (answer && data.answers[key] !== (answer === "yes")) changes[key] = answer === "yes";
      }
      if (!Object.keys(changes).length) { details.open = false; return; }
      save.disabled = true;
      refreshRisk(changes);
    };
  } catch {
    if (id === revision) { panel.hidden = false; panel.className = ""; panel.textContent = words.error; }
  }
}

function showAssistance(data, lang) {
  const labels = {
    english: ["Personalized action plan", "Act now", "Keep evidence", "Reporting", "Complaint draft · review before use", "Copy complaint", "Download .txt", "Copied", "Select and copy manually"],
    telugu: ["మీ కార్యాచరణ", "వెంటనే చేయండి", "ఆధారాలు దాచండి", "ఫిర్యాదు", "ఫిర్యాదు ముసాయిదా · తనిఖీ చేయండి", "కాపీ చేయండి", "డౌన్‌లోడ్ .txt", "కాపీ అయింది", "ఎంచుకొని కాపీ చేయండి"],
    tenglish: ["Mee action plan", "Ippude cheyandi", "Evidence dachandi", "Report cheyandi", "Complaint draft · check cheyandi", "Copy cheyandi", "Download .txt", "Copy ayyindi", "Select chesi copy cheyandi"]
  }[lang];
  node("h3", labels[0], panel);
  const {immediate, evidence, reporting} = data.plan;
  [immediate.slice(data.emergency_override ? 1 : 0), evidence, reporting].forEach((items, index) => {
    node("strong", labels[index+1], panel);
    const list = node("ul", "", panel);
    for (const item of items) node("li", item, list);
  });
  const portal = node("a", "cybercrime.gov.in", panel);
  portal.href = "https://cybercrime.gov.in/";
  portal.rel = "noreferrer noopener";
  portal.target = "_blank";
  node("a", " · 1930", panel).href = "tel:1930";
  const preview = node("details", "", panel);
  node("summary", labels[4], preview);
  const field = node("textarea", "", preview);
  field.setAttribute("aria-label", labels[4]);
  field.lang = "en";
  field.readOnly = true;
  field.rows = 12;
  field.value = data.draft;
  const copy = node("button", labels[5], preview);
  const download = node("button", labels[6], preview);
  const feedback = node("p", "", preview);
  feedback.setAttribute("role", "status");
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(field.value);
      feedback.textContent = labels[7];
    } catch {
      field.select();
      feedback.textContent = labels[8];
    }
  };
  download.onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([field.value], {type:"text/plain;charset=utf-8"}));
    link.download = "cyber-astra-draft.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  };
}
