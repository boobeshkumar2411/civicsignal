"""Emails to residents about their reports, sent through a Gmail account.

Needs EMAIL_ADDRESS and EMAIL_APP_PASSWORD (a Gmail app password, not the account password).
Without them nothing is sent and the app works as before. Emails go out on a background
thread, so a slow mail server never makes a page wait.
"""
import logging
import smtplib
import threading
from email.message import EmailMessage

from .database import setting
from .i18n import ISSUE_NAMES, STATUS_NAMES, name

log = logging.getLogger(__name__)

# {reference} {issue} {status} are filled in. Each event has a subject and a first line.
TEXTS = {
    "en": {
        "created": ("We received your report {reference}", "Thank you. Your report {reference} ({issue}) has been received and sent to the right department."),
        "acknowledged": ("Work has started on {reference}", "An officer has started work on your report {reference} ({issue})."),
        "resolved": ("{reference} is resolved", "Your report {reference} ({issue}) has been marked as resolved."),
        "rejected": ("{reference} was closed", "Your report {reference} ({issue}) was closed as not valid."),
        "status_changed": ("Update on {reference}", "The status of your report {reference} ({issue}) has changed."),
        "status": "Status: {status}",
        "note": "Note from the officer: {note}",
        "reopen": "Not really fixed? Open the report within 7 days to reopen it, or confirm the fix.",
        "link": "Follow your report: {url}",
        "no_link": "Follow your report on CivicSignal with the reference number {reference}.",
        "footer": "CivicSignal is an independent demo, not a government service. Reports are not sent to any department.",
    },
    "ta": {
        "created": ("உங்கள் புகார் {reference} கிடைத்தது", "நன்றி. உங்கள் புகார் {reference} ({issue}) பெறப்பட்டு உரிய துறைக்கு அனுப்பப்பட்டது."),
        "acknowledged": ("{reference}: பணி தொடங்கியது", "உங்கள் புகார் {reference} ({issue}) மீது ஒரு அலுவலர் பணியைத் தொடங்கியுள்ளார்."),
        "resolved": ("{reference} சரிசெய்யப்பட்டது", "உங்கள் புகார் {reference} ({issue}) சரிசெய்யப்பட்டதாகக் குறிக்கப்பட்டுள்ளது."),
        "rejected": ("{reference} முடிக்கப்பட்டது", "உங்கள் புகார் {reference} ({issue}) செல்லாதது என முடிக்கப்பட்டது."),
        "status_changed": ("{reference} பற்றிய தகவல்", "உங்கள் புகார் {reference} ({issue}) நிலை மாறியுள்ளது."),
        "status": "நிலை: {status}",
        "note": "அலுவலரின் குறிப்பு: {note}",
        "reopen": "உண்மையில் சரியாகவில்லையா? 7 நாட்களுக்குள் புகாரைத் திறந்து மீண்டும் திறக்கலாம், அல்லது சரியானதை உறுதிசெய்யலாம்.",
        "link": "உங்கள் புகாரைப் பின்தொடர: {url}",
        "no_link": "CivicSignal-இல் {reference} என்ற எண்ணைக் கொண்டு உங்கள் புகாரைப் பின்தொடரலாம்.",
        "footer": "CivicSignal ஒரு சுயாதீன மாதிரிச் செயலி; அரசு சேவை அல்ல. புகார்கள் எந்தத் துறைக்கும் அனுப்பப்படுவதில்லை.",
    },
    "hi": {
        "created": ("आपकी शिकायत {reference} मिल गई", "धन्यवाद। आपकी शिकायत {reference} ({issue}) मिल गई है और सही विभाग को भेज दी गई है।"),
        "acknowledged": ("{reference} पर काम शुरू हुआ", "एक अधिकारी ने आपकी शिकायत {reference} ({issue}) पर काम शुरू कर दिया है।"),
        "resolved": ("{reference} ठीक कर दी गई", "आपकी शिकायत {reference} ({issue}) को ठीक हुआ चिह्नित किया गया है।"),
        "rejected": ("{reference} बंद कर दी गई", "आपकी शिकायत {reference} ({issue}) को अमान्य बताकर बंद कर दिया गया।"),
        "status_changed": ("{reference} पर अपडेट", "आपकी शिकायत {reference} ({issue}) की स्थिति बदल गई है।"),
        "status": "स्थिति: {status}",
        "note": "अधिकारी की टिप्पणी: {note}",
        "reopen": "सच में ठीक नहीं हुआ? 7 दिनों के भीतर शिकायत खोलकर उसे फिर से खोलें, या ठीक होने की पुष्टि करें।",
        "link": "अपनी शिकायत देखें: {url}",
        "no_link": "CivicSignal पर संदर्भ संख्या {reference} से अपनी शिकायत देखें।",
        "footer": "CivicSignal एक स्वतंत्र डेमो है, सरकारी सेवा नहीं। शिकायतें किसी विभाग को नहीं भेजी जातीं।",
    },
    "te": {
        "created": ("మీ ఫిర్యాదు {reference} అందింది", "ధన్యవాదాలు. మీ ఫిర్యాదు {reference} ({issue}) అందింది, సంబంధిత విభాగానికి పంపబడింది."),
        "acknowledged": ("{reference} పై పని మొదలైంది", "ఒక అధికారి మీ ఫిర్యాదు {reference} ({issue}) పై పని మొదలుపెట్టారు."),
        "resolved": ("{reference} పరిష్కరించబడింది", "మీ ఫిర్యాదు {reference} ({issue}) పరిష్కరించబడినట్లు గుర్తించబడింది."),
        "rejected": ("{reference} మూసివేయబడింది", "మీ ఫిర్యాదు {reference} ({issue}) చెల్లదని మూసివేయబడింది."),
        "status_changed": ("{reference} గురించి సమాచారం", "మీ ఫిర్యాదు {reference} ({issue}) స్థితి మారింది."),
        "status": "స్థితి: {status}",
        "note": "అధికారి గమనిక: {note}",
        "reopen": "నిజంగా సరి కాలేదా? 7 రోజుల్లోగా ఫిర్యాదును తెరిచి మళ్లీ తెరవండి, లేదా సరైందని నిర్ధారించండి.",
        "link": "మీ ఫిర్యాదును చూడండి: {url}",
        "no_link": "CivicSignal లో {reference} సంఖ్యతో మీ ఫిర్యాదును చూడవచ్చు.",
        "footer": "CivicSignal ఒక స్వతంత్ర డెమో, ప్రభుత్వ సేవ కాదు. ఫిర్యాదులు ఏ విభాగానికీ పంపబడవు.",
    },
    "ml": {
        "created": ("നിങ്ങളുടെ പരാതി {reference} ലഭിച്ചു", "നന്ദി. നിങ്ങളുടെ പരാതി {reference} ({issue}) ലഭിച്ചു, ബന്ധപ്പെട്ട വകുപ്പിന് അയച്ചു."),
        "acknowledged": ("{reference}: പണി തുടങ്ങി", "ഒരു ഉദ്യോഗസ്ഥൻ നിങ്ങളുടെ പരാതി {reference} ({issue}) പരിഹരിക്കാനുള്ള പണി തുടങ്ങി."),
        "resolved": ("{reference} പരിഹരിച്ചു", "നിങ്ങളുടെ പരാതി {reference} ({issue}) പരിഹരിച്ചതായി രേഖപ്പെടുത്തി."),
        "rejected": ("{reference} അവസാനിപ്പിച്ചു", "നിങ്ങളുടെ പരാതി {reference} ({issue}) സാധുവല്ലെന്ന് കാണിച്ച് അവസാനിപ്പിച്ചു."),
        "status_changed": ("{reference} സംബന്ധിച്ച വിവരം", "നിങ്ങളുടെ പരാതി {reference} ({issue}) യുടെ നില മാറി."),
        "status": "നില: {status}",
        "note": "ഉദ്യോഗസ്ഥന്റെ കുറിപ്പ്: {note}",
        "reopen": "ശരിക്കും പരിഹരിച്ചില്ലേ? 7 ദിവസത്തിനുള്ളിൽ പരാതി തുറന്ന് വീണ്ടും തുറക്കുക, അല്ലെങ്കിൽ പരിഹരിച്ചെന്ന് ഉറപ്പിക്കുക.",
        "link": "നിങ്ങളുടെ പരാതി കാണുക: {url}",
        "no_link": "CivicSignal-ൽ {reference} എന്ന നമ്പർ ഉപയോഗിച്ച് പരാതി കാണാം.",
        "footer": "CivicSignal ഒരു സ്വതന്ത്ര ഡെമോ ആണ്, സർക്കാർ സേവനമല്ല. പരാതികൾ ഒരു വകുപ്പിനും അയയ്ക്കുന്നില്ല.",
    },
    "kn": {
        "created": ("ನಿಮ್ಮ ದೂರು {reference} ಸ್ವೀಕರಿಸಲಾಗಿದೆ", "ಧನ್ಯವಾದಗಳು. ನಿಮ್ಮ ದೂರು {reference} ({issue}) ಸ್ವೀಕರಿಸಲಾಗಿದೆ ಮತ್ತು ಸಂಬಂಧಿತ ಇಲಾಖೆಗೆ ಕಳುಹಿಸಲಾಗಿದೆ."),
        "acknowledged": ("{reference}: ಕೆಲಸ ಆರಂಭವಾಗಿದೆ", "ಒಬ್ಬ ಅಧಿಕಾರಿ ನಿಮ್ಮ ದೂರು {reference} ({issue}) ಕುರಿತು ಕೆಲಸ ಆರಂಭಿಸಿದ್ದಾರೆ."),
        "resolved": ("{reference} ಪರಿಹರಿಸಲಾಗಿದೆ", "ನಿಮ್ಮ ದೂರು {reference} ({issue}) ಪರಿಹರಿಸಲಾಗಿದೆ ಎಂದು ಗುರುತಿಸಲಾಗಿದೆ."),
        "rejected": ("{reference} ಮುಚ್ಚಲಾಗಿದೆ", "ನಿಮ್ಮ ದೂರು {reference} ({issue}) ಮಾನ್ಯವಲ್ಲ ಎಂದು ಮುಚ್ಚಲಾಗಿದೆ."),
        "status_changed": ("{reference} ಕುರಿತು ಮಾಹಿತಿ", "ನಿಮ್ಮ ದೂರು {reference} ({issue}) ಸ್ಥಿತಿ ಬದಲಾಗಿದೆ."),
        "status": "ಸ್ಥಿತಿ: {status}",
        "note": "ಅಧಿಕಾರಿಯ ಟಿಪ್ಪಣಿ: {note}",
        "reopen": "ನಿಜವಾಗಿಯೂ ಸರಿಯಾಗಿಲ್ಲವೇ? 7 ದಿನಗಳೊಳಗೆ ದೂರು ತೆರೆದು ಮತ್ತೆ ತೆರೆಯಿರಿ, ಅಥವಾ ಸರಿಯಾಗಿದೆ ಎಂದು ದೃಢೀಕರಿಸಿ.",
        "link": "ನಿಮ್ಮ ದೂರನ್ನು ನೋಡಿ: {url}",
        "no_link": "CivicSignal ನಲ್ಲಿ {reference} ಸಂಖ್ಯೆಯಿಂದ ನಿಮ್ಮ ದೂರನ್ನು ನೋಡಬಹುದು.",
        "footer": "CivicSignal ಒಂದು ಸ್ವತಂತ್ರ ಡೆಮೊ, ಸರ್ಕಾರಿ ಸೇವೆಯಲ್ಲ. ದೂರುಗಳನ್ನು ಯಾವುದೇ ಇಲಾಖೆಗೆ ಕಳುಹಿಸುವುದಿಲ್ಲ.",
    },
}
EVENTS = {"created", "acknowledged", "resolved", "rejected", "status_changed"}


def compose(language, kind, report, note=""):
    """(subject, body) for an event, or None for events residents are not emailed about."""
    if kind not in EVENTS:
        return None
    texts = TEXTS.get(language) or TEXTS["en"]
    values = {"reference": report.id, "issue": name(ISSUE_NAMES, report.type, language),
              "status": name(STATUS_NAMES, report.status, language)}
    subject, opening = (part.format(**values) for part in texts[kind])
    lines = [opening, "", texts["status"].format(**values)]
    if note:
        lines.append(texts["note"].format(note=note))
    if kind == "resolved":
        lines += ["", texts["reopen"]]
    url = setting("APP_URL")
    lines += ["", texts["link"].format(url=f"{url.rstrip('/')}/track?ref={report.id}") if url else texts["no_link"].format(**values),
              "", "—", texts["footer"]]
    return f"CivicSignal · {subject}", "\n".join(lines)


def configured():
    return bool(setting("EMAIL_ADDRESS") and setting("EMAIL_APP_PASSWORD"))


def _send(to, subject, body):
    message = EmailMessage()
    message["From"] = f"CivicSignal <{setting('EMAIL_ADDRESS')}>"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
            server.login(setting("EMAIL_ADDRESS"), setting("EMAIL_APP_PASSWORD").replace(" ", ""))
            server.send_message(message)
    except (smtplib.SMTPException, OSError) as error:
        # An email that cannot be sent must never break reporting.
        log.warning("Email to resident failed: %s", error)


def report_event(email, language, kind, report, note=""):
    """Emails the resident about their report in their language, without waiting."""
    content = compose(language, kind, report, note)
    if content and email and configured():
        threading.Thread(target=_send, args=(email, *content), daemon=True).start()
