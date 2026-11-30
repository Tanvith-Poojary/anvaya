import { BeneficiaryCategory, FollowUpBucket, SupportedLanguage } from '../types/anvaya';

export interface LanguageOption {
  code: SupportedLanguage;
  label: string;
  nativeLabel: string;
  featured?: boolean;
}

export const LANGUAGE_OPTIONS: LanguageOption[] = [
  { code: 'kn-IN', label: 'Kannada', nativeLabel: 'ಕನ್ನಡ', featured: true },
  { code: 'en-IN', label: 'English', nativeLabel: 'English', featured: true },
  { code: 'hi-IN', label: 'Hindi', nativeLabel: 'हिन्दी', featured: true },
  { code: 'ta-IN', label: 'Tamil', nativeLabel: 'தமிழ்' },
  { code: 'te-IN', label: 'Telugu', nativeLabel: 'తెలుగు' },
  { code: 'ml-IN', label: 'Malayalam', nativeLabel: 'മലയാളം' },
  { code: 'mr-IN', label: 'Marathi', nativeLabel: 'मराठी' },
  { code: 'gu-IN', label: 'Gujarati', nativeLabel: 'ગુજરાતી' },
  { code: 'bn-IN', label: 'Bengali', nativeLabel: 'বাংলা' },
  { code: 'pa-IN', label: 'Punjabi', nativeLabel: 'ਪੰਜਾਬੀ' },
  { code: 'or-IN', label: 'Odia', nativeLabel: 'ଓଡ଼ିଆ' },
  { code: 'as-IN', label: 'Assamese', nativeLabel: 'অসমীয়া' },
  { code: 'ur-IN', label: 'Urdu', nativeLabel: 'اردو' },
];

export const CATEGORY_LABELS: Record<BeneficiaryCategory, string> = {
  maternal_health: 'Maternal Health',
  child_health: 'Child Health',
  immunisation: 'Immunisation',
  general_followup: 'General Follow-up',
};

export const BUCKET_LABELS: Record<FollowUpBucket, string> = {
  due_today: 'Due Today',
  upcoming: 'Upcoming',
  overdue: 'Overdue',
  completed: 'Completed',
};

interface UiCopy {
  tagline: string;
  nav: {
    home: string;
    voice: string;
    beneficiaries: string;
    followups: string;
    reports: string;
  };
  voiceHeroTitle: string;
  voiceHeroSubtitle: string;
  tapToSpeak: string;
  listening: string;
  tapToStop: string;
  stats: {
    totalBeneficiaries: string;
    visitsToday: string;
    upcomingFollowups: string;
    pendingFollowups: string;
  };
}

const EN_BASE: UiCopy = {
  tagline: 'Less time on paperwork. More time for people.',
  nav: {
    home: 'Home',
    voice: 'Voice Assistant',
    beneficiaries: 'Beneficiaries',
    followups: 'Follow-ups',
    reports: 'Reports',
  },
  voiceHeroTitle: 'Speak Your Household Visit',
  voiceHeroSubtitle:
    'Tap the microphone and speak naturally in your regional language. ANVAYA organises the record and confirms before saving.',
  tapToSpeak: 'Tap to Speak',
  listening: 'Listening...',
  tapToStop: 'Tap to Stop',
  stats: {
    totalBeneficiaries: 'Total Beneficiaries',
    visitsToday: 'Visits Today',
    upcomingFollowups: 'Upcoming Follow-ups',
    pendingFollowups: 'Pending Follow-ups',
  },
};

export const UI_TRANSLATIONS: Record<SupportedLanguage, UiCopy> = {
  'en-IN': EN_BASE,
  'kn-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'ಮುಖಪುಟ',
      voice: 'ಧ್ವನಿ ಸಹಾಯಕ',
      beneficiaries: 'ಫಲಾನುಭವಿಗಳು',
      followups: 'ಫಾಲೋ-ಅಪ್‌ಗಳು',
      reports: 'ವರದಿಗಳು',
    },
    voiceHeroTitle: 'ಮನೆ ಭೇಟಿಯನ್ನು ಮಾತನಾಡಿ ದಾಖಲಿಸಿ',
    voiceHeroSubtitle:
      'ಮೈಕ್ರೊಫೋನ್ ಒತ್ತಿ ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ಮಾತನಾಡಿ. ANVAYA ವಿವರಗಳನ್ನು ಸಂಗ್ರಹಿಸಿ ದೃಢೀಕರಣ ಕೇಳುತ್ತದೆ.',
    tapToSpeak: 'ಮಾತನಾಡಲು ಒತ್ತಿರಿ',
    listening: 'ಕೇಳುತ್ತಿದೆ...',
    tapToStop: 'ನಿಲ್ಲಿಸಲು ಒತ್ತಿರಿ',
    stats: {
      totalBeneficiaries: 'ಒಟ್ಟು ಫಲಾನುಭವಿಗಳು',
      visitsToday: 'ಇಂದಿನ ಭೇಟಿಗಳು',
      upcomingFollowups: 'ಮುಂಬರುವ ಫಾಲೋ-ಅಪ್',
      pendingFollowups: 'ಬಾಕಿ ಫಾಲೋ-ಅಪ್',
    },
  },
  'hi-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'होम',
      voice: 'वॉइस असिस्टेंट',
      beneficiaries: 'लाभार्थी',
      followups: 'फ़ॉलो-अप',
      reports: 'रिपोर्ट',
    },
    voiceHeroTitle: 'बोलकर घर का विज़िट दर्ज करें',
    voiceHeroSubtitle:
      'माइक दबाएँ और अपनी भाषा में बोलें। ANVAYA जानकारी व्यवस्थित करके सेव करने से पहले पुष्टि पूछेगा।',
    tapToSpeak: 'बोलने के लिए दबाएँ',
    listening: 'सुन रहा है...',
    tapToStop: 'रोकने के लिए दबाएँ',
    stats: {
      totalBeneficiaries: 'कुल लाभार्थी',
      visitsToday: 'आज के विज़िट',
      upcomingFollowups: 'आगामी फ़ॉलो-अप',
      pendingFollowups: 'बकाया फ़ॉलो-अप',
    },
  },
  'ta-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'முகப்பு',
      voice: 'குரல் உதவியாளர்',
      beneficiaries: 'பயனாளிகள்',
      followups: 'பின்தொடர்தல்',
      reports: 'அறிக்கைகள்',
    },
    voiceHeroTitle: 'வீட்டு வருகையைப் பேசி பதிவு செய்யுங்கள்',
    voiceHeroSubtitle:
      'மைக்ரோஃபோனைத் தட்டி உங்கள் மொழியில் பேசுங்கள். சேமிப்பதற்கு முன் ANVAYA உறுதிப்படுத்தல் கேட்கும்.',
    tapToSpeak: 'பேச தட்டவும்',
    listening: 'கேட்கிறது...',
    tapToStop: 'நிறுத்த தட்டவும்',
    stats: {
      totalBeneficiaries: 'மொத்த பயனாளிகள்',
      visitsToday: 'இன்றைய வருகைகள்',
      upcomingFollowups: 'வரவிருக்கும் பின்தொடர்தல்',
      pendingFollowups: 'நிலுவையில் உள்ளவை',
    },
  },
  'te-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'హోమ్',
      voice: 'వాయిస్ అసిస్టెంట్',
      beneficiaries: 'లబ్ధిదారులు',
      followups: 'ఫాలో-అప్‌లు',
      reports: 'నివేదికలు',
    },
    voiceHeroTitle: 'ఇంటి సందర్శనను మాట్లాడి నమోదు చేయండి',
    voiceHeroSubtitle:
      'మైక్రోఫోన్ నొక్కి మీ భాషలో మాట్లాడండి. సేవ్ చేసే ముందు ANVAYA నిర్ధారణ అడుగుతుంది.',
    tapToSpeak: 'మాట్లాడటానికి నొక్కండి',
    listening: 'వింటోంది...',
    tapToStop: 'ఆపడానికి నొక్కండి',
    stats: {
      totalBeneficiaries: 'మొత్తం లబ్ధిదారులు',
      visitsToday: 'నేటి సందర్శనలు',
      upcomingFollowups: 'రాబోయే ఫాలో-అప్‌లు',
      pendingFollowups: 'పెండింగ్ ఫాలో-అప్‌లు',
    },
  },
  'ml-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'ഹോം',
      voice: 'വോയ്‌സ് അസിസ്റ്റന്റ്',
      beneficiaries: 'ഗുണഭോക്താക്കൾ',
      followups: 'ഫോളോ-അപ്പുകൾ',
      reports: 'റിപ്പോർട്ടുകൾ',
    },
    voiceHeroTitle: 'ഗൃഹസന്ദർശനം സംസാരിച്ച് രേഖപ്പെടുത്തൂ',
    voiceHeroSubtitle:
      'മൈക്രോഫോൺ അമർത്തി നിങ്ങളുടെ ഭാഷയിൽ സംസാരിക്കൂ. സേവ് ചെയ്യുന്നതിന് മുമ്പ് ANVAYA സ്ഥിരീകരിക്കും.',
    tapToSpeak: 'സംസാരിക്കാൻ അമർത്തുക',
    listening: 'ശ്രദ്ധിക്കുന്നു...',
    tapToStop: 'നിർത്താൻ അമർത്തുക',
    stats: {
      totalBeneficiaries: 'ആകെ ഗുണഭോക്താക്കൾ',
      visitsToday: 'ഇന്നത്തെ സന്ദർശനങ്ങൾ',
      upcomingFollowups: 'വരാനിരിക്കുന്നവ',
      pendingFollowups: 'ബാക്കിയുള്ളവ',
    },
  },
  'mr-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'होम',
      voice: 'व्हॉइस असिस्टंट',
      beneficiaries: 'लाभार्थी',
      followups: 'फॉलो-अप',
      reports: 'अहवाल',
    },
    voiceHeroTitle: 'बोलून घरभेटीची नोंद करा',
    voiceHeroSubtitle:
      'माइक दाबा आणि तुमच्या भाषेत बोला. माहिती जतन करण्यापूर्वी ANVAYA खात्री विचारेल.',
    tapToSpeak: 'बोलण्यासाठी दाबा',
    listening: 'ऐकत आहे...',
    tapToStop: 'थांबवण्यासाठी दाबा',
    stats: {
      totalBeneficiaries: 'एकूण लाभार्थी',
      visitsToday: 'आजच्या भेटी',
      upcomingFollowups: 'आगामी फॉलो-अप',
      pendingFollowups: 'प्रलंबित फॉलो-अप',
    },
  },
  'gu-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'હોમ',
      voice: 'વૉઇસ આસિસ્ટન્ટ',
      beneficiaries: 'લાભાર્થીઓ',
      followups: 'ફોલો-અપ',
      reports: 'રિપોર્ટ્સ',
    },
    voiceHeroTitle: 'બોલીને ઘરની મુલાકાત નોંધો',
    voiceHeroSubtitle:
      'માઇક દબાવો અને તમારી ભાષામાં બોલો. સેવ કરતા પહેલા ANVAYA પુષ્ટિ પૂછશે.',
    tapToSpeak: 'બોલવા માટે દબાવો',
    listening: 'સાંભળી રહ્યું છે...',
    tapToStop: 'રોકવા માટે દબાવો',
    stats: {
      totalBeneficiaries: 'કુલ લાભાર્થીઓ',
      visitsToday: 'આજની મુલાકાતો',
      upcomingFollowups: 'આગામી ફોલો-અપ',
      pendingFollowups: 'બાકી ફોલો-અપ',
    },
  },
  'bn-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'হোম',
      voice: 'ভয়েস অ্যাসিস্ট্যান্ট',
      beneficiaries: 'উপভোক্তা',
      followups: 'ফলো-আপ',
      reports: 'রিপোর্ট',
    },
    voiceHeroTitle: 'কথা বলে গৃহ পরিদর্শন নথিভুক্ত করুন',
    voiceHeroSubtitle:
      'মাইক্রোফোনে ট্যাপ করে আপনার ভাষায় বলুন। সংরক্ষণের আগে ANVAYA নিশ্চিত করবে।',
    tapToSpeak: 'বলতে ট্যাপ করুন',
    listening: 'শুনছে...',
    tapToStop: 'থামাতে ট্যাপ করুন',
    stats: {
      totalBeneficiaries: 'মোট উপভোক্তা',
      visitsToday: 'আজকের পরিদর্শন',
      upcomingFollowups: 'আসন্ন ফলো-আপ',
      pendingFollowups: 'বাকি ফলো-আপ',
    },
  },
  'pa-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'ਹੋਮ',
      voice: 'ਵੌਇਸ ਅਸਿਸਟੈਂਟ',
      beneficiaries: 'ਲਾਭਪਾਤਰੀ',
      followups: 'ਫਾਲੋ-ਅੱਪ',
      reports: 'ਰਿਪੋਰਟਾਂ',
    },
    voiceHeroTitle: 'ਬੋਲ ਕੇ ਘਰ ਦੀ ਫੇਰੀ ਦਰਜ ਕਰੋ',
    voiceHeroSubtitle:
      'ਮਾਈਕ ਦਬਾਓ ਅਤੇ ਆਪਣੀ ਭਾਸ਼ਾ ਵਿੱਚ ਬੋਲੋ। ਸੇਵ ਕਰਨ ਤੋਂ ਪਹਿਲਾਂ ANVAYA ਪੁਸ਼ਟੀ ਪੁੱਛੇਗਾ।',
    tapToSpeak: 'ਬੋਲਣ ਲਈ ਦਬਾਓ',
    listening: 'ਸੁਣ ਰਿਹਾ ਹੈ...',
    tapToStop: 'ਰੋਕਣ ਲਈ ਦਬਾਓ',
    stats: {
      totalBeneficiaries: 'ਕੁੱਲ ਲਾਭਪਾਤਰੀ',
      visitsToday: 'ਅੱਜ ਦੀਆਂ ਫੇਰੀਆਂ',
      upcomingFollowups: 'ਆਉਣ ਵਾਲੇ ਫਾਲੋ-ਅੱਪ',
      pendingFollowups: 'ਬਕਾਇਆ ਫਾਲੋ-ਅੱਪ',
    },
  },
  'or-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'ହୋମ୍',
      voice: 'ଭଏସ୍ ସହାୟକ',
      beneficiaries: 'ହିତାଧିକାରୀ',
      followups: 'ଫଲୋ-ଅପ୍',
      reports: 'ରିପୋର୍ଟ',
    },
    voiceHeroTitle: 'କହି ଘର ପରିଦର୍ଶନ ଲେଖନ୍ତୁ',
    voiceHeroSubtitle:
      'ମାଇକ୍ ଦବାଇ ଆପଣଙ୍କ ଭାଷାରେ କୁହନ୍ତୁ। ସେଭ୍ କରିବା ପୂର୍ବରୁ ANVAYA ନିଶ୍ଚିତ କରିବ।',
    tapToSpeak: 'କହିବାକୁ ଦବାନ୍ତୁ',
    listening: 'ଶୁଣୁଛି...',
    tapToStop: 'ବନ୍ଦ କରିବାକୁ ଦବାନ୍ତୁ',
    stats: {
      totalBeneficiaries: 'ମୋଟ ହିତାଧିକାରୀ',
      visitsToday: 'ଆଜିର ପରିଦର୍ଶନ',
      upcomingFollowups: 'ଆଗାମୀ ଫଲୋ-ଅପ୍',
      pendingFollowups: 'ବାକି ଫଲୋ-ଅପ୍',
    },
  },
  'as-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'হোম',
      voice: 'ভইচ সহায়ক',
      beneficiaries: 'হিতাধিকাৰী',
      followups: 'ফলো-আপ',
      reports: 'ৰিপৰ্ট',
    },
    voiceHeroTitle: 'কথা কৈ গৃহ পৰিদৰ্শন লিপিবদ্ধ কৰক',
    voiceHeroSubtitle:
      'মাইক্ৰফোন টিপি আপোনাৰ ভাষাত কওক। সংৰক্ষণৰ আগতে ANVAYA-ই নিশ্চিত কৰিব।',
    tapToSpeak: 'কবলৈ টিপক',
    listening: 'শুনি আছে...',
    tapToStop: 'ৰখাবলৈ টিপক',
    stats: {
      totalBeneficiaries: 'মুঠ হিতাধিকাৰী',
      visitsToday: 'আজিৰ পৰিদৰ্শন',
      upcomingFollowups: 'আগন্তুক ফলো-আপ',
      pendingFollowups: 'বাকী ফলো-আপ',
    },
  },
  'ur-IN': {
    tagline: 'Less time on paperwork. More time for people.',
    nav: {
      home: 'ہوم',
      voice: 'وائس اسسٹنٹ',
      beneficiaries: 'مستفید افراد',
      followups: 'فالو اپ',
      reports: 'رپورٹس',
    },
    voiceHeroTitle: 'بول کر گھر کا وزٹ درج کریں',
    voiceHeroSubtitle:
      'مائیک دبائیں اور اپنی زبان میں بولیں۔ محفوظ کرنے سے پہلے ANVAYA تصدیق پوچھے گا۔',
    tapToSpeak: 'بولنے کے لیے دبائیں',
    listening: 'سن رہا ہے...',
    tapToStop: 'روکنے کے لیے دبائیں',
    stats: {
      totalBeneficiaries: 'کل مستفید افراد',
      visitsToday: 'آج کے وزٹ',
      upcomingFollowups: 'آئندہ فالو اپ',
      pendingFollowups: 'بقایا فالو اپ',
    },
  },
};
