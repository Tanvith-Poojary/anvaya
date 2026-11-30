from datetime import date
from app.parser import DeterministicVoiceParser, KnownBeneficiary


KNOWN = [
    KnownBeneficiary(id="BEN-001", name="Lakshmi", category="maternal_health", pregnancy_months=7),
    KnownBeneficiary(id="BEN-002", name="Meena", category="maternal_health", pregnancy_months=5),
    KnownBeneficiary(id="BEN-003", name="Ravi", category="child_health"),
]


def test_core_lakshmi_visit_parsing():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)  # Saturday
    res = parser.parse(
        "I visited Lakshmi today. She is seven months pregnant and needs a check-up on Friday.",
        language="en-IN",
        known_beneficiaries=KNOWN,
        recognition_confidence=0.94,
        reference_date=ref,
    )
    assert res.intent == "record_visit"
    assert res.clarification_needed is False
    assert res.confirmation_required is True
    assert res.confidence_warning is False
    assert res.visit_draft is not None
    assert res.visit_draft.beneficiary_name == "Lakshmi"
    assert res.visit_draft.beneficiary_exists is True
    assert res.visit_draft.visit_date == "2026-11-28"
    assert res.visit_draft.pregnancy_months == 7
    assert res.visit_draft.visit_category == "maternal_health"
    assert res.visit_draft.follow_up_date == "2026-12-04"
    assert (
        res.spoken_reply
        == "I understood that you visited Lakshmi today. She is seven months pregnant and needs a follow-up on Friday. Should I save this visit?"
    )


def test_relative_dates_yesterday_tomorrow_and_in_days():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)

    res1 = parser.parse(
        "Visited Meena yesterday, follow-up tomorrow",
        language="en-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert res1.clarification_needed is False
    assert res1.visit_draft is not None
    assert res1.visit_draft.visit_date == "2026-11-27"
    assert res1.visit_draft.follow_up_date == "2026-11-29"

    res2 = parser.parse(
        "Visited Ravi today, check-up in 3 days",
        language="en-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert res2.visit_draft is not None
    assert res2.visit_draft.follow_up_date == "2026-12-01"
    assert res2.visit_draft.visit_category == "child_health"


def test_confirmation_intents():
    parser = DeterministicVoiceParser()
    assert (
        parser.parse("Yes, save it.", awaiting_confirmation=True, known_beneficiaries=KNOWN).intent
        == "confirmation_yes"
    )
    assert (
        parser.parse("No, change it.", awaiting_confirmation=True, known_beneficiaries=KNOWN).intent
        == "confirmation_no"
    )
    assert (
        parser.parse("Repeat that.", awaiting_confirmation=True, known_beneficiaries=KNOWN).intent
        == "confirmation_repeat"
    )


def test_missing_name_unclear_date_and_unrelated():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)

    missing_name = parser.parse(
        "I visited someone today and she is five months pregnant.",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert missing_name.clarification_needed is True
    assert "beneficiary_name" in missing_name.missing_fields

    unclear_followup = parser.parse(
        "I visited Lakshmi today and she needs a follow-up someday.",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert unclear_followup.clarification_needed is True
    assert "follow_up_date" in unclear_followup.missing_fields

    unrelated = parser.parse(
        "What is the weather forecast for tomorrow?",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert unrelated.intent == "unrelated"
    assert unrelated.clarification_needed is True


def test_low_confidence_and_mixed_language():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)
    res = parser.parse(
        "Aaj Lakshmi ka visit kiya today, 7 months pregnant, Friday follow up",
        language="hi-IN",
        known_beneficiaries=KNOWN,
        recognition_confidence=0.45,
        reference_date=ref,
    )
    assert res.confidence_warning is True
    assert res.mixed_language_detected is True
    assert res.visit_draft is not None
    assert res.visit_draft.beneficiary_name == "Lakshmi"


def test_kannada_and_hindi_visit_and_queries():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)

    kn_visit = parser.parse(
        "ನಾನು ಇಂದು ಲಕ್ಷ್ಮಿಯನ್ನು ಭೇಟಿಯಾದೆ. ಅವಳು ಏಳು ತಿಂಗಳ ಗರ್ಭಿಣಿ ಮತ್ತು ಶುಕ್ರವಾರ ತಪಾಸಣೆ ಬೇಕು.",
        language="kn-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert kn_visit.intent == "record_visit"
    assert kn_visit.clarification_needed is False
    assert kn_visit.visit_draft is not None
    assert kn_visit.visit_draft.beneficiary_name == "Lakshmi"
    assert kn_visit.visit_draft.pregnancy_months == 7
    assert kn_visit.visit_draft.follow_up_date == "2026-12-04"

    assert (
        parser.parse("Who needs a follow-up this week?", known_beneficiaries=KNOWN).intent
        == "query_followups_week"
    )
    assert (
        parser.parse("Give me a summary of today's visits.", known_beneficiaries=KNOWN).intent
        == "query_today_summary"
    )
    q_ben = parser.parse("Show me Lakshmi's details.", known_beneficiaries=KNOWN)
    assert q_ben.intent == "query_beneficiary"
    assert q_ben.query_result == {"target_name": "Lakshmi"}
    assert (
        parser.parse("Show my recent visits.", known_beneficiaries=KNOWN).intent
        == "query_recent_visits"
    )
    assert (
        parser.parse("What are my pending reminders?", known_beneficiaries=KNOWN).intent
        == "query_pending_reminders"
    )


def test_additional_indian_regional_languages():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)

    # Tamil
    ta_res = parser.parse(
        "இன்று லட்சுமி 7 மாத கர்ப்பிணி வெள்ளி பரிசோதனை",
        language="ta-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert ta_res.intent == "record_visit"
    assert ta_res.visit_draft is not None
    assert ta_res.visit_draft.beneficiary_name == "Lakshmi"
    assert ta_res.visit_draft.pregnancy_months == 7
    assert ta_res.visit_draft.follow_up_date == "2026-12-04"
    assert "சேமிக்கவா" in ta_res.spoken_reply

    # Telugu
    te_res = parser.parse(
        "ఈరోజు లక్ష్మి ఏడు నెలల గర్భవతి శుక్రవారం పరీక్ష",
        language="te-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert te_res.visit_draft is not None
    assert te_res.visit_draft.beneficiary_name == "Lakshmi"
    assert te_res.visit_draft.pregnancy_months == 7
    assert "సేవ్ చేయాలా" in te_res.spoken_reply

    # Bengali
    bn_res = parser.parse(
        "আজ লক্ষ্মী সাত মাসের গর্ভবতী শুক্রবার",
        language="bn-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert bn_res.visit_draft is not None
    assert bn_res.visit_draft.beneficiary_name == "Lakshmi"
    assert bn_res.visit_draft.pregnancy_months == 7
    assert "সেভ" in bn_res.spoken_reply


def test_voice_field_correction_and_immunisation_in_weeks():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)  # Saturday

    corr = parser.parse(
        "Change follow-up to Monday and 6 months pregnant",
        language="en-IN",
        known_beneficiaries=KNOWN,
        awaiting_confirmation=True,
        reference_date=ref,
    )
    assert corr.intent == "confirmation_update"
    assert corr.visit_draft is not None
    assert corr.visit_draft.follow_up_date == "2026-11-30"
    assert corr.visit_draft.pregnancy_months == 6

    imm = parser.parse(
        "Gave Ravi polio drops today, next vaccine in 4 weeks",
        language="en-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert imm.intent == "record_visit"
    assert imm.visit_draft is not None
    assert imm.visit_draft.beneficiary_name == "Ravi"
    assert imm.visit_draft.visit_category == "immunisation"
    assert imm.visit_draft.follow_up_date == "2026-12-26"


def test_clinical_vitals_bp_ifa_and_danger_signs():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)

    res = parser.parse(
        "I visited Lakshmi today. BP is 145 over 95, gave 30 iron tablets, she has swelling, follow-up on Friday.",
        language="en-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert res.intent == "record_visit"
    assert res.visit_draft is not None
    assert res.visit_draft.blood_pressure == "145/95"
    assert res.visit_draft.ifa_tablets == 30
    assert "High BP (145/95)" in res.visit_draft.danger_signs
    assert "Swelling / Edema" in res.visit_draft.danger_signs
    assert res.visit_draft.risk_level == "high"
    assert "above standard range" in res.spoken_reply


def test_kanglish_and_new_voice_commands():
    parser = DeterministicVoiceParser()
    ref = date(2026, 11, 28)  # Saturday

    kanglish = parser.parse(
        "Lakshmi ge next Friday checkup ide, reminder haaku.",
        language="kn-IN",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert kanglish.intent == "record_visit"
    assert kanglish.mixed_language_detected is True
    assert kanglish.clarification_needed is False
    assert kanglish.visit_draft is not None
    assert kanglish.visit_draft.beneficiary_name == "Lakshmi"
    assert kanglish.visit_draft.follow_up_date == "2026-12-04"

    tmrw = parser.parse("Who needs a follow-up tomorrow?", known_beneficiaries=KNOWN)
    assert tmrw.intent == "query_followups_tomorrow"

    rep = parser.parse("Generate my weekly report.", known_beneficiaries=KNOWN)
    assert rep.intent == "query_weekly_report"

    done_cmd = parser.parse("Mark Meena's follow-up as completed.", known_beneficiaries=KNOWN)
    assert done_cmd.intent == "voice_complete_followup"
    assert done_cmd.query_result == {"target_name": "Meena"}

    upd_cmd = parser.parse(
        "Correct Lakshmi's last visit: change follow-up to Monday",
        known_beneficiaries=KNOWN,
        reference_date=ref,
    )
    assert upd_cmd.intent == "voice_update_visit"
    assert upd_cmd.visit_draft is not None
    assert upd_cmd.visit_draft.beneficiary_name == "Lakshmi"
    assert upd_cmd.visit_draft.follow_up_date == "2026-11-30"




