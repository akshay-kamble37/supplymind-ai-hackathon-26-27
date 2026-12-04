"""Read-only model-selected tools, LangGraph and isolated digital scenarios."""
import os,json,urllib.request,re,copy,time
from typing import TypedDict, Literal
from fastapi import Depends
from pydantic import Field
from .db import *
from .main import app,P,db,org_context,owned,output,audit,error,tool_snapshot,snapshot,Schema,MODELS,fingerprint,guard,lock_org,PLAN,PlanInput,plan
from .tools import REGISTRY,metadata,run_read_tool
from .optimizer import optimize
LOCALES=set('en hi mr gu bn ta te kn ml pa ur as or sa kok mni brx doi ks mai ne sat sd'.split())
GROUPS=['Inventory','Procurement','Logistics','Disruption','Optimization','Simulation','Finance','Governance']
TEMPLATES={"recovery":["detect_stock_shortage","analyze_root_cause","check_supplier_capacity","optimize_procurement","validate_budget","validate_business_policy"],"inventory":["get_inventory","check_stock_availability","detect_stock_shortage","optimize_inventory_allocation"],"procurement":["search_suppliers","compare_supplier_quotes","check_supplier_capacity","optimize_procurement","calculate_procurement_cost","validate_budget"],"logistics":["get_shipment_status","compare_transport_options","calculate_delivery_eta","calculate_transportation_cost"],"resilience":["detect_disruption","get_affected_orders","simulate_supplier_failure","simulate_demand_surge","rank_recovery_plans","validate_constraints"],"governance":["validate_business_policy","validate_budget","validate_constraints","get_shipment_status"],"simulation":["compare_simulation_results","calculate_performance_metrics","simulate_supplier_failure","simulate_demand_surge"]}
class CopilotInput(Schema):
 order_id:str
 message:str=Field(min_length=1,max_length=1200)
 locale:str='en'
 workflow:Literal['recovery','inventory','procurement','logistics','resilience','governance','simulation','auto']='recovery'
class SimulationInput(Schema):
 order_id:str
 quantity:int|None=Field(default=None,gt=0,le=10**7)
 deadline_days:int|None=Field(default=None,gt=0,le=3650)
 supplier_delay_days:int=Field(default=0,ge=0,le=365)
 disabled_offer_id:str|None=None
 disabled_warehouse_id:str|None=None
 transport_delay_days:int=Field(default=0,ge=0,le=365)
 budget_paise:int|None=Field(default=None,ge=0,le=10**14)
def select_workflow(message):
    # Transparent keyword routing, not an LLM. Explicit choices remain available.
    terms={'inventory':('stock','inventory','warehouse','भंडार','साठा','स्टॉक'),'procurement':('supplier','purchase','quote','खरीद','पुरवठादार'),'logistics':('shipment','delivery','transport','वाहतूक','परिवहन'),'resilience':('risk','failure','disruption','जोखिम','धोका'),'governance':('approval','budget','policy','मंजूरी','मान्यता'),'simulation':('simulate','scenario','what if','परिदृश्य','अनुकरण')}
    text=message.casefold()
    scores={k:sum(term in text for term in words) for k,words in terms.items()}
    best=max(scores,key=scores.get)
    return best if scores[best] else 'recovery'
class State(TypedDict):
 pending:list[str]
 events:list[dict]
 group:str
def run_graph(selected,snap):
 from langgraph.graph import StateGraph,START,END
 def supervisor(state): return {'group':REGISTRY[state['pending'][0]][0] if state['pending'] else 'done'}
 def worker(group):
  def execute(state):
   name=state['pending'][0]
   if REGISTRY[name][0]!=group: raise RuntimeError('Routing mismatch')
   start=time.monotonic();result=run_read_tool(name,snap)
   return {'pending':state['pending'][1:],'events':state['events']+[{'trace_id':uid(),'agent':group,'tool':name,'duration_ms':round((time.monotonic()-start)*1000,3),'result':result}]}
  return execute
 graph=StateGraph(State);graph.add_node('supervisor',supervisor)
 for group in GROUPS:
  graph.add_node(group,worker(group));graph.add_edge(group,'supervisor')
 graph.add_edge(START,'supervisor')
 graph.add_conditional_edges('supervisor',lambda state:state['group'],{**{g:g for g in GROUPS},'done':END})
 return graph.compile().invoke({'pending':selected,'events':[],'group':''},config={'recursion_limit':24})['events']
@app.post(P+'/copilot')
def copilot(data:CopilotInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 if data.locale not in LOCALES: error(422,'Unsupported locale')
 oid=ctx[1].org_id;lock_org(s,oid);owned(s,Order,data.order_id,oid);snap=tool_snapshot(s,oid,data.order_id)
 # Structured workflow selection uses no external provider, and never grants permissions.
 workflow=select_workflow(data.message) if data.workflow=='auto' else data.workflow
 selected=TEMPLATES[workflow]
 selection_mode='keyword_router' if data.workflow=='auto' else 'explicit_template'
 if data.workflow=='auto' and os.getenv('ENABLE_LOCAL_MODEL','false').lower()=='true':
  from .local_model import choose_tools
  try:
   selected=choose_tools(data.message,[{'name':x['name'],'description':x['description']} for x in metadata()]);selection_mode='local_model'
  except RuntimeError: selection_mode='keyword_fallback'
 run=AgentRun(org_id=oid,order_id=data.order_id,user_id=ctx[0].id,request=data.message,locale=data.locale,status='FAILED',result={})
 try:
  events=run_graph(selected,snap)
  from .knowledge import search,SearchInput
  evidence=search(SearchInput(query=data.message,semantic=False),ctx,s)
  run.status='COMPLETED'
  run.result={'events':events,'mode':'deterministic_langgraph','workflow':workflow,'selection_mode':selection_mode,'selected_tools':selected,'knowledge_evidence':evidence['results'],'snapshot_fingerprint':fingerprint(snapshot(s,oid,data.order_id)),'external_commitments':False,'locale_requested':data.locale,'localized_summary_available':False,'summary':{'status':'COMPLETED','tools_completed':len(events),'workflow':workflow,'evidence_count':len(evidence['results'])},'request_interpretation':selection_mode}
 except Exception as exc:
  # Never return internal exception text or sensitive data.
  run.result={'error':'Workflow could not complete. No operational action executed.','error_type':type(exc).__name__,'external_commitments':False}
 s.add(run);s.flush();audit(s,ctx,'agent.run',{'run_id':run.id,'status':run.status});return output(run)
def simulate_events(snap):
 import simpy
 plan=optimize(snap);env=simpy.Environment();events=[]
 def arrive(day,q,source):
  yield env.timeout(day);events.append({'day':env.now,'quantity':q,'source':source})
 env.process(arrive(0,plan['available_allocated'],'recorded stock'))
 for p in plan['purchases']: env.process(arrive(p['lead_days'],p['quantity'],p['supplier']))
 env.run()
 demand=snap['order']['quantity'];on_time=sum(e['quantity'] for e in events if e['day']<=snap['order']['deadline_days']) if plan['solver_status']=='OPTIMAL' else 0
 return {'events':events,'fulfilled_by_deadline':on_time,'unfulfilled_by_deadline':demand-on_time,'procurement_cost_paise':plan['procurement_cost_paise'],'solver_status':plan['solver_status'],'assumptions':plan['assumptions'],'simulated':True}
@app.post(P+'/digital-simulations',status_code=201)
def simulation(data:SimulationInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 oid=ctx[1].org_id;snap=snapshot(s,oid,data.order_id);alt=copy.deepcopy(snap)
 if data.quantity is not None: alt['order']['quantity']=data.quantity
 if data.deadline_days is not None: alt['order']['deadline_days']=data.deadline_days
 if data.budget_paise is not None: alt['budget_paise']=data.budget_paise
 if data.disabled_offer_id and not any(o['id']==data.disabled_offer_id for o in alt['offers']): error(404,'Offer not found')
 if data.disabled_warehouse_id:
  owned(s,Warehouse,data.disabled_warehouse_id,oid)
  alt['stock']=[x for x in alt['stock'] if x['warehouse_id']!=data.disabled_warehouse_id]
 for offer in alt['offers']:
  if offer['id']==data.disabled_offer_id: offer['active']=False
  offer['lead_days']+=data.supplier_delay_days+data.transport_delay_days
 try: result={'baseline':simulate_events(snap),'scenario':simulate_events(alt)}
 except ImportError: error(503,'Simulation engine unavailable')
 row=SimulationRecord(org_id=oid,order_id=data.order_id,scenario=data.model_dump(),result=result);s.add(row);s.flush();audit(s,ctx,'simulation.created',{'id':row.id});return output(row)
@app.get(P+'/digital-twin/{order_id}')
def twin(order_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 import networkx as nx
 oid=ctx[1].org_id;snap=snapshot(s,oid,order_id);graph=nx.DiGraph()
 graph.add_node(order_id,kind='order',label='Customer order',quantity=snap['order']['quantity'])
 for stock in snap['stock']:
  w=owned(s,Warehouse,stock['warehouse_id'],oid);graph.add_node(w.id,kind='warehouse',label=w.name,available=stock['quantity']-stock['reserved']);graph.add_edge(w.id,order_id,kind='fulfillment')
 for offer in snap['offers']:
  graph.add_node(offer['supplier_id'],kind='supplier',label=offer['supplier'],capacity=offer['capacity'],active=offer['active'])
  for stock in snap['stock']: graph.add_edge(offer['supplier_id'],stock['warehouse_id'],kind='potential supply')
 return {'nodes':[{'id':i,**a} for i,a in graph.nodes(data=True)],'edges':[{'source':a,'target':b,**d} for a,b,d in graph.edges(data=True)],'scope':'recorded order and potential supply relationships'}
MODELS.update({'agent_runs':AgentRun})

@app.get(P+'/workflow-templates')
def workflow_templates(ctx=Depends(org_context,scope="function")):
 return {'mode':'deterministic_langgraph','templates':[{'name':name,'tools':tools} for name,tools in TEMPLATES.items()]}
@app.post(P+'/agent-runs/{run_id}/request-approval')
def request_approval(run_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
 if not org.demo: error(403,'Demonstration organizations only')
 run=owned(s,AgentRun,run_id,oid)
 if run.status!='COMPLETED' or run.result.get('workflow')!='recovery' or not set(TEMPLATES['recovery']).issubset(run.result.get('selected_tools',[])): error(409,'Completed recovery workflow required')
 if run.user_id!=ctx[0].id: error(403,'Only the workflow creator can request approval')
 if run.result.get('plan_id'):
  return output(owned(s,Plan,run.result['plan_id'],oid))
 if run.result.get('snapshot_fingerprint')!=fingerprint(snapshot(s,oid,run.order_id)): error(409,'Workflow snapshot changed; rerun analysis')
 proposal=plan(PlanInput(order_id=run.order_id),ctx,s)
 run.result={**run.result,'plan_id':proposal['id'],'approval_status':proposal['status'],'execution_phase':proposal['status']}
 audit(s,ctx,'agent.approval_requested',{'run_id':run.id,'plan_id':proposal['id']})
 return proposal
