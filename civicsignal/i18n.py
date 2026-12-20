"""Names of issues, statuses, departments and urgencies in every language, shared by the
website and the emails. English is the fallback for anything missing."""

ISSUE_NAMES = {
    "Pothole": {"en": "Road damage", "ta": "சாலைச் சேதம்", "hi": "सड़क की खराबी", "te": "రోడ్డు దెబ్బతినడం", "ml": "റോഡ് തകർച്ച", "kn": "ರಸ್ತೆ ಹಾನಿ"},
    "Streetlight": {"en": "Streetlight", "ta": "தெருவிளக்கு", "hi": "स्ट्रीट लाइट", "te": "వీధి దీపం", "ml": "തെരുവുവിളക്ക്", "kn": "ಬೀದಿ ದೀಪ"},
    "Water Supply": {"en": "Water supply", "ta": "குடிநீர்", "hi": "पानी की आपूर्ति", "te": "నీటి సరఫరా", "ml": "ജലവിതരണം", "kn": "ನೀರು ಪೂರೈಕೆ"},
    "Waste": {"en": "Garbage", "ta": "குப்பை", "hi": "कचरा", "te": "చెత్త", "ml": "മാലിന്യം", "kn": "ಕಸ"},
    "Drainage": {"en": "Drainage", "ta": "வடிகால்", "hi": "नाली", "te": "డ్రైనేజీ", "ml": "അഴുക്കുചാൽ", "kn": "ಚರಂಡಿ"},
}

ISSUE_HINTS = {
    "Pothole": {"en": "Potholes and broken surfaces", "ta": "பள்ளங்கள், உடைந்த சாலை", "hi": "गड्ढे और टूटी सड़क", "te": "గుంతలు, పాడైన రోడ్డు", "ml": "കുഴികളും തകർന്ന റോഡും", "kn": "ಗುಂಡಿಗಳು, ಒಡೆದ ರಸ್ತೆ"},
    "Streetlight": {"en": "Broken or not working", "ta": "உடைந்தது அல்லது எரியவில்லை", "hi": "टूटी या बंद", "te": "విరిగింది లేదా వెలగడం లేదు", "ml": "പൊട്ടിയതോ കത്താത്തതോ", "kn": "ಒಡೆದಿದೆ ಅಥವಾ ಉರಿಯುತ್ತಿಲ್ಲ"},
    "Water Supply": {"en": "Pipe leaks or no water", "ta": "குழாய் கசிவு அல்லது நீர் வரவில்லை", "hi": "पाइप लीक या पानी नहीं", "te": "పైపు లీకేజీ లేదా నీరు రావడం లేదు", "ml": "പൈപ്പ് ചോർച്ച അല്ലെങ്കിൽ വെള്ളമില്ല", "kn": "ಪೈಪ್ ಸೋರಿಕೆ ಅಥವಾ ನೀರಿಲ್ಲ"},
    "Waste": {"en": "Overflowing or not collected", "ta": "நிரம்பி வழிகிறது அல்லது அகற்றப்படவில்லை", "hi": "भरा हुआ या उठाया नहीं गया", "te": "నిండిపోయింది లేదా తీసుకెళ్లలేదు", "ml": "നിറഞ്ഞൊഴുകുന്നു അല്ലെങ്കിൽ ശേഖരിച്ചിട്ടില്ല", "kn": "ತುಂಬಿ ಹರಿಯುತ್ತಿದೆ ಅಥವಾ ಸಂಗ್ರಹಿಸಿಲ್ಲ"},
    "Drainage": {"en": "Blocked drains and flooding", "ta": "அடைப்பு, நீர் தேக்கம்", "hi": "नाली जाम और जलभराव", "te": "మూసుకుపోయిన కాలువ, నీటి నిల్వ", "ml": "അടഞ്ഞ ചാലും വെള്ളക്കെട്ടും", "kn": "ಕಟ್ಟಿಕೊಂಡ ಚರಂಡಿ, ನೀರು ನಿಲ್ಲುವುದು"},
}

STATUS_NAMES = {
    "Escalated": {"en": "Escalated", "ta": "காலம் கடந்தது", "hi": "समय सीमा पार", "te": "గడువు దాటింది", "ml": "സമയപരിധി കഴിഞ്ഞു", "kn": "ಗಡುವು ಮೀರಿದೆ"},
    "Attention": {"en": "Needs attention", "ta": "கவனம் தேவை", "hi": "ध्यान देना है", "te": "శ్రద్ధ అవసరం", "ml": "ശ്രദ്ധ ആവശ്യമാണ്", "kn": "ಗಮನ ಅಗತ್ಯ"},
    "Progress": {"en": "In progress", "ta": "பணி நடைபெறுகிறது", "hi": "काम जारी है", "te": "పని జరుగుతోంది", "ml": "പണി നടക്കുന്നു", "kn": "ಕೆಲಸ ನಡೆಯುತ್ತಿದೆ"},
    "Resolved": {"en": "Resolved", "ta": "சரிசெய்யப்பட்டது", "hi": "ठीक कर दिया गया", "te": "పరిష్కరించబడింది", "ml": "പരിഹരിച്ചു", "kn": "ಪರಿಹರಿಸಲಾಗಿದೆ"},
    "Rejected": {"en": "Not valid", "ta": "செல்லாதது", "hi": "अमान्य", "te": "చెల్లదు", "ml": "സാധുവല്ല", "kn": "ಮಾನ್ಯವಲ್ಲ"},
}

DEPARTMENT_NAMES = {
    "Roads & Transport Department": {"en": "Roads & Transport", "ta": "சாலை மற்றும் போக்குவரத்து", "hi": "सड़क और परिवहन", "te": "రోడ్లు మరియు రవాణా", "ml": "റോഡുകളും ഗതാഗതവും", "kn": "ರಸ್ತೆ ಮತ್ತು ಸಾರಿಗೆ"},
    "Electrical Services Department": {"en": "Electrical Services", "ta": "மின் சேவைகள்", "hi": "विद्युत सेवाएँ", "te": "విద్యుత్ సేవలు", "ml": "വൈദ്യുത സേവനങ്ങൾ", "kn": "ವಿದ್ಯುತ್ ಸೇವೆಗಳು"},
    "Water & Drainage Department": {"en": "Water & Drainage", "ta": "குடிநீர் மற்றும் வடிகால்", "hi": "जल और जल निकासी", "te": "నీరు మరియు డ్రైనేజీ", "ml": "ജലവും ഡ്രെയിനേജും", "kn": "ನೀರು ಮತ್ತು ಒಳಚರಂಡಿ"},
    "Sanitation & Waste Department": {"en": "Sanitation & Waste", "ta": "சுகாதாரம் மற்றும் கழிவு", "hi": "स्वच्छता और कचरा", "te": "పారిశుద్ధ్యం మరియు వ్యర్థాలు", "ml": "ശുചിത്വവും മാലിന്യവും", "kn": "ನೈರ್ಮಲ್ಯ ಮತ್ತು ತ್ಯಾಜ್ಯ"},
}

URGENCY_NAMES = {
    "Standard": {"en": "Standard", "ta": "இயல்பு", "hi": "सामान्य", "te": "సాధారణం", "ml": "സാധാരണ", "kn": "ಸಾಮಾನ್ಯ"},
    "High": {"en": "High", "ta": "அவசரம்", "hi": "ज़रूरी", "te": "అత్యవసరం", "ml": "അടിയന്തരം", "kn": "ತುರ್ತು"},
    "Safety critical": {"en": "Danger", "ta": "ஆபத்து", "hi": "खतरा", "te": "ప్రమాదం", "ml": "അപകടം", "kn": "ಅಪಾಯ"},
}


def name(table, key, language):
    """table[key] in the language, falling back to English, then to the key itself."""
    names = table.get(key, {})
    return names.get(language) or names.get("en") or key
