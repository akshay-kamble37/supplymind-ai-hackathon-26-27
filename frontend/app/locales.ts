export const locales=[['en','English'],['hi','हिन्दी'],['mr','मराठी'],['as','অসমীয়া'],['bn','বাংলা'],['brx','बड़ो'],['doi','डोगरी'],['gu','ગુજરાતી'],['kn','ಕನ್ನಡ'],['ks','کٲشُر'],['kok','कोंकणी'],['mai','मैथिली'],['ml','മലയാളം'],['mni','মৈতৈলোন্'],['ne','नेपाली'],['or','ଓଡ଼ିଆ'],['pa','ਪੰਜਾਬੀ'],['sa','संस्कृतम्'],['sat','ᱥᱟᱱᱛᱟᱲᱤ'],['sd','سنڌي'],['ta','தமிழ்'],['te','తెలుగు'],['ur','اردو']] as const;
export const messages:Record<string,Record<string,string>>={
 en:{dashboard:'Control tower',signin:'Sign in',register:'Register',email:'Email',password:'Password',logout:'Sign out',workspace:'Workspace',organization:'Organization',refresh:'Refresh',loading:'Loading…'},
 hi:{dashboard:'नियंत्रण केंद्र',signin:'साइन इन करें',register:'पंजीकरण',email:'ईमेल',password:'पासवर्ड',logout:'साइन आउट करें',workspace:'कार्यक्षेत्र',organization:'संगठन',refresh:'ताज़ा करें',loading:'लोड हो रहा है…'},
 mr:{dashboard:'नियंत्रण केंद्र',signin:'प्रवेश करा',register:'नोंदणी',email:'ईमेल',password:'पासवर्ड',logout:'बाहेर पडा',workspace:'कार्यक्षेत्र',organization:'संस्था',refresh:'पुन्हा लोड करा',loading:'लोड होत आहे…'}
};
export const t=(locale:string,key:string)=>messages[locale]?.[key]??messages.en[key]??key;
export const translated=(locale:string)=>locale in messages;
