"""Pure scoring from explicit facts and normalized reports. No model or network calls."""
import time

from .risk_rules import WEIGHTS, SUSPICIOUS, band
from .risk_schema import Assessment, Factor
from .threat_intel.schemas import Evidence, Status

COPY = {
    "unknown": ("More information is needed. Missing facts do not mean low risk.",
                "ఇంకా సమాచారం కావాలి. వివరాలు లేకపోతే ప్రమాదం తక్కువ అని కాదు.",
                "Inka details kavali. Details lekapothe risk takkuva ani kaadu."),
    "score": ("Known factors add up to {n} points. This is not a probability or safety guarantee.",
              "తెలిసిన అంశాలకు మొత్తం {n} పాయింట్లు. ఇది శాతం లేదా భద్రతకు హామీ కాదు.",
              "Telisina factors ki {n} points. Idi percentage kaadu, safety guarantee ledu."),
    "urgent": ("Reported loss or takeover requires urgent action regardless of points.",
               "డబ్బు నష్టం లేదా ఖాతా దుర్వినియోగం వల్ల పాయింట్లతో సంబంధం లేకుండా వెంటనే చర్య తీసుకోండి.",
               "Money loss leda account takeover valla points tho sambandham lekunda ventane action teesukondi."),
    "bank": ("Call your bank's official number and 1930 now. Preserve transaction evidence.",
             "వెంటనే బ్యాంకు అధికారిక నంబరుకు, 1930కి కాల్ చేయండి. లావాదేవీ ఆధారాలు దాచండి.",
             "Ventane bank official number ki, 1930 ki call cheyandi. Evidence save cheyandi."),
    "secure": ("Use a trusted device to recover the account, change passwords and sign out other sessions.",
               "నమ్మకమైన పరికరంలో ఖాతాను తిరిగి పొందండి. పాస్‌వర్డ్ మార్చి ఇతర సెషన్లను ఆపండి.",
               "Trusted device lo account recover chesi password marchandi. Other sessions sign out cheyandi."),
    "stop": ("End contact now. Do not transfer money or install apps.",
             "వెంటనే సంప్రదింపులు ఆపండి. డబ్బు పంపకండి. యాప్‌లు ఇన్‌స్టాల్ చేయకండి.",
             "Contact aapandi. Money pampakandi. Apps install cheyakandi."),
    "verify": ("Avoid links and verify independently through the official app. Never share codes.",
               "లింకులు తెరవకండి. అధికారిక యాప్‌లో నిర్ధారించుకోండి. కోడ్‌లు చెప్పకండి.",
               "Links open cheyakandi. Official app lo verify cheyandi. Codes share cheyakandi."),
}


def assess(case, language=None, now=None):
    index = {"english": 0, "telugu": 1, "tenglish": 2}[language or case.language]
    facts = case.reported
    factors, missing = [], []
    for key, answer in facts.model_dump().items():
        source, detail = "citizen", "yes" if answer else "no"
        if answer is None:
            missing.append(key)
            source, detail = "unknown", "unknown"
            if key in case.inferred:
                source, detail = "AI", "unconfirmed"
        # A takeover and credential exposure share one points bucket.
        points = WEIGHTS.get(key, 0) if answer else 0
        if key == "takeover" and answer and not facts.shared:
            points = WEIGHTS["shared"]
        factors.append(Factor(key=key, points=points, source=source, evidence=detail))

    link = case.link_seen or case.evidence is not None or case.incident.clicked is True or case.incident.category in {"link", "phishing"} or case.incident.requested == "click"
    if link:
        clock = time.monotonic() if now is None else now
        reports = []
        if case.evidence and clock < case.evidence_until:
            reports = Evidence.model_validate(case.evidence).findings
        # Use the strongest single result even if several engines flag the same URL.
        values = {Status.MALICIOUS: WEIGHTS["reputation"], Status.SUSPICIOUS: SUSPICIOUS}
        strongest = max(reports, key=lambda item: values.get(item.status, 0), default=None)
        if not strongest or not values.get(strongest.status):
            missing.append("reputation")
        for item in reports:
            factors.append(Factor(key="reputation", source="provider",
                points=values.get(item.status, 0) if item is strongest else 0,
                evidence=f"{item.provider}: {item.status.value}"))
        if not reports:
            factors.append(Factor(key="reputation", points=0, source="unknown", evidence="unknown"))

    total = sum(f.points for f in factors)
    emergency = bool(facts.lost_money or facts.takeover)
    sufficient = emergency or total >= 25 or not missing
    level = ("CRITICAL" if emergency else band(total)) if sufficient else None
    actions = []
    if emergency:
        actions.append("bank")
    if facts.ongoing:
        actions.append("stop")
    if facts.shared or facts.takeover:
        actions.append("secure")
    actions.append("verify")
    count = len(type(facts).model_fields) + int(link)
    reason = "urgent" if emergency else "score" if sufficient else "unknown"
    return Assessment(score=total if sufficient else None, level=level,
        status="ASSESSED" if sufficient else "INSUFFICIENT_DATA", factors=factors,
        missing=missing, completeness=f"{count-len(missing)}/{count}",
        emergency_override=emergency, actions=[COPY[k][index] for k in actions],
        explanation=COPY[reason][index].format(n=total), answers=facts)
