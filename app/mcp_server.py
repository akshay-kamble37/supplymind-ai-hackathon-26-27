"""Local read-only MCP bridge. Run explicitly with a scoped credential.

The bridge sends requests only to the configured SupplyMind server. It never
exposes action tools and never accepts identity or organization from the model.
"""
import os,json,urllib.request,urllib.parse
from mcp.server.fastmcp import FastMCP

server=FastMCP('SupplyMind read-only')
BASE=os.environ.get('SUPPLYMIND_MCP_BASE','http://127.0.0.1:8000').rstrip('/')
ORG=os.environ.get('SUPPLYMIND_MCP_ORG','')
TOKEN=os.environ.get('SUPPLYMIND_MCP_TOKEN','')
parsed=urllib.parse.urlsplit(BASE)
if parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path:
    raise RuntimeError('Configure a valid SupplyMind base URL')
if parsed.scheme=='http' and parsed.hostname not in ('localhost','127.0.0.1'):
    raise RuntimeError('HTTPS required for remote MCP targets')
if not ORG or not TOKEN: raise RuntimeError('Configure a short-lived MCP credential and organization')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
opener=urllib.request.build_opener(NoRedirect())
def call(path,data=None):
    url=BASE+'/api/v1/organizations/'+urllib.parse.quote(ORG,safe='')+path
    req=urllib.request.Request(url,data=json.dumps(data).encode() if data is not None else None,headers={'Authorization':'Bearer '+TOKEN,'Content-Type':'application/json','X-SupplyMind-Request':'1'},method='POST' if data is not None else 'GET')
    try:
        with opener.open(req,timeout=20) as response: return json.loads(response.read(1048576))
    except (OSError,ValueError): raise RuntimeError('SupplyMind request failed or session expired') from None

@server.tool()
def list_business_tools()->list:
    """List read-only business tools available through the authenticated application."""
    return call('/mcp/tools')

@server.tool()
def analyze_order(tool_name:str,order_id:str)->dict:
    """Execute a registered read-only tool for an order in the configured organization."""
    permitted={t['name'] for t in list_business_tools() if t['read_only']}
    if tool_name not in permitted: raise ValueError('Tool not authorized')
    return call('/mcp/analyze',{'name':tool_name,'arguments':{'order_id':order_id}})

@server.tool()
def search_knowledge(query:str)->dict:
    """Retrieve recorded organization knowledge using local lexical search."""
    return call('/mcp/knowledge',{'query':query,'semantic':False})

@server.resource('supplymind://tool-registry')
def registry_resource()->str:
    return json.dumps(list_business_tools(),ensure_ascii=False)

if __name__=='__main__': server.run(transport='stdio')
