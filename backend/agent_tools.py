"""The only actions available to Gemini. All are local and session-scoped."""
import time

from google.genai import types
from pydantic import ValidationError

from .incident_schema import Update
from .risk_engine import assess

DESCRIPTIONS = {
    "assess_fraud_risk": "Read the deterministic assessment of this case. No arguments. Never provide a score or facts.",
    "check_url_reputation": "Read the latest approved URL evidence in this case. No arguments. Never supply a URL.",
    "get_incident_context": "Read the current provisional incident and unanswered fields.",
    "update_incident_context": "Record only explicit facts and tentative category/intent. Omit unknown fields.",
    "get_emergency_guidance": "Immediate action if funds were transferred or deducted.",
    "get_reporting_guidance": "How the citizen can report cybercrime in India.",
    "get_general_safety_guidance": "Preventive advice for the current suspected scam.",
}
EMERGENCY = {
    "english": "Contact your bank immediately using its official number to block further transfers. Call 1930 now. Keep transaction evidence and report at https://cybercrime.gov.in. Never share an OTP or PIN.",
    "telugu": "వెంటనే మీ బ్యాంకు అధికారిక నంబరుకు కాల్ చేసి మరిన్ని లావాదేవీలు ఆపమని అడగండి. ఇప్పుడే 1930కు కాల్ చేయండి. ఆధారాలు దాచండి. https://cybercrime.gov.in లో ఫిర్యాదు చేయండి. OTP లేదా PIN చెప్పకండి.",
    "tenglish": "Ventane mee bank official number ki call chesi transfers aapamani adagandi. Ippude 1930 ki call cheyandi. Evidence save chesi https://cybercrime.gov.in lo report cheyandi. OTP, PIN evariki cheppakandi.",
}
REPORT = {
    "english": "Report at https://cybercrime.gov.in. For financial fraud call 1930 and contact your bank immediately. You must review and submit the report yourself.",
    "telugu": "https://cybercrime.gov.in లో మీరే వివరాలు చూసి ఫిర్యాదు చేయండి. డబ్బు పోతే వెంటనే 1930కి, మీ బ్యాంకుకి కాల్ చేయండి.",
    "tenglish": "https://cybercrime.gov.in lo details check chesi meere report cheyandi. Money fraud ayithe ventane 1930 ki, mee bank ki call cheyandi.",
}


def declarations():
    # The SDK needs optional properties without Pydantic's nullable unions.
    fields = {}
    for key, spec in Update.model_json_schema()["properties"].items():
        fields[key] = types.Schema(**spec["anyOf"][0])
    return [types.Tool(function_declarations=[
        types.FunctionDeclaration(name=name, description=description,
            parameters=types.Schema(type="OBJECT", properties=fields)
            if name == "update_incident_context" else None)
        for name, description in DESCRIPTIONS.items()
    ])]


TOOLS = declarations()


def execute(case, name, args):
    if name not in DESCRIPTIONS or not isinstance(args, dict):
        raise ValueError("Invalid tool")
    if name == "update_incident_context":
        try:
            case.apply(Update.model_validate(args), inferred=True)
        except ValidationError:
            raise ValueError("Invalid facts") from None
    elif args:
        raise ValueError("Unexpected arguments")
    case.tools.append(name)
    if name == "assess_fraud_risk":
        return assess(case).model_dump(mode="json")
    if name == "check_url_reputation":
        if case.evidence and time.monotonic() < case.evidence_until:
            return case.evidence
        return {"status": "INSUFFICIENT_DATA", "action": "Use URL mode and approve a new lookup."}
    if name == "get_emergency_guidance":
        return {"advice": EMERGENCY[case.language]}
    if name == "get_reporting_guidance":
        return {"advice": REPORT[case.language]}
    if name == "get_general_safety_guidance":
        advice = {
            "digital_arrest": "End the call. Police do not demand payment by video call.",
            "account": "Use the official app to reset credentials and revoke unknown sessions.",
            "upi_payment": "Decline collect requests. Receiving money never requires a UPI PIN.",
            "fake_support": "End contact. Do not install remote access software.",
            "investment": "Stop deposits and do not pay withdrawal fees.",
            "job": "Do not pay recruitment fees. Verify the employer independently.",
            "impersonation": "Call the person back using a number you already know.",
        }.get(case.incident.category, "Do not open links. Verify through the official app.")
        return {"advice": advice, "translate_to": case.language}
    return case.context()


class ToolBudget:
    """One budget per HTTP request or voice turn, including rejected requests."""
    def __init__(self):
        self.remaining = 5

    def run(self, case, calls):
        if not calls or len(calls) > self.remaining:
            raise ValueError("Tool limit")
        self.remaining -= len(calls)
        results = []
        for call in calls:
            response = execute(case, call.name, {} if call.args is None else call.args)
            results.append(types.FunctionResponse(name=call.name, id=call.id, response=response))
        return results
