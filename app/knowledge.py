"""Tenant-scoped knowledge ingestion and retrieval. Documents remain untrusted data."""
import os,json,hashlib,re,urllib.request,math
from fastapi import Depends
from pydantic import Field
from sqlalchemy import select,text
from .db import *
from .main import app,P,db,org_context,guard,lock_org,audit,output,error,Schema,MODELS
class DocumentInput(Schema):
    title:str=Field(min_length=1,max_length=200)
    content:str=Field(min_length=1,max_length=12000)
    embed:bool=False
class SearchInput(Schema):
    query:str=Field(min_length=1,max_length=1200)
    semantic:bool=False
def embed(text_value):
    model=os.getenv('EMBEDDING_MODEL','')
    key=os.getenv('GEMINI_API_KEY')
    if os.getenv('ENABLE_LIVE_AI','false').lower()!='true' or not key or not re.fullmatch(r'[A-Za-z0-9._-]+',model):
        error(503,'Embedding provider not configured')
    req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/'+model+':embedContent',data=json.dumps({'model':'models/'+model,'content':{'parts':[{'text':text_value}]},'outputDimensionality':768}).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key},method='POST')
    try:
        with urllib.request.urlopen(req,timeout=12) as response: values=json.loads(response.read(262144))['embedding']['values']
        if len(values)!=768 or any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in values): raise ValueError('Invalid embedding')
        return model,values
    except (OSError,ValueError,TypeError,KeyError): error(503,'Embedding provider unavailable')
@app.post(P+'/knowledge',status_code=201)
def ingest(data:DocumentInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'});oid=ctx[1].org_id;lock_org(s,oid)
    source=data.content.strip()
    if not source: error(422,'Document is empty')
    digest=hashlib.sha256(source.encode()).hexdigest()
    existing=s.scalar(select(KnowledgeDocument).where(KnowledgeDocument.org_id==oid,KnowledgeDocument.content_hash==digest))
    if existing: return output(existing)
    chunks=[source[i:i+1600] for i in range(0,len(source),1400)]
    if data.embed and len(chunks)>4: error(422,'Embedding batch limited to four chunks; split the text or use lexical indexing')
    document=KnowledgeDocument(org_id=oid,title=data.title,content_hash=digest,created_by=ctx[0].id)
    s.add(document);s.flush()
    for i,chunk in enumerate(chunks):
        model,vector=embed(chunk) if data.embed else (None,None)
        s.add(KnowledgeChunk(org_id=oid,document_id=document.id,sequence=i,content=chunk,embedding=vector,embedding_model=model))
    audit(s,ctx,'knowledge.ingested',{'id':document.id,'chunks':len(chunks),'embedded':data.embed})
    return output(document)
@app.post(P+'/knowledge/search')
def search(data:SearchInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id
    if data.semantic:
        if engine.dialect.name!='postgresql': error(503,'Semantic retrieval requires PostgreSQL')
        model,vector=embed(data.query)
        rows=s.execute(text("""SELECT c.id,c.document_id,c.sequence,c.content,d.title,
        CAST(CAST(c.embedding AS text) AS vector) <=> CAST(:vector AS vector) AS distance
        FROM knowledge_chunks c JOIN knowledge_documents d ON d.id=c.document_id AND d.org_id=c.org_id
        WHERE c.org_id=:oid AND c.embedding_model=:model AND c.embedding IS NOT NULL
        ORDER BY distance LIMIT 8"""),{'vector':json.dumps(vector),'oid':oid,'model':model}).mappings().all()
        return {'mode':'semantic_pgvector','results':[dict(x) for x in rows],'untrusted_evidence':True}
    terms=set(re.findall(r'\w+',data.query.casefold()))
    if not terms: return {'mode':'lexical','results':[],'untrusted_evidence':True}
    records=s.execute(select(KnowledgeChunk,KnowledgeDocument.title).join(KnowledgeDocument,KnowledgeDocument.id==KnowledgeChunk.document_id).where(KnowledgeChunk.org_id==oid,KnowledgeDocument.org_id==oid).order_by(KnowledgeChunk.id).limit(2000)).all()
    scored=[]
    for c,title in records:
        score=len(terms & set(re.findall(r'\w+',c.content.casefold())))
        if score: scored.append({'id':c.id,'document_id':c.document_id,'sequence':c.sequence,'content':c.content,'title':title,'score':score})
    scored.sort(key=lambda x:(-x['score'],x['id']))
    return {'mode':'lexical','results':scored[:8],'untrusted_evidence':True}
MODELS.update({'knowledge_documents':KnowledgeDocument})
