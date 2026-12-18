"""Read-only model-selected tools, LangGraph and isolated digital scenarios."""
import os,json,urllib.request,re,copy,time
from .local_model import enabled as model_enabled, embedding_model
from typing import TypedDict, Literal
from fastapi import Depends
from sqlalchemy import select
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
def evidence_followups(events,selected,limit=3):
    """Bounded read-only delegation from observed tool results, without inference credentials."""
    chosen=set(selected); decisions=[]
    def add(name,event,reason):
        if name not in chosen and len(decisions)<limit:
            chosen.add(name);decisions.append({'tool':name,'source_trace_id':event['trace_id'],'reason':reason})
    for event in events:
        value=event['result'];tool=event['tool']
        if tool=='detect_stock_shortage' and value['shortage']>0:
            add('calculate_disruption_impact',event,'Recorded shortage requires cost exposure analysis')
            add('evaluate_supplier_risk',event,'Recorded shortage requires supplier risk evidence')
        if tool=='check_supplier_capacity' and value['excluded_offers']:
            add('evaluate_supplier_risk',event,'Excluded offers require supplier evidence')
        if tool in ('optimize_procurement','validate_constraints') and value['solver_status']!='OPTIMAL':
            add('calculate_disruption_impact',event,'Unresolved procurement candidate requires impact analysis')
        if tool=='compare_transport_options' and not value['options']:
            add('calculate_disruption_impact',event,'No capacity-qualified carrier; review order exposure')
    return decisions

class State(TypedDict):
 pending:list[str]
 events:list[dict]
 group:str
def build_graph(snap):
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
 return graph

def run_graph(selected,snap):
 return build_graph(snap).compile().invoke({'pending':selected,'events':[],'group':''},config={'recursion_limit':24})['events']

def resume_graph(selected,snap,thread_id,saved=None,previous=None):
 from .graph_checkpoint import JobSaver
 saver=JobSaver(thread_id,saved)
 graph=build_graph(snap).compile(checkpointer=saver,interrupt_after=GROUPS)
 config={**saver.config(),'recursion_limit':24}
 previous=previous or []
 initial=None if saved else {'pending':selected[len(previous):],'events':previous,'group':''}
 state=graph.invoke(initial,config=config)
 if len(state['events'])!=len(previous)+1:raise RuntimeError('Expected exactly one read-only tool step')
 if not state['pending']:
  state=graph.invoke(None,config=config)
  if graph.get_state(config).next:raise RuntimeError('Graph did not complete')
 return state['events'],saver.export()

@app.post(P + '/agent-team')
def agent_team(
    data: CopilotInput,
    ctx=Depends(org_context, scope="function"),
    s=Depends(db, scope="function"),
):
    if data.locale not in LOCALES:
        error(422, 'Unsupported locale')

    oid = ctx[1].org_id

    lock_org(s, oid)

    owned(s, Order, data.order_id, oid)

    # Obtain a tenant-scoped business snapshot.
    snap = tool_snapshot(s, oid, data.order_id)

    from .agent_team import run_agent_team

    from .summaries import summary

    try:
        result = run_agent_team(
            message=data.message,
            snapshot=snap,
            workflow=data.workflow,
        )

        localized = summary(
            data.locale,
            result['events'],
            [],
        )

        selected_tools = list(dict.fromkeys(
            event['tool']
            for event in result['events']
            if event['status'] == 'COMPLETED'
        ))

        result.update({
            'workflow': data.workflow,
            'selected_tools': selected_tools,
            'snapshot_fingerprint': fingerprint(
                snapshot(s, oid, data.order_id)
            ),
            'locale_requested': data.locale,
            'localized_summary': localized,
            'summary': {
                'status': 'COMPLETED',
                'agents_completed': len(result['agent_outputs']),
                'tools_completed': len(result['events']),
                'workflow': data.workflow,
            },
        })

        run_status = 'COMPLETED'

    except Exception as exc:

        result = {
            'error': 'Agent workflow could not complete.',
            'error_type': type(exc).__name__,
            'external_commitments': False,
        }

        run_status = 'FAILED'

    run = AgentRun(
        org_id=oid,
        order_id=data.order_id,
        user_id=ctx[0].id,
        request=data.message,
        locale=data.locale,
        status=run_status,
        result=result,
    )

    s.add(run)
    s.flush()

    audit(
        s,
        ctx,
        'agent.team_run',
        {
            'run_id': run.id,
            'status': run.status,
        },
    )

    return output(run)

@app.post(P+'/copilot')
def copilot(data:CopilotInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 return analyze(data,ctx,s,[])
def analyze(data,ctx,s,history):
 if data.locale not in LOCALES: error(422,'Unsupported locale')
 oid=ctx[1].org_id;lock_org(s,oid);owned(s,Order,data.order_id,oid);snap=tool_snapshot(s,oid,data.order_id)

 from .knowledge import search,SearchInput
 evidence=search(SearchInput(query=data.message,semantic=False),ctx,s)
 retrieval_mode='lexical'
 if model_enabled() and embedding_model() and engine.dialect.name=='postgresql':
  from fastapi import HTTPException
  try:
   evidence=search(SearchInput(query=data.message,hybrid=True),ctx,s);retrieval_mode='hybrid'
  except HTTPException as exc:
   if exc.status_code!=503:raise
   retrieval_mode='lexical_fallback'
 # Structured workflow selection uses no external provider, and never grants permissions.
 workflow=select_workflow(data.message) if data.workflow=='auto' else data.workflow
 selected=TEMPLATES[workflow]
 selection_mode='keyword_router' if data.workflow=='auto' else 'explicit_template'
 if data.workflow=='auto' and model_enabled():
  from .local_model import choose_tools
  try:
   selected=choose_tools(data.message,[{'name':x['name'],'description':x['description']} for x in metadata()],{'prior_turns':history,'retrieved_business_evidence':[{'title':d.get('title',''),'content':d.get('content','')[:1200]} for d in evidence['results'][:5]]});selection_mode='local_model'
  except RuntimeError: selection_mode='keyword_fallback'
 run=AgentRun(org_id=oid,order_id=data.order_id,user_id=ctx[0].id,request=data.message,locale=data.locale,status='FAILED',result={})
 try:
  events=run_graph(selected,snap)
  if selection_mode=='local_model' and len(selected)<6:
   from .local_model import follow_up
   allowed=[{'name':x['name'],'description':x['description']} for x in metadata() if x['name'] not in selected]
   try:
    more=follow_up(data.message,allowed,events,history)[:6-len(selected)]
    events.extend(run_graph(more,snap));selected=selected+more
   except RuntimeError: selection_mode='local_model_partial'
  delegation=[]
  if (data.workflow=='auto' and selection_mode in ('keyword_router','keyword_fallback')) or data.workflow=='recovery':
   delegation=evidence_followups(events,selected)
   if data.workflow=='recovery':
    source=next((e for e in events if e['tool']=='optimize_procurement'),None)
    if source:
     for name,reason in [('rank_recovery_plans','Compare recorded procurement alternatives'),('validate_constraints','Check recovery feasibility independently')]:
      if name not in selected and all(d['tool']!=name for d in delegation):
       delegation.append({'tool':name,'source_trace_id':source['trace_id'],'reason':reason})
   more=[d['tool'] for d in delegation]
   if more:events.extend(run_graph(more,snap));selected=selected+more
  from .summaries import summary
  localized=summary(data.locale,events,evidence['results'])
  run.status='COMPLETED'
  run.result={'events':events,'mode':'deterministic_langgraph','workflow':workflow,'selection_mode':selection_mode,'selected_tools':selected,'delegation_decisions':delegation,'knowledge_evidence':evidence['results'],'snapshot_fingerprint':fingerprint(snapshot(s,oid,data.order_id)),'external_commitments':False,'locale_requested':data.locale,'localized_summary_available':not localized['fallback'],'localized_summary':localized,'retrieval_mode':retrieval_mode,'knowledge_retrieved_before_selection':True,'prior_turns_used':len(history),'summary':{'status':'COMPLETED','tools_completed':len(events),'workflow':workflow,'evidence_count':len(evidence['results'])},'request_interpretation':selection_mode}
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
def network(s,oid,order_id=None):
    import networkx as nx
    graph=nx.DiGraph();limit=200
    orders_query=select(Order).where(Order.org_id==oid)
    if order_id:orders_query=orders_query.where(Order.id==order_id)
    orders=s.scalars(orders_query.order_by(Order.id).limit(limit+1)).all()
    if order_id and not orders:error(404,'Order not found')
    if len(orders)>limit:error(422,'Network exceeds 200 orders; select an order')
    product_ids={o.product_id for o in orders}
    if not order_id:
        product_ids=set(s.scalars(select(Product.id).where(Product.org_id==oid).limit(limit+1)))
        if len(product_ids)>limit:error(422,'Network exceeds 200 products; select an order')
    def records(model,*conditions):
        rows=s.scalars(select(model).where(model.org_id==oid,*conditions).order_by(model.id).limit(1001)).all()
        if len(rows)>1000:error(422,'Network exceeds supported scope; select an order')
        return rows
    for product in records(Product,Product.id.in_(product_ids)):
        graph.add_node(product.id,kind='product',label=product.name,sku=product.sku)
    for order in orders:
        graph.add_node(order.id,kind='order',label=order.customer,quantity=order.quantity,status=order.status)
        graph.add_edge(order.product_id,order.id,kind='requested product',quantity=order.quantity)
    for st in records(Stock,Stock.product_id.in_(product_ids)):
        w=owned(s,Warehouse,st.warehouse_id,oid)
        graph.add_node(w.id,kind='warehouse',label=w.name)
        graph.add_edge(w.id,st.product_id,kind='recorded stock',available=st.quantity-st.reserved,reserved=st.reserved)
    for offer in records(Offer,Offer.product_id.in_(product_ids)):
        sup=owned(s,Supplier,offer.supplier_id,oid)
        graph.add_node(sup.id,kind='supplier',label=sup.name,active=sup.active)
        graph.add_edge(sup.id,offer.product_id,kind='recorded quotation',capacity=offer.capacity,lead_days=offer.lead_days,price_paise=offer.price_paise)
    order_ids=[x.id for x in orders]
    for shipment in records(Shipment,Shipment.order_id.in_(order_ids)):
        graph.add_node(shipment.id,kind='shipment',label='Shipment '+shipment.id[:8],status=shipment.status,quantity=shipment.quantity)
        graph.add_edge(shipment.order_id,shipment.id,kind='recorded shipment')
        from .logistics import active_schedule
        schedule=active_schedule(s,oid,shipment.id)
        if schedule:
            provider=owned(s,TransportProvider,schedule.provider_id,oid)
            graph.add_node(provider.id,kind='carrier',label=provider.name)
            graph.add_edge(shipment.id,provider.id,kind='recorded internal schedule',arrival_days=schedule.arrival_days,cost_paise=schedule.cost_paise)
    return {'nodes':[{'id':i,**a} for i,a in graph.nodes(data=True)],'edges':[{'source':a,'target':b,**d} for a,b,d in graph.edges(data=True)],'scope':'Recorded organization network' if not order_id else 'Recorded selected-order network','live_tracking':False}
@app.get(P+'/digital-twin')
def organization_twin(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    return network(s,ctx[1].org_id)
@app.get(P+'/digital-twin/{order_id}')
def twin(order_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    return network(s,ctx[1].org_id,order_id)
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
