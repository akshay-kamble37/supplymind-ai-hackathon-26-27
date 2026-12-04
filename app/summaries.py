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
    return {'language':used,'requested_language':locale,'fallback':used!=locale,'text':MESSAGES[used].format(steps=len(events),docs=len(documents)),'facts':facts,'document_citations':[{'document_id':d['document_id'],'sequence':d['sequence'],'title':d['title']} for d in documents],'mode':'deterministic_evidence_summary','recommendations':recommendations(events,used),'recommendation_language':used if used in RECOMMENDATION_MESSAGES else 'en','translation_review':'draft_native_speaker_review_pending' if used!='en' else 'source'}
