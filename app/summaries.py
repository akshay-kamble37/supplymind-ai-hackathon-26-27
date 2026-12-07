"""Deterministic summaries of recorded evidence, not generated model claims."""
MESSAGES={
 'en':'Analysis completed. Tools completed: {steps}. Document evidence: {docs}. No external business actions were performed. Review the evidence before requesting approval.',
 'hi':'विश्लेषण पूरा हुआ। पूरे किए गए टूल: {steps}। दस्तावेज़ साक्ष्य: {docs}। कोई बाहरी व्यावसायिक कार्रवाई नहीं की गई। अनुमोदन से पहले साक्ष्य की समीक्षा करें।',
 'mr':'विश्लेषण पूर्ण झाले. पूर्ण केलेली साधने: {steps}. दस्तऐवज पुरावे: {docs}. कोणतीही बाह्य व्यावसायिक कारवाई केलेली नाही. मंजुरीपूर्वी पुरावे तपासा.'
}
MESSAGES.update({"as":"বিশ্লেষণ সম্পূৰ্ণ হৈছে। সম্পন্ন কৰা সঁজুলি: {steps}। নথিৰ প্ৰমাণ: {docs}। বাহ্যিক ব্যৱসায়িক কাৰ্য কৰা হোৱা নাই। অনুমোদনৰ আগতে প্ৰমাণ পৰীক্ষা কৰক।","bn":"বিশ্লেষণ সম্পন্ন হয়েছে। সম্পন্ন টুল: {steps}। নথির প্রমাণ: {docs}। কোনো বাহ্যিক ব্যবসায়িক কাজ করা হয়নি। অনুমোদনের আগে প্রমাণ পর্যালোচনা করুন।","gu":"વિશ્લેષણ પૂર્ણ થયું. પૂર્ણ થયેલ સાધનો: {steps}. દસ્તાવેજી પુરાવા: {docs}. કોઈ બાહ્ય વ્યવસાયિક કાર્યવાહી કરવામાં આવી નથી. મંજૂરી પહેલાં પુરાવા તપાસો.","kn":"ವಿಶ್ಲೇಷಣೆ ಪೂರ್ಣಗೊಂಡಿದೆ. ಪೂರ್ಣಗೊಂಡ ಸಾಧನಗಳು: {steps}. ದಾಖಲೆಗಳ ಸಾಕ್ಷ್ಯ: {docs}. ಯಾವುದೇ ಬಾಹ್ಯ ವ್ಯಾಪಾರ ಕ್ರಮ ಕೈಗೊಂಡಿಲ್ಲ. ಅನುಮೋದನೆಗೂ ಮೊದಲು ಸಾಕ್ಷ್ಯ ಪರಿಶೀಲಿಸಿ.","ml":"വിശകലനം പൂർത്തിയായി. പൂർത്തിയായ ഉപകരണങ്ങൾ: {steps}. രേഖകളിലെ തെളിവുകൾ: {docs}. ബാഹ്യ വ്യാപാര നടപടി നടത്തിയിട്ടില്ല. അംഗീകാരത്തിന് മുമ്പ് തെളിവുകൾ പരിശോധിക്കുക.","ne":"विश्लेषण पूरा भयो। पूरा भएका उपकरण: {steps}। कागजातका प्रमाण: {docs}। कुनै बाह्य व्यावसायिक कार्य गरिएको छैन। स्वीकृतिअघि प्रमाण समीक्षा गर्नुहोस्।","or":"ବିଶ୍ଳେଷଣ ସମ୍ପୂର୍ଣ୍ଣ ହେଲା। ସମ୍ପୂର୍ଣ୍ଣ ଉପକରଣ: {steps}। ଦଲିଲ ପ୍ରମାଣ: {docs}। କୌଣସି ବାହ୍ୟ ବ୍ୟବସାୟିକ କାର୍ଯ୍ୟ ହୋଇନାହିଁ। ଅନୁମୋଦନ ପୂର୍ବରୁ ପ୍ରମାଣ ଯାଞ୍ଚ କରନ୍ତୁ।","pa":"ਵਿਸ਼ਲੇਸ਼ਣ ਪੂਰਾ ਹੋਇਆ। ਪੂਰੇ ਹੋਏ ਟੂਲ: {steps}। ਦਸਤਾਵੇਜ਼ੀ ਸਬੂਤ: {docs}। ਕੋਈ ਬਾਹਰੀ ਵਪਾਰਕ ਕਾਰਵਾਈ ਨਹੀਂ ਕੀਤੀ ਗਈ। ਮਨਜ਼ੂਰੀ ਤੋਂ ਪਹਿਲਾਂ ਸਬੂਤ ਵੇਖੋ।","ta":"பகுப்பாய்வு நிறைவடைந்தது. முடிந்த கருவிகள்: {steps}. ஆவணச் சான்றுகள்: {docs}. வெளிப்புற வணிக நடவடிக்கை எதுவும் மேற்கொள்ளப்படவில்லை. ஒப்புதலுக்கு முன் சான்றுகளைச் சரிபார்க்கவும்.","te":"విశ్లేషణ పూర్తయింది. పూర్తయిన సాధనాలు: {steps}. పత్రాల ఆధారాలు: {docs}. బాహ్య వ్యాపార చర్యలు జరగలేదు. ఆమోదానికి ముందు ఆధారాలను పరిశీలించండి.","ur":"تجزیہ مکمل ہوا۔ مکمل شدہ ٹولز: {steps}۔ دستاویزی شواہد: {docs}۔ کوئی بیرونی کاروباری کارروائی نہیں کی گئی۔ منظوری سے پہلے شواہد کا جائزہ لیں۔","doi":"विश्लेषण पूरा होई गेआ। पूरे होए टूल: {steps}। दस्तावेज़ी सबूत: {docs}। कोई बाहरी कारोबार दी कार्रवाई नेईं कीती गेई। मंजूरी कोला पैह्लें सबूत दिक्खो।","mai":"विश्लेषण पूरा भेल। पूरा भेल उपकरण: {steps}। दस्तावेजक प्रमाण: {docs}। कोनो बाहरी व्यावसायिक कार्रवाई नहि कएल गेल। अनुमोदनसँ पहिने प्रमाणक समीक्षा करू।","kok":"विश्लेषण पुराय जालें. पुराय जाल्लीं साधनां: {steps}. दस्तावेजांचे पुरावे: {docs}. भायली वेवसायीक कारवाय केल्ली ना. मान्यते पयलीं पुरावे तपासात.","sa":"विश्लेषणं सम्पन्नम्। सम्पन्नानि साधनानि: {steps}। दस्तावेजप्रमाणानि: {docs}। बाह्यव्यावसायिककार्यं न कृतम्। अनुमोदनात् पूर्वं प्रमाणानि परीक्षताम्।","sd":"تجزيو مڪمل ٿيو. مڪمل ٿيل اوزار: {steps}. دستاويزي ثبوت: {docs}. ڪا به ٻاهرين ڪاروباري ڪارروائي نه ڪئي وئي. منظوري کان اڳ ثبوتن جو جائزو وٺو."})

RECOMMENDATION_MESSAGES={
  "hi": {
    "STOCK_SHORTAGE": "स्टॉक आरक्षित करने से पहले {shortage} कम इकाइयों के लिए आपूर्तिकर्ता की क्षमता की समीक्षा करें।",
    "REVIEW_CANDIDATE": "व्यवहार्य आवंटन और {procurement_cost_paise} पैसे की खरीद लागत की समीक्षा करें। क्रियान्वयन से पहले अलग अनुमोदन प्राप्त करें।",
    "NO_VERIFIED_ALLOCATION": "इस प्रस्ताव को क्रियान्वित न करें। क्षमता, समय सीमा, आदेश की मात्रा और उपलब्ध बजट की समीक्षा करें।",
    "BUDGET_OR_DEMAND": "अनुमोदन माँगने से पहले अपूर्ण मांग या बजट सीमा की समीक्षा करें।",
    "REVIEW_DISRUPTION": "व्यवधान रजिस्टर में दर्ज कमी और संबंधित आदेश की समय सीमा की समीक्षा करें।",
    "NO_CARRIER": "एकीकृत परिवहन नियोजन से पहले पर्याप्त क्षमता वाले परिवहन प्रदाता का रिकॉर्ड बनाएँ।"
  },
  "mr": {
    "STOCK_SHORTAGE": "साठा आरक्षित करण्यापूर्वी कमी असलेल्या {shortage} नगांसाठी पुरवठादाराची क्षमता तपासा.",
    "REVIEW_CANDIDATE": "व्यवहार्य वाटप आणि {procurement_cost_paise} पैशांचा खरेदी खर्च तपासा. अंमलबजावणीपूर्वी स्वतंत्र मंजुरी घ्या.",
    "NO_VERIFIED_ALLOCATION": "हा प्रस्ताव अंमलात आणू नका. क्षमता, अंतिम मुदत, आदेशाचे प्रमाण आणि उपलब्ध बजेट तपासा.",
    "BUDGET_OR_DEMAND": "मंजुरी मागण्यापूर्वी अपूर्ण मागणी किंवा बजेट मर्यादा तपासा.",
    "REVIEW_DISRUPTION": "व्यत्यय नोंदवहीतील कमतरता आणि संबंधित आदेशाची अंतिम मुदत तपासा.",
    "NO_CARRIER": "एकात्मिक वाहतूक नियोजनापूर्वी पुरेशी क्षमता असलेल्या वाहतूक प्रदात्याची नोंद करा."
  }
}

# Draft translations require native-speaker review; identifiers and values remain unchanged.
RECOMMENDATION_MESSAGES.update({
  "bn": {
    "STOCK_SHORTAGE": "স্টক বরাদ্দ করার আগে ঘাটতি থাকা {shortage} ইউনিটের জন্য সরবরাহকারীর সক্ষমতা যাচাই করুন।",
    "REVIEW_CANDIDATE": "সম্ভব বরাদ্দ ও {procurement_cost_paise} পয়সা ক্রয় ব্যয় পর্যালোচনা করুন। বাস্তবায়নের আগে পৃথক অনুমোদন নিন।",
    "NO_VERIFIED_ALLOCATION": "এই প্রস্তাব বাস্তবায়ন করবেন না। সক্ষমতা, সময়সীমা, অর্ডারের পরিমাণ ও বাজেট পর্যালোচনা করুন।",
    "BUDGET_OR_DEMAND": "অনুমোদনের আগে অপূর্ণ চাহিদা বা বাজেটের সীমা পর্যালোচনা করুন।",
    "REVIEW_DISRUPTION": "নথিভুক্ত ঘাটতি ও সংশ্লিষ্ট অর্ডারের সময়সীমা পর্যালোচনা করুন।",
    "NO_CARRIER": "সমন্বিত পরিবহন পরিকল্পনার আগে পর্যাপ্ত সক্ষমতার পরিবহনকারী নথিভুক্ত করুন।"
  },
  "gu": {
    "STOCK_SHORTAGE": "સ્ટોક ફાળવતા પહેલાં ખૂટતા {shortage} એકમો માટે સપ્લાયરની ક્ષમતા તપાસો.",
    "REVIEW_CANDIDATE": "શક્ય ફાળવણી અને {procurement_cost_paise} પૈસાના ખરીદી ખર્ચની સમીક્ષા કરો. અમલ પહેલાં અલગ મંજૂરી મેળવો.",
    "NO_VERIFIED_ALLOCATION": "આ પ્રસ્તાવનો અમલ કરશો નહીં. ક્ષમતા, સમયમર્યાદા, ઓર્ડરની માત્રા અને ઉપલબ્ધ બજેટ તપાસો.",
    "BUDGET_OR_DEMAND": "મંજૂરી પહેલાં અધૂરી માંગ અથવા બજેટની મર્યાદા તપાસો.",
    "REVIEW_DISRUPTION": "નોંધાયેલી અછત અને સંબંધિત ઓર્ડરની સમયમર્યાદા તપાસો.",
    "NO_CARRIER": "સંકલિત પરિવહન આયોજન પહેલાં પૂરતી ક્ષમતા ધરાવતા પરિવહનકારની નોંધ કરો."
  },
  "ta": {
    "STOCK_SHORTAGE": "சரக்கை ஒதுக்கும் முன் பற்றாக்குறையான {shortage} அலகுகளுக்கான வழங்குநர் திறனைச் சரிபார்க்கவும்.",
    "REVIEW_CANDIDATE": "சாத்தியமான ஒதுக்கீட்டையும் {procurement_cost_paise} பைசா கொள்முதல் செலவையும் ஆய்வு செய்யவும். செயல்படுத்தும் முன் தனி ஒப்புதல் பெறவும்.",
    "NO_VERIFIED_ALLOCATION": "இந்த முன்மொழிவைச் செயல்படுத்த வேண்டாம். திறன், காலக்கெடு, ஆர்டர் அளவு மற்றும் கிடைக்கும் நிதியை ஆய்வு செய்யவும்.",
    "BUDGET_OR_DEMAND": "ஒப்புதல் கோரும் முன் நிறைவேறாத தேவையையோ நிதி வரம்பையோ ஆய்வு செய்யவும்.",
    "REVIEW_DISRUPTION": "பதிவான பற்றாக்குறையையும் தொடர்புடைய ஆர்டர் காலக்கெடுவையும் ஆய்வு செய்யவும்.",
    "NO_CARRIER": "ஒருங்கிணைந்த போக்குவரத்துத் திட்டத்திற்கு முன் போதுமான திறனுள்ள போக்குவரத்து வழங்குநரைப் பதிவு செய்யவும்."
  },
  "te": {
    "STOCK_SHORTAGE": "స్టాక్ కేటాయించే ముందు కొరత ఉన్న {shortage} యూనిట్ల కోసం సరఫరాదారు సామర్థ్యాన్ని పరిశీలించండి.",
    "REVIEW_CANDIDATE": "సాధ్యమైన కేటాయింపు మరియు {procurement_cost_paise} పైసల కొనుగోలు ఖర్చును పరిశీలించండి. అమలుకు ముందు ప్రత్యేక ఆమోదం పొందండి.",
    "NO_VERIFIED_ALLOCATION": "ఈ ప్రతిపాదనను అమలు చేయవద్దు. సామర్థ్యం, గడువు, ఆర్డర్ పరిమాణం మరియు అందుబాటులోని బడ్జెట్‌ను పరిశీలించండి.",
    "BUDGET_OR_DEMAND": "ఆమోదం కోరే ముందు తీరని డిమాండ్ లేదా బడ్జెట్ పరిమితిని పరిశీలించండి.",
    "REVIEW_DISRUPTION": "నమోదైన కొరత మరియు సంబంధిత ఆర్డర్ గడువును పరిశీలించండి.",
    "NO_CARRIER": "సమగ్ర రవాణా ప్రణాళికకు ముందు తగిన సామర్థ్యం ఉన్న రవాణాదారును నమోదు చేయండి."
  },
  "kn": {
    "STOCK_SHORTAGE": "ದಾಸ್ತಾನು ಹಂಚುವ ಮೊದಲು ಕೊರತೆಯಿರುವ {shortage} ಘಟಕಗಳಿಗೆ ಪೂರೈಕೆದಾರರ ಸಾಮರ್ಥ್ಯ ಪರಿಶೀಲಿಸಿ.",
    "REVIEW_CANDIDATE": "ಕಾರ್ಯಸಾಧ್ಯ ಹಂಚಿಕೆ ಮತ್ತು {procurement_cost_paise} ಪೈಸೆಯ ಖರೀದಿ ವೆಚ್ಚ ಪರಿಶೀಲಿಸಿ. ಕಾರ್ಯಗತಗೊಳಿಸುವ ಮೊದಲು ಪ್ರತ್ಯೇಕ ಅನುಮೋದನೆ ಪಡೆಯಿರಿ.",
    "NO_VERIFIED_ALLOCATION": "ಈ ಪ್ರಸ್ತಾವವನ್ನು ಕಾರ್ಯಗತಗೊಳಿಸಬೇಡಿ. ಸಾಮರ್ಥ್ಯ, ಗಡುವು, ಆದೇಶದ ಪ್ರಮಾಣ ಮತ್ತು ಲಭ್ಯ ಬಜೆಟ್ ಪರಿಶೀಲಿಸಿ.",
    "BUDGET_OR_DEMAND": "ಅನುಮೋದನೆ ಕೋರುವ ಮೊದಲು ಈಡೇರದ ಬೇಡಿಕೆ ಅಥವಾ ಬಜೆಟ್ ಮಿತಿ ಪರಿಶೀಲಿಸಿ.",
    "REVIEW_DISRUPTION": "ದಾಖಲಾದ ಕೊರತೆ ಮತ್ತು ಸಂಬಂಧಿತ ಆದೇಶದ ಗಡುವು ಪರಿಶೀಲಿಸಿ.",
    "NO_CARRIER": "ಸಮಗ್ರ ಸಾರಿಗೆ ಯೋಜನೆಗೆ ಮೊದಲು ಸಾಕಷ್ಟು ಸಾಮರ್ಥ್ಯದ ಸಾರಿಗೆದಾರರನ್ನು ದಾಖಲಿಸಿ."
  },
  "ml": {
    "STOCK_SHORTAGE": "സ്റ്റോക്ക് നീക്കിവയ്ക്കുന്നതിനു മുമ്പ് കുറവുള്ള {shortage} യൂണിറ്റുകൾക്കായി വിതരണക്കാരന്റെ ശേഷി പരിശോധിക്കുക.",
    "REVIEW_CANDIDATE": "സാധ്യമായ വിന്യാസവും {procurement_cost_paise} പൈസയുടെ വാങ്ങൽച്ചെലവും പരിശോധിക്കുക. നടപ്പാക്കുന്നതിനു മുമ്പ് പ്രത്യേക അംഗീകാരം നേടുക.",
    "NO_VERIFIED_ALLOCATION": "ഈ നിർദ്ദേശം നടപ്പാക്കരുത്. ശേഷി, സമയപരിധി, ഓർഡർ അളവ്, ലഭ്യമായ ബജറ്റ് എന്നിവ പരിശോധിക്കുക.",
    "BUDGET_OR_DEMAND": "അംഗീകാരം തേടുന്നതിനു മുമ്പ് നിറവേറ്റാത്ത ആവശ്യകതയോ ബജറ്റ് പരിധിയോ പരിശോധിക്കുക.",
    "REVIEW_DISRUPTION": "രേഖപ്പെടുത്തിയ കുറവും ബന്ധപ്പെട്ട ഓർഡറിന്റെ സമയപരിധിയും പരിശോധിക്കുക.",
    "NO_CARRIER": "സംയോജിത ഗതാഗത ആസൂത്രണത്തിനു മുമ്പ് മതിയായ ശേഷിയുള്ള ഗതാഗതദാതാവിനെ രേഖപ്പെടുത്തുക."
  },
  "pa": {
    "STOCK_SHORTAGE": "ਸਟਾਕ ਰਾਖਵਾਂ ਕਰਨ ਤੋਂ ਪਹਿਲਾਂ ਘੱਟ ਪੈਂਦੀਆਂ {shortage} ਇਕਾਈਆਂ ਲਈ ਸਪਲਾਇਰ ਦੀ ਸਮਰੱਥਾ ਦੀ ਜਾਂਚ ਕਰੋ।",
    "REVIEW_CANDIDATE": "ਸੰਭਵ ਵੰਡ ਅਤੇ {procurement_cost_paise} ਪੈਸੇ ਦੀ ਖਰੀਦ ਲਾਗਤ ਦੀ ਸਮੀਖਿਆ ਕਰੋ। ਲਾਗੂ ਕਰਨ ਤੋਂ ਪਹਿਲਾਂ ਵੱਖਰੀ ਮਨਜ਼ੂਰੀ ਲਵੋ।",
    "NO_VERIFIED_ALLOCATION": "ਇਸ ਪ੍ਰਸਤਾਵ ਨੂੰ ਲਾਗੂ ਨਾ ਕਰੋ। ਸਮਰੱਥਾ, ਸਮਾਂ ਸੀਮਾ, ਆਰਡਰ ਦੀ ਮਾਤਰਾ ਅਤੇ ਬਜਟ ਦੀ ਜਾਂਚ ਕਰੋ।",
    "BUDGET_OR_DEMAND": "ਮਨਜ਼ੂਰੀ ਮੰਗਣ ਤੋਂ ਪਹਿਲਾਂ ਅਧੂਰੀ ਮੰਗ ਜਾਂ ਬਜਟ ਦੀ ਸੀਮਾ ਦੀ ਜਾਂਚ ਕਰੋ।",
    "REVIEW_DISRUPTION": "ਦਰਜ ਘਾਟ ਅਤੇ ਸੰਬੰਧਿਤ ਆਰਡਰ ਦੀ ਸਮਾਂ ਸੀਮਾ ਦੀ ਸਮੀਖਿਆ ਕਰੋ।",
    "NO_CARRIER": "ਏਕੀਕ੍ਰਿਤ ਆਵਾਜਾਈ ਯੋਜਨਾ ਤੋਂ ਪਹਿਲਾਂ ਢੁਕਵੀਂ ਸਮਰੱਥਾ ਵਾਲੇ ਆਵਾਜਾਈ ਪ੍ਰਦਾਤਾ ਨੂੰ ਦਰਜ ਕਰੋ।"
  },
  "ur": {
    "STOCK_SHORTAGE": "اسٹاک مختص کرنے سے پہلے کم پڑنے والے {shortage} یونٹس کے لیے سپلائر کی گنجائش کا جائزہ لیں۔",
    "REVIEW_CANDIDATE": "ممکنہ تقسیم اور {procurement_cost_paise} پیسے کی خریداری لاگت کا جائزہ لیں۔ عمل درآمد سے پہلے الگ منظوری حاصل کریں۔",
    "NO_VERIFIED_ALLOCATION": "اس تجویز پر عمل نہ کریں۔ گنجائش، آخری تاریخ، آرڈر کی مقدار اور دستیاب بجٹ کا جائزہ لیں۔",
    "BUDGET_OR_DEMAND": "منظوری مانگنے سے پہلے نامکمل طلب یا بجٹ کی حد کا جائزہ لیں۔",
    "REVIEW_DISRUPTION": "درج شدہ کمی اور متعلقہ آرڈر کی آخری تاریخ کا جائزہ لیں۔",
    "NO_CARRIER": "مربوط نقل و حمل کی منصوبہ بندی سے پہلے مناسب گنجائش والے فراہم کنندہ کا اندراج کریں۔"
  },
  "ne": {
    "STOCK_SHORTAGE": "स्टक छुट्याउनुअघि अभाव भएका {shortage} एकाइका लागि आपूर्तिकर्ताको क्षमता जाँच्नुहोस्।",
    "REVIEW_CANDIDATE": "सम्भव बाँडफाँट र {procurement_cost_paise} पैसाको खरिद लागत समीक्षा गर्नुहोस्। कार्यान्वयनअघि छुट्टै अनुमोदन लिनुहोस्।",
    "NO_VERIFIED_ALLOCATION": "यो प्रस्ताव कार्यान्वयन नगर्नुहोस्। क्षमता, समयसीमा, अर्डरको मात्रा र उपलब्ध बजेट समीक्षा गर्नुहोस्।",
    "BUDGET_OR_DEMAND": "अनुमोदन माग्नुअघि अपूरो माग वा बजेट सीमा समीक्षा गर्नुहोस्।",
    "REVIEW_DISRUPTION": "अभिलेखित अभाव र सम्बन्धित अर्डरको समयसीमा समीक्षा गर्नुहोस्।",
    "NO_CARRIER": "एकीकृत ढुवानी योजना अघि पर्याप्त क्षमता भएको ढुवानी प्रदायक दर्ता गर्नुहोस्।"
  },
  "as": {
    "STOCK_SHORTAGE": "ষ্টক সংৰক্ষণৰ আগতে অভাৱ থকা {shortage} এককৰ বাবে যোগানকাৰীৰ ক্ষমতা পৰীক্ষা কৰক।",
    "REVIEW_CANDIDATE": "সম্ভৱ আবণ্টন আৰু {procurement_cost_paise} পইচাৰ ক্ৰয় ব্যয় পৰ্যালোচনা কৰক। কাৰ্যকৰী কৰাৰ আগতে পৃথক অনুমোদন লওক।",
    "NO_VERIFIED_ALLOCATION": "এই প্ৰস্তাৱ কাৰ্যকৰী নকৰিব। ক্ষমতা, সময়সীমা, অৰ্ডাৰৰ পৰিমাণ আৰু উপলব্ধ বাজেট পৰ্যালোচনা কৰক।",
    "BUDGET_OR_DEMAND": "অনুমোদন বিচৰাৰ আগতে অপূৰ্ণ চাহিদা বা বাজেটৰ সীমা পৰ্যালোচনা কৰক।",
    "REVIEW_DISRUPTION": "নথিভুক্ত অভাৱ আৰু সংশ্লিষ্ট অৰ্ডাৰৰ সময়সীমা পৰ্যালোচনা কৰক।",
    "NO_CARRIER": "সমন্বিত পৰিবহণ পৰিকল্পনাৰ আগতে যথেষ্ট ক্ষমতাসম্পন্ন পৰিবহণকাৰী নথিভুক্ত কৰক।"
  },
  "or": {
    "STOCK_SHORTAGE": "ଷ୍ଟକ୍ ବଣ୍ଟନ ପୂର୍ବରୁ ଅଭାବ ଥିବା {shortage} ଏକକ ପାଇଁ ଯୋଗାଣକାରୀଙ୍କ କ୍ଷମତା ଯାଞ୍ଚ କରନ୍ତୁ।",
    "REVIEW_CANDIDATE": "ସମ୍ଭବ ବଣ୍ଟନ ଓ {procurement_cost_paise} ପଇସାର କ୍ରୟ ଖର୍ଚ୍ଚ ସମୀକ୍ଷା କରନ୍ତୁ। କାର୍ଯ୍ୟାନ୍ୱୟନ ପୂର୍ବରୁ ପୃଥକ ଅନୁମୋଦନ ନିଅନ୍ତୁ।",
    "NO_VERIFIED_ALLOCATION": "ଏହି ପ୍ରସ୍ତାବ କାର୍ଯ୍ୟକାରୀ କରନ୍ତୁ ନାହିଁ। କ୍ଷମତା, ସମୟସୀମା, ଅର୍ଡର ପରିମାଣ ଓ ବଜେଟ୍ ସମୀକ୍ଷା କରନ୍ତୁ।",
    "BUDGET_OR_DEMAND": "ଅନୁମୋଦନ ପୂର୍ବରୁ ଅପୂରଣୀୟ ଚାହିଦା କିମ୍ବା ବଜେଟ୍ ସୀମା ସମୀକ୍ଷା କରନ୍ତୁ।",
    "REVIEW_DISRUPTION": "ନଥିଭୁକ୍ତ ଅଭାବ ଓ ସମ୍ପୃକ୍ତ ଅର୍ଡରର ସମୟସୀମା ସମୀକ୍ଷା କରନ୍ତୁ।",
    "NO_CARRIER": "ସମନ୍ୱିତ ପରିବହନ ଯୋଜନା ପୂର୍ବରୁ ପର୍ଯ୍ୟାପ୍ତ କ୍ଷମତା ଥିବା ପରିବହନକାରୀଙ୍କୁ ନଥିଭୁକ୍ତ କରନ୍ତୁ।"
  },
  "mai": {
    "STOCK_SHORTAGE": "भंडार आरक्षित करबासँ पहिने कम पड़ल {shortage} इकाइ लेल आपूर्तिकर्ताक क्षमता जाँचू।",
    "REVIEW_CANDIDATE": "सम्भव आवंटन आ {procurement_cost_paise} पैसाक खरीद लागतक समीक्षा करू। कार्यान्वयनसँ पहिने अलग अनुमोदन लिअ।",
    "NO_VERIFIED_ALLOCATION": "ई प्रस्ताव लागू नहि करू। क्षमता, समयसीमा, आदेशक मात्रा आ उपलब्ध बजटक समीक्षा करू।",
    "BUDGET_OR_DEMAND": "अनुमोदन माँगबासँ पहिने अपूर्ण माँग अथवा बजट सीमाक समीक्षा करू।",
    "REVIEW_DISRUPTION": "दर्ज कमी आ सम्बन्धित आदेशक समयसीमाक समीक्षा करू।",
    "NO_CARRIER": "एकीकृत परिवहन योजना सँ पहिने पर्याप्त क्षमता वाला परिवहन प्रदाता दर्ज करू।"
  },
  "doi": {
    "STOCK_SHORTAGE": "स्टॉक आरक्षित करने कोला पैह्लें घट्ट पेदियां {shortage} इकाइयें आस्तै सप्लायर दी क्षमता जांचो।",
    "REVIEW_CANDIDATE": "संभव बंड ते {procurement_cost_paise} पैसे दी खरीद लागत दी समीक्षा करो। लागू करने कोला पैह्लें बक्खरी मंजूरी लैओ।",
    "NO_VERIFIED_ALLOCATION": "इस प्रस्ताव गी लागू नेईं करो। क्षमता, समय सीमा, आर्डर दी मात्रा ते उपलब्ध बजट जांचो।",
    "BUDGET_OR_DEMAND": "मंजूरी मंगने कोला पैह्लें अधूरी मंग जां बजट सीमा जांचो।",
    "REVIEW_DISRUPTION": "दर्ज कमी ते संबधत आर्डर दी समय सीमा जांचो।",
    "NO_CARRIER": "एकीकृत ढुलाई योजना कोला पैह्लें पर्याप्त क्षमता आह्ले ढुलाई प्रदाता गी दर्ज करो।"
  },
  "kok": {
    "STOCK_SHORTAGE": "साठो राखून दवरचे पयलीं उण्या {shortage} एककां खातीर पुरवणदाराची क्षमता तपासात.",
    "REVIEW_CANDIDATE": "शक्य वांटणी आनी {procurement_cost_paise} पैशांचो खरेदी खर्च तपासात. अंमलबजावणी पयलीं वेगळी मान्यताय घेयात.",
    "NO_VERIFIED_ALLOCATION": "हो प्रस्ताव अंमलांत हाडूं नाकात. क्षमता, वेळमर्यादा, ऑर्डरीचें प्रमाण आनी उपलब्ध बजेट तपासात.",
    "BUDGET_OR_DEMAND": "मान्यताय मागचे पयलीं अपुरी मागणी वा बजेट मर्यादा तपासात.",
    "REVIEW_DISRUPTION": "नोंद केल्ली उणीव आनी संबंधित ऑर्डरीची वेळमर्यादा तपासात.",
    "NO_CARRIER": "एकात्मीक येरादारी नियोजन पयलीं पुरेशी क्षमता आशिल्लो येरादारी पुरवणदार नोंद करात."
  },
  "sa": {
    "STOCK_SHORTAGE": "भाण्डारविनियोगात् पूर्वं न्यूनानां {shortage} एककानां कृते प्रदातुः सामर्थ्यं परीक्षताम्।",
    "REVIEW_CANDIDATE": "सम्भवविनियोगं {procurement_cost_paise} पैसामितं क्रयव्ययं च परीक्षताम्। कार्यान्वयनात् पूर्वं पृथगनुमोदनं प्राप्नुत।",
    "NO_VERIFIED_ALLOCATION": "एतं प्रस्तावं मा कार्यान्वयत। सामर्थ्यं समयसीमाम् आदेशपरिमाणं उपलब्धधनं च परीक्षताम्।",
    "BUDGET_OR_DEMAND": "अनुमोदनात् पूर्वम् अपूर्णां याचनां धनसीमां वा परीक्षताम्।",
    "REVIEW_DISRUPTION": "अभिलिखितां न्यूनतां सम्बद्धादेशस्य समयसीमां च परीक्षताम्।",
    "NO_CARRIER": "एकीकृतपरिवहनयोजनात् पूर्वं पर्याप्तसामर्थ्ययुक्तं परिवहनप्रदातारं पञ्जीकरोतु।"
  },
  "sd": {
    "STOCK_SHORTAGE": "ذخيرو مخصوص ڪرڻ کان اڳ گهٽ پوندڙ {shortage} يونٽن لاءِ فراهم ڪندڙ جي گنجائش جو جائزو وٺو.",
    "REVIEW_CANDIDATE": "ممڪن ورڇ ۽ {procurement_cost_paise} پئسن جي خريداري خرچ جو جائزو وٺو. عمل کان اڳ الڳ منظوري وٺو.",
    "NO_VERIFIED_ALLOCATION": "هن تجويز تي عمل نه ڪريو. گنجائش، آخري مدي، آرڊر جي مقدار ۽ موجود بجيٽ جو جائزو وٺو.",
    "BUDGET_OR_DEMAND": "منظوري گهرڻ کان اڳ اڻپوري گهرج يا بجيٽ جي حد جو جائزو وٺو.",
    "REVIEW_DISRUPTION": "درج ٿيل کوٽ ۽ لاڳاپيل آرڊر جي آخري مدي جو جائزو وٺو.",
    "NO_CARRIER": "گڏيل آمدرفت جي رٿابندي کان اڳ مناسب گنجائش وارو فراهم ڪندڙ درج ڪريو."
  }
})

def recommendations(events,locale='en'):
    result=[]
    def add(event,code,text):
        template=RECOMMENDATION_MESSAGES.get(locale,{}).get(code)
        used='en'
        if template:
            text=template.format(**event['result'])
            used=locale
        result.append({'code':code,'text':text,'trace_id':event['trace_id'],'tool':event['tool'],'language':used})
    for event in events:
        value=event['result'];name=event['tool']
        if name=='detect_stock_shortage' and value.get('shortage',0)>0:add(event,'STOCK_SHORTAGE','Review supplier capacity for '+str(value['shortage'])+' missing units before committing stock.')
        if name=='optimize_procurement':
            if value.get('solver_status') in ('OPTIMAL','FEASIBLE') and value.get('unmet')==0:add(event,'REVIEW_CANDIDATE','Review the feasible allocation and its procurement cost of '+str(value['procurement_cost_paise'])+' paise; obtain separate approval before execution.')
            else:add(event,'NO_VERIFIED_ALLOCATION','Do not execute this candidate. Review capacity, deadlines, order quantities and the available budget.')
        if name=='validate_budget' and (not value.get('within_budget') or not value.get('demand_fulfilled')):add(event,'BUDGET_OR_DEMAND','Review the unmet demand or budget constraint before requesting approval.')
        if name=='calculate_disruption_impact' and value.get('shortage',0)>0:add(event,'REVIEW_DISRUPTION','Review the recorded shortage and associated order deadline in the disruption register.')
        if name=='compare_transport_options' and not value.get('options'):add(event,'NO_CARRIER','Record a capacity-qualified carrier before integrated transport planning.')
    return result

def summary(locale,events,documents):
    used=locale if locale in MESSAGES else 'en'
    facts=[]
    keys={'detect_stock_shortage':('shortage',),'check_stock_availability':('available','requested'),'optimize_procurement':('demand','available_allocated','shortage','unmet','procurement_cost_paise','estimated_ready_days','solver_status'),'validate_budget':('within_budget','demand_fulfilled','procurement_cost_paise','budget_available_paise')}
    for e in events:
        if e['tool'] in keys:
            facts.append({'tool':e['tool'],'trace_id':e['trace_id'],'values':{k:e['result'][k] for k in keys[e['tool']] if k in e['result']}})
    return {'language':used,'requested_language':locale,'fallback':used!=locale,'text':MESSAGES[used].format(steps=len(events),docs=len(documents)),'facts':facts,'document_citations':[{'document_id':d['document_id'],'sequence':d['sequence'],'title':d['title']} for d in documents],'mode':'deterministic_evidence_summary','recommendations':recommendations(events,locale),'recommendation_language':locale if locale in RECOMMENDATION_MESSAGES else 'en','translation_review':'draft_native_speaker_review_pending' if used!='en' else 'source'}
