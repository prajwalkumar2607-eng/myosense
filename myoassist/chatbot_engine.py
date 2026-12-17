"""AI Muscle Therapy Chatbot with environment-configured AI API + structured knowledge base fallback."""

import os
from typing import Any, Dict, Optional
import requests


SAFETY_DISCLAIMER = (
    "Note: I am an educational muscle-health assistant, not a doctor or physiotherapist. "
    "I cannot diagnose conditions or prescribe medication."
)

URGENT_KEYWORDS = [
    "chest pain",
    "chest tightness",
    "shortness of breath",
    "difficulty breathing",
    "numbness",
    "tingling",
    "loss of sensation",
    "sudden weakness",
    "paralysis",
    "can't move",
    "cannot move",
    "broken bone",
    "fracture",
    "head injury",
    "fainting",
    "severe sudden",
]

# The language chooser uses ISO language codes so the same setting can be sent
# by the web UI and used in prompts to either configured AI provider.
CHATBOT_LANGUAGES = {
    "en": "English", "hi": "हिन्दी", "bn": "বাংলা", "te": "తెలుగు",
    "mr": "मराठी", "ta": "தமிழ்", "gu": "ગુજરાતી", "kn": "ಕನ್ನಡ",
    "ml": "മലയാളം", "pa": "ਪੰਜਾਬੀ", "ur": "اردو", "or": "ଓଡ଼ିଆ",
    "as": "অসমীয়া",
}

# Short, locally available fallback answers keep language support useful even
# when no paid AI key is configured. Open-ended answers use the selected
# language through the existing Gemini/OpenAI integrations when configured.
LOCALIZED_FALLBACKS = {
    "hi": {
        "default": "मैं मांसपेशियों की जकड़न, सामान्य मांसपेशी जानकारी, सुरक्षित हलचल और आपके आकलन को समझने में मदद कर सकता हूँ।",
        "tight": "मांसपेशियों में जकड़न लंबे समय तक एक ही मुद्रा, थकान या कम हलचल से हो सकती है। हल्की, दर्द-रहित हलचल करें और दर्द बढ़े तो रुकें।",
        "stretch": "हल्का खिंचाव ही रखें—तेज दर्द, जलन या चुभन नहीं। धीरे चलें, उछलें नहीं, और दर्द बढ़े तो तुरंत रुकें।",
        "assessment": "मैं आपके हाल के आकलन को सरल भाषा में समझा सकता हूँ। आप पूछ सकते हैं: ‘मेरे आकलन का क्या मतलब है?’",
        "urgent": "आपने गंभीर हो सकने वाले लक्षण बताए हैं। अभी स्ट्रेच न करें; तुरंत योग्य स्वास्थ्यकर्मी या आपातकालीन सेवा से संपर्क करें।",
        "safety": "यह केवल शैक्षिक जानकारी है, निदान या इलाज नहीं।",
        "context": "आपके हाल के आकलन में {areas} क्षेत्र के लिए दर्द का स्तर {intensity}/10 बताया गया है। यह आपकी दी हुई जानकारी है, निदान नहीं।",
        "tight_words": ["जकड़न", "कसाव", "टाइट"], "stretch_words": ["खिंचाव", "स्ट्रेच", "व्यायाम"], "assessment_words": ["आकलन", "रिपोर्ट", "परिणाम"],
    },
    "bn": {
        "default": "আমি পেশির টান, পেশি সম্পর্কে সাধারণ তথ্য, নিরাপদ নড়াচড়া এবং আপনার মূল্যায়ন বুঝতে সাহায্য করতে পারি।",
        "tight": "দীর্ঘক্ষণ একই ভঙ্গিতে থাকা, ক্লান্তি বা কম নড়াচড়ায় পেশি শক্ত লাগতে পারে। আরামদায়ক, ব্যথাহীন নড়াচড়া করুন; ব্যথা বাড়লে থামুন।",
        "stretch": "শুধু হালকা টান অনুভব করুন—তীব্র ব্যথা বা জ্বালা নয়। ধীরে নড়ুন, ঝাঁকুনি দেবেন না; ব্যথা বাড়লে থামুন।",
        "assessment": "আপনার সাম্প্রতিক মূল্যায়ন সহজভাবে বুঝতে সাহায্য করতে পারি। জিজ্ঞেস করুন: ‘আমার মূল্যায়নের অর্থ কী?’",
        "urgent": "আপনি গুরুতর হতে পারে এমন লক্ষণ বলেছেন। এখন স্ট্রেচ করবেন না; দ্রুত স্বাস্থ্যকর্মী বা জরুরি পরিষেবার সাহায্য নিন।",
        "safety": "এটি শিক্ষামূলক তথ্য, রোগ নির্ণয় বা চিকিৎসা নয়।",
        "context": "আপনার সাম্প্রতিক মূল্যায়নে {areas} অঞ্চলের ব্যথার মাত্রা {intensity}/10 বলা হয়েছে। এটি আপনার দেওয়া তথ্য, রোগ নির্ণয় নয়।",
        "tight_words": ["শক্ত", "টান", "কঠিন"], "stretch_words": ["স্ট্রেচ", "ব্যায়াম"], "assessment_words": ["মূল্যায়ন", "রিপোর্ট", "ফলাফল"],
    },
    "te": {
        "default": "కండరాల బిగుతు, సాధారణ కండరాల సమాచారం, సురక్షిత కదలికలు, మీ అంచనాను అర్థం చేసుకోవడంలో నేను సహాయపడగలను.",
        "tight": "ఎక్కువసేపు ఒకే భంగిమలో ఉండటం, అలసట లేదా తక్కువ కదలిక వల్ల కండరాలు బిగుసుకోవచ్చు. నొప్పిలేని సున్నితమైన కదలిక చేయండి; నొప్పి పెరిగితే ఆపండి.",
        "stretch": "స్వల్పమైన లాగుడు మాత్రమే ఉండాలి—తీవ్రమైన నొప్పి లేదా మంట కాదు. నెమ్మదిగా కదలండి; నొప్పి పెరిగితే వెంటనే ఆపండి.",
        "assessment": "మీ తాజా అంచనాను సులభంగా వివరించగలను. ‘నా అంచనా అర్థం ఏమిటి?’ అని అడగండి.",
        "urgent": "మీరు తీవ్రమైనవై ఉండే లక్షణాలు చెప్పారు. ఇప్పుడే స్ట్రెచ్ చేయవద్దు; వెంటనే ఆరోగ్య నిపుణుడిని లేదా అత్యవసర సేవలను సంప్రదించండి.",
        "safety": "ఇది విద్యాపరమైన సమాచారం మాత్రమే; వైద్య నిర్ధారణ లేదా చికిత్స కాదు.",
        "context": "మీ తాజా అంచనాలో {areas} ప్రాంతానికి నొప్పి స్థాయి {intensity}/10గా నమోదైంది. ఇది మీరు అందించిన సమాచారం మాత్రమే; నిర్ధారణ కాదు.",
        "tight_words": ["బిగుతు", "గట్టిగా", "కండరాల నొప్పి"], "stretch_words": ["స్ట్రెచ్", "వ్యాయామం"], "assessment_words": ["అంచనా", "ఫలితం", "రిపోర్ట్"],
    },
    "mr": {
        "default": "मी स्नायूंचा ताण, स्नायूंविषयी सामान्य माहिती, सुरक्षित हालचाल आणि तुमचे मूल्यांकन समजावून सांगू शकतो.",
        "tight": "एकाच स्थितीत जास्त वेळ राहणे, थकवा किंवा कमी हालचाल यामुळे स्नायू ताठर वाटू शकतात. हलकी, वेदनारहित हालचाल करा; वेदना वाढल्यास थांबा.",
        "stretch": "फक्त सौम्य ताण जाणवू द्या—तीव्र वेदना किंवा जळजळ नको. हळू हालचाल करा; वेदना वाढल्यास थांबा.",
        "assessment": "तुमचे अलीकडील मूल्यांकन सोप्या भाषेत समजावू शकतो. विचारा: ‘माझ्या मूल्यांकनाचा अर्थ काय?’",
        "urgent": "तुम्ही गंभीर असू शकणारी लक्षणे सांगितली आहेत. आत्ता स्ट्रेच करू नका; त्वरित आरोग्यतज्ज्ञ किंवा आपत्कालीन सेवांशी संपर्क साधा.",
        "safety": "ही शैक्षणिक माहिती आहे; निदान किंवा उपचार नाही.",
        "context": "तुमच्या अलीकडील मूल्यांकनात {areas} भागातील वेदना {intensity}/10 नोंदवल्या आहेत. ही तुम्ही दिलेली माहिती आहे, निदान नाही.",
        "tight_words": ["ताठर", "आखड", "जकड"], "stretch_words": ["स्ट्रेच", "व्यायाम"], "assessment_words": ["मूल्यांकन", "अहवाल", "निकाल"],
    },
    "ta": {
        "default": "தசை இறுக்கம், பொதுவான தசைத் தகவல், பாதுகாப்பான அசைவுகள் மற்றும் உங்கள் மதிப்பீட்டை புரிந்துகொள்ள நான் உதவலாம்.",
        "tight": "நீண்ட நேரம் ஒரே நிலையில் இருப்பது, சோர்வு அல்லது குறைந்த அசைவு தசை இறுக்கத்தை ஏற்படுத்தலாம். வலியில்லாத மென்மையான அசைவுகளைச் செய்யுங்கள்; வலி அதிகரித்தால் நிறுத்துங்கள்.",
        "stretch": "லேசான இழுப்பு மட்டும் இருக்கட்டும்—கூர்மையான வலி அல்லது எரிச்சல் வேண்டாம். மெதுவாக அசையுங்கள்; வலி அதிகரித்தால் நிறுத்துங்கள்.",
        "assessment": "உங்கள் சமீபத்திய மதிப்பீட்டை எளிமையாக விளக்கலாம். ‘என் மதிப்பீட்டின் பொருள் என்ன?’ என்று கேளுங்கள்.",
        "urgent": "தீவிரமாக இருக்கக்கூடிய அறிகுறிகளை நீங்கள் குறிப்பிட்டுள்ளீர்கள். இப்போது நீட்டிப்பு செய்ய வேண்டாம்; உடனே சுகாதார நிபுணரை அல்லது அவசர சேவையை அணுகுங்கள்.",
        "safety": "இது கல்வி நோக்கத்திற்கான தகவல் மட்டுமே; நோயறிதல் அல்லது சிகிச்சை அல்ல.",
        "context": "உங்கள் சமீபத்திய மதிப்பீட்டில் {areas} பகுதியில் வலி அளவு {intensity}/10 எனக் குறிப்பிடப்பட்டுள்ளது. இது நீங்கள் வழங்கிய தகவல் மட்டுமே; நோயறிதல் அல்ல.",
        "tight_words": ["இறுக்கம்", "விறைப்பு", "தசை வலி"], "stretch_words": ["நீட்டிப்பு", "உடற்பயிற்சி"], "assessment_words": ["மதிப்பீடு", "முடிவு", "அறிக்கை"],
    },
    "gu": {
        "default": "હું સ્નાયુઓના ખેંચાણ, સ્નાયુઓ વિશેની સામાન્ય માહિતી, સલામત હલનચલન અને તમારું મૂલ્યાંકન સમજવામાં મદદ કરી શકું છું.",
        "tight": "લાંબા સમય સુધી એક જ સ્થિતિમાં રહેવું, થાક અથવા ઓછી હલનચલનથી સ્નાયુઓ કડક લાગી શકે છે. હળવી, પીડા વગરની હલનચલન કરો; પીડા વધે તો અટકો.",
        "stretch": "માત્ર હળવો ખેંચાવ અનુભવવો જોઈએ—તીવ્ર પીડા કે બળતરા નહીં. ધીમે હલો; પીડા વધે તો તરત અટકો.",
        "assessment": "તમારું તાજેતરનું મૂલ્યાંકન સરળ ભાષામાં સમજાવી શકું છું. પૂછો: ‘મારા મૂલ્યાંકનનો અર્થ શું છે?’",
        "urgent": "તમે ગંભીર હોઈ શકે તેવા લક્ષણો જણાવ્યા છે. હમણાં સ્ટ્રેચ ન કરો; તરત આરોગ્ય નિષ્ણાત અથવા ઇમરજન્સી સેવાનો સંપર્ક કરો.",
        "safety": "આ માત્ર શૈક્ષણિક માહિતી છે; નિદાન કે સારવાર નથી.",
        "context": "તમારા તાજેતરના મૂલ્યાંકનમાં {areas} ભાગ માટે પીડાનું સ્તર {intensity}/10 દર્શાવ્યું છે. આ તમે આપેલી માહિતી છે, નિદાન નથી.",
        "tight_words": ["કડક", "જકડ", "ખેંચાણ"], "stretch_words": ["સ્ટ્રેચ", "કસરત"], "assessment_words": ["મૂલ્યાંકન", "પરિણામ", "રિપોર્ટ"],
    },
    "kn": {
        "default": "ಸ್ನಾಯು ಬಿಗಿತ, ಸಾಮಾನ್ಯ ಸ್ನಾಯು ಮಾಹಿತಿ, ಸುರಕ್ಷಿತ ಚಲನೆ ಮತ್ತು ನಿಮ್ಮ ಮೌಲ್ಯಮಾಪನವನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು ನಾನು ಸಹಾಯ ಮಾಡಬಹುದು.",
        "tight": "ಒಂದೇ ಭಂಗಿಯಲ್ಲಿ ಹೆಚ್ಚು ಹೊತ್ತು ಇರುವುದು, ದಣಿವು ಅಥವಾ ಕಡಿಮೆ ಚಲನೆಯಿಂದ ಸ್ನಾಯು ಬಿಗಿತ ಉಂಟಾಗಬಹುದು. ನೋವಿಲ್ಲದ ಮೃದುವಾದ ಚಲನೆ ಮಾಡಿ; ನೋವು ಹೆಚ್ಚಾದರೆ ನಿಲ್ಲಿಸಿ.",
        "stretch": "ಸೌಮ್ಯವಾದ ಎಳೆತ ಮಾತ್ರ ಇರಲಿ—ತೀವ್ರ ನೋವು ಅಥವಾ ಉರಿ ಬೇಡ. ನಿಧಾನವಾಗಿ ಚಲಿಸಿ; ನೋವು ಹೆಚ್ಚಾದರೆ ತಕ್ಷಣ ನಿಲ್ಲಿಸಿ.",
        "assessment": "ನಿಮ್ಮ ಇತ್ತೀಚಿನ ಮೌಲ್ಯಮಾಪನವನ್ನು ಸರಳವಾಗಿ ವಿವರಿಸಬಹುದು. ‘ನನ್ನ ಮೌಲ್ಯಮಾಪನದ ಅರ್ಥವೇನು?’ ಎಂದು ಕೇಳಿ.",
        "urgent": "ಗಂಭೀರವಾಗಿರಬಹುದಾದ ಲಕ್ಷಣಗಳನ್ನು ನೀವು ಹೇಳಿದ್ದೀರಿ. ಈಗ ಸ್ಟ್ರೆಚ್ ಮಾಡಬೇಡಿ; ತಕ್ಷಣ ಆರೋಗ್ಯ ತಜ್ಞರನ್ನು ಅಥವಾ ತುರ್ತು ಸೇವೆಯನ್ನು ಸಂಪರ್ಕಿಸಿ.",
        "safety": "ಇದು ಶಿಕ್ಷಣ ಉದ್ದೇಶದ ಮಾಹಿತಿ ಮಾತ್ರ; ರೋಗನಿರ್ಣಯ ಅಥವಾ ಚಿಕಿತ್ಸೆ ಅಲ್ಲ.",
        "context": "ನಿಮ್ಮ ಇತ್ತೀಚಿನ ಮೌಲ್ಯಮಾಪನದಲ್ಲಿ {areas} ಭಾಗದ ನೋವಿನ ಮಟ್ಟ {intensity}/10 ಎಂದು ದಾಖಲಾಗಿದೆ. ಇದು ನೀವು ನೀಡಿದ ಮಾಹಿತಿ ಮಾತ್ರ; ರೋಗನಿರ್ಣಯವಲ್ಲ.",
        "tight_words": ["ಬಿಗಿತ", "ಗಟ್ಟಿತನ", "ಸ್ನಾಯು ನೋವು"], "stretch_words": ["ಸ್ಟ್ರೆಚ್", "ವ್ಯಾಯಾಮ"], "assessment_words": ["ಮೌಲ್ಯಮಾಪನ", "ಫಲಿತಾಂಶ", "ವರದಿ"],
    },
    "ml": {
        "default": "പേശിവലിവ്, പേശികളെക്കുറിച്ചുള്ള പൊതുവിവരം, സുരക്ഷിതമായ ചലനങ്ങൾ, നിങ്ങളുടെ വിലയിരുത്തൽ എന്നിവ മനസ്സിലാക്കാൻ ഞാൻ സഹായിക്കാം.",
        "tight": "ദീർഘനേരം ഒരേ നിലയിൽ ഇരിക്കുക, ക്ഷീണം, അല്ലെങ്കിൽ കുറഞ്ഞ ചലനം എന്നിവ പേശിവലിവിന് കാരണമാകാം. വേദനയില്ലാത്ത മൃദുവായ ചലനം ചെയ്യുക; വേദന കൂടിയാൽ നിർത്തുക.",
        "stretch": "ലഘുവായ വലിവ് മാത്രം മതിയാകും—കടുത്ത വേദനയോ എരിച്ചിലോ വേണ്ട. പതുക്കെ നീങ്ങുക; വേദന കൂടിയാൽ ഉടൻ നിർത്തുക.",
        "assessment": "നിങ്ങളുടെ ഏറ്റവും പുതിയ വിലയിരുത്തൽ ലളിതമായി വിശദീകരിക്കാം. ‘എന്റെ വിലയിരുത്തലിന്റെ അർത്ഥമെന്താണ്?’ എന്ന് ചോദിക്കുക.",
        "urgent": "ഗുരുതരമായിരിക്കാവുന്ന ലക്ഷണങ്ങൾ നിങ്ങൾ പറഞ്ഞു. ഇപ്പോൾ സ്ട്രെച്ച് ചെയ്യരുത്; ഉടൻ ആരോഗ്യ വിദഗ്ധനെയോ അടിയന്തര സേവനങ്ങളെയോ ബന്ധപ്പെടുക.",
        "safety": "ഇത് വിദ്യാഭ്യാസ വിവരമാണ്; രോഗനിർണയമോ ചികിത്സയോ അല്ല.",
        "context": "നിങ്ങളുടെ ഏറ്റവും പുതിയ വിലയിരുത്തലിൽ {areas} ഭാഗത്തെ വേദന {intensity}/10 ആയി രേഖപ്പെടുത്തിയിട്ടുണ്ട്. ഇത് നിങ്ങൾ നൽകിയ വിവരമാണ്; രോഗനിർണയം അല്ല.",
        "tight_words": ["വലിവ്", "മുറുക്ക്", "പേശിവേദന"], "stretch_words": ["സ്ട്രെച്ച്", "വ്യായാമം"], "assessment_words": ["വിലയിരുത്തൽ", "ഫലം", "റിപ്പോർട്ട്"],
    },
    "pa": {
        "default": "ਮੈਂ ਮਾਸਪੇਸ਼ੀਆਂ ਦੇ ਖਿਚਾਅ, ਆਮ ਮਾਸਪੇਸ਼ੀ ਜਾਣਕਾਰੀ, ਸੁਰੱਖਿਅਤ ਹਿਲਜੁਲ ਅਤੇ ਤੁਹਾਡੀ ਜਾਂਚ ਨੂੰ ਸਮਝਣ ਵਿੱਚ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ।",
        "tight": "ਲੰਮਾ ਸਮਾਂ ਇੱਕੋ ਅਵਸਥਾ ਵਿੱਚ ਰਹਿਣਾ, ਥਕਾਵਟ ਜਾਂ ਘੱਟ ਹਿਲਜੁਲ ਨਾਲ ਮਾਸਪੇਸ਼ੀਆਂ ਅਕੜ ਸਕਦੀਆਂ ਹਨ। ਹੌਲੀ, ਦਰਦ-ਰਹਿਤ ਹਿਲਜੁਲ ਕਰੋ; ਦਰਦ ਵਧੇ ਤਾਂ ਰੁਕੋ।",
        "stretch": "ਸਿਰਫ਼ ਹਲਕਾ ਖਿਚਾਅ ਹੋਵੇ—ਤੇਜ਼ ਦਰਦ ਜਾਂ ਸੜਨ ਨਹੀਂ। ਹੌਲੀ ਹਿਲੋ; ਦਰਦ ਵਧੇ ਤਾਂ ਤੁਰੰਤ ਰੁਕੋ।",
        "assessment": "ਮੈਂ ਤੁਹਾਡੀ ਤਾਜ਼ਾ ਜਾਂਚ ਸੌਖੇ ਸ਼ਬਦਾਂ ਵਿੱਚ ਸਮਝਾ ਸਕਦਾ ਹਾਂ। ਪੁੱਛੋ: ‘ਮੇਰੀ ਜਾਂਚ ਦਾ ਕੀ ਮਤਲਬ ਹੈ?’",
        "urgent": "ਤੁਸੀਂ ਗੰਭੀਰ ਹੋ ਸਕਣ ਵਾਲੇ ਲੱਛਣ ਦੱਸੇ ਹਨ। ਹੁਣੇ ਖਿਚਾਅ ਵਾਲੀ ਕਸਰਤ ਨਾ ਕਰੋ; ਤੁਰੰਤ ਸਿਹਤ ਮਾਹਿਰ ਜਾਂ ਐਮਰਜੈਂਸੀ ਸੇਵਾ ਨਾਲ ਸੰਪਰਕ ਕਰੋ।",
        "safety": "ਇਹ ਸਿਰਫ਼ ਸਿੱਖਿਆ ਲਈ ਜਾਣਕਾਰੀ ਹੈ; ਨਿਦਾਨ ਜਾਂ ਇਲਾਜ ਨਹੀਂ।",
        "context": "ਤੁਹਾਡੀ ਤਾਜ਼ਾ ਜਾਂਚ ਵਿੱਚ {areas} ਹਿੱਸੇ ਲਈ ਦਰਦ ਦਾ ਪੱਧਰ {intensity}/10 ਦਰਜ ਹੈ। ਇਹ ਤੁਹਾਡੇ ਦਿੱਤੇ ਵੇਰਵੇ ਹਨ, ਨਿਦਾਨ ਨਹੀਂ।",
        "tight_words": ["ਅਕੜ", "ਖਿਚਾਅ", "ਮਾਸਪੇਸ਼ੀ ਦਰਦ"], "stretch_words": ["ਖਿਚਾਅ", "ਕਸਰਤ"], "assessment_words": ["ਜਾਂਚ", "ਨਤੀਜਾ", "ਰਿਪੋਰਟ"],
    },
    "ur": {
        "default": "میں پٹھوں کے کھچاؤ، پٹھوں کی عمومی معلومات، محفوظ حرکت اور آپ کی جانچ سمجھنے میں مدد کر سکتا ہوں۔",
        "tight": "زیادہ دیر ایک ہی حالت میں رہنا، تھکن یا کم حرکت سے پٹھے اکڑ سکتے ہیں۔ ہلکی، درد سے پاک حرکت کریں؛ درد بڑھے تو رک جائیں۔",
        "stretch": "صرف ہلکا کھنچاؤ ہونا چاہیے—تیز درد یا جلن نہیں۔ آہستہ حرکت کریں؛ درد بڑھے تو فوراً رک جائیں۔",
        "assessment": "میں آپ کی حالیہ جانچ آسان الفاظ میں سمجھا سکتا ہوں۔ پوچھیں: ‘میری جانچ کا کیا مطلب ہے؟’",
        "urgent": "آپ نے ایسی علامات بتائی ہیں جو سنگین ہو سکتی ہیں۔ ابھی کھنچاؤ والی ورزش نہ کریں؛ فوراً طبی ماہر یا ہنگامی سروس سے رابطہ کریں۔",
        "safety": "یہ صرف تعلیمی معلومات ہیں؛ تشخیص یا علاج نہیں۔",
        "context": "آپ کی حالیہ جانچ میں {areas} حصے کے درد کی سطح {intensity}/10 درج ہے۔ یہ آپ کی فراہم کردہ معلومات ہیں، تشخیص نہیں۔",
        "tight_words": ["اکڑ", "کھچاؤ", "پٹھوں کا درد"], "stretch_words": ["کھنچاؤ", "ورزش"], "assessment_words": ["جانچ", "نتیجہ", "رپورٹ"],
    },
    "or": {
        "default": "ମାଂସପେଶୀ ଟାଣ, ସାଧାରଣ ମାଂସପେଶୀ ସୂଚନା, ସୁରକ୍ଷିତ ଚଳନ ଏବଂ ଆପଣଙ୍କ ମୂଲ୍ୟାଙ୍କନ ବୁଝିବାରେ ମୁଁ ସହାୟତା କରିପାରିବି।",
        "tight": "ଦୀର୍ଘ ସମୟ ଏକେ ଅବସ୍ଥାରେ ରହିବା, କ୍ଲାନ୍ତି କିମ୍ବା କମ୍ ଚଳନରୁ ମାଂସପେଶୀ ଟାଣ ହୋଇପାରେ। ହାଲୁକା, ବିନା ଯନ୍ତ୍ରଣାର ଚଳନ କରନ୍ତୁ; ଯନ୍ତ୍ରଣା ବଢ଼ିଲେ ବନ୍ଦ କରନ୍ତୁ।",
        "stretch": "କେବଳ ହାଲୁକା ଟାଣ ଅନୁଭବ ହେବା ଉଚିତ—ତୀବ୍ର ଯନ୍ତ୍ରଣା ନୁହେଁ। ଧୀରେ ଚଳନ କରନ୍ତୁ; ଯନ୍ତ୍ରଣା ବଢ଼ିଲେ ବନ୍ଦ କରନ୍ତୁ।",
        "assessment": "ଆପଣଙ୍କ ସମ୍ପ୍ରତିକ ମୂଲ୍ୟାଙ୍କନକୁ ସରଳ ଭାବରେ ବୁଝାଇପାରିବି। ପଚାରନ୍ତୁ: ‘ମୋ ମୂଲ୍ୟାଙ୍କନର ଅର୍ଥ କଣ?’",
        "urgent": "ଆପଣ ଗମ୍ଭୀର ହୋଇପାରୁଥିବା ଲକ୍ଷଣ କହିଛନ୍ତି। ବର୍ତ୍ତମାନ ଷ୍ଟ୍ରେଚ୍ କରନ୍ତୁ ନାହିଁ; ତୁରନ୍ତ ସ୍ୱାସ୍ଥ୍ୟ ବିଶେଷଜ୍ଞ କିମ୍ବା ଜରୁରୀ ସେବା ସହ ଯୋଗାଯୋଗ କରନ୍ତୁ।",
        "safety": "ଏହା କେବଳ ଶିକ୍ଷାମୂଳକ ସୂଚନା; ରୋଗ ନିର୍ଣ୍ଣୟ କିମ୍ବା ଚିକିତ୍ସା ନୁହେଁ।",
        "context": "ଆପଣଙ୍କ ସମ୍ପ୍ରତିକ ମୂଲ୍ୟାଙ୍କନରେ {areas} ଅଞ୍ଚଳ ପାଇଁ ଯନ୍ତ୍ରଣା ସ୍ତର {intensity}/10 ରେକର୍ଡ ହୋଇଛି। ଏହା ଆପଣ ଦେଇଥିବା ସୂଚନା, ରୋଗ ନିର୍ଣ୍ଣୟ ନୁହେଁ।",
        "tight_words": ["ଟାଣ", "କଠିନ", "ମାଂସପେଶୀ"], "stretch_words": ["ଷ୍ଟ୍ରେଚ୍", "ବ୍ୟାୟାମ"], "assessment_words": ["ମୂଲ୍ୟାଙ୍କନ", "ଫଳାଫଳ", "ରିପୋର୍ଟ"],
    },
    "as": {
        "default": "মই পেশীৰ টান, পেশীৰ সাধাৰণ তথ্য, নিৰাপদ চলাচল আৰু আপোনাৰ মূল্যায়ন বুজিবলৈ সহায় কৰিব পাৰোঁ।",
        "tight": "একেটা ভংগীত বহু সময় থকা, ভাগৰ বা কম চলাচলৰ বাবে পেশী টান হ’ব পাৰে। মৃদু, বিষ নোহোৱা চলাচল কৰক; বিষ বাঢ়িলে বন্ধ কৰক।",
        "stretch": "কেৱল অলপ টান অনুভৱ হ’ব লাগে—তীব্ৰ বিষ বা জ্বলা নহয়। লাহে লাহে চলক; বিষ বাঢ়িলে তৎক্ষণাৎ বন্ধ কৰক।",
        "assessment": "আপোনাৰ শেহতীয়া মূল্যায়ন সহজকৈ বুজাই দিব পাৰোঁ। সুধিব: ‘মোৰ মূল্যায়নৰ অৰ্থ কি?’",
        "urgent": "আপুনি গুৰুতৰ হ’ব পৰা লক্ষণ উল্লেখ কৰিছে। এতিয়া ষ্ট্ৰেচ নকৰিব; তৎক্ষণাৎ স্বাস্থ্য বিশেষজ্ঞ বা জৰুৰী সেৱাৰ সৈতে যোগাযোগ কৰক।",
        "safety": "এইটো শিক্ষামূলক তথ্যহে; ৰোগ নিৰ্ণয় বা চিকিৎসা নহয়।",
        "context": "আপোনাৰ শেহতীয়া মূল্যায়নত {areas} অঞ্চলৰ বিষৰ মাত্ৰা {intensity}/10 বুলি উল্লেখ আছে। এইটো আপোনাৰ দিয়া তথ্য, ৰোগ নিৰ্ণয় নহয়।",
        "tight_words": ["টান", "কঠিন", "পেশীৰ বিষ"], "stretch_words": ["ষ্ট্ৰেচ", "ব্যায়াম"], "assessment_words": ["মূল্যায়ন", "ফলাফল", "প্ৰতিবেদন"],
    },
}


def _localized_fallback_reply(
    message: str,
    language: str,
    assessment_context: Optional[Dict[str, Any]] = None,
) -> str:
    pack = LOCALIZED_FALLBACKS.get(language)
    if not pack:
        return _knowledge_base_reply(message)
    lower = message.lower()
    if any(word in lower for word in pack["assessment_words"]):
        key = "assessment"
    elif any(word in lower for word in pack["stretch_words"]):
        key = "stretch"
    elif any(word in lower for word in pack["tight_words"]):
        key = "tight"
    else:
        key = "default"
    reply = pack[key]
    if assessment_context:
        areas = ", ".join(assessment_context.get("affected_areas", [])) or "—"
        intensity = assessment_context.get("pain_intensity", "—")
        reply += "\n\n" + pack["context"].format(areas=areas, intensity=intensity)
    return reply + "\n\n" + pack["safety"]


LOCALIZED_URGENT_KEYWORDS = {
    "hi": ["सीने में दर्द", "सांस लेने में कठिनाई", "सांस फूलना", "सुन्नपन", "झुनझुनी", "अचानक कमजोरी", "बेहोशी", "लकवा"],
    "bn": ["বুকে ব্যথা", "শ্বাসকষ্ট", "অসাড়তা", "ঝিনঝিনি", "হঠাৎ দুর্বলতা", "অজ্ঞান"],
    "te": ["ఛాతీ నొప్పి", "శ్వాస తీసుకోవడంలో ఇబ్బంది", "తిమ్మిరి", "జలదరింపు", "ఆకస్మిక బలహీనత", "స్పృహ కోల్పోవడం"],
    "mr": ["छातीत दुखणे", "श्वास घेण्यास त्रास", "बधिरपणा", "मुंग्या", "अचानक अशक्तपणा", "बेशुद्ध"],
    "ta": ["மார்பு வலி", "மூச்சுத்திணறல்", "உணர்வின்மை", "கூச்ச உணர்வு", "திடீர் பலவீனம்", "மயக்கம்"],
    "gu": ["છાતીમાં દુખાવો", "શ્વાસ લેવામાં તકલીફ", "સુન્નતા", "ઝણઝણાટી", "અચાનક નબળાઈ", "બેભાન"],
    "kn": ["ಎದೆ ನೋವು", "ಉಸಿರಾಟದ ತೊಂದರೆ", "ಮರಗಟ್ಟುವಿಕೆ", "ಜುಮ್ಮೆನಿಸುವಿಕೆ", "ಹಠಾತ್ ದುರ್ಬಲತೆ", "ಮೂರ್ಛೆ"],
    "ml": ["നെഞ്ചുവേദന", "ശ്വാസതടസ്സം", "മരവിപ്പ്", "തരിപ്പ്", "പെട്ടെന്നുള്ള ബലഹീനത", "ബോധക്ഷയം"],
    "pa": ["ਛਾਤੀ ਵਿੱਚ ਦਰਦ", "ਸਾਹ ਲੈਣ ਵਿੱਚ ਮੁਸ਼ਕਲ", "ਸੁੰਨਪਨ", "ਝਨਝਨਾਹਟ", "ਅਚਾਨਕ ਕਮਜ਼ੋਰੀ", "ਬੇਹੋਸ਼ੀ"],
    "ur": ["سینے میں درد", "سانس لینے میں دشواری", "سن ہونا", "جھنجھناہٹ", "اچانک کمزوری", "بے ہوشی"],
    "or": ["ଛାତି ଯନ୍ତ୍ରଣା", "ଶ୍ୱାସ ନେବାରେ କଷ୍ଟ", "ଅସାଢ଼ତା", "ଝିମଝିମ", "ହଠାତ୍ ଦୁର୍ବଳତା", "ଚେତାଶୂନ୍ୟ"],
    "as": ["বুকৰ বিষ", "উশাহ লোৱাত কষ্ট", "অসাৰতা", "জিনজিননি", "হঠাৎ দুৰ্বলতা", "অচেতন"],
}


def _check_urgent_symptoms(message: str) -> Optional[str]:
    lower = message.lower()
    for kw in URGENT_KEYWORDS:
        if kw in lower:
            return (
                "**Important Safety Notice:** You mentioned symptoms that can be serious "
                f"(*{kw}*). Please **do not attempt self-directed stretches** right now. "
                "If you are experiencing chest pain, shortness of breath, sudden weakness, numbness, "
                "or a major injury, seek **urgent medical evaluation** from a qualified healthcare professional or emergency services.\n\n"
                + SAFETY_DISCLAIMER
            )
    return None


def _format_context_summary(assessment_context: Optional[Dict[str, Any]]) -> str:
    if not assessment_context:
        return ""
    areas = ", ".join(assessment_context.get("affected_areas", [])) or "your selected area"
    intensity = assessment_context.get("pain_intensity", "N/A")
    symptom = assessment_context.get("symptom_type", "discomfort")
    safe = assessment_context.get("safe_to_stretch", True)
    safety_str = "gentle educational stretches may be appropriate" if safe else "self-directed stretching is currently paused due to safety screening"
    return (
        f"Based on your latest assessment (**{areas}**, intensity **{intensity}/10**, "
        f"symptom: **{symptom}**; {safety_str}): "
    )


def _knowledge_base_reply(message: str, assessment_context: Optional[Dict[str, Any]] = None) -> str:
    lower = message.lower().strip()
    ctx_prefix = _format_context_summary(assessment_context)

    # 1. Context-specific assessment inquiry
    if any(p in lower for p in ["my assessment", "my result", "my pain", "my muscle", "what did i get", "explain my"]):
        if assessment_context:
            areas = ", ".join(assessment_context.get("affected_areas", [])) or "the selected region"
            intensity = assessment_context.get("pain_intensity", "N/A")
            symptom = assessment_context.get("symptom_type", "discomfort")
            safe = assessment_context.get("safe_to_stretch", True)
            advice = assessment_context.get("professional_advice", "")
            reply = (
                f"{ctx_prefix}\n\n"
                f"Your inputs point to **{symptom.lower()}** in the **{areas}** area at **{intensity}/10** intensity. "
            )
            if safe:
                reply += (
                    "Gentle, pain-free mobility exercises from our **Stretching Exercises** library may help ease mild tension, "
                    "provided you stop immediately if pain sharpens.\n\n"
                )
            else:
                reply += (
                    "Because of the intensity or symptom flags you reported, our safety screening **paused self-directed stretching**. "
                    "Rest and a professional check-up are recommended first.\n\n"
                )
            if advice:
                reply += f"{advice}\n\n"
            return reply + SAFETY_DISCLAIMER
        return (
            "I don't see a recent muscle assessment in your current session yet. "
            "You can complete the **Muscle Assessment** (takes under 2 minutes) and I'll tailor my educational explanations to your selected body region!\n\n"
            + SAFETY_DISCLAIMER
        )

    # 2. Why do muscles feel tight?
    if "tight" in lower or "tightness" in lower:
        return (
            f"{ctx_prefix if assessment_context else ''}**Why Muscles Feel Tight:**\n"
            "Muscle tightness is a common protective or adaptive response. Frequent contributors include:\n"
            "- **Prolonged static posture** (e.g., sitting at a desk or looking down at a phone), which keeps certain muscles shortened.\n"
            "- **Muscle fatigue or overload** after exercise or repetitive physical work.\n"
            "- **Protective guarding**, where surrounding muscles tense up to stabilize an irritated joint or tired area.\n"
            "- **Dehydration or lack of movement breaks** during the day.\n\n"
            "Gentle movement breaks, warmth, and slow pain-free stretching (when no red flags are present) often help. "
            "If tightness persists for weeks or comes with numbness or sharp pain, consult a healthcare professional.\n\n"
            + SAFETY_DISCLAIMER
        )

    # 3. Shoulder discomfort
    if "shoulder" in lower:
        return (
            f"{ctx_prefix if assessment_context else ''}**Common Reasons for Shoulder Discomfort:**\n"
            "The shoulder is a highly mobile ball-and-socket joint supported by the rotator cuff, deltoid, and upper trapezius muscles. Common contributors include:\n"
            "- **Rounded-shoulder posture** during desk or laptop work.\n"
            "- **Overhead reaching or repetitive lifting** that fatigues the rotator cuff.\n"
            "- **Sleeping on one side** with awkward arm positioning.\n\n"
            "**Safe Educational Tips:** Gentle **Shoulder Rolls** and **Cross-Body Shoulder Stretches** can help mild stiffness. "
            "Avoid forcing any overhead movement if you feel sharp pinching, weakness, or radiating pain down the arm.\n\n"
            + SAFETY_DISCLAIMER
        )

    # 4. Major muscle groups / anatomy
    if "major muscle" in lower or "anatomy" in lower or "muscle group" in lower:
        return (
            "**Major Human Muscle Groups:**\n"
            "- **Upper Body:** Neck (sternocleidomastoid, upper trapezius), Shoulders (deltoids, rotator cuff), Chest (pectorals), Upper Back (rhomboids, latissimus dorsi), and Arms/Forearms (biceps, triceps, wrist flexors/extensors).\n"
            "- **Core & Trunk:** Abdomen (rectus abdominis, obliques, transversus abdominis) and Lower Back (erector spinae).\n"
            "- **Lower Body:** Hips/Glutes (gluteus maximus/medius, hip flexors), Thighs (quadriceps in front, hamstrings in back), and Calves (gastrocnemius, soleus).\n\n"
            "These groups work in balanced pairs—when one side gets tight from sitting, the opposite side often becomes fatigued.\n\n"
            + SAFETY_DISCLAIMER
        )

    # 5. Improve flexibility
    if "flexibility" in lower or "flexible" in lower:
        return (
            "**How to Safely Improve Flexibility:**\n"
            "1. **Warm up first:** 3–5 minutes of light walking or gentle joint circles makes muscles more pliable.\n"
            "2. **Use gentle static holds:** Hold a mild stretch (tension, never sharp pain) for **20–30 seconds**.\n"
            "3. **Breathe steadily:** Slow exhales help the nervous system relax muscle tone.\n"
            "4. **Consistency beats intensity:** 5–10 minutes most days of the week is far safer and more effective than aggressive stretching.\n\n"
            + SAFETY_DISCLAIMER
        )

    # 6. Muscle strain vs muscle soreness
    if "strain" in lower or "soreness" in lower or "doms" in lower or "difference" in lower:
        return (
            "**Muscle Strain vs. Muscle Soreness (DOMS):**\n"
            "- **Muscle Soreness (DOMS):** Usually appears **12–48 hours** after unaccustomed exercise, feels like a dull, generalized ache or stiffness, and gradually improves over a few days.\n"
            "- **Muscle Strain:** Often occurs **suddenly** during a specific movement or lift, feels localized and sharper, and may involve swelling, bruising, or noticeable weakness.\n\n"
            "Mild soreness often responds well to gentle mobility and rest, whereas suspected strains—especially with swelling or weakness—should be assessed by a clinician.\n\n"
            + SAFETY_DISCLAIMER
        )

    # 7. Stiff after sitting
    if "sitting" in lower or "sit" in lower or "desk" in lower or "stiff" in lower:
        return (
            "**Why Muscles Feel Stiff After Sitting:**\n"
            "When you sit for long periods, muscles such as your **hip flexors, hamstrings, chest, and neck** stay in one shortened or lengthened position. "
            "Reduced movement also slows local circulation and joint fluid lubrication, making tissues feel stiff when you stand up.\n\n"
            "**Practical Habit:** Stand up every **30–45 minutes** for 1–2 minutes of gentle movement (like shoulder rolls, chin tucks, or a short walk).\n\n"
            + SAFETY_DISCLAIMER
        )

    # 8. Basic stretching exercises / techniques / precautions
    if "stretch" in lower or "exercise" in lower or "precaution" in lower:
        return (
            f"{ctx_prefix if assessment_context else ''}**Basic Stretching Principles & Precautions:**\n"
            "- **Mild tension only:** A stretch should feel like a comfortable pull, never sharp, burning, or pinching pain.\n"
            "- **No bouncing:** Move smoothly into and out of each position.\n"
            "- **Respect red flags:** Do not stretch an area with high pain (7+/10), acute swelling, numbness, or recent trauma.\n\n"
            "You can browse region-specific guides with step-by-step timers in the **Stretching Exercises** page.\n\n"
            + SAFETY_DISCLAIMER
        )

    # 9. Maintain healthy muscles
    if "maintain" in lower or "healthy muscle" in lower or "prevent" in lower:
        return (
            "**How to Maintain Healthy Muscles:**\n"
            "- **Move regularly:** Mix gentle daily mobility with balanced strength and aerobic activity.\n"
            "- **Ergonomics:** Keep screens near eye level and support your lower back when sitting.\n"
            "- **Hydration & Nutrition:** Adequate water and protein support normal muscle recovery.\n"
            "- **Sleep & Recovery:** Muscles repair and adapt during quality sleep.\n\n"
            + SAFETY_DISCLAIMER
        )

    # 10. Neck / back / leg / calf / wrist specific
    for region, tip in [
        ("neck", "For mild neck stiffness, gentle **Chin Tucks** and **Neck Side Tilts** paired with raising your screen to eye level can help."),
        ("back", "For mild back stiffness, **Cat-Cow** mobility and **Seated Thoracic Rotations** are gentle options—stop if pain radiates into your legs."),
        ("calf", "For calf tightness, **Wall-Supported Calf Stretches** and **Ankle Circles** can help, along with good hydration."),
        ("calves", "For calf tightness, **Wall-Supported Calf Stretches** and **Ankle Circles** can help, along with good hydration."),
        ("wrist", "For wrist/forearm fatigue, **Wrist Flexor & Extensor Stretches** and frequent typing breaks are helpful."),
        ("knee", "Discomfort around the knee is often influenced by thigh (quad/hamstring) tightness. Gentle **Seated Knee Extensions** can support mobility."),
        ("hip", "Tight hips from sitting often respond well to a gentle **Seated Figure-4 Hip Stretch**."),
    ]:
        if region in lower:
            return f"{ctx_prefix if assessment_context else ''}{tip}\n\n" + SAFETY_DISCLAIMER

    # Default helpful educational response
    return (
        f"{ctx_prefix if assessment_context else ''}I can help explain muscle anatomy, common reasons for muscle tightness or soreness, "
        "safe stretching principles, and how to interpret your **MyoAssist** assessment observations.\n\n"
        "Try asking about:\n"
        "- *Why do my muscles feel tight?*\n"
        "- *What is the difference between muscle strain and muscle soreness?*\n"
        "- *Why do muscles feel stiff after sitting for a long time?*\n"
        "- *Explain my assessment results*\n\n"
        + SAFETY_DISCLAIMER
    )


def generate_chat_response(
    message: str,
    assessment_context: Optional[Dict[str, Any]] = None,
    language: str = "en",
) -> Dict[str, Any]:
    """Generate a safe, educational chatbot response using an AI API if configured, or fallback KB."""
    language = language if language in CHATBOT_LANGUAGES else "en"
    urgent = _check_urgent_symptoms(message)
    localized_urgent = any(
        keyword in message.lower()
        for keyword in LOCALIZED_URGENT_KEYWORDS.get(language, [])
    )
    if urgent or localized_urgent:
        if language != "en" and language in LOCALIZED_FALLBACKS:
            response = LOCALIZED_FALLBACKS[language]["urgent"] + "\n\n" + LOCALIZED_FALLBACKS[language]["safety"]
        else:
            response = urgent or (
                "**Important Safety Notice:** You mentioned symptoms that can be serious. "
                "Please do not attempt self-directed stretches right now. Seek urgent medical evaluation "
                "from a qualified healthcare professional or emergency services.\n\n" + SAFETY_DISCLAIMER
            )
        return {
            "response": response,
            "source": "safety_protocol",
            "used_assessment_context": bool(assessment_context),
            "language": language,
        }

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    system_prompt = (
        "You are MyoAssist AI, an educational muscle-health assistant. "
        "You are NOT a doctor or physiotherapist. Never diagnose conditions, prescribe medications, "
        "or guarantee that an exercise will cure pain. For severe pain, chest pain, numbness, weakness, "
        "or major injuries, advise urgent medical assessment instead of stretches. "
        "Keep answers concise, clear, empathetic, and structured with markdown bullet points."
    )
    if language != "en":
        system_prompt += (
            f" Respond in {CHATBOT_LANGUAGES[language]} using clear, simple language. "
            "Keep medical safety guidance in that language too."
        )
    if assessment_context:
        system_prompt += (
            f"\nUser's latest assessment context (use only if relevant): "
            f"Areas={assessment_context.get('affected_areas')}, "
            f"Intensity={assessment_context.get('pain_intensity')}/10, "
            f"Symptom={assessment_context.get('symptom_type')}, "
            f"SafeToStretch={assessment_context.get('safe_to_stretch')}."
        )

    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": f"{system_prompt}\n\nUser question: {message}"}],
                    }
                ]
            }
            resp = requests.post(url, json=payload, timeout=12)
            if resp.ok:
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return {
                    "response": text,
                    "source": "gemini_api",
                    "used_assessment_context": bool(assessment_context),
                    "language": language,
                }
        except Exception:
            pass

    if openai_key:
        try:
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {openai_key}"},
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message},
                    ],
                    "max_tokens": 450,
                },
                timeout=12,
            )
            if resp.ok:
                text = resp.json()["choices"][0]["message"]["content"]
                return {
                    "response": text,
                    "source": "openai_api",
                    "used_assessment_context": bool(assessment_context),
                    "language": language,
                }
        except Exception:
            pass

    # Transparent, functional knowledge-base fallback
    return {
        "response": (
            _knowledge_base_reply(message, assessment_context)
            if language == "en"
            else _localized_fallback_reply(message, language, assessment_context)
        ),
        "source": "knowledge_base",
        "used_assessment_context": bool(assessment_context),
        "language": language,
    }
