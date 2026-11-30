from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import re
from typing import Dict, List, Optional, Protocol, Sequence, Tuple

from .models import BeneficiaryCategory, ParsedVisitDraft, VoiceParseResponse


@dataclass
class KnownBeneficiary:
    id: str
    name: str
    category: str
    pregnancy_months: Optional[int] = None


class BaseVoiceParser(Protocol):
    """Modular parser interface so an LLM-backed implementation can be swapped in later."""

    def parse(
        self,
        transcript: str,
        language: str,
        known_beneficiaries: Sequence[KnownBeneficiary],
        recognition_confidence: Optional[float] = None,
        awaiting_confirmation: bool = False,
        reference_date: Optional[date] = None,
    ) -> VoiceParseResponse:
        ...


# Number words across English and Indian regional languages
NUMBER_WORDS: Dict[str, int] = {
    "one": 1, "first": 1, "two": 2, "second": 2, "three": 3, "third": 3,
    "four": 4, "fourth": 4, "five": 5, "fifth": 5, "six": 6, "sixth": 6,
    "seven": 7, "seventh": 7, "eight": 8, "eighth": 8, "nine": 9, "ninth": 9,
    "ten": 10, "tenth": 10,
    # Hindi / Marathi (Devanagari + Roman)
    "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "panch": 5,
    "chhah": 6, "chhe": 6, "saat": 7, "sat": 7, "aath": 8, "nau": 9, "das": 10,
    "एक": 1, "दो": 2, "दोन": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "पाच": 5,
    "छह": 6, "सहा": 6, "सात": 7, "आठ": 8, "नौ": 9, "नऊ": 9, "दस": 10, "दहा": 10,
    # Kannada
    "ondu": 1, "eradu": 2, "mooru": 3, "nalku": 4, "aidu": 5,
    "aaru": 6, "elu": 7, "entu": 8, "ombattu": 9, "hattu": 10,
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5,
    "ಆರು": 6, "ಏಳು": 7, "ಎಂಟು": 8, "ಒಂಬತ್ತು": 9, "ಹತ್ತು": 10,
    # Tamil
    "ஒன்று": 1, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5,
    "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10,
    # Telugu
    "ఒకటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5,
    "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9, "పది": 10,
    # Malayalam
    "ഒന്ന്": 1, "രണ്ട്": 2, "മൂന്ന്": 3, "നാല്": 4, "അഞ്ച്": 5,
    "ആറ്": 6, "ഏഴ്": 7, "എട്ട്": 8, "ഒമ്പത്": 9, "പത്ത്": 10,
    # Gujarati
    "એક": 1, "બે": 2, "ત્રણ": 3, "ચાર": 4, "પાંચ": 5,
    "છ": 6, "સાત": 7, "આઠ": 8, "નવ": 9, "દસ": 10,
    # Bengali / Assamese
    "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5,
    "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10,
    "দুটা": 2, "তিনি": 3, "চাৰি": 4, "পাঁচটা": 5, "ছয়টা": 6, "সাতটা": 7,
    # Punjabi
    "ਇੱਕ": 1, "ਦੋ": 2, "ਤਿੰਨ": 3, "ਚਾਰ": 4, "ਪੰਜ": 5,
    "ਛੇ": 6, "ਸੱਤ": 7, "ਅੱਠ": 8, "ਨੌਂ": 9, "ਦਸ": 10,
    # Odia
    "ଏକ": 1, "ଦୁଇ": 2, "ତିନି": 3, "ଚାରି": 4, "ପାଞ୍ଚ": 5,
    "ଛଅ": 6, "ସାତ": 7, "ଆଠ": 8, "ନଅ": 9, "ଦଶ": 10,
    # Urdu
    "ایک": 1, "دو": 2, "تین": 3, "چار": 4, "پانچ": 5,
    "چھ": 6, "سات": 7, "آٹھ": 8, "نو": 9, "دس": 10,
}

WEEKDAYS: Dict[str, int] = {
    # English (Monday=0 .. Sunday=6)
    "monday": 0, "mon": 0,
    "tuesday": 1, "tue": 1, "tues": 1,
    "wednesday": 2, "wed": 2,
    "thursday": 3, "thu": 3, "thur": 3, "thurs": 3,
    "friday": 4, "fri": 4,
    "saturday": 5, "sat": 5,
    "sunday": 6, "sun": 6,
    # Hindi / Marathi Devanagari + Roman
    "somwar": 0, "somvar": 0, "सोमवार": 0,
    "mangalwar": 1, "mangalvar": 1, "मंगलवार": 1,
    "budhwar": 2, "budhvar": 2, "बुधवार": 2,
    "guruwar": 3, "guruvar": 3, "brihaspatiwar": 3, "गुरुवार": 3,
    "shukrawar": 4, "shukravar": 4, "शुक्रवार": 4,
    "shaniwar": 5, "shanivar": 5, "शनिवार": 5,
    "raviwar": 6, "ravivar": 6, "रविवार": 6,
    # Kannada
    "somavara": 0, "ಸೋಮವಾರ": 0,
    "mangalavara": 1, "ಮಂಗಳವಾರ": 1,
    "budhavara": 2, "ಬುಧವಾರ": 2,
    "guruvara": 3, "ಗುರುವಾರ": 3,
    "shukravara": 4, "ಶುಕ್ರವಾರ": 4,
    "shanivara": 5, "ಶನಿವಾರ": 5,
    "bhanuvara": 6, "ravivara": 6, "ಭಾನುವಾರ": 6, "ರವಿವಾರ": 6,
    # Tamil
    "திங்கள்": 0, "செவ்வாய்": 1, "புதன்": 2, "வியாழன்": 3,
    "வெள்ளி": 4, "வெள்ளிக்கிழமை": 4, "சனி": 5, "ஞாயிறு": 6,
    # Telugu
    "సోమవారం": 0, "మంగళవారం": 1, "బుధవారం": 2, "గురువారం": 3,
    "శుక్రవారం": 4, "శనివారం": 5, "ఆదివారం": 6,
    # Malayalam
    "തിങ്കൾ": 0, "ചൊവ്വ": 1, "ബുധൻ": 2, "വ്യാഴം": 3,
    "വെള്ളി": 4, "വെള്ളിയാഴ്ച": 4, "ശനി": 5, "ഞായർ": 6,
    # Gujarati
    "સોમવાર": 0, "મંગળવાર": 1, "બુધવાર": 2, "ગુરુવાર": 3,
    "શુક્રવાર": 4, "શનિવાર": 5, "રવિવાર": 6,
    # Bengali / Assamese
    "সোমবার": 0, "মঙ্গলবার": 1, "বুধবার": 2, "বৃহস্পতিবার": 3,
    "শুক্রবার": 4, "শনিবার": 5, "রবিবার": 6,
    "সোমবাৰ": 0, "মঙ্গলবাৰ": 1, "বুধবাৰ": 2, "বৃহস্পতিবাৰ": 3,
    "শুক্রবাৰ": 4, "শনিবাৰ": 5, "ৰবিবাৰ": 6,
    # Punjabi
    "ਸੋਮਵਾਰ": 0, "ਮੰਗਲਵਾਰ": 1, "ਬੁੱਧਵਾਰ": 2, "ਵੀਰਵਾਰ": 3,
    "ਸ਼ੁੱਕਰਵਾਰ": 4, "ਸ਼ਨਿੱਚਰਵਾਰ": 5, "ਐਤਵਾਰ": 6,
    # Odia
    "ସୋମବାର": 0, "ମଙ୍ଗଳବାର": 1, "ବୁଧବାର": 2, "ଗୁରୁବାର": 3,
    "ଶୁକ୍ରବାର": 4, "ଶନିବାର": 5, "ରବିବାର": 6,
    # Urdu
    "پیر": 0, "منگل": 1, "بدھ": 2, "جمعرات": 3,
    "جمعہ": 4, "ہفتہ": 5, "اتوار": 6,
}

WEEKDAY_ENGLISH_NAMES = [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
]

# Transliteration aliases for common Indian names across regional scripts
NAME_TRANSLITERATIONS: Dict[str, str] = {
    # Lakshmi
    "लक्ष्मी": "Lakshmi", "लक्षमी": "Lakshmi", "ಲಕ್ಷ್ಮಿ": "Lakshmi", "ಲಕ್ಷ್ಮೀ": "Lakshmi",
    "லட்சுமி": "Lakshmi", "లక్ష్మి": "Lakshmi", "ലക്ഷ്മി": "Lakshmi",
    "લક્ષ્મી": "Lakshmi", "লক্ষ্মী": "Lakshmi", "ਲਕਸ਼ਮੀ": "Lakshmi",
    "ଲକ୍ଷ୍ମୀ": "Lakshmi", "لکشمی": "Lakshmi",
    # Meena
    "मीना": "Meena", "ಮೀನಾ": "Meena", "மீனா": "Meena", "మీనా": "Meena",
    "മീന": "Meena", "મીના": "Meena", "মীনা": "Meena", "ਮੀਨਾ": "Meena",
    "ମୀନା": "Meena", "مینا": "Meena",
    # Ravi
    "रवि": "Ravi", "ರವಿ": "Ravi", "ரவி": "Ravi", "రవి": "Ravi",
    "രവി": "Ravi", "રવિ": "Ravi", "রবি": "Ravi", "ਰਵੀ": "Ravi",
    "ରବି": "Ravi", "روی": "Ravi",
    # Asha
    "आशा": "Asha", "ಆಶಾ": "Asha", "ஆஷா": "Asha", "ఆశా": "Asha",
    "ആശ": "Asha", "આશા": "Asha", "আশা": "Asha", "ਆਸ਼ਾ": "Asha",
    "ଆଶା": "Asha", "آشا": "Asha",
    # Sita
    "सीता": "Sita", "ಸೀತಾ": "Sita", "சீதா": "Sita", "సీత": "Sita",
    "സീത": "Sita", "સીતા": "Sita", "সীতা": "Sita", "ਸੀਤਾ": "Sita",
    "ସୀତା": "Sita", "سیتا": "Sita",
    # Kavya
    "काव्या": "Kavya", "ಕಾವ್ಯಾ": "Kavya", "காவ்யா": "Kavya", "కావ్య": "Kavya",
    "കാവ്യ": "Kavya", "કાવ્યા": "Kavya", "কাব্যা": "Kavya",
    "राधा": "Radha", "ರಾಧಾ": "Radha",
    "गीता": "Geeta", "ಗೀತಾ": "Geeta",
}

NON_NAME_WORDS = {
    "i", "we", "she", "he", "they", "today", "yesterday", "tomorrow", "aaj", "kal",
    "indu", "ninne", "nale", "someone", "somebody", "anyone", "nobody", "patient",
    "beneficiary", "mother", "woman", "child", "baby", "pregnant", "months", "month",
    "week", "friday", "monday", "tuesday", "wednesday", "thursday", "saturday",
    "sunday", "checkup", "check-up", "check", "visit", "visited", "followup",
    "follow-up", "follow", "home", "house", "household", "her", "him", "his",
    "the", "and", "for", "with", "about", "needs", "need", "is", "was", "are",
}

MIXED_ROMAN_MARKERS = {
    "aaj", "kal", "parso", "mahine", "garbhavati", "jaanch", "bimar", "bacha",
    "indu", "ninne", "nale", "tingalu", "garbhini", "tapasane", "bheti", "maga",
    "ge", "ide", "haaku", "haku", "madide", "nodide", "bande",
    "ko", "ki", "ka", "hai", "hain", "ke", "aur", "matthu", "avalu", "naanu",
}

UNRELATED_KEYWORDS = {
    "weather", "temperature", "rain", "cricket", "score", "movie", "song", "music",
    "joke", "recipe", "stock", "news", "pizza", "order", "flight", "train",
    "मौसम", "गाना", "क्रिकेट", "ಹವಾಮಾನ", "ಹಾಡು", "ಕ್ರಿಕೆಟ್",
}

GUIDANCE_EXAMPLES: Dict[str, List[str]] = {
    "en-IN": [
        "I visited Lakshmi today. She is seven months pregnant and needs a check-up on Friday.",
        "Who needs a follow-up this week?",
        "Give me a summary of today's visits.",
        "Show me Lakshmi's details.",
        "What are my pending reminders?",
    ],
    "hi-IN": [
        "I visited Lakshmi today. She is seven months pregnant and needs a check-up on Friday.",
        "मैंने आज लक्ष्मी से मुलाकात की। वह सात महीने की गर्भवती है और शुक्रवार को जांच की जरूरत है।",
        "आज के विजिट का सारांश बताओ।",
        "बकाया रिमाइंडर दिखाओ।",
    ],
    "kn-IN": [
        "I visited Lakshmi today. She is seven months pregnant and needs a check-up on Friday.",
        "ನಾನು ಇಂದು ಲಕ್ಷ್ಮಿಯನ್ನು ಭೇಟಿಯಾದೆ. ಅವಳು ಏಳು ತಿಂಗಳ ಗರ್ಭಿಣಿ ಮತ್ತು ಶುಕ್ರವಾರ ತಪಾಸಣೆ ಬೇಕು.",
        "ಇಂದಿನ ಭೇಟಿಗಳ ಸಾರಾಂಶ ನೀಡಿ.",
        "ಬಾಕಿ ಇರುವ ಫಾಲೋ ಅಪ್ ತೋರಿಸಿ.",
    ],
}


def resolve_next_weekday(ref: date, target_weekday: int) -> date:
    delta = (target_weekday - ref.weekday()) % 7
    if delta == 0:
        delta = 7
    return ref + timedelta(days=delta)


def _detect_mixed_language(text: str) -> bool:
    script_patterns = [
        r"[A-Za-z]",
        r"[\u0900-\u097F]",  # Devanagari (Hindi / Marathi)
        r"[\u0C80-\u0CFF]",  # Kannada
        r"[\u0B80-\u0BFF]",  # Tamil
        r"[\u0C00-\u0C7F]",  # Telugu
        r"[\u0D00-\u0D7F]",  # Malayalam
        r"[\u0A80-\u0AFF]",  # Gujarati
        r"[\u0980-\u09FF]",  # Bengali / Assamese
        r"[\u0A00-\u0A7F]",  # Gurmukhi (Punjabi)
        r"[\u0B00-\u0B7F]",  # Odia
        r"[\u0600-\u06FF]",  # Urdu
    ]
    script_count = sum(1 for pat in script_patterns if re.search(pat, text))
    if script_count >= 2:
        return True
    has_latin = bool(re.search(r"[A-Za-z]", text))
    tokens = set(re.findall(r"[a-z]+", text.lower()))
    if has_latin and bool(tokens & MIXED_ROMAN_MARKERS):
        return True
    return False


def _extract_number_token(token: str) -> Optional[int]:
    cleaned = token.strip().lower()
    if cleaned.isdigit():
        return int(cleaned)
    return NUMBER_WORDS.get(cleaned)


REGIONAL_CONFIRM_TEMPLATES: Dict[str, Dict[str, str]] = {
    "hi-IN": {
        "visited": "मैंने समझा कि आपने {visit_label} {name} से मुलाकात की।",
        "preg": "वह {months} महीने की गर्भवती हैं।",
        "followup": "अगला फॉलो-अप {follow_up_label} को है।",
        "new_ben": "{name} सूची में नहीं हैं, क्या मैं नया प्रोफ़ाइल बनाकर यह विज़िट सेव करूँ?",
        "ask": "क्या मैं यह विज़िट सेव कर दूँ?",
        "low_conf": "आवाज़ थोड़ी कम स्पष्ट थी, कृपया जांच लें।",
    },
    "kn-IN": {
        "visited": "ನೀವು {visit_label} {name} ಅವರನ್ನು ಭೇಟಿಯಾದಿರಿ ಎಂದು ತಿಳಿದುಕೊಂಡಿದ್ದೇನೆ.",
        "preg": "ಅವರು {months} ತಿಂಗಳ ಗರ್ಭಿಣಿಯಾಗಿದ್ದಾರೆ.",
        "followup": "ಮುಂದಿನ ತಪಾಸಣೆ {follow_up_label} ರಂದು ಇದೆ.",
        "new_ben": "{name} ಪಟ್ಟಿಯಲ್ಲಿ ಇಲ್ಲ. ಹೊಸ ಪ್ರೊಫೈಲ್ ರಚಿಸಿ ಈ ಭೇಟಿಯನ್ನು ಉಳಿಸಲೇ?",
        "ask": "ಈ ಭೇಟಿಯನ್ನು ಉಳಿಸಲೇ?",
        "low_conf": "ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ, ದಯವಿಟ್ಟು ಪರಿಶೀಲಿಸಿ.",
    },
    "ta-IN": {
        "visited": "நீங்கள் {visit_label} {name} அவர்களை சந்தித்தீர்கள் எனப் புரிந்துகொண்டேன்.",
        "preg": "அவர் {months} மாத கர்ப்பிணியாக உள்ளார்.",
        "followup": "அடுத்த பரிசோதனை {follow_up_label} அன்று உள்ளது.",
        "new_ben": "{name} பட்டியலில் இல்லை. புதிய சுயவிவரம் உருவாக்கி சேமிக்கவா?",
        "ask": "இந்த பதிவை சேமிக்கவா?",
        "low_conf": "குரல் தெளிவாக இல்லை, விவரங்களைச் சரிபார்க்கவும்.",
    },
    "te-IN": {
        "visited": "మీరు {visit_label} {name} ను కలిశారని అర్థమైంది.",
        "preg": "ఆమె {months} నెలల గర్భవతి.",
        "followup": "తదుపరి పరీక్ష {follow_up_label} నాడు ఉంది.",
        "new_ben": "{name} జాబితాలో లేరు. కొత్త ప్రొఫైల్ సృష్టించి సేవ్ చేయాలా?",
        "ask": "ఈ సందర్శనను సేవ్ చేయాలా?",
        "low_conf": "వాయిస్ స్పష్టంగా లేదు, దయచేసి వివరాలను తనిఖీ చేయండి.",
    },
    "ml-IN": {
        "visited": "നിങ്ങൾ {visit_label} {name}-യെ സന്ദർശിച്ചതായി മനസ്സിലായി.",
        "preg": "അവർ {months} മാസം ഗർഭിണിയാണ്.",
        "followup": "അടുത്ത പരിശോധന {follow_up_label} ആണ്.",
        "new_ben": "{name} പട്ടികയിൽ ഇല്ല. പുതിയ പ്രൊഫൈൽ ഉണ്ടാക്കി സേവ് ചെയ്യട്ടെ?",
        "ask": "ഈ സന്ദർശനം സേവ് ചെയ്യട്ടെ?",
        "low_conf": "ശബ്ദം വ്യക്തമായിരുന്നില്ല, ദയവായി വിവരങ്ങൾ പരിശോധിക്കുക.",
    },
    "mr-IN": {
        "visited": "तुम्ही {visit_label} {name} यांची भेट घेतली असे समजले.",
        "preg": "त्या {months} महिन्यांच्या गर्भवती आहेत.",
        "followup": "पुढील तपासणी {follow_up_label} रोजी आहे.",
        "new_ben": "{name} यादीत नाहीत. नवीन प्रोफाइल तयार करून जतन करू का?",
        "ask": "ही भेट जतन करू का?",
        "low_conf": "आवाज थोडा अस्पष्ट होता, कृपया तपशील तपासा.",
    },
    "gu-IN": {
        "visited": "તમે {visit_label} {name} ની મુલાકાત લીધી તેવું સમજાયું.",
        "preg": "તેઓ {months} મહિનાના ગર્ભવતી છે.",
        "followup": "આગળની તપાસ {follow_up_label} ના રોજ છે.",
        "new_ben": "{name} યાદીમાં નથી. નવી પ્રોફાઇલ બનાવીને સેવ કરું?",
        "ask": "શું હું આ મુલાકાત સેવ કરું?",
        "low_conf": "અવાજ ઓછો સ્પષ્ટ હતો, કૃપા કરીને વિગતો તપાસો.",
    },
    "bn-IN": {
        "visited": "আপনি {visit_label} {name}-এর সাথে দেখা করেছেন বলে বুঝেছি।",
        "preg": "তিনি {months} মাসের গর্ভবতী।",
        "followup": "পরবর্তী ফলো-আপ {follow_up_label} তারিখে।",
        "new_ben": "{name} তালিকায় নেই। নতুন প্রোফাইল তৈরি করে সেভ করব কি?",
        "ask": "আমি কি এই ভিজিটটি সেভ করব?",
        "low_conf": "কথা স্পষ্ট ছিল না, অনুগ্রহ করে তথ্য যাচাই করুন।",
    },
    "pa-IN": {
        "visited": "ਤੁਸੀਂ {visit_label} {name} ਨੂੰ ਮਿਲੇ ਹੋ, ਇਹ ਸਮਝ ਆਇਆ ਹੈ।",
        "preg": "ਉਹ {months} ਮਹੀਨੇ ਦੀ ਗਰਭਵਤੀ ਹੈ।",
        "followup": "ਅਗਲੀ ਜਾਂਚ {follow_up_label} ਨੂੰ ਹੈ।",
        "new_ben": "{name} ਸੂਚੀ ਵਿੱਚ ਨਹੀਂ ਹੈ। ਕੀ ਨਵਾਂ ਪ੍ਰੋਫਾਈਲ ਬਣਾ ਕੇ ਸੇਵ ਕਰਾਂ?",
        "ask": "ਕੀ ਮੈਂ ਇਹ ਵਿਜ਼ਿਟ ਸੇਵ ਕਰਾਂ?",
        "low_conf": "ਆਵਾਜ਼ ਘੱਟ ਸਪਸ਼ਟ ਸੀ, ਕਿਰਪਾ ਕਰਕੇ ਵੇਰਵੇ ਜਾਂਚ ਲਓ।",
    },
    "or-IN": {
        "visited": "ଆପଣ {visit_label} {name}ଙ୍କୁ ଭେଟିଛନ୍ତି ବୋଲି ବୁଝିଲି।",
        "preg": "ସେ {months} ମାସର ଗର୍ଭବତୀ ଅଟନ୍ତି।",
        "followup": "ପରବର୍ତ୍ତୀ ପରୀକ୍ଷା {follow_up_label} ଦିନ ଅଛି।",
        "new_ben": "{name} ତାଲିକାରେ ନାହାଁନ୍ତି। ନୂଆ ପ୍ରୋଫାଇଲ୍ ତିଆରି କରି ସେଭ୍ କରିବି କି?",
        "ask": "ମୁଁ ଏହି ଭିଜିଟ୍ ସେଭ୍ କରିବି କି?",
        "low_conf": "ସ୍ୱର ସ୍ପଷ୍ଟ ନଥିଲା, ଦୟାକରି ବିବରଣୀ ଯାଞ୍ଚ କରନ୍ତୁ।",
    },
    "as-IN": {
        "visited": "আপুনি {visit_label} {name}ক সাক্ষাৎ কৰিছে বুলি বুজিছোঁ।",
        "preg": "তেওঁ {months} মাহৰ গৰ্ভৱতী।",
        "followup": "পৰৱৰ্তী পৰীক্ষা {follow_up_label} তাৰিখে আছে।",
        "new_ben": "{name} তালিকাত নাই। নতুন প্ৰফাইল বনাই চেভ কৰিমনে?",
        "ask": "এই ভিজিটটো চেভ কৰিমনে?",
        "low_conf": "মাত স্পষ্ট নাছিল, অনুগ্ৰহ কৰি তথ্য পৰীক্ষা কৰক।",
    },
    "ur-IN": {
        "visited": "مجھے سمجھ آیا کہ آپ نے {visit_label} {name} سے ملاقات کی۔",
        "preg": "وہ {months} ماہ کی حاملہ ہیں۔",
        "followup": "اگلا معائنہ {follow_up_label} کو ہے۔",
        "new_ben": "{name} فہرست میں نہیں ہیں۔ کیا نیا پروفائل بنا کر محفوظ کروں؟",
        "ask": "کیا میں یہ وزٹ محفوظ کر دوں؟",
        "low_conf": "آواز واضح نہیں تھی، براہِ کرم تفصیلات چیک کریں۔",
    },
}


def _format_confirmation_reply(
    language: str,
    name: str,
    visit_label: str,
    pregnancy_months: Optional[int],
    follow_up_label: Optional[str],
    beneficiary_exists: bool,
    confidence_warning: bool,
) -> str:
    months_word = {
        1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
        6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
    }
    tpl = REGIONAL_CONFIRM_TEMPLATES.get(language)
    if tpl:
        parts = [tpl["visited"].format(visit_label=visit_label, name=name)]
        if pregnancy_months:
            parts.append(tpl["preg"].format(months=pregnancy_months))
        if follow_up_label:
            parts.append(tpl["followup"].format(follow_up_label=follow_up_label))
        if not beneficiary_exists:
            parts.append(tpl["new_ben"].format(name=name))
        else:
            parts.append(tpl["ask"])
        if confidence_warning:
            parts.insert(0, tpl["low_conf"])
        return " ".join(parts)

    # Default English (matches core test case phrasing)
    visit_phrase = f"you visited {name} {visit_label}".strip()
    sentences = [f"I understood that {visit_phrase}."]
    if pregnancy_months and follow_up_label:
        m_str = months_word.get(pregnancy_months, str(pregnancy_months))
        sentences.append(
            f"She is {m_str} months pregnant and needs a follow-up on {follow_up_label}."
        )
    elif pregnancy_months:
        m_str = months_word.get(pregnancy_months, str(pregnancy_months))
        sentences.append(f"She is {m_str} months pregnant.")
    elif follow_up_label:
        sentences.append(f"She needs a follow-up on {follow_up_label}.")

    if not beneficiary_exists:
        sentences.append(
            f"{name} is not in your beneficiary list yet. Should I create a new profile for {name} and save this visit?"
        )
    else:
        sentences.append("Should I save this visit?")

    if confidence_warning:
        sentences.insert(0, "Speech recognition confidence was low, so please check the details.")
    return " ".join(sentences)


class DeterministicVoiceParser:
    """Rule-based multilingual parser for ANVAYA with clean boundaries and no external API dependency."""

    def parse(
        self,
        transcript: str,
        language: str = "en-IN",
        known_beneficiaries: Sequence[KnownBeneficiary] = (),
        recognition_confidence: Optional[float] = None,
        awaiting_confirmation: bool = False,
        reference_date: Optional[date] = None,
    ) -> VoiceParseResponse:
        ref_date = reference_date or date.today()
        cleaned = re.sub(r"\s+", " ", transcript or "").strip()
        lowered = cleaned.lower()
        mixed_detected = _detect_mixed_language(cleaned)
        confidence_warning = (
            recognition_confidence is not None and recognition_confidence < 0.65
        )
        examples = GUIDANCE_EXAMPLES.get(language, GUIDANCE_EXAMPLES["en-IN"])

        if not cleaned or len(cleaned) < 2:
            return VoiceParseResponse(
                intent="unclear",
                transcript=cleaned,
                language=language,
                confidence_warning=True,
                mixed_language_detected=mixed_detected,
                clarification_needed=True,
                clarification_prompt="I could not hear anything clearly. Please tap the microphone and speak again.",
                spoken_reply="I could not hear anything clearly. Please repeat what you said.",
                guidance_examples=examples,
            )

        # 1. Handle confirmation turns if awaiting_confirmation is active
        if awaiting_confirmation:
            confirm_intent = self._detect_confirmation_intent(lowered, cleaned)
            if confirm_intent == "confirmation_yes":
                return VoiceParseResponse(
                    intent="confirmation_yes",
                    transcript=cleaned,
                    language=language,
                    confidence_warning=confidence_warning,
                    mixed_language_detected=mixed_detected,
                    spoken_reply="Saving the confirmed visit record.",
                )
            if confirm_intent == "confirmation_repeat":
                return VoiceParseResponse(
                    intent="confirmation_repeat",
                    transcript=cleaned,
                    language=language,
                    confidence_warning=confidence_warning,
                    mixed_language_detected=mixed_detected,
                    spoken_reply="Repeating the summary for your confirmation.",
                )

            # Check if the worker spoke a specific field correction ("Change follow-up to Monday", "6 months pregnant")
            corr_follow_dt, corr_follow_label, _ = self._extract_follow_up_date(cleaned, lowered, ref_date)
            corr_preg = self._extract_pregnancy_months(cleaned, lowered)
            corr_visit_dt, corr_visit_label, corr_visit_explicit = self._extract_visit_date(cleaned, lowered, ref_date)
            corr_name, corr_known = self._extract_beneficiary_name(cleaned, lowered, known_beneficiaries)

            if any([corr_follow_dt, corr_preg, corr_visit_explicit, corr_name]) and (
                confirm_intent == "confirmation_no"
                or any(k in lowered for k in ["change", "update", "make", "actually", "set", "instead", "to "])
            ):
                updated_draft = ParsedVisitDraft(
                    beneficiary_id=corr_known.id if corr_known else None,
                    beneficiary_name=corr_name,
                    beneficiary_exists=corr_known is not None,
                    visit_date=corr_visit_dt.isoformat() if corr_visit_dt else None,
                    visit_date_label=corr_visit_label,
                    visit_category="maternal_health" if corr_preg else "general_followup",
                    pregnancy_months=corr_preg,
                    follow_up_date=corr_follow_dt.isoformat() if corr_follow_dt else None,
                    follow_up_label=corr_follow_label,
                    notes="",
                )
                return VoiceParseResponse(
                    intent="confirmation_update",
                    transcript=cleaned,
                    language=language,
                    confidence_warning=confidence_warning,
                    mixed_language_detected=mixed_detected,
                    confirmation_required=True,
                    spoken_reply="Updated those details. Please review and confirm to save.",
                    visit_draft=updated_draft,
                )

            if confirm_intent == "confirmation_no":
                return VoiceParseResponse(
                    intent="confirmation_no",
                    transcript=cleaned,
                    language=language,
                    confidence_warning=confidence_warning,
                    mixed_language_detected=mixed_detected,
                    spoken_reply="Okay, I have not saved it. Please edit the details or speak the correction.",
                )

        # 2. Check voice action commands (complete reminder / correct saved visit) & DB query intents
        action_res = self._detect_action_or_query_intent(
            lowered=lowered,
            raw=cleaned,
            language=language,
            known_beneficiaries=known_beneficiaries,
            confidence_warning=confidence_warning,
            mixed_detected=mixed_detected,
            ref_date=ref_date,
        )
        if action_res is not None:
            return action_res

        # 3. Check if clearly unrelated
        words = re.findall(r"[^\s.,!?]+", lowered)
        if self._is_unrelated(lowered, words, known_beneficiaries):
            return VoiceParseResponse(
                intent="unrelated",
                transcript=cleaned,
                language=language,
                confidence_warning=confidence_warning,
                mixed_language_detected=mixed_detected,
                clarification_needed=True,
                clarification_prompt=(
                    "ANVAYA helps record household visits, check follow-ups, view today's visit summary, "
                    "and look up beneficiary profiles."
                ),
                spoken_reply=(
                    "I can help you record a household visit, check upcoming follow-ups, "
                    "or look up a beneficiary's details. Try saying: I visited Lakshmi today."
                ),
                guidance_examples=examples,
            )

        # 4. Parse as a household visit entry
        return self._parse_visit(
            cleaned=cleaned,
            lowered=lowered,
            language=language,
            known_beneficiaries=known_beneficiaries,
            confidence_warning=confidence_warning,
            mixed_detected=mixed_detected,
            ref_date=ref_date,
            examples=examples,
        )

    def _detect_confirmation_intent(self, lowered: str, raw: str) -> Optional[str]:
        yes_patterns = [
            r"\byes\b", r"\bsave it\b", r"\bsave\b", r"\bconfirm\b", r"\bcorrect\b",
            r"\bgo ahead\b", r"\bokay\b", r"\bok\b", r"\bhaan\b", r"\bha\b", r"\btheek\b",
            r"हाँ", r"हां", r"सेव", r"ठीक है", r"सही", r"होय", r"जतन",
            r"ಹೌದು", r"ಸರಿ", r"ಉಳಿಸಿ", r"ಸೇವ್",
            r"ஆம்", r"சரி", r"சேமி",
            r"అవును", r"సరే", r"సేవ్",
            r"അതെ", r"ശരി", r"സേവ്",
            r"હા", r"બરાબર", r"સેવ",
            r"হ্যাঁ", r"ঠিক আছে", r"সেভ",
            r"হয়", r"ਹਾਂ", r"ਠੀਕ", r"ହଁ", r"ہاں", r"جی",
        ]
        no_patterns = [
            r"\bno\b", r"\bchange it\b", r"\bchange\b", r"\bedit\b", r"\bcancel\b",
            r"\bwrong\b", r"\bdon'?t save\b", r"\bnahi\b", r"\bbadlo\b",
            r"नहीं", r"नही", r"बदलो", r"बदल", r"गलत", r"मत सेव", r"नाही", r"बदला",
            r"ಬೇಡ", r"ಬದಲಾಯಿಸಿ", r"ತಪ್ಪು", r"ರದ್ದು",
            r"இல்லை", r"வேண்டாம்", r"மாற்று",
            r"వద్దు", r"కాదు", r"మార్చు",
            r"വേണ്ട", r"അല്ല", r"മാറ്റുക",
            r"ના", r"બદલો", r"না", r"নহয়", r"ਨਹੀਂ", r"ନା", r"نہیں",
        ]
        repeat_patterns = [
            r"\brepeat\b", r"\bsay again\b", r"\bpardon\b", r"\bonce more\b",
            r"फिर से", r"दोहरा", r"पुन्हा", r"ಮತ್ತೆ ಹೇಳಿ", r"ಪುನಃ",
            r"மீண்டும்", r"మళ్ళీ", r"വീണ്ടും", r"ફરીથી", r"আবার", r"ਦੁਬਾਰਾ", r"ଆଉଥରେ", r"دوبارہ",
        ]

        # Check negative first for phrases like "no, don't save"
        for pat in no_patterns:
            if re.search(pat, lowered) or re.search(pat, raw):
                return "confirmation_no"
        for pat in repeat_patterns:
            if re.search(pat, lowered) or re.search(pat, raw):
                return "confirmation_repeat"
        for pat in yes_patterns:
            if re.search(pat, lowered) or re.search(pat, raw):
                return "confirmation_yes"
        return None

    def _detect_action_or_query_intent(
        self,
        lowered: str,
        raw: str,
        language: str,
        known_beneficiaries: Sequence[KnownBeneficiary],
        confidence_warning: bool,
        mixed_detected: bool,
        ref_date: date,
    ) -> Optional[VoiceParseResponse]:
        # Voice action 1: Complete a follow-up reminder by speech
        if (
            any(k in lowered or k in raw for k in ["mark", "complete", "completed", "done", "finish", "मुकम्मल", "ಪೂರ್ಣ", "ಮುಗಿದಿದೆ"])
            and any(k in lowered or k in raw for k in ["follow", "reminder", "checkup", "check-up", "फॉलो", "ರಿಮೈಂಡರ್", "ಫಾಲೋ"])
        ):
            matched = self._match_known_beneficiary(raw, lowered, known_beneficiaries)
            target_name = matched.name if matched else None
            if not target_name:
                m = re.search(r"(?:for|of|mark)\s+([A-Za-z]+)(?:'s)?", raw, re.IGNORECASE)
                if m and m.group(1).lower() not in NON_NAME_WORDS:
                    target_name = m.group(1).strip().title()
            return VoiceParseResponse(
                intent="voice_complete_followup",
                transcript=raw,
                language=language,
                confidence_warning=confidence_warning,
                mixed_language_detected=mixed_detected,
                confirmation_required=bool(target_name),
                clarification_needed=not bool(target_name),
                clarification_prompt=None if target_name else "Which beneficiary's follow-up reminder would you like to mark completed?",
                spoken_reply="",
                query_result={"target_name": target_name} if target_name else None,
            )

        # Voice action 2: Correct previously saved visit through speech
        if (
            any(k in lowered for k in ["correct", "update", "change", "edit", "fix"])
            and any(k in lowered for k in ["last visit", "previous visit", "saved visit", "record", "visit"])
            and not any(k in lowered for k in ["i visited", "visited today"])
        ):
            matched = self._match_known_beneficiary(raw, lowered, known_beneficiaries)
            target_name = matched.name if matched else None
            corr_follow_dt, corr_follow_label, _ = self._extract_follow_up_date(raw, lowered, ref_date)
            corr_preg = self._extract_pregnancy_months(raw, lowered)
            bp, ifa, danger, risk = self._extract_clinical_vitals(raw, lowered)
            draft = ParsedVisitDraft(
                beneficiary_id=matched.id if matched else None,
                beneficiary_name=target_name,
                beneficiary_exists=matched is not None,
                visit_date=None,
                visit_category="maternal_health" if corr_preg else "general_followup",
                pregnancy_months=corr_preg,
                blood_pressure=bp,
                ifa_tablets=ifa,
                danger_signs=danger,
                risk_level=risk,  # type: ignore[arg-type]
                follow_up_date=corr_follow_dt.isoformat() if corr_follow_dt else None,
                follow_up_label=corr_follow_label,
                notes="",
            )
            return VoiceParseResponse(
                intent="voice_update_visit",
                transcript=raw,
                language=language,
                confidence_warning=confidence_warning,
                mixed_language_detected=mixed_detected,
                confirmation_required=True,
                spoken_reply="",
                visit_draft=draft,
                query_result={"target_name": target_name} if target_name else None,
            )

        # Database query intents
        query_intent, target_name = self._detect_query_intent(lowered, raw, known_beneficiaries)
        if query_intent is not None:
            return VoiceParseResponse(
                intent=query_intent,
                transcript=raw,
                language=language,
                confidence_warning=confidence_warning,
                mixed_language_detected=mixed_detected,
                spoken_reply="",
                query_result={"target_name": target_name} if target_name else None,
            )
        return None

    def _detect_query_intent(
        self,
        lowered: str,
        raw: str,
        known_beneficiaries: Sequence[KnownBeneficiary],
    ) -> Tuple[Optional[str], Optional[str]]:
        # Report queries: "Generate my weekly report." / "Generate my daily report."
        if any(k in lowered or k in raw for k in ["report", "रिपोर्ट", "ವರದಿ"]):
            if any(k in lowered or k in raw for k in ["daily", "today", "आज", "ಇಂದು"]):
                return "query_daily_report", None
            return "query_weekly_report", None

        # Follow-up tomorrow query: "Who needs a follow-up tomorrow?"
        if (
            any(k in lowered or k in raw for k in ["follow", "check-up", "checkup", "reminder", "फॉलो", "ಫಾಲೋ"])
            and (re.search(r"\b(?:tomorrow|nale)\b", lowered) or any(w in raw for w in ["ನಾಳೆ", "कल"]))
            and not any(k in lowered or k in raw for k in ["visited", "met", "saw", "pregnant", "गर्भवती", "ಗರ್ಭಿಣಿ"])
        ):
            return "query_followups_tomorrow", None

        # A. Follow-up query: "Who needs a follow-up this week?" / "Find all beneficiaries who need follow-ups this week."
        if (
            ("follow" in lowered or "check-up" in lowered or "checkup" in lowered or "फॉलो" in raw or "ಫಾಲೋ" in raw)
            and any(k in lowered or k in raw for k in ["who", "this week", "week", "list", "find", "all", "कौन", "हफ्ते", "ಸಪ್ತಾಹ", "ಈ ವಾರ", "ಯಾರು"])
            and not any(k in lowered or k in raw for k in ["visited", "met", "saw", "pregnant", "गर्भवती", "ಗರ್ಭಿಣಿ"])
        ):
            return "query_followups_week", None

        # Village / search beneficiary query: "Find beneficiaries in Hebbale"
        village_m = re.search(
            r"\b(?:find|search|list|show)\s+(?:beneficiaries|patients|people|mothers)?\s*(?:in|from|at)\s+([A-Za-z]+)\b",
            raw,
            re.IGNORECASE,
        )
        if village_m:
            return "query_beneficiaries_village", village_m.group(1).strip().title()

        # B. Daily summary: "Give me a summary of today's visits." / "Daily briefing"
        if (
            any(k in lowered or k in raw for k in ["summary", "briefing", "how many visits", "सारांश", "ಸಾರಾಂಶ"])
            and any(k in lowered or k in raw for k in ["today", "visit", "daily", "aaj", "आज", "ಇಂದು", "ಇಂದಿನ", "ಭೇಟಿ"])
        ) or ("today's visits" in lowered) or ("todays visits" in lowered) or ("daily briefing" in lowered):
            return "query_today_summary", None

        # E. Reminder query: "What are my pending reminders?"
        if any(
            phrase in lowered or phrase in raw
            for phrase in [
                "pending reminder", "pending reminders", "my reminders", "pending follow",
                "due reminders", "बकाया रिमाइंडर", "बकाया फॉलो", "ಬಾಕಿ ಇರುವ", "ರಿಮೈಂಡರ್",
            ]
        ):
            return "query_pending_reminders", None

        # D. Visit history: "Show my recent visits."
        if any(
            phrase in lowered or phrase in raw
            for phrase in [
                "recent visit", "recent visits", "latest visit", "visit history",
                "last visits", "पिछले विजिट", "हाल के विजिट", "ಇತ್ತೀಚಿನ ಭೇಟಿ",
            ]
        ):
            return "query_recent_visits", None

        # C. Beneficiary lookup: "Show me Lakshmi's details."
        if any(
            k in lowered or k in raw
            for k in ["details", "detail", "profile", "tell me about", "show me", "lookup", "जानकारी", "विवरण", "ವಿವರ"]
        ) and not any(k in lowered or k in raw for k in ["visited", "pregnant", "needs a follow", "गर्भवती", "ಗರ್ಭಿಣಿ"]):
            matched = self._match_known_beneficiary(raw, lowered, known_beneficiaries)
            if matched:
                return "query_beneficiary", matched.name
            # Try extracting name after "show me" or "details of" or before "'s details"
            m = re.search(r"([A-Za-z]+)'s\s+details?", raw, re.IGNORECASE)
            if not m:
                m = re.search(r"(?:details?\s+(?:of|for)|about|show\s+me)\s+([A-Za-z]+)", raw, re.IGNORECASE)
            if m and m.group(1).lower() not in NON_NAME_WORDS:
                return "query_beneficiary", m.group(1).strip().title()
            return "query_beneficiary", None

        return None, None

    def _is_unrelated(
        self,
        lowered: str,
        words: List[str],
        known_beneficiaries: Sequence[KnownBeneficiary],
    ) -> bool:
        if any(k in lowered for k in UNRELATED_KEYWORDS):
            return True

        domain_markers = {
            "visit", "visited", "met", "saw", "pregnant", "pregnancy", "month", "months",
            "follow", "followup", "follow-up", "check", "checkup", "check-up", "asha",
            "vaccine", "immunisation", "immunization", "baby", "child", "mother", "bp",
            "tablet", "iron", "fever", "anc", "reminder", "beneficiary", "health",
            "गर्भवती", "महीने", "जांच", "मुलाकात", "विजिट", "टीका", "बच्चा", "भेटी", "महिने", "तपासणी",
            "ಗರ್ಭಿಣಿ", "ತಿಂಗಳ", "ತಪಾಸಣೆ", "ಭೇಟಿ", "ಲಸಿಕೆ", "ಮಗು",
            "கர்ப்பிணி", "மாதம்", "பரிசோதனை", "சந்தித்தேன்",
            "గర్భవతి", "నెల", "నెలల", "పరీక్ష", "కలిశాను",
            "ഗർഭിണി", "മാസം", "പരിശോധന", "സന്ദർശിച്ചു",
            "ગર્ભવતી", "મહિના", "તપાસ", "મુલાકાત",
            "গর্ভবতী", "মাস", "মাসের", "পরীক্ষা", "দেখা", "গৰ্ভৱতী", "মাহ",
            "ਗਰਭਵਤੀ", "ਮਹੀਨੇ", "ਜਾਂਚ",
            "ଗର୍ଭବତୀ", "ମାସ", "ପରୀକ୍ଷା",
            "حاملہ", "ماہ", "مہینے", "معائنہ",
            "aaj", "indu", "nale", "bheti", "garbhini", "garbhavati",
            "ge", "ide", "haaku", "haku", "madide", "nodide",
        }
        has_domain_marker = any(m in lowered for m in domain_markers)
        has_known_name = self._match_known_beneficiary(lowered, lowered, known_beneficiaries) is not None
        if not has_domain_marker and not has_known_name and len(words) >= 2:
            return True
        return False

    def _match_known_beneficiary(
        self,
        raw: str,
        lowered: str,
        known_beneficiaries: Sequence[KnownBeneficiary],
    ) -> Optional[KnownBeneficiary]:
        # Check transliterations first
        for token in re.findall(r"[^\s.,!?]+", raw):
            mapped = NAME_TRANSLITERATIONS.get(token)
            if mapped:
                for b in known_beneficiaries:
                    if b.name.lower() == mapped.lower():
                        return b

        for b in known_beneficiaries:
            if re.search(rf"\b{re.escape(b.name.lower())}\b", lowered):
                return b
        return None

    def _extract_beneficiary_name(
        self,
        raw: str,
        lowered: str,
        known_beneficiaries: Sequence[KnownBeneficiary],
    ) -> Tuple[Optional[str], Optional[KnownBeneficiary]]:
        known = self._match_known_beneficiary(raw, lowered, known_beneficiaries)
        if known:
            return known.name, known

        # Check transliteration table even if not yet in DB
        for token in re.findall(r"[^\s.,!?]+", raw):
            if token in NAME_TRANSLITERATIONS:
                return NAME_TRANSLITERATIONS[token], None

        # English visit name patterns: "visited Kavya", "met Suman", "check-up for Priya"
        patterns = [
            r"\b(?:visited|met|saw|checked|visiting)\s+([A-Z][a-z]+|[a-z]{3,})\b",
            r"\b(?:for|beneficiary|patient|name\s+is)\s+([A-Z][a-z]+)\b",
        ]
        for pat in patterns:
            m = re.search(pat, raw, re.IGNORECASE)
            if m:
                candidate = m.group(1).strip()
                if candidate.lower() not in NON_NAME_WORDS:
                    return candidate.title(), None

        # Hindi pattern: "<Name> से मुलाकात" or "आज <Name> का विजिट"
        m_hi = re.search(r"([^\s.,!?]+)\s+(?:से\s+मुलाकात|की\s+जांच|का\s+विजिट)", raw)
        if m_hi:
            cand = m_hi.group(1).strip()
            return NAME_TRANSLITERATIONS.get(cand, cand), None

        # Kannada pattern: "<Name> ಅವರನ್ನು ಭೇಟಿ" or "<Name> ಭೇಟಿಯಾದೆ"
        m_kn = re.search(r"([^\s.,!?]+?)(?:ಯನ್ನು|ರನ್ನು|ನ್ನು)?\s+(?:ಅವರನ್ನು\s+)?ಭೇಟಿ", raw)
        if m_kn:
            cand = m_kn.group(1).strip()
            if cand not in {"ಇಂದು", "ನಿನ್ನೆ", "ನಾನು"}:
                return NAME_TRANSLITERATIONS.get(cand, cand), None

        return None, None

    def _extract_visit_date(
        self, raw: str, lowered: str, ref_date: date
    ) -> Tuple[Optional[date], Optional[str], bool]:
        """Returns (visit_date, label, explicit_or_clear)."""
        today_words = [
            "आज", "ಇಂದು", "ಇವತ್ತು", "இன்று", "ఈరోజు", "ఈ రోజు", "ഇന്ന്",
            "આજ", "આજે", "আজ", "আজি", "ਅੱਜ", "ଆଜି", "آج",
        ]
        yesterday_words = [
            "बीता कल", "काल", "ನಿನ್ನೆ", "நேற்று", "నిన్న", "ഇന്നലെ",
            "ગઈકાલે", "গতকাল", "যোৱাকালি", "ਕੱਲ੍ਹ", "ଗତକାଲି", "گزشتہ کل",
        ]
        if re.search(r"\b(?:today|aaj|indu)\b", lowered) or any(w in raw for w in today_words):
            return ref_date, "today", True
        if re.search(r"\b(?:yesterday|ninne)\b", lowered) or any(w in raw for w in yesterday_words):
            return ref_date - timedelta(days=1), "yesterday", True

        # Kanglish / reminder scheduling phrases ("Lakshmi ge next Friday checkup ide, reminder haaku")
        if any(
            phrase in lowered
            for phrase in ["reminder haaku", "reminder haku", "set reminder", "add reminder", "put reminder", "checkup ide"]
        ):
            return ref_date, "today", True

        # Explicit ISO or DD/MM/YYYY date in visit context
        iso_m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", raw)
        if iso_m:
            try:
                parsed = date.fromisoformat(iso_m.group(1))
                return parsed, parsed.isoformat(), True
            except ValueError:
                pass

        return None, None, False

    def _extract_follow_up_date(
        self, raw: str, lowered: str, ref_date: date
    ) -> Tuple[Optional[date], Optional[str], bool]:
        """Returns (follow_up_date, label, unclear_date_phrase_found)."""
        has_followup_context = any(
            k in lowered or k in raw
            for k in [
                "follow", "check-up", "checkup", "check up", "next visit", "again",
                "reminder", "जांच", "फॉलो", "ತಪಾಸಣೆ", "ಫಾಲೋ",
            ]
        )

        # Check ambiguous / unclear follow-up phrases
        if has_followup_context and any(
            amb in lowered
            for amb in ["someday", "later", "next time", "soon", "whenever", "maybe"]
        ):
            return None, None, True

        # "tomorrow" across regional scripts
        tomorrow_words = [
            "ನಾಳೆ", "कल", "उद्या", "நாளை", "రేపు", "നാളെ",
            "આવતીકાલે", "আগামীকাল", "কাইলৈ", "ਭਲਕੇ", "ଆସନ୍ତାକାଲି", "کل",
        ]
        if (
            re.search(r"\b(?:tomorrow|nale)\b", lowered)
            or any(w in raw for w in tomorrow_words)
        ):
            if "visited tomorrow" not in lowered:
                return ref_date + timedelta(days=1), "tomorrow", False

        # "next week" / "in 7 days"
        if any(w in lowered or w in raw for w in ["next week", "अगले हफ्ते", "ಮುಂದಿನ ವಾರ"]):
            return ref_date + timedelta(days=7), "next week", False

        # "in N weeks" / "after N weeks"
        in_weeks = re.search(
            r"\b(?:in|after)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+weeks?\b",
            lowered,
        )
        if in_weeks:
            num_w = _extract_number_token(in_weeks.group(1))
            if num_w and 1 <= num_w <= 24:
                target = ref_date + timedelta(days=num_w * 7)
                return target, f"in {num_w} week{'s' if num_w != 1 else ''} ({target.isoformat()})", False

        # "in N days" / "after N days"
        in_days = re.search(r"\b(?:in|after)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+days?\b", lowered)
        if in_days:
            num = _extract_number_token(in_days.group(1))
            if num and 1 <= num <= 90:
                target = ref_date + timedelta(days=num)
                return target, f"in {num} days ({target.isoformat()})", False

        # Weekday mention ("on Friday", "Friday", "ಶುಕ್ರವಾರ", "शुक्रवार")
        for token, wd in WEEKDAYS.items():
            # Avoid false partial matches on short English abbreviations unless word boundary
            if token.isascii():
                if re.search(rf"\b{re.escape(token)}\b", lowered):
                    target = resolve_next_weekday(ref_date, wd)
                    return target, WEEKDAY_ENGLISH_NAMES[wd], False
            else:
                if token in raw:
                    target = resolve_next_weekday(ref_date, wd)
                    return target, WEEKDAY_ENGLISH_NAMES[wd], False

        # If follow-up explicitly requested without any date/day
        if has_followup_context and any(
            phrase in lowered
            for phrase in ["needs a follow-up", "needs a follow up", "needs a check-up", "needs a checkup", "follow-up on", "follow up on"]
        ):
            return None, None, True

        return None, None, False

    def _extract_pregnancy_months(self, raw: str, lowered: str) -> Optional[int]:
        patterns = [
            r"\b(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\s+months?\s+pregnant\b",
            r"\bpregnant\s+(?:for\s+)?(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\s+months?\b",
            r"\b(\d{1,2}|ek|do|teen|char|paanch|panch|chhe|saat|aath|nau)\s+mahin[eo]\s+(?:ki\s+)?garbhavati\b",
            r"([^\s.,!?]+)\s+(?:महीने\s+की\s+गर्भवती|महिन्यांची\s+गर्भवती)",
            r"([^\s.,!?]+)\s+ತಿಂಗಳ\s+ಗರ್ಭಿಣಿ",
            r"([^\s.,!?]+)\s+மாத\s+கர்ப்பிணி",
            r"([^\s.,!?]+)\s+నెలల\s+గర్భవతి",
            r"([^\s.,!?]+)\s+മാസം\s+ഗർഭിണി",
            r"([^\s.,!?]+)\s+મહિનાની\s+ગર્ભવતી",
            r"([^\s.,!?]+)\s+(?:মাসের\s+গর্ভবতী|মাহৰ\s+গৰ্ভৱতী)",
            r"([^\s.,!?]+)\s+ਮਹੀਨੇ\s+ਦੀ\s+ਗਰਭਵਤੀ",
            r"([^\s.,!?]+)\s+ମାସର\s+ଗର୍ଭବତୀ",
            r"([^\s.,!?]+)\s+(?:ماہ|مہینے)\s+کی\s+حاملہ",
        ]
        for pat in patterns:
            m = re.search(pat, lowered if pat.isascii() else raw)
            if m:
                val = _extract_number_token(m.group(1))
                if val is not None and 1 <= val <= 10:
                    return val
        return None

    def _classify_category(
        self,
        raw: str,
        lowered: str,
        pregnancy_months: Optional[int],
        known: Optional[KnownBeneficiary],
    ) -> BeneficiaryCategory:
        if pregnancy_months is not None or any(
            k in lowered or k in raw
            for k in [
                "pregnant", "pregnancy", "anc", "delivery", "ifa",
                "गर्भवती", "ಗರ್ಭಿಣಿ", "கர்ப்பிணி", "గర్భవతి", "ഗർഭിണി",
                "ગર્ભવતી", "গর্ভবতী", "গৰ্ভৱতী", "ਗਰਭਵਤੀ", "ଗର୍ଭବତୀ", "حاملہ",
            ]
        ):
            return "maternal_health"
        if any(
            k in lowered or k in raw
            for k in [
                "vaccine", "vaccin", "immunis", "immuniz", "polio", "bcg", "dpt",
                "opv", "measles", "pentavalent", "booster", "drops",
                "टीका", "लस", "ಲಸಿಕೆ", "தடுப்பூசி", "టీకా", "വാക്സിൻ",
                "રસી", "টিকা", "টিকাকৰণ", "ਟੀਕਾ", "ଟୀକା", "ٹیکہ",
            ]
        ):
            return "immunisation"
        if any(
            k in lowered or k in raw
            for k in [
                "child", "baby", "infant", "toddler", "nutrition", "growth",
                "बच्चा", "बाळ", "ಮಗು", "குழந்தை", "పిల్ల", "കുട്ടി",
                "બાળક", "শিশু", "বচ্চা", "ਬੱਚਾ", "ଶିଶୁ", "بچہ",
            ]
        ):
            return "child_health"
        if known and known.category in {"maternal_health", "child_health", "immunisation", "general_followup"}:
            return known.category  # type: ignore[return-value]
        return "general_followup"

    def _extract_clinical_vitals(
        self, raw: str, lowered: str
    ) -> Tuple[Optional[str], Optional[int], str, str]:
        """Extract (blood_pressure, ifa_tablets, danger_signs_csv, risk_level)."""
        blood_pressure: Optional[str] = None
        danger_list: List[str] = []
        risk_level = "normal"

        # Blood pressure: "BP 145/95", "BP 145 over 95", "blood pressure 120 by 80", "BP is 140 90"
        bp_match = re.search(
            r"\b(?:bp|blood\s*pressure)\s*(?:is|was|at|:)?\s*(\d{2,3})\s*(?:/|over|by|\s)\s*(\d{2,3})\b",
            lowered,
        )
        if bp_match:
            sys_val = int(bp_match.group(1))
            dia_val = int(bp_match.group(2))
            if 60 <= sys_val <= 250 and 40 <= dia_val <= 150:
                blood_pressure = f"{sys_val}/{dia_val}"
                if sys_val >= 140 or dia_val >= 90:
                    danger_list.append(f"High BP ({blood_pressure})")
                    risk_level = "high"

        # IFA / Iron tablets: "30 iron tablets", "gave 30 IFA tablets", "15 iron folic acid tablets"
        ifa_tablets: Optional[int] = None
        ifa_match = re.search(
            r"\b(\d{1,3})\s+(?:ifa|iron(?:\s+and\s+folic\s+acid)?|folic\s+acid|calcium)\s+tablets?\b",
            lowered,
        )
        if not ifa_match:
            ifa_match = re.search(
                r"\b(?:ifa|iron)\s+tablets?\s*[:\-]?\s*(\d{1,3})\b",
                lowered,
            )
        if ifa_match:
            count = int(ifa_match.group(1))
            if 0 <= count <= 500:
                ifa_tablets = count

        # Danger signs (maternal & child)
        danger_checks = [
            ("Severe headache", ["severe headache", "headache", "सिरदर्द", "ತಲೆನೋವು"], "attention"),
            ("Swelling / Edema", ["swelling", "edema", "oedema", "सूजन", "ಊತ"], "attention"),
            ("Bleeding", ["bleeding", "blood loss", "रक्तस्राव", "ರಕ್ತಸ್ರಾವ"], "high"),
            ("Blurred vision", ["blurred vision", "blurry vision", "धुंधला"], "high"),
            ("Fever", ["high fever", "fever", "बुखार", "ಜ್ವರ"], "attention"),
            ("Dizziness", ["dizzy", "dizziness", "चक्कर", "ತಲೆತಿರುಗುವಿಕೆ"], "attention"),
            ("Reduced fetal movement", ["reduced movement", "no movement", "baby not moving"], "high"),
        ]
        for label, keywords, severity in danger_checks:
            if any(k in lowered or k in raw for k in keywords):
                if label not in danger_list:
                    danger_list.append(label)
                if severity == "high":
                    risk_level = "high"
                elif risk_level == "normal":
                    risk_level = "attention"

        return blood_pressure, ifa_tablets, ", ".join(danger_list), risk_level

    def _parse_visit(
        self,
        cleaned: str,
        lowered: str,
        language: str,
        known_beneficiaries: Sequence[KnownBeneficiary],
        confidence_warning: bool,
        mixed_detected: bool,
        ref_date: date,
        examples: List[str],
    ) -> VoiceParseResponse:
        name, known = self._extract_beneficiary_name(cleaned, lowered, known_beneficiaries)
        visit_dt, visit_label, visit_explicit = self._extract_visit_date(cleaned, lowered, ref_date)
        follow_dt, follow_label, followup_date_unclear = self._extract_follow_up_date(cleaned, lowered, ref_date)
        pregnancy_months = self._extract_pregnancy_months(cleaned, lowered)
        category = self._classify_category(cleaned, lowered, pregnancy_months, known)
        blood_pressure, ifa_tablets, danger_signs, risk_level = self._extract_clinical_vitals(
            cleaned, lowered
        )

        missing_fields: List[str] = []
        if not name:
            missing_fields.append("beneficiary_name")
        if not visit_explicit:
            missing_fields.append("visit_date")
        if followup_date_unclear:
            missing_fields.append("follow_up_date")

        # Build draft with whatever was safely extracted
        note_parts = []
        if pregnancy_months:
            note_parts.append(f"{pregnancy_months} months pregnant")
        if blood_pressure:
            note_parts.append(f"BP {blood_pressure}")
        if ifa_tablets is not None:
            note_parts.append(f"{ifa_tablets} IFA tablets given")
        if danger_signs:
            note_parts.append(f"Alerts: {danger_signs}")
        if follow_label:
            note_parts.append(f"Follow-up requested for {follow_label}")
        if not note_parts:
            note_parts.append(cleaned)
        notes = "; ".join(note_parts) + ("." if not note_parts[-1].endswith(".") else "")

        draft = ParsedVisitDraft(
            beneficiary_id=known.id if known else None,
            beneficiary_name=name,
            beneficiary_exists=known is not None,
            visit_date=visit_dt.isoformat() if visit_dt else None,
            visit_date_label=visit_label,
            visit_category=category,
            pregnancy_months=pregnancy_months,
            blood_pressure=blood_pressure,
            ifa_tablets=ifa_tablets,
            danger_signs=danger_signs,
            risk_level=risk_level,  # type: ignore[arg-type]
            follow_up_date=follow_dt.isoformat() if follow_dt else None,
            follow_up_label=follow_label,
            notes=notes,
        )

        # If anything critical is missing or ambiguous, ask for clarification instead of guessing
        if missing_fields:
            prompts: List[str] = []
            if "beneficiary_name" in missing_fields:
                prompts.append("Please tell me the beneficiary's name.")
            if "visit_date" in missing_fields:
                prompts.append("Please tell me when the visit happened (for example, today or yesterday).")
            if "follow_up_date" in missing_fields:
                prompts.append("The follow-up date was unclear. Please specify a day or date (for example, tomorrow or Friday).")

            clarification = " ".join(prompts)
            return VoiceParseResponse(
                intent="record_visit",
                transcript=cleaned,
                language=language,
                confidence_warning=confidence_warning,
                mixed_language_detected=mixed_detected,
                clarification_needed=True,
                missing_fields=missing_fields,
                clarification_prompt=clarification,
                confirmation_required=False,
                spoken_reply=clarification,
                visit_draft=draft,
                guidance_examples=examples,
            )

        assert name is not None and visit_label is not None
        spoken_reply = _format_confirmation_reply(
            language=language,
            name=name,
            visit_label=visit_label,
            pregnancy_months=pregnancy_months,
            follow_up_label=follow_label,
            beneficiary_exists=known is not None,
            confidence_warning=confidence_warning,
        )
        if blood_pressure or ifa_tablets is not None or danger_signs:
            clinical_bits = []
            if blood_pressure:
                clinical_bits.append(f"BP {blood_pressure}")
            if ifa_tablets is not None:
                clinical_bits.append(f"{ifa_tablets} IFA tablets")
            if danger_signs:
                clinical_bits.append(f"alert: {danger_signs}")
            if risk_level == "high":
                clinical_bits.append("above standard range — notify ANM or PHC per protocol")
            spoken_reply = f"{spoken_reply} Recorded observations: {', '.join(clinical_bits)}."

        return VoiceParseResponse(
            intent="record_visit",
            transcript=cleaned,
            language=language,
            confidence_warning=confidence_warning,
            mixed_language_detected=mixed_detected,
            clarification_needed=False,
            missing_fields=[],
            confirmation_required=True,
            spoken_reply=spoken_reply,
            visit_draft=draft,
        )


default_voice_parser = DeterministicVoiceParser()
