"""Bound JSON requests before authentication, decoding or upload processing."""
from starlette.responses import JSONResponse
class RequestBounds:
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        path=scope.get('path','')
        if scope['type']!='http' or not (path.startswith('/api/') or path.startswith('/mcp/')) or scope.get('method') in ('GET','HEAD','OPTIONS'):
            return await self.app(scope,receive,send)
        limit=10*1024*1024 if path.endswith('/intelligence/documents/pdf') else 8*1024*1024 if '/intelligence/spreadsheet/' in path else 1024*1024 if path.endswith('/intelligence/sales-observations') else 2_900_000 if path.endswith('/knowledge/pdf') else 16_384 if path.startswith('/api/v1/auth/') else 131_072
        async def reject(status,message):
            response=JSONResponse({'detail':message},status_code=status,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
            await response(scope,receive,send)
        lengths=[v for k,v in scope.get('headers',[]) if k.lower()==b'content-length']
        if lengths:
            try:
                if len(lengths)!=1 or int(lengths[0])<0:raise ValueError()
                if int(lengths[0])>limit:return await reject(413,'Request exceeds supported size')
            except ValueError:return await reject(400,'Invalid request length')
        chunks=[];size=0
        while True:
            message=await receive()
            if message['type']=='http.disconnect':return
            chunk=message.get('body',b'');size+=len(chunk)
            if size>limit:return await reject(413,'Request exceeds supported size')
            chunks.append(chunk)
            if not message.get('more_body',False):break
        body=b''.join(chunks);sent=False
        async def replay():
            nonlocal sent
            if not sent:
                sent=True;return {'type':'http.request','body':body,'more_body':False}
            return await receive()
        return await self.app(scope,replay,send)
