"""Language registry and resilient translation helpers."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Dict

from deep_translator import GoogleTranslator

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "code": "en",
        "name": "English",
        "native_name": "English",
        "speech_locale": "en-IN",
        "tts_code": "en",
        "badge": "EN",
        "greeting": "Tap the mic and ask your legal question in simple words.",
    },
    "hi": {
        "code": "hi",
        "name": "Hindi",
        "native_name": "हिन्दी",
        "speech_locale": "hi-IN",
        "tts_code": "hi",
        "badge": "हि",
        "greeting": "माइक दबाएं और आसान भाषा में अपना कानूनी सवाल पूछें।",
    },
    "mr": {
        "code": "mr",
        "name": "Marathi",
        "native_name": "मराठी",
        "speech_locale": "mr-IN",
        "tts_code": "mr",
        "badge": "म",
        "greeting": "माइक दाबा आणि सोप्या शब्दांत तुमचा कायदेशीर प्रश्न विचारा.",
    },
    "ta": {
        "code": "ta",
        "name": "Tamil",
        "native_name": "தமிழ்",
        "speech_locale": "ta-IN",
        "tts_code": "ta",
        "badge": "த",
        "greeting": "மைக்கைத் தட்டி உங்கள் சட்டக் கேள்வியை எளிய வார்த்தைகளில் கேளுங்கள்.",
    },
    "te": {
        "code": "te",
        "name": "Telugu",
        "native_name": "తెలుగు",
        "speech_locale": "te-IN",
        "tts_code": "te",
        "badge": "తె",
        "greeting": "మైక్ నొక్కి మీ చట్టపరమైన ప్రశ్నను సరళమైన మాటల్లో అడగండి.",
    },
    "bn": {
        "code": "bn",
        "name": "Bengali",
        "native_name": "বাংলা",
        "speech_locale": "bn-IN",
        "tts_code": "bn",
        "badge": "বা",
        "greeting": "মাইকে ট্যাপ করে সহজ ভাষায় আপনার আইনি প্রশ্ন জিজ্ঞাসা করুন।",
    },
    "gu": {
        "code": "gu",
        "name": "Gujarati",
        "native_name": "ગુજરાતી",
        "speech_locale": "gu-IN",
        "tts_code": "gu",
        "badge": "ગુ",
        "greeting": "માઇક દબાવીને સરળ ભાષામાં તમારો કાનૂની પ્રશ્ન પૂછો.",
    },
    "kn": {
        "code": "kn",
        "name": "Kannada",
        "native_name": "ಕನ್ನಡ",
        "speech_locale": "kn-IN",
        "tts_code": "kn",
        "badge": "ಕ",
        "greeting": "ಮೈಕ್ ಒತ್ತಿ ಸರಳ ಭಾಷೆಯಲ್ಲಿ ನಿಮ್ಮ ಕಾನೂನು ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ.",
    },
    "ml": {
        "code": "ml",
        "name": "Malayalam",
        "native_name": "മലയാളം",
        "speech_locale": "ml-IN",
        "tts_code": "ml",
        "badge": "മ",
        "greeting": "മൈക്ക് ടാപ്പ് ചെയ്ത് ലളിതമായ ഭാഷയിൽ നിങ്ങളുടെ നിയമ ചോദ്യം ചോദിക്കൂ.",
    },
    "pa": {
        "code": "pa",
        "name": "Punjabi",
        "native_name": "ਪੰਜਾਬੀ",
        "speech_locale": "pa-IN",
        "tts_code": "pa",
        "badge": "ਪੰ",
        "greeting": "ਮਾਈਕ ਦਬਾਓ ਅਤੇ ਸੌਖੇ ਸ਼ਬਦਾਂ ਵਿੱਚ ਆਪਣਾ ਕਾਨੂੰਨੀ ਸਵਾਲ ਪੁੱਛੋ।",
    },
    "ur": {
        "code": "ur",
        "name": "Urdu",
        "native_name": "اردو",
        "speech_locale": "ur-IN",
        "tts_code": "ur",
        "badge": "اُ",
        "greeting": "مائیک دبائیں اور آسان الفاظ میں اپنا قانونی سوال پوچھیں۔",
    },
    "ne": {
        "code": "ne",
        "name": "Nepali",
        "native_name": "नेपाली",
        "speech_locale": "ne-NP",
        "tts_code": "ne",
        "badge": "ने",
        "greeting": "माइक थिचेर सरल भाषामा आफ्नो कानुनी प्रश्न सोध्नुहोस्।",
    },
}

DISCLAIMERS: Dict[str, str] = {
    "en": "Safety Note: This app gives general legal information from official Indian sources. It is not a substitute for advice from a qualified lawyer.",
    "hi": "सुरक्षा सूचना: यह ऐप आधिकारिक भारतीय स्रोतों से सामान्य कानूनी जानकारी देता है। यह किसी योग्य वकील की सलाह का विकल्प नहीं है।",
    "mr": "सुरक्षा सूचना: हे ॲप अधिकृत भारतीय स्रोतांवर आधारित सामान्य कायदेशीर माहिती देते. हा पात्र वकिलांच्या सल्ल्याला पर्याय नाही.",
}

UI_STRINGS_BASE: Dict[str, Dict[str, str]] = {
    "en": {
        "app_title": "Legal Mitra",
        "app_tagline": "Simple Voice-First Legal Help for Everyone",
        "choose_language": "Choose Your Language",
        "choose_language_sub": "Tap a language button below. You can speak or type in your language.",
        "change_language": "Language",
        "read_aloud_on": "Auto Read Aloud: ON",
        "read_aloud_off": "Auto Read Aloud: OFF",
        "tap_to_speak": "Tap to Speak Your Question",
        "listening": "Listening... Speak clearly now",
        "stop_listening": "Tap to Stop",
        "ask_placeholder": "Or type your question here (e.g., What is free legal aid?)",
        "ask_button": "Get Simple Answer",
        "tab_ask": "Ask Help",
        "tab_laws": "All Laws",
        "tab_terms": "Simple Words",
        "tab_steps": "Step Guides",
        "tab_aid": "Legal Aid",
        "listen_answer": "Listen",
        "stop_audio": "Stop Audio",
        "quick_topics": "Common Legal Questions (Tap to Listen & Read)",
        "what_to_do": "What You Can Do Next",
        "official_source": "Verified Official Source",
        "helpful_services": "Official Legal Aid Services for You",
        "laws_title": "Citizen's A–Z Law Dictionary (All Key Indian Laws)",
        "laws_search_placeholder": "Search any law by name, topic, or right (e.g., Consumer, Wages, RTI, RERA, Cyber)...",
        "laws_all_letters": "All A–Z",
        "key_rights": "Key Citizen Rights",
        "jargon_title": "Simplify Legal Words",
        "jargon_placeholder": "Paste a legal sentence or word (e.g., FIR, Bail, Affidavit, Vakalatnama)...",
        "jargon_button": "Explain Simply",
        "steps_title": "Step-by-Step Legal Procedures",
        "docs_needed": "Documents / Details Helpful to Keep",
        "aid_title": "Official Government Legal Aid & Helplines",
        "call_helpline": "Helpline",
        "visit_portal": "Open Official Portal",
        "no_match": "We could not find an exact topic, so here are the closest verified guides and free official helplines (NALSA 15100).",
    },
    "hi": {
        "app_title": "लीगल मित्र (Legal Mitra)",
        "app_tagline": "सभी के लिए सरल और आवाज-आधारित कानूनी सहायता",
        "choose_language": "अपनी भाषा चुनें",
        "choose_language_sub": "नीचे अपनी भाषा चुनें। आप अपनी भाषा में बोलकर या लिखकर सवाल पूछ सकते हैं।",
        "change_language": "भाषा",
        "read_aloud_on": "जवाब सुनें: चालू",
        "read_aloud_off": "जवाब सुनें: बंद",
        "tap_to_speak": "बोलकर सवाल पूछने के लिए दबाएं",
        "listening": "सुन रहा हूँ... अब साफ बोलें",
        "stop_listening": "रोकने के लिए दबाएं",
        "ask_placeholder": "या यहाँ अपना सवाल लिखें (जैसे: मुफ्त कानूनी सहायता क्या है?)",
        "ask_button": "सरल जवाब पाएं",
        "tab_ask": "सवाल पूछें",
        "tab_laws": "सभी कानून",
        "tab_terms": "आसान शब्द",
        "tab_steps": "प्रक्रिया गाइड",
        "tab_aid": "कानूनी मदद",
        "listen_answer": "सुनें",
        "stop_audio": "आवाज रोकें",
        "quick_topics": "आम कानूनी सवाल (सुनने और पढ़ने के लिए दबाएं)",
        "what_to_do": "अब आप क्या कर सकते हैं",
        "official_source": "सत्यापित सरकारी स्रोत",
        "helpful_services": "आपके लिए आधिकारिक कानूनी सहायता सेवाएं",
        "laws_title": "नागरिक कानून शब्दकोश (A–Z सभी प्रमुख भारतीय कानून)",
        "laws_search_placeholder": "नाम, विषय या अधिकार से कोई भी कानून खोजें (जैसे: उपभोक्ता, मजदूरी, RTI, RERA)...",
        "laws_all_letters": "सभी A–Z",
        "key_rights": "नागरिकों के मुख्य अधिकार",
        "jargon_title": "कठिन कानूनी शब्दों को आसान भाषा में समझें",
        "jargon_placeholder": "कोई कानूनी शब्द या वाक्य लिखें (जैसे: FIR, Bail, Affidavit, Vakalatnama)...",
        "jargon_button": "सरल भाषा में समझें",
        "steps_title": "चरण-दर-चरण कानूनी प्रक्रिया गाइड",
        "docs_needed": "साथ रखने योग्य जरूरी दस्तावेज / जानकारी",
        "aid_title": "आधिकारिक सरकारी कानूनी सहायता और हेल्पलाइन",
        "call_helpline": "हेल्पलाइन",
        "visit_portal": "सरकारी पोर्टल खोलें",
        "no_match": "सटीक विषय नहीं मिला, इसलिए नीचे सबसे करीबी जानकारी और मुफ्त सरकारी हेल्पलाइन (NALSA 15100) दी गई है।",
    },
    "mr": {
        "app_title": "लीगल मित्र (Legal Mitra)",
        "app_tagline": "सर्वांसाठी सोपी आणि आवाजावर आधारित कायदेशीर मदत",
        "choose_language": "तुमची भाषा निवडा",
        "choose_language_sub": "खालील भाषा निवडा. तुम्ही तुमच्या भाषेत बोलून किंवा लिहून प्रश्न विचारू शकता.",
        "change_language": "भाषा",
        "read_aloud_on": "मोठ्याने वाचा: सुरू",
        "read_aloud_off": "मोठ्याने वाचा: बंद",
        "tap_to_speak": "बोलून प्रश्न विचारण्यासाठी दाबा",
        "listening": "ऐकत आहे... आता स्पष्ट बोला",
        "stop_listening": "थांबवण्यासाठी दाबा",
        "ask_placeholder": "किंवा तुमचा प्रश्न येथे लिहा (उदा. मोफत कायदेशीर मदत म्हणजे काय?)",
        "ask_button": "सोपे उत्तर मिळवा",
        "tab_ask": "प्रश्न विचारा",
        "tab_laws": "सर्व कायदे",
        "tab_terms": "सोपे शब्द",
        "tab_steps": "पायरी मार्गदर्शक",
        "tab_aid": "कायदेशीर मदत",
        "listen_answer": "ऐका",
        "stop_audio": "आवाज थांबवा",
        "quick_topics": "नेहमीचे कायदेशीर प्रश्न (ऐकण्यासाठी आणि वाचण्यासाठी दाबा)",
        "what_to_do": "पुढे तुम्ही काय करू शकता",
        "official_source": "पडताळलेला अधिकृत स्रोत",
        "helpful_services": "तुमच्यासाठी अधिकृत कायदेशीर मदत सेवा",
        "laws_title": "नागरिक कायदा शब्दकोश (A–Z सर्व प्रमुख भारतीय कायदे)",
        "laws_search_placeholder": "नाव, विषय किंवा हक्काने कोणताही कायदा शोधा (उदा. ग्राहक, मजुरी, RTI, RERA)...",
        "laws_all_letters": "सर्व A–Z",
        "key_rights": "नागरिकांचे मुख्य हक्क",
        "jargon_title": "अवघड कायदेशीर शब्द सोप्या भाषेत समजून घ्या",
        "jargon_placeholder": "कायदेशीर शब्द किंवा वाक्य टाका (उदा. FIR, Bail, Affidavit, Vakalatnama)...",
        "jargon_button": "सोप्या भाषेत समजावून सांगा",
        "steps_title": "पायरी-पायरीने कायदेशीर प्रक्रिया मार्गदर्शक",
        "docs_needed": "सोबत ठेवण्याची आवश्यक कागदपत्रे / माहिती",
        "aid_title": "अधिकृत सरकारी कायदेशीर मदत व हेल्पलाइन",
        "call_helpline": "हेल्पलाइन",
        "visit_portal": "अधिकृत पोर्टल उघडा",
        "no_match": "नेमका विषय सापडला नाही, त्यामुळे जवळची माहिती आणि मोफत सरकारी हेल्पलाइन (NALSA 15100) दिली आहे.",
    },
}


def normalize_lang(lang: str | None) -> str:
    """Return a valid supported language code, defaulting to English."""
    if not lang:
        return "en"
    code = lang.strip().lower().split("-")[0]
    return code if code in SUPPORTED_LANGUAGES else "en"


@lru_cache(maxsize=2048)
def translate_text(text: str, target_lang: str, source_lang: str = "en") -> str:
    """Translate text into target_lang, caching results and falling back safely."""
    clean = (text or "").strip()
    if not clean:
        return ""
    target = normalize_lang(target_lang)
    source = "auto" if source_lang == "auto" else normalize_lang(source_lang)
    if target == source:
        return clean

    try:
        translated = GoogleTranslator(source=source, target=target).translate(clean)
        return translated or clean
    except Exception as exc:  # pragma: no cover - network fallback path
        logger.warning("Translation fallback (%s -> %s): %s", source, target, exc)
        return clean


def translate_to_english(text: str, source_lang: str = "auto") -> str:
    """Translate an incoming regional query to English for cross-lingual retrieval."""
    clean = (text or "").strip()
    if not clean:
        return ""
    if clean.isascii():
        return clean
    try:
        translated = GoogleTranslator(source=source_lang, target="en").translate(clean)
        return translated or clean
    except Exception as exc:  # pragma: no cover - network fallback path
        logger.warning("Query translation to English failed: %s", exc)
        return clean


def get_disclaimer(lang: str) -> str:
    """Return the legal safety disclaimer in the requested language."""
    code = normalize_lang(lang)
    if code in DISCLAIMERS:
        return DISCLAIMERS[code]
    return translate_text(DISCLAIMERS["en"], code, "en")


def get_ui_strings(lang: str) -> Dict[str, str]:
    """Return localized UI labels for the requested language."""
    code = normalize_lang(lang)
    if code in UI_STRINGS_BASE:
        return dict(UI_STRINGS_BASE[code])
    return {
        key: translate_text(value, code, "en")
        for key, value in UI_STRINGS_BASE["en"].items()
    }


def localize_record(
    translations: Dict[str, dict], lang: str, fallback_lang: str = "en"
) -> dict:
    """Return a localized copy of a structured dict, translating dynamically if needed."""
    code = normalize_lang(lang)
    if code in translations:
        return dict(translations[code])

    base = translations.get(fallback_lang) or next(iter(translations.values()))
    localized: dict = {}
    for key, val in base.items():
        if isinstance(val, str):
            localized[key] = translate_text(val, code, fallback_lang)
        elif isinstance(val, list):
            localized[key] = [
                translate_text(item, code, fallback_lang) if isinstance(item, str) else item
                for item in val
            ]
        else:
            localized[key] = val
    return localized
