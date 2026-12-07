"""Authenticated recipient-specific notification routes."""
from fastapi import Depends, Query
from pydantic import Field
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,error,audit,output,Schema
from .notification_service import deliver


# Render only system-generated text; retain original persisted content and manual messages.
NOTIFICATION_LABELS={
 'hi':('अनुमोदन आवश्यक','एक आंतरिक अनुरोध आपके निर्णय की प्रतीक्षा में है।','कार्यप्रवाह की स्थिति बदली','नई स्थिति: {status}।'),
 'mr':('मंजुरी आवश्यक','एक अंतर्गत विनंती आपल्या निर्णयाच्या प्रतीक्षेत आहे.','कार्यप्रवाहाची स्थिती बदलली','नवीन स्थिती: {status}.'),
 'bn':('অনুমোদন প্রয়োজন','একটি অভ্যন্তরীণ অনুরোধ আপনার সিদ্ধান্তের অপেক্ষায় আছে।','কর্মপ্রবাহের অবস্থা পরিবর্তিত হয়েছে','নতুন অবস্থা: {status}।'),
 'gu':('મંજૂરી જરૂરી','એક આંતરિક વિનંતી તમારા નિર્ણયની રાહ જોઈ રહી છે.','કાર્યપ્રવાહની સ્થિતિ બદલાઈ','નવી સ્થિતિ: {status}.'),
 'ta':('ஒப்புதல் தேவை','ஒரு உள் கோரிக்கை உங்கள் முடிவுக்காக காத்திருக்கிறது.','பணிப்பாய்வு நிலை மாறியுள்ளது','புதிய நிலை: {status}.'),
 'te':('ఆమోదం అవసరం','ఒక అంతర్గత అభ్యర్థన మీ నిర్ణయం కోసం వేచి ఉంది.','కార్యప్రవాహ స్థితి మారింది','కొత్త స్థితి: {status}.'),
 'kn':('ಅನುಮೋದನೆ ಅಗತ್ಯ','ಒಂದು ಆಂತರಿಕ ವಿನಂತಿ ನಿಮ್ಮ ನಿರ್ಧಾರಕ್ಕಾಗಿ ಕಾಯುತ್ತಿದೆ.','ಕಾರ್ಯಪ್ರವಾಹದ ಸ್ಥಿತಿ ಬದಲಾಗಿದೆ','ಹೊಸ ಸ್ಥಿತಿ: {status}.'),
 'ml':('അംഗീകാരം ആവശ്യമാണ്','ഒരു ആഭ്യന്തര അഭ്യർത്ഥന നിങ്ങളുടെ തീരുമാനത്തിനായി കാത്തിരിക്കുന്നു.','പ്രവർത്തനത്തിന്റെ നില മാറി','പുതിയ നില: {status}.'),
 'pa':('ਮਨਜ਼ੂਰੀ ਲੋੜੀਂਦੀ ਹੈ','ਇੱਕ ਅੰਦਰੂਨੀ ਬੇਨਤੀ ਤੁਹਾਡੇ ਫ਼ੈਸਲੇ ਦੀ ਉਡੀਕ ਕਰ ਰਹੀ ਹੈ।','ਕਾਰਜ ਦੀ ਸਥਿਤੀ ਬਦਲੀ','ਨਵੀਂ ਸਥਿਤੀ: {status}।'),
 'ur':('منظوری درکار ہے','ایک داخلی درخواست آپ کے فیصلے کی منتظر ہے۔','عمل کی حالت تبدیل ہوئی','نئی حالت: {status}۔'),
}
NOTIFICATION_LABELS.update({
  "as": [
    "অনুমোদন প্ৰয়োজন",
    "এটা আভ্যন্তৰীণ অনুৰোধ আপোনাৰ সিদ্ধান্তৰ অপেক্ষাত আছে।",
    "কাৰ্যপ্ৰবাহৰ স্থিতি সলনি হৈছে",
    "নতুন স্থিতি: {status}।"
  ],
  "or": [
    "ଅନୁମୋଦନ ଆବଶ୍ୟକ",
    "ଏକ ଆଭ୍ୟନ୍ତରୀଣ ଅନୁରୋଧ ଆପଣଙ୍କ ନିଷ୍ପତ୍ତି ପାଇଁ ଅପେକ୍ଷା କରୁଛି।",
    "କାର୍ଯ୍ୟପ୍ରବାହର ସ୍ଥିତି ବଦଳିଛି",
    "ନୂତନ ସ୍ଥିତି: {status}।"
  ],
  "ne": [
    "अनुमोदन आवश्यक",
    "एउटा आन्तरिक अनुरोध तपाईंको निर्णयको प्रतीक्षामा छ।",
    "कार्यप्रवाहको स्थिति बदलियो",
    "नयाँ स्थिति: {status}।"
  ],
  "mai": [
    "अनुमोदन आवश्यक",
    "एकटा आन्तरिक अनुरोध अहाँक निर्णयक प्रतीक्षामे अछि।",
    "कार्यप्रवाहक स्थिति बदलल",
    "नव स्थिति: {status}।"
  ],
  "doi": [
    "मंजूरी जरूरी ऐ",
    "इक अंदरूनी अनुरोध तुंदे फैसले दी उडीक करदा ऐ।",
    "कार्यप्रवाह दी स्थिति बदली गेई",
    "नमीं स्थिति: {status}।"
  ],
  "kok": [
    "मान्यताय जाय",
    "एक अंतर्गत विनंती तुमच्या निर्णयाची वाट पळयता.",
    "कामाची स्थिती बदलली",
    "नवी स्थिती: {status}."
  ],
  "sa": [
    "अनुमोदनम् आवश्यकम्",
    "आन्तरिकम् अनुरोधं प्रति भवतः निर्णयः अपेक्षितः।",
    "कार्यप्रवाहस्य स्थितिः परिवर्तिता",
    "नूतना स्थितिः: {status}।"
  ],
  "sd": [
    "منظوري ضروري آهي",
    "هڪ اندروني درخواست توهان جي فيصلي جي انتظار ۾ آهي.",
    "ڪم جي حالت تبديل ٿي",
    "نئين حالت: {status}."
  ]
})

def localized_notification(n,locale):
    record=output(n)
    labels=NOTIFICATION_LABELS.get(locale)
    record['requested_language']=locale
    record['display_language']='en' if n.kind in ('APPROVAL_REQUEST','STATUS_CHANGE') else None
    if not labels or n.kind not in ('APPROVAL_REQUEST','STATUS_CHANGE'):
        return record
    record['display_language']=locale
    record['original_title']=n.title
    record['original_message']=n.message
    if n.kind=='APPROVAL_REQUEST':
        record['title'],record['message']=labels[:2]
    else:
        status=n.request_key.rsplit(':',1)[-1]
        record['title']=labels[2]
        record['message']=labels[3].format(status=status)
    return record

class NotificationInput(Schema):
    recipient_id:str=Field(min_length=1,max_length=36)
    title:str=Field(min_length=1,max_length=160)
    message:str=Field(min_length=1,max_length=1000)
    request_key:str=Field(min_length=8,max_length=80)
@app.get(P+'/notifications')
def notifications(locale:str=Query('en',max_length=8),limit:int=Query(200,ge=1,le=200),offset:int=Query(0,ge=0,le=100000),ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id
    records=s.scalars(select(Notification).where(Notification.org_id==oid,Notification.recipient_id==ctx[0].id).order_by(Notification.created_at.desc(),Notification.id).offset(offset).limit(limit)).all()
    return [localized_notification(n,locale) for n in records]
@app.get(P+'/team-members')
def members(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'})
    records=s.execute(select(Membership,User.name).join(User,User.id==Membership.user_id).where(Membership.org_id==ctx[1].org_id)).all()
    return [{'user_id':m.user_id,'name':name,'role':m.role} for m,name in records]
@app.post(P+'/notifications',status_code=201)
def send(data:NotificationInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'});oid=ctx[1].org_id;lock_org(s,oid)
    n=deliver(s,oid,data.recipient_id,ctx[0].id,'manual:'+data.request_key,'MESSAGE',data.title,data.message)
    if not n: error(404,'Recipient not found')
    if n.sender_id!=ctx[0].id or n.title!=data.title or n.message!=data.message: error(409,'Request key already used')
    audit(s,ctx,'notification.delivered',{'id':n.id,'channel':'in_app'})
    return {'notification':output(n),'channel':'in_app','external_delivery':False}
@app.post(P+'/notifications/{notification_id}/read')
def mark_read(notification_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    n=s.scalar(select(Notification).where(Notification.id==notification_id,Notification.org_id==ctx[1].org_id,Notification.recipient_id==ctx[0].id).with_for_update())
    if not n: error(404,'Notification not found')
    if n.read_at is None: n.read_at=now()
    return output(n)
