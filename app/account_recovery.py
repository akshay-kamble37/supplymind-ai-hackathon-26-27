"""Optional SMTP account recovery. Tokens are never returned by the API."""
import os,secrets,smtplib,ssl,logging,json,urllib.request
from email.message import EmailMessage
from fastapi import Depends
from pydantic import Field
from sqlalchemy import select,delete,update
from .db import AccountToken,LoginSession,User,McpCredential,now
from .main import app,db,user,email,digest,error,Schema,PH,TokenInput
log=logging.getLogger(__name__)
class EmailInput(Schema):
    email:str=Field(max_length=254)
class ResetInput(TokenInput):
    password:str=Field(min_length=12,max_length=128)
def configured():
    if os.getenv('ENABLE_ACCOUNT_EMAIL','false').lower()!='true':return False
    provider=os.getenv('ACCOUNT_EMAIL_PROVIDER','smtp')
    if provider=='resend':return all(os.getenv(x) for x in ('RESEND_API_KEY','SMTP_FROM'))
    return provider=='smtp' and all(os.getenv(x) for x in ('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','SMTP_FROM'))

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def send_https(message):
    payload={'from':str(message['From']),'to':[str(message['To'])],'subject':str(message['Subject']),'text':message.get_content()}
    req=urllib.request.Request('https://api.resend.com/emails',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+os.environ['RESEND_API_KEY'],'Content-Type':'application/json','User-Agent':'SupplyMind/0.3.1'},method='POST')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(req,timeout=8) as response:
        if not 200<=response.status<300:raise OSError('Email provider rejected request')
def send_secure(message):
    if os.getenv('ACCOUNT_EMAIL_PROVIDER','smtp')=='resend':return send_https(message)
    mode=os.getenv('SMTP_SECURITY','implicit_tls')
    context=ssl.create_default_context()
    host=os.environ['SMTP_HOST']
    port=int(os.getenv('SMTP_PORT','465'))
    if not 1<=port<=65535:raise ValueError('Invalid email port')
    if mode=='implicit_tls':
        connection=smtplib.SMTP_SSL(host,port,timeout=8,context=context)
    elif mode=='starttls':
        connection=smtplib.SMTP(host,port,timeout=8)
    else:raise ValueError('Unsupported email security mode')
    with connection as client:
        if mode=='starttls':
            client.ehlo()
            client.starttls(context=context)
            client.ehlo()
        client.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
        refused=client.send_message(message)
        if refused:raise smtplib.SMTPRecipientsRefused(refused)

def issue(s,u,purpose):
    token=secrets.token_urlsafe(32)
    # Lock account to serialize requests and token consumption.
    u=s.scalar(select(User).where(User.id==u.id).with_for_update())
    s.execute(update(AccountToken).where(AccountToken.user_id==u.id,AccountToken.purpose==purpose,AccountToken.used_at.is_(None)).values(used_at=now()))
    s.add(AccountToken(token_hash=digest(token),user_id=u.id,purpose=purpose,expires=now()+900))
    s.flush()
    message=EmailMessage()
    message['From']=os.environ['SMTP_FROM']
    message['To']=u.email
    message['Subject']='SupplyMind account verification' if purpose=='VERIFY_EMAIL' else 'SupplyMind password reset'
    message.set_content('Your requested SupplyMind account code is:\n\n'+token+'\n\nEnter this code in the account form. It expires in 15 minutes. If you did not request this, ignore this message. Never share the code.')
    try:
        send_secure(message)
    except (OSError,ValueError,smtplib.SMTPException):
        log.warning('Account email delivery failed')
        # Invalidate this token on delivery failure, do not expose the address or secret.
        s.execute(update(AccountToken).where(AccountToken.token_hash==digest(token)).values(used_at=now()))
def consume(s,token,purpose):
    candidate=s.get(AccountToken,digest(token))
    if not candidate or candidate.purpose!=purpose: error(400,'Invalid or expired code')
    u=s.scalar(select(User).where(User.id==candidate.user_id).with_for_update())
    row=s.scalar(select(AccountToken).where(AccountToken.token_hash==digest(token)).with_for_update().execution_options(populate_existing=True))
    if not row or row.used_at is not None or row.expires<=now() or row.purpose!=purpose: error(400,'Invalid or expired code')
    row.used_at=now();return u
@app.post('/api/v1/auth/request-verification')
def request_verification(u=Depends(user,scope="function"),s=Depends(db,scope="function")):
    if not configured(): error(503,'Account email delivery is not configured')
    if u.email_verified_at is None: issue(s,u,'VERIFY_EMAIL')
    return {'status':'request_processed'}
@app.post('/api/v1/auth/verify-email')
def verify_email(data:TokenInput,u=Depends(user,scope="function"),s=Depends(db,scope="function")):
    owner=consume(s,data.token,'VERIFY_EMAIL')
    if owner.id!=u.id: error(400,'Invalid or expired code')
    owner.email_verified_at=now();return {'status':'email_verified'}
@app.post('/api/v1/auth/request-password-reset')
def request_reset(data:EmailInput,s=Depends(db,scope="function")):
    if not configured(): error(503,'Account email delivery is not configured')
    u=s.scalar(select(User).where(User.email==email(data.email)))
    if u: issue(s,u,'RESET_PASSWORD')
    return {'status':'request_processed','message':'If an eligible account exists, a code was requested.'}
@app.post('/api/v1/auth/reset-password')
def reset(data:ResetInput,s=Depends(db,scope="function")):
    u=consume(s,data.token,'RESET_PASSWORD')
    u.password_hash=PH.hash(data.password)
    s.execute(delete(LoginSession).where(LoginSession.user_id==u.id))
    s.execute(update(McpCredential).where(McpCredential.user_id==u.id,McpCredential.revoked_at.is_(None)).values(revoked_at=now()))
    s.execute(update(AccountToken).where(AccountToken.user_id==u.id,AccountToken.used_at.is_(None)).values(used_at=now()))
    return {'status':'password_reset','message':'Sign in using your new password.'}
