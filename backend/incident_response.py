"""Read-only assistance from one case. Never copy chat history into a complaint."""
from .risk_engine import COPY, assess
from .risk_schema import Assessment


class Dashboard(Assessment):
    plan: dict[str, list[str]]
    draft: str


def generate_action_plan(case, risk=None, language=None):
    lang = language or case.language
    i = ("english", "telugu", "tenglish").index(lang)
    risk = risk or assess(case, lang)
    incident = case.incident
    steps = risk.actions.copy()
    financial = incident.category in {"upi_payment", "bank_kyc", "investment"} or incident.requested == "payment"
    if not risk.emergency_override and (financial or incident.lost_money):
        steps.insert(0, COPY["bank"][i])
    if risk.level in {"HIGH", "CRITICAL"} and not case.reported.ongoing:
        steps.insert(int(steps[0] == COPY["bank"][i]), COPY["stop"][i])
    if incident.category == "fake_support" or incident.requested == "install":
        steps.append(("Refuse remote access.", "రిమోట్ యాక్సెస్ ఇవ్వకండి.", "Remote access ivvakandi.")[i])
    evidence = [("Save original messages, call logs and timestamps privately.",
                 "సందేశాలు, కాల్ వివరాలు, సమయాలు భద్రంగా దాచండి.",
                 "Messages, call logs, timings private ga save cheyandi.")[i]]
    if case.reported.lost_money:
        evidence.append(("Keep bank receipts and transaction IDs.", "రసీదులు, లావాదేవీ ఐడీలు దాచండి.",
                         "Receipts, transaction IDs save cheyandi.")[i])
    if any(f.source == "provider" and f.points for f in risk.factors):
        evidence.append(("Save the URL warning without opening the link.",
                         "లింక్ తెరవకుండా హెచ్చరికను దాచండి.", "Link open cheyakunda warning save cheyandi.")[i])
    return {"immediate": steps, "evidence": evidence, "reporting": [REPORT[lang]]}


def generate_complaint_draft(case, risk=None):
    risk = risk or assess(case)
    facts = case.reported
    incident = case.incident
    missing = "[add if known]"
    category = incident.category.replace("_", " ") if incident.category != "unknown" and "category" not in case.inferred else missing
    channel = None if "channel" in case.inferred else incident.channel
    description = " ".join(sentence for key, sentence in (
        ("lost_money", "Financial loss reported."), ("shared", "Credentials exposed."),
        ("takeover", "Account takeover reported."), ("ongoing", "Contact ongoing."),
        ("request", "Suspicious request or impersonation reported."),
    ) if getattr(facts, key))
    loss = {True: "Yes [add amount]", False: "No", None: missing}[facts.lost_money]
    findings = [f.evidence for f in risk.factors if f.source == "provider"]
    return {"draft": "\n".join([
        "CYBERCRIME COMPLAINT DRAFT — Citizen review required. Nothing submitted.",
        "Verify every detail. Omit passwords, OTPs and PINs.",
        f"Suspected category (verify): {category}",
        f"Incident description: {description or '[describe what happened]'}",
        f"Date: {missing}",
        f"Communication channel (verify): {channel or missing}",
        f"Financial loss: {loss}",
        "Relevant evidence: " + " | ".join(findings + ["[list available records]"]),
        f"Actions already taken: {missing}",
    ])}


def dashboard(case, language=None):
    risk = assess(case, language)
    return Dashboard(**risk.model_dump(), plan=generate_action_plan(case, risk, language),
                     **generate_complaint_draft(case, risk))


REPORT = {
    "english": "Report at https://cybercrime.gov.in. For financial fraud call 1930 and contact your bank immediately. You must review and submit the report yourself.",
    "telugu": "https://cybercrime.gov.in లో మీరే వివరాలు చూసి ఫిర్యాదు చేయండి. డబ్బు పోతే వెంటనే 1930కి, మీ బ్యాంకుకి కాల్ చేయండి.",
    "tenglish": "https://cybercrime.gov.in lo details check chesi meere report cheyandi. Money fraud ayithe ventane 1930 ki, mee bank ki call cheyandi.",
}
