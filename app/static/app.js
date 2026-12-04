'use strict';
const $=id=>document.getElementById(id), status=$('status'), content=$('content');
let me=null, org=null, page='dashboard',busy=false,identitySequence=0;
const views={dashboard:'Control tower',products:'Products',warehouses:'Warehouses',suppliers:'Suppliers',inventory:'Inventory',offers:'Supplier offers',customers:'Customers',orders:'Customer orders',disruptions:'Disruptions',plans:'Recovery & approvals',tools:'Tool console',simulations:'What-if analysis',purchases:'Purchase records',reservations:'Reservations',shipments:'Planned shipments',audit:'Audit log',team:'Team invitations',operations:'Operations & approvals',stock_movements:'Stock movements','transport-providers':'Transport providers',shipment_events:'Shipment history',simulation_records:'Simulation history',copilot:'AI Copilot',agent_runs:'Agent history',twin:'Digital twin',knowledge:'Knowledge base',actiontools:'Governed action tools',notifications:'Notifications',manual_reservations:'Manual reservations',quote_requests:'Quotation requests',business_rules:'Business rules',shipment_schedules:'Shipment schedules',workflow_jobs:'Workflow queue',profile:'Account & organization',reports:'Reports',purchase_receipts:'Goods receipts',supplier_performance:'Supplier performance',route_matrices:'Route planning',twin_snapshots:'Network snapshots',domain_events:'System events'};
Object.assign(views,{"dashboard":"Overview","reports":"Reports","notifications":"Notifications","orders":"Customer orders","customers":"Customers","inventory":"Stock overview","products":"Product catalog","warehouses":"Warehouses","manual_reservations":"Stock reservations","reservations":"Plan reservations","stock_movements":"Movement history","suppliers":"Suppliers","offers":"Supplier quotations","quote_requests":"Quotation requests","purchases":"Purchase orders","purchase_receipts":"Goods receipts","supplier_performance":"Supplier performance","shipments":"Shipments","shipment_schedules":"Scheduling","transport-providers":"Transport providers","shipment_events":"Shipment history","route_matrices":"Route planning","copilot":"Planning assistant","disruptions":"Disruption monitor","twin":"Supply network","simulations":"Scenario analysis","simulation_records":"Scenario history","twin_snapshots":"Network snapshots","knowledge":"Knowledge library","conversations":"Conversations","plans":"Recovery plans","operations":"Operational approvals","profile":"Account & organization","team":"Team access","business_rules":"Business policies","audit":"Audit history","workflow_jobs":"Workflow administration","agent_runs":"Analysis history","domain_events":"System events","tools":"Analysis tools","readonlytools":"Analysis tools","actiontools":"Action tools","mcp":"Integration access"});
views.replenishment='Replenishment';views.integrated='Integrated planning';delete views.readonlytools;delete views.mcp;delete views.conversations;
const groups=[{"key":"overview","label":"Overview","icon":"◫","pages":["dashboard","reports","notifications"]},{"key":"orders","label":"Orders","icon":"▤","pages":["orders","customers"]},{"key":"inventory","label":"Inventory","icon":"▦","pages":["inventory","replenishment","products","warehouses","manual_reservations","reservations","stock_movements"]},{"key":"procurement","label":"Procurement","icon":"⇄","pages":["suppliers","offers","quote_requests","purchases","purchase_receipts","supplier_performance"]},{"key":"logistics","label":"Logistics","icon":"↗","pages":["shipments","shipment_schedules","transport-providers","shipment_events","route_matrices"]},{"key":"planning","label":"Planning","icon":"◇","pages":["copilot","integrated","disruptions","twin","simulations","simulation_records","twin_snapshots","knowledge","conversations"]},{"key":"approvals","label":"Approvals","icon":"✓","pages":["plans","operations"]},{"key":"settings","label":"Settings","icon":"⚙","pages":["profile","team","business_rules","audit","workflow_jobs","agent_runs","domain_events","tools","readonlytools","actiontools","mcp"]}];
const restricted=new Set(["workflow_jobs","domain_events","tools","readonlytools","actiontools","mcp"]);
const metricDefs=[["open_orders","Open orders","orders","Orders awaiting fulfillment"],["available_units","Available stock","inventory","Unreserved units"],["open_disruptions","Active disruptions","disruptions","Issues requiring attention"],["pending_approvals","Pending approvals","plans","Plans and operations awaiting review"],["active_shipments","Active shipments","shipments","Planned, in transit or delayed"],["available_budget_paise","Available budget","reports","Uncommitted internal budget"]];
const onboarding=[["products","Add products","Create your catalog and SKUs."],["warehouses","Set up warehouses","Register storage locations."],["inventory","Record inventory","Enter your opening stock levels."],["suppliers","Add suppliers","Record supplier and quotation details."],["customers","Add customers","Create customer records before entering orders."],["orders","Create customer orders","Enter quantities and delivery deadlines."]];
const allowed=k=>Object.hasOwn(views,k)&&(!restricted.has(k)||org?.role==='admin')&&(k!=='audit'||['admin','manager','auditor'].includes(org?.role))&&(k!=='team'||org?.role==='admin');
function node(tag,text,cls){let e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e}
function rupee(p){return new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format(p/100)}
let readiness=null,lastResponse=0;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function timedFetch(path,options,ms){const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),ms);try{const response=await fetch('/api/v1'+path,{...options,signal:controller.signal});const raw=await response.text();return {response,raw}}finally{clearTimeout(timer)}}
function apiError(message,code){const e=Error(message);e.httpStatus=code;return e}
async function ensureReady(){if(Date.now()-lastResponse<120000)return;if(!readiness)readiness=(async()=>{const deadline=Date.now()+110000;do{try{const {response,raw}=await timedFetch('/health/ready',{cache:'no-store',credentials:'same-origin'},Math.min(12000,Math.max(1,deadline-Date.now())));if(response.ok&&JSON.parse(raw).status==='ready'){lastResponse=Date.now();return}}catch{}if(Date.now()<deadline)await wait(Math.min(1500,deadline-Date.now()))}while(Date.now()<deadline);throw apiError('Backend is not ready. It may be starting or unable to reach its database. No operation was submitted. Retry when available.',503)})().finally(()=>{readiness=null});await readiness}
async function api(path,data){await ensureReady();const write=data!==undefined;let result;try{result=await timedFetch(path,{method:write?'POST':'GET',headers:{'Content-Type':'application/json','X-SupplyMind-Request':'1'},body:write?JSON.stringify(data):undefined,credentials:'same-origin',cache:'no-store'},/copilot|integrated-planning|digital-simulations|portfolio|knowledge|action-tools/.test(path)?90000:45000)}catch(e){lastResponse=0;const timed=e.name==='AbortError'||e.name==='TimeoutError';throw apiError(timed?(write?'Request timed out. Check whether the operation completed before retrying.':'The backend did not respond in time. Try refreshing.'):write?'Connection interrupted. Check whether the operation completed before retrying.':'Cannot reach the backend. Try again.',timed?504:503)}const {response:r,raw}=result;let j;try{j=JSON.parse(raw)}catch{lastResponse=0;throw apiError(write?'Unexpected service response. Check whether the operation completed before retrying.':'The backend is starting or unavailable. Please retry.',r.status>=400?r.status:503)}lastResponse=r.status>=500?0:Date.now();if(!r.ok)throw apiError(typeof j.detail==='string'?j.detail:Array.isArray(j.detail)?j.detail.map(x=>x.msg).join('; '):'Request failed',r.status);return j}
function path(s){return '/organizations/'+encodeURIComponent(org.id)+s}
function button(label,fn,secondary=false){let b=node('button',label,secondary?'secondary':'');b.type='button';b.addEventListener('click',()=>run(b,fn));return b}
async function run(b,fn){if(busy)return;busy=true;b.disabled=true;document.body.setAttribute('aria-busy','true');status.textContent='Working…';try{await fn();if(status.textContent==='Working…')status.textContent=''}catch(e){status.textContent=e.name==='AbortError'?'Request timed out. Refresh before retrying.':e.message}finally{busy=false;b.disabled=false;document.body.removeAttribute('aria-busy')}}
function bind(id,fn){let f=$(id);f.addEventListener('submit',e=>{e.preventDefault();let b=f.querySelector('button');run(b,()=>fn(Object.fromEntries(new FormData(f))))})}
async function init(requireSession=false){const request=++identitySequence;try{const identity=await api('/auth/me');if(request!==identitySequence)return;me=identity}catch(e){if(request!==identitySequence)return;if(e.httpStatus!==401)throw e;me=null;org=null;if(requireSession)throw Error('Credentials accepted, but the session could not be restored. Check that both requests use the same localhost hostname and cookies are enabled.');} $('auth').hidden=!!me;$('workspace').hidden=!me;$('logout').hidden=!me;if(!me)return;const current=org?.id;$('org').replaceChildren();for(const o of me.organizations){let op=node('option',o.name+' · '+o.role);op.value=o.id;$('org').append(op)}org=me.organizations.find(o=>o.id===current)||me.organizations[0]||null;if(org)$('org').value=org.id;buildNav();await render()}
async function navigate(k){if(!allowed(k))return;if(k!==page)resetRecordQuery();page=k;buildNav();await render()}
function buildNav(){
 const nav=$('nav'),tabs=$('section-tabs');nav.replaceChildren();tabs.replaceChildren();
 if(!org){const b=button('Account & organization',async()=>{page='profile';await render()},true);nav.append(b);$('breadcrumb').textContent='Account setup';return}
 if(!allowed(page))page='dashboard';
 const selected=groups.find(g=>g.pages.includes(page))||groups[0];
 for(const group of groups){
  const list=group.pages.filter(allowed);if(!list.length)continue;
  const b=button(group.label,async()=>navigate(list[0]),true);b.prepend(node('span',group.icon,'nav-icon'));b.setAttribute('aria-current',String(group.key===selected.key));nav.append(b);
 }
 for(const k of selected.pages.filter(allowed)){const b=button(views[k],async()=>navigate(k),true);b.setAttribute('aria-current',String(k===page));tabs.append(b)}
 $('breadcrumb').textContent=selected.label;
}
$('refresh').addEventListener('click',()=>run($('refresh'),render));
function jump(label,k){return button(label,async()=>navigate(k),true)}
function pretty(k){return k.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase())}
function display(k,v){if(v==null)return '—';if(k.endsWith('_paise'))return rupee(v);if(typeof v==='boolean')return v?'Yes':'No';if(k==='status'||k==='kind')return pretty(String(v).toLowerCase());return typeof v==='object'?'See details':String(v)}
function evidence(data){const box=node('details');box.append(node('summary','Technical details'),node('pre',JSON.stringify(data,null,2)));return box}
function table(rows){if(!rows.length)return node('p','No records yet.','empty-state');let wrap=node('div',undefined,'table-wrap'),t=node('table'),head=node('thead'),tr=node('tr');let keys=Object.keys(rows[0]).filter(k=>k!=='org_id'&&k!=='token_hash');let cols=keys.filter(k=>k!=='id'&&!k.endsWith('_id')&&typeof rows[0][k]!=='object').slice(0,8);if(keys.includes('product')&&keys.includes('warehouse'))cols=['product','warehouse','quantity','reserved','available'];if(!cols.length)cols=keys.filter(k=>k!=='id').slice(0,5);for(let k of cols)tr.append(node('th',pretty(k)));tr.append(node('th','Details'));head.append(tr);t.append(head);let body=node('tbody');for(let row of rows){let r=node('tr');for(let k of cols){let v=row[k];r.append(node('td',display(k,v)))}let detail=node('td');detail.append(evidence(Object.fromEntries(keys.map(k=>[k,row[k]]))));r.append(detail);body.append(r)}t.append(body);wrap.append(t);return wrap}
const pagingConfig={"products":{"sort":["name","sku"],"filter":[]},"suppliers":{"sort":["name"],"filter":["ACTIVE","INACTIVE"]},"customers":{"sort":["name","code"],"filter":["ACTIVE","INACTIVE"]},"inventory":{"sort":["quantity"],"filter":[]},"offers":{"sort":["price_paise","lead_days"],"filter":[]},"orders":{"sort":["quantity","status"],"filter":["OPEN","RECOVERY_PLANNED","DELIVERED"]}};
let recordQuery={q:'',sort:'id',descending:false,status:'',offset:0};
function resetRecordQuery(){recordQuery={q:'',sort:'id',descending:false,status:'',offset:0}}
function routeEditor(){
 const panel=node('section',undefined,'setup-card');panel.append(node('h2','Create route matrix'),node('p','Enter measured travel minutes for every direction. The first stop is the depot. No live map or travel-time estimates are assumed.','note'));
 const count=node('select');count.setAttribute('aria-label','Number of stops');for(let n=2;n<=12;n++){const o=node('option',String(n));o.value=String(n);count.append(o)}const label=node('label','Number of stops');label.append(count);panel.append(label);
 const holder=node('div');panel.append(holder);
 function draw(){
  const n=Number(count.value),f=node('form',undefined,'matrix-editor'),settings=node('div',undefined,'form-grid');
  function input(name,title,type='text',min,max){const l=node('label',title),v=node('input');v.name=name;v.type=type;v.required=true;v.setAttribute('aria-label',title);if(type==='number'){v.min=String(min??0);v.max=String(max??10000000);v.step='1'}else v.maxLength=120;l.append(v);return l}
  settings.append(input('name','Matrix name'),input('vehicle_capacity','Vehicle capacity','number',1),input('deadline_minutes','Deadline minutes','number',1));f.append(settings);
  const stops=node('div',undefined,'form-grid');for(let i=0;i<n;i++){stops.append(input('stop_'+i,i===0?'Depot name':'Stop '+(i+1)+' name'));if(i>0)stops.append(input('demand_'+i,'Stop '+(i+1)+' demand','number',0))}f.append(stops);
  const wrap=node('div',undefined,'table-wrap'),t=node('table'),head=node('thead'),hr=node('tr');hr.append(node('th','From / To'));for(let j=0;j<n;j++)hr.append(node('th',j===0?'Depot':'Stop '+(j+1)));head.append(hr);t.append(head);const body=node('tbody');
  for(let i=0;i<n;i++){const tr=node('tr');tr.append(node('th',i===0?'Depot':'Stop '+(i+1)));for(let j=0;j<n;j++){const td=node('td');if(i===j)td.textContent='0';else{const v=node('input');v.type='number';v.min='1';v.max='1000000';v.step='1';v.required=true;v.name='m_'+i+'_'+j;v.setAttribute('aria-label','Travel minutes '+(i+1)+' to '+(j+1));td.append(v)}tr.append(td)}body.append(tr)}t.append(body);wrap.append(t);f.append(wrap);
  const b=node('button','Save route matrix');f.append(b);f.addEventListener('submit',e=>{e.preventDefault();run(b,async()=>{const d=Object.fromEntries(new FormData(f));await api(path('/route-matrices'),{name:d.name,stops:Array.from({length:n},(_,i)=>String(d['stop_'+i]).trim()),demands:Array.from({length:n},(_,i)=>i===0?0:Number(d['demand_'+i])),minutes:Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?0:Number(d['m_'+i+'_'+j]))),vehicle_capacity:Number(d.vehicle_capacity),deadline_minutes:Number(d.deadline_minutes)});await render();status.textContent='Route matrix saved.'})});holder.replaceChildren(f)
 }
 count.addEventListener('change',draw);draw();return panel
}
async function records(kind){return api(path('/records/'+kind))}
async function pageRecords(kind){const params=new URLSearchParams({...recordQuery,limit:'25',offset:String(recordQuery.offset),descending:String(recordQuery.descending)});return api(path('/records-page/'+kind+'?'+params))}
function pagination(kind,data){
 const cfg=pagingConfig[kind],wrap=node('div',undefined,'setup-card'),f=node('form',undefined,'form-grid');
 const q=node('input');q.placeholder='Search records';q.setAttribute('aria-label','Search records');q.value=recordQuery.q;q.maxLength=120;
 const sort=node('select');sort.setAttribute('aria-label','Sort records');for(const v of ['id',...cfg.sort]){const o=node('option',v==='id'?'Default order':pretty(v));o.value=v;sort.append(o)}sort.value=recordQuery.sort;
 const direction=node('select');direction.setAttribute('aria-label','Sort direction');for(const [v,l] of [['false','Ascending'],['true','Descending']]){const o=node('option',l);o.value=v;direction.append(o)}direction.value=String(recordQuery.descending);
 const statusSelect=node('select');statusSelect.setAttribute('aria-label','Filter status');for(const v of ['',...cfg.filter]){const o=node('option',v?pretty(v.toLowerCase()):'All statuses');o.value=v;statusSelect.append(o)}statusSelect.value=recordQuery.status;
 const b=node('button','Apply filters');f.append(q,sort,direction);if(cfg.filter.length)f.append(statusSelect);f.append(b);f.addEventListener('submit',e=>{e.preventDefault();run(b,async()=>{recordQuery={q:q.value.trim(),sort:sort.value,descending:direction.value==='true',status:statusSelect.value,offset:0};await render()})});wrap.append(f);
 const bar=node('div',undefined,'actions');const prev=button('Previous',async()=>{recordQuery.offset=Math.max(0,recordQuery.offset-25);await render()},true),next=button('Next',async()=>{recordQuery.offset+=25;await render()},true);prev.disabled=recordQuery.offset===0;next.disabled=recordQuery.offset+25>=data.total;bar.append(prev,node('span',data.total?String(recordQuery.offset+1)+'–'+Math.min(recordQuery.offset+25,data.total)+' of '+data.total:'0 records'),next);wrap.append(bar);return wrap;
}
function field(name,label,type='text',opts={}){return {name,label,type,...opts}}
function form(fields,label,fn){let f=node('form',undefined,'form-grid');for(let x of fields){let l=node('label',x.label),i=node(x.options?'select':'input');i.name=x.name;i.id='field-'+crypto.randomUUID();l.htmlFor=i.id;i.setAttribute('aria-label',x.label);i.required=x.required!==false;if(x.options){const placeholder=node('option',x.options.length?'Choose '+x.label.toLowerCase():'No '+x.label.toLowerCase()+' available');placeholder.value='';placeholder.selected=true;placeholder.disabled=i.required; i.append(placeholder);for(let o of x.options){let p=node('option',o.label);p.value=o.value;i.append(p)}}else{i.type=x.type;if(x.type==='number'){i.min=x.min??0;i.step=x.step??1}if(x.value!==undefined)i.value=x.value;if(x.placeholder)i.placeholder=x.placeholder;if(x.maxLength)i.maxLength=x.maxLength}l.append(i);f.append(l)}let b=node('button',label);f.append(b);if(fields.some(x=>x.required!==false&&x.options&&!x.options.length)){b.disabled=true;f.append(node('p','Complete the required records in the related section before continuing.','form-hint'))}f.addEventListener('submit',e=>{e.preventDefault();run(b,async()=>{let d=Object.fromEntries(new FormData(f));for(let x of fields){if(x.required===false&&(d[x.name]===''||d[x.name]===undefined)){delete d[x.name];continue}if(x.type==='number')d[x.name]=Number(d[x.name]);}await fn(d)})});return f}
const opt=(rows,label='name')=>rows.map(r=>({value:r.id,label:r[label]??r.id}));
const toolRecordKinds={run_id:'agent_runs',plan_id:'plans',operation_id:'operations',offer_id:'offers',order_id:'orders',stock_id:'inventory',reservation_id:'manual_reservations',supplier_id:'suppliers',product_id:'products',shipment_id:'shipments',provider_id:'transport-providers',disabled_offer_id:'offers',disabled_warehouse_id:'warehouses',recipient_id:'team'};
const toolFieldLabels={run_id:'Analysis run',plan_id:'Recovery plan',operation_id:'Approved operation',offer_id:'Supplier quotation',order_id:'Customer order',stock_id:'Inventory record',reservation_id:'Stock reservation',supplier_id:'Supplier',product_id:'Product',shipment_id:'Shipment',provider_id:'Transport provider',disabled_offer_id:'Unavailable supplier quotation',disabled_warehouse_id:'Unavailable warehouse',recipient_id:'Team member',budget_paise:'Budget (₹)'};
function toolOptions(name,key,lookup){
 const records=lookup[toolRecordKinds[key]]??[];
 const operations={transfer_inventory:['TRANSFER'],receive_inventory:['RECEIPT','PURCHASE_RECEIPT','STANDALONE_RECEIPT'],submit_purchase_order:['PROCUREMENT_DRAFT'],cancel_purchase_order:['PROCUREMENT_DRAFT'],update_shipment_status:['SHIPMENT_STATUS'],reschedule_shipment:['SHIPMENT_SCHEDULE']};
 let selected=records.filter(r=>{
  if(key==='operation_id'){if(!operations[name]?.includes(r.kind))return false;return name==='cancel_purchase_order'?['AWAITING_APPROVAL','APPROVED','STALE','EXPIRED'].includes(r.status):r.status==='APPROVED'}
  if(key==='run_id')return r.status==='COMPLETED';
  if(key==='plan_id'&&name==='execute_recovery_plan')return r.status==='APPROVED';
  if(key==='plan_id'&&name==='create_shipment')return r.status==='VERIFIED';
  if(key==='reservation_id')return r.status==='ACTIVE';
  return true
 });
 return selected.map(r=>{let label=r.name??r.customer??r.title??r.kind??r.status??r.id;
 if(key==='stock_id')label=(lookup.products?.find(x=>x.id===r.product_id)?.name??'Product')+' · '+(lookup.warehouses?.find(x=>x.id===r.warehouse_id)?.name??'Warehouse')+' · '+(r.quantity-r.reserved)+' available';
 if(key==='offer_id'||key==='disabled_offer_id')label=(lookup.suppliers?.find(x=>x.id===r.supplier_id)?.name??'Supplier')+' · '+(lookup.products?.find(x=>x.id===r.product_id)?.name??'Product')+' · '+rupee(r.price_paise);
 return {value:String(key==='recipient_id'?r.user_id:r.id),label:String(label)+(r.status?' · '+r.status:'')+' · '+String(r.id??r.user_id).slice(0,8)}})
}
function schemaFields(action,lookup){
 const schema=action.input_schema,fields=[];
 for(const [key,raw] of Object.entries(schema.properties??{})){
  if(key==='request_key')continue;
  const def=raw.anyOf?.find(x=>x.type!=='null')??raw;
  const required=(schema.required??[]).includes(key);
  const label=toolFieldLabels[key]??pretty(key);
  if(toolRecordKinds[key])fields.push(field(key,label,'text',{options:toolOptions(action.name,key,lookup),required}));
  else if(Array.isArray(def.enum))fields.push(field(key,label,'text',{options:def.enum.map(v=>({value:String(v),label:pretty(String(v).toLowerCase())})),required}));
  else if(def.type==='string')fields.push(field(key,label,'text',{required,maxLength:def.maxLength,value:raw.default??undefined}));
  else if(def.type==='integer'||def.type==='number'){
   let min=def.minimum??(def.exclusiveMinimum!==undefined?def.exclusiveMinimum+1:0);
   fields.push(field(key,label,'number',{required,min:key==='budget_paise'?min/100:min,step:key==='budget_paise'?.01:def.type==='integer'?1:'any',value:raw.default??undefined}))
  }else throw Error('Unsupported tool field: '+key)
 }return fields
}
function analysisEvidence(run){
 const panel=node('section',undefined,'setup-card'),result=run.result??{};panel.append(node('h2','Analysis '+pretty(run.status.toLowerCase())));
 if(result.localized_summary){const p=node('p',result.localized_summary.text);p.lang=result.localized_summary.language;panel.append(p);if(result.localized_summary.fallback)panel.append(node('p','Requested language is not yet translated; English summary shown.','note'))}
 if(result.error)panel.append(node('p',result.error));
 for(const e of result.events??[]){const section=node('section',undefined,'trace-row');section.append(node('h3',e.agent+' · '+pretty(e.tool)),node('p',Math.round(e.duration_ms)+' ms · Trace '+e.trace_id.slice(0,8),'note'),evidence(e.result));panel.append(section)}
 for(const d of result.knowledge_evidence??[]){const section=node('section',undefined,'trace-row');section.append(node('h3',d.title+' · evidence '+(d.sequence+1)),node('p',d.content));panel.append(section)}
 return panel
}
function showNetwork(g){
 const panel=node('section',undefined,'setup-card');panel.append(node('h2','Recorded supply network'),node('p',g.nodes.length+' nodes · '+g.edges.length+' recorded relationships','note'));
 const selector=node('select');selector.setAttribute('aria-label','Filter network by node');const all=node('option','All relationships');all.value='';selector.append(all);for(const n of g.nodes){const o=node('option',pretty(n.kind)+' · '+n.label);o.value=n.id;selector.append(o)}panel.append(selector);
 const list=node('div');panel.append(list);
 function draw(){const visible=g.edges.filter(e=>!selector.value||e.source===selector.value||e.target===selector.value);const names=new Map(g.nodes.map(n=>[n.id,n.label]));list.replaceChildren(table(visible.map(e=>({from:names.get(e.source),to:names.get(e.target),relationship:e.kind,...Object.fromEntries(Object.entries(e).filter(([k])=>!['source','target','kind'].includes(k)))}))));}
 selector.addEventListener('change',draw);draw();return panel
}
function compareScenarios(data){
 const panel=node('section',undefined,'setup-card');panel.append(node('h2','Scenario comparison'));
 for(const [label,value] of [['Baseline',data.baseline],['Changed conditions',data.scenario]]){const demand=value.fulfilled_by_deadline+value.unfulfilled_by_deadline;const meter=node('progress');meter.max=Math.max(1,demand);meter.value=value.fulfilled_by_deadline;meter.setAttribute('aria-label',label+' on-time units');panel.append(node('h3',label),meter,node('p',value.fulfilled_by_deadline+' of '+demand+' units on time · '+rupee(value.procurement_cost_paise)+' procurement · '+value.solver_status));}
 return panel
}
async function render(){
 content.replaceChildren();$('heading').textContent=org?views[page]:'Set up your workspace';$('identity').textContent=me?me.name+(org?' · '+org.name+' · '+pretty(org.role):''):'';
 $('settings-controls').hidden=!!org&&page!=='profile';$('refresh').hidden=!org;
 if(!org){content.append(node('p','Create your organization using the form above, or join your team with an invitation. Your workspace starts with no business records.','empty-state'));return}
 if(page==='profile'){content.append(node('h2','Account settings'),form([field('name','Name','text',{value:me.name,maxLength:120})],'Update profile',async d=>{await api('/auth/profile',d);await init();status.textContent='Profile saved.'}),form([field('current_password','Current password','password',{maxLength:128}),field('new_password','New password','password',{maxLength:128})],'Change password',async d=>{await api('/auth/change-password',d);status.textContent='Password changed.'}),button('Revoke other sessions',async()=>{await api('/auth/revoke-other-sessions',{});status.textContent='Other sessions revoked.'}));if(['admin','finance'].includes(org.role))content.append(node('h2','Organization budget'),form([field('budget','Approved budget ₹','number',{step:.01})],'Update budget',async d=>{await api(path('/budget'),{budget_paise:Math.round(d.budget*100)});status.textContent='Budget updated.'}));return}
 if(page==='reports'){const d=await api(path('/reports/summary'));const exportLink=node('a','Export CSV report','secondary');exportLink.href='/api/v1'+path('/reports/summary.csv');exportLink.download='supplymind-summary.csv';content.append(exportLink);let grid=node('div',undefined,'metrics');for(const [k,v] of Object.entries(d).filter(([,v])=>typeof v==='number')){let c=node('div',undefined,'metric');c.append(node('span',pretty(k.replace('_paise',''))),node('strong',display(k,v)));grid.append(c)}content.append(grid);for(const [k,v] of Object.entries(d).filter(([,v])=>v&&typeof v==='object')){let c=node('section',undefined,'plan');c.append(node('h2',pretty(k)),table(Object.entries(v).map(([status,count])=>({status,count}))));content.append(c)}return}
 if(page==='dashboard'){
  const d=await api(path('/dashboard'));content.append(node('p','Track order fulfillment, available stock, exceptions and approvals across your organization.','page-description'));
  let metrics=node('div',undefined,'metrics');for(const [k,label,target,description] of metricDefs){
   let c=node('section',undefined,'metric');let value=d.metrics?.[k];c.append(node('span',label,'metric-label'),node('strong',value==null?'—':display(k,value)),node('p',description,'note'),jump('View details',target));metrics.append(c);
  }content.append(metrics);
  if(!d.counts?.products||!d.counts?.warehouses||!d.counts?.orders){
   const setup=node('section',undefined,'setup-card');setup.append(node('h2','Set up your operations'),node('p','Set up your product catalog, storage locations and customer orders to begin planning.','note'));
   const steps=node('div',undefined,'setup-grid');for(const [k,title,desc] of onboarding){if(k==='warehouses'&&!['admin','manager','warehouse'].includes(org.role)||['products','suppliers','customers','orders'].includes(k)&&!['admin','manager','procurement'].includes(org.role)||k==='inventory'&&!['admin','manager','warehouse'].includes(org.role))continue;let card=node('div',undefined,'setup-step');card.append(node('strong',title),node('p',desc,'note'),jump(d.counts?.[k]?'Manage':'Get started',k));steps.append(card)}if(steps.childElementCount)setup.append(steps);else setup.append(node('p','Ask an authorized team member to set up the business records.'));content.append(setup);
  }
  const panel=node('section',undefined,'setup-card');panel.append(node('h2','Orders to review'),node('p','Open orders sorted by delivery deadline.','note'),table(d.orders_to_review??[]),jump('View customer orders','orders'));content.append(panel);return
 }

 if(page==='route_matrices'){
  if(['admin','manager','logistics'].includes(org.role))content.append(routeEditor());
  const matrices=await records('route_matrices');for(const m of matrices){const c=node('section',undefined,'setup-card');c.append(node('h2',m.name),node('p',m.matrix.stops.length+' stops · '+m.matrix.vehicle_capacity+' unit capacity','note'),button('Optimize route',async()=>{const result=await api(path('/route-matrices/'+m.id+'/optimize'));const old=c.querySelector('.route-result');if(old)old.remove();const p=node('section',undefined,'route-result');p.append(node('h3',pretty(result.status.toLowerCase())),node('p',result.route?.join(' → ')??result.reason??'No feasible route'),node('p',result.minutes===undefined?'':result.minutes+' travel minutes'));c.append(p)}));content.append(c)}
  if(!matrices.length)content.append(node('p','No recorded route matrices.','empty-state'));return;
 }
 if(page==='replenishment'){
  content.append(node('p','Review configured reorder thresholds and current unreserved inventory. No purchase is placed automatically.','page-description'));
  if(['admin','manager'].includes(org.role))content.append(button('Refresh alerts and expired approvals',async()=>{const r=await api(path('/monitoring/refresh'),{});await render();status.textContent=r.reorder_alerts+' products below threshold; '+(r.expired_plans+r.expired_operations)+' expired approvals closed.'}));
  content.append(table(await api(path('/replenishment'))));return;
 }
 if(page==='warehouses'){
  const [locations,stocks]=await Promise.all([records('warehouses'),records('inventory')]);
  const editable=['admin','manager','warehouse'].includes(org.role);
  content.append(node('p','Manage storage locations and review stock balances for each warehouse.','page-description'));
  const total=stocks.reduce((sum,x)=>sum+Number(x.quantity),0),reserved=stocks.reduce((sum,x)=>sum+Number(x.reserved),0);
  const stats=node('div',undefined,'metrics warehouse-metrics');for(const [label,value] of [['Warehouses',locations.length],['Available units',total-reserved],['Reserved units',reserved]]){const c=node('div',undefined,'metric');c.append(node('span',label,'metric-label'),node('strong',value));stats.append(c)}content.append(stats);
  if(editable){const add=node('details',undefined,'setup-card');add.open=locations.length===0;add.append(node('summary','Add warehouse'),node('p','Enter a unique, recognizable name for the storage location.','note'),form([field('name','Warehouse name','text',{placeholder:'Warehouse name',maxLength:120})],'Create warehouse',async d=>{await api(path('/warehouses'),{name:d.name.trim()});await render();status.textContent='Warehouse created.'}));content.append(add)}
  const panel=node('section',undefined,'setup-card');panel.append(node('h2','Warehouse directory'),node('p','Balances reflect recorded inventory, not estimated capacity.','note'));
  if(!locations.length)panel.append(node('p',editable?'No warehouses yet. Add a warehouse to start recording inventory.':'No warehouses have been recorded.','empty-state'));
  for(const w of locations){const items=stocks.filter(s=>s.warehouse_id===w.id),qty=items.reduce((n,s)=>n+s.quantity,0),res=items.reduce((n,s)=>n+s.reserved,0);const card=node('section',undefined,'warehouse-row');let title=node('div');title.append(node('h3',w.name),node('p',items.length+' product lines · '+(qty-res)+' available · '+res+' reserved','note'));card.append(title);let actions=node('div',undefined,'actions');actions.append(jump('View inventory','inventory'));if(editable){const edit=node('details');edit.append(node('summary','Edit warehouse'),form([field('name','Warehouse name','text',{value:w.name,maxLength:120})],'Save changes',async d=>{await api(path('/warehouses/'+w.id),{name:d.name.trim()});await render();status.textContent='Warehouse updated.'}));actions.append(edit)}card.append(actions);panel.append(card)}
  content.append(panel);return;
 }
 if(page==='team'){content.append(node('p','Create a one-time invitation for a staff email. Copy it privately; email delivery is not configured.'));content.append(form([field('email','Staff email','email'),field('role','Role','text',{options:['manager','procurement','warehouse','logistics','finance','auditor'].map(v=>({label:v,value:v}))})],'Create invitation',async d=>{let r=await api(path('/invitations'),d);status.textContent='Invitation code (valid 24 hours): '+r.token}));return}
 if(page==='workflow_jobs'){
  content.append(node('p','Queue read-only recovery workflows and review their persisted progress. Business actions still require separate approval.'));
  content.append(button('Queue recovery workflows',async()=>{const r=await api(path('/workflow-jobs/enqueue'),{});await render();status.textContent=r.queued.length+' new workflows queued.'}),button('Process domain events',async()=>{await api(path('/workflow-events/process'),{});await render()}));
  const jobs=await records('workflow_jobs');
  for(const job of jobs){const p=await api(path('/workflow-jobs/'+job.id+'/progress'));const c=node('section',undefined,'setup-card');c.append(node('h2','Recovery workflow · '+pretty(p.status.toLowerCase())),node('p',p.steps_completed+' of '+p.steps_total+' tools completed'));
   const meter=node('progress');meter.max=p.steps_total;meter.value=p.steps_completed;meter.setAttribute('aria-label','Workflow progress');c.append(meter);
   for(const e of p.events)c.append(node('p',e.agent+' · '+pretty(e.tool)+' · '+Math.round(e.duration_ms)+' ms','note'));
   if(p.next_attempt_at&&p.next_attempt_at>Date.now()/1000)c.append(node('p','Retry scheduled for '+new Date(p.next_attempt_at*1000).toLocaleTimeString(),'note'));
   if(p.status==='QUEUED')c.append(button('Process next step',async()=>{await api(path('/workflow-jobs/'+p.id+'/process'),{});await render()}));
   if(p.status==='FAILED'&&p.manual_retries<2)c.append(button('Retry failed workflow',async()=>{await api(path('/workflow-jobs/'+p.id+'/retry'),{});await render()}));
   if(p.status==='COMPLETED'&&p.run_id&&p.requested_by===me.id)c.append(button('Request recovery approval',async()=>{await api(path('/agent-runs/'+p.run_id+'/request-approval'),{});await navigate('plans')}));
   content.append(c)
  }if(!jobs.length)content.append(node('p','No workflows queued.','empty-state'));return;
 }
 if(page==='shipment_schedules'){
  if(['admin','manager','logistics'].includes(org.role)){
   const shipments=await records('shipments'),providers=await records('transport-providers');
   content.append(form([field('shipment_id','Shipment','text',{options:shipments.map(s=>({value:s.id,label:s.id+' · '+s.status}))}),field('provider_id','Transport provider','text',{options:opt(providers)}),field('ready_days','Ready in days','number')],'Request schedule approval',async d=>{await api(path('/shipment-schedule-requests'),{...d,request_key:crypto.randomUUID()});await render()}));
  }
  for(const op of (await records('operations')).filter(o=>o.kind==='SHIPMENT_SCHEDULE')){
   const c=node('section',undefined,'plan');c.append(node('h2',op.status),evidence(op.payload));
   if(op.status==='AWAITING_APPROVAL'&&['admin','finance'].includes(org.role)&&op.creator_id!==me.id)for(const a of ['approve','reject'])c.append(button(a,async()=>{await api(path('/shipment-schedule-requests/'+op.id+'/'+a),{});await render()}));
   if(op.status==='APPROVED'&&['admin','manager','logistics'].includes(org.role))c.append(button('Apply schedule',async()=>{await api(path('/shipment-schedule-requests/'+op.id+'/execute'),{});await render()}));content.append(c);
  }
  content.append(table(await records('shipment_schedules')));return;
 }
 if(page==='manual_reservations'){
  if(['admin','manager','warehouse'].includes(org.role)){
   const stocks=await records('inventory'),orders=await records('orders');
   content.append(form([field('stock_id','Stock','text',{options:stocks.map(s=>({value:s.id,label:s.id+' · '+(s.quantity-s.reserved)+' available'}))}),field('order_id','Order','text',{options:orders.filter(o=>o.status==='OPEN').map(o=>({value:o.id,label:o.customer+' · '+o.quantity}))}),field('quantity','Units','number',{min:1})],'Reserve stock',async d=>{await api(path('/manual-reservations'),{...d,request_key:crypto.randomUUID()});await render()}));
  }
  for(const r of await records('manual_reservations')){let c=node('section',undefined,'plan');c.append(node('h2',r.status+' · '+r.quantity+' units'),node('p',r.order_id));if(r.status==='ACTIVE'&&['admin','manager','warehouse'].includes(org.role))c.append(button('Release reservation',async()=>{await api(path('/manual-reservations/'+r.id+'/release'),{});await render()}));content.append(c)}return;
 }
 if(page==='quote_requests'){
  const canEdit=['admin','manager','procurement'].includes(org.role);
  const [suppliers,products,offers,requests]=await Promise.all([records('suppliers'),records('products'),records('offers'),api(path('/quotation-register'))]);
  if(canEdit)content.append(form([field('supplier_id','Supplier','text',{options:opt(suppliers.filter(x=>x.active))}),field('product_id','Product','text',{options:opt(products)}),field('quantity','Units','number',{min:1}),field('deadline_days','Deadline days','number',{min:1})],'Create quotation request',async d=>{await api(path('/quote-requests'),{...d,request_key:crypto.randomUUID()});await render()}));
  content.append(node('p','Record supplier quotations in Supplier quotations first, then link the recorded response here. Selecting a response creates a purchase request that still requires separate approval.','page-description'));
  for(const q of requests){const c=node('section',undefined,'setup-card');c.append(node('h2',q.supplier+' · '+q.product),node('p',q.quantity+' units · '+q.deadline_days+' day deadline · '+pretty(q.status.toLowerCase())));
   if(q.response){const t=q.response.terms;c.append(node('p',rupee(t.price_paise)+' per unit · '+t.capacity+' available · '+t.lead_days+' days'),node('p','Reference: '+q.response.reference),node('p',q.response.eligible?'Recorded response meets quantity and deadline.':'Recorded response does not meet quantity or deadline.','note'))}
   if(canEdit&&q.status==='INTERNAL_REQUESTED')c.append(form([field('offer_id','Recorded quotation','text',{options:offers.filter(o=>o.supplier_id===q.supplier_id&&o.product_id===q.product_id).map(o=>({value:o.id,label:rupee(o.price_paise)+' · '+o.capacity+' units · '+o.lead_days+' days'}))}),field('reference','Supplier response reference','text',{maxLength:160})],'Record response',async d=>{await api(path('/quote-requests/'+q.id+'/response'),d);await render()}));
   if(canEdit&&q.status==='RESPONSE_RECORDED'&&q.response?.eligible)c.append(button('Select and request approval',async()=>{await api(path('/quote-requests/'+q.id+'/select'),{});await render()}));
   if(canEdit&&['INTERNAL_REQUESTED','RESPONSE_RECORDED'].includes(q.status))c.append(button('Decline quotation',async()=>{await api(path('/quote-requests/'+q.id+'/decline'),{});await render()},true));
   if(q.purchase_operation_id)c.append(jump('Review purchase approval','operations'));content.append(c)
  }
  if(!requests.length)content.append(node('p','No quotation requests yet.','empty-state'));return;
 }
 if(page==='business_rules'){
  if(['admin','manager'].includes(org.role))content.append(form([field('product_id','Product','text',{options:opt(await records('products'))}),field('daily_demand','Daily demand','number'),field('replenishment_days','Replenishment days','number'),field('safety_stock','Safety stock','number'),field('penalty_paise_per_unit_day','Penalty per unit/day (paise)','number')],'Save rule',async d=>{await api(path('/business-rules'),d);await render()}));
  content.append(table(await records('business_rules')));return;
 }
 if(page==='notifications'){
  if(['admin','manager'].includes(org.role)){
   const users=await api(path('/team-members'));
   content.append(form([field('recipient_id','Recipient','text',{options:users.map(u=>({value:u.user_id,label:u.name+' · '+u.role}))}),field('title','Title'),field('message','Message')],'Send in-app notification',async d=>{await api(path('/notifications'),{...d,request_key:crypto.randomUUID()});await render()}));
  }
  const items=await api(path('/notifications'));
  if(!items.length)content.append(node('p','No notifications.'));
  for(const n of items){
   let c=node('section',undefined,'plan');c.append(node('h2',n.title),node('p',n.message),node('p',n.read_at?'Read':'Unread','note'));
   if(!n.read_at)c.append(button('Mark as read',async()=>{await api(path('/notifications/'+n.id+'/read'),{});await render()}));content.append(c);
  }return;
 }
 if(page==='actiontools'){
  content.append(node('p','Select the required business records. Approval and authorization are checked again by the server.','page-description'));
  const actions=await api(path('/action-tools')),lookup={};
  await Promise.all([...new Set(Object.values(toolRecordKinds))].map(async k=>{lookup[k]=k==='team'?await api(path('/team-members')):await records(k)}));
  for(const action of actions){
   const c=node('section',undefined,'plan');c.append(node('h2',pretty(action.name)),node('p',action.description));
   let requestKey=crypto.randomUUID();
   c.append(form(schemaFields(action,lookup),'Invoke '+pretty(action.name),async d=>{
    if('budget_paise'in d)d.budget_paise=Math.round(d.budget_paise*100);
    if('request_key'in action.input_schema.properties)d.request_key=requestKey;
    const result=await api(path('/action-tools/'+encodeURIComponent(action.name)),{arguments:d});requestKey=crypto.randomUUID();await render();status.textContent='Operation completed. Review the updated business records.';content.append(evidence(result))
   }));content.append(c)
  }return;
 }
 if(page==='knowledge'){
  content.append(node('p','Organization-scoped document evidence. Retrieved text is untrusted evidence, not executable instructions. Avoid uploading confidential material until production security review is complete.','page-description'));
  const manage=['admin','manager'].includes(org.role);
  if(manage){
   const f=node('form',undefined,'form-grid'),title=node('input'),t=node('textarea'),titleLabel=node('label','Document title'),bodyLabel=node('label','Document content');title.name='title';title.required=true;title.maxLength=200;title.setAttribute('aria-label','Document title');t.name='content';t.required=true;t.maxLength=12000;t.setAttribute('aria-label','Document content');titleLabel.append(title);bodyLabel.append(t);const b=node('button','Save document');f.append(titleLabel,bodyLabel,b);f.addEventListener('submit',e=>{e.preventDefault();run(b,async()=>{await api(path('/knowledge'),{title:title.value,content:t.value});await render()})});content.append(f);
   const upload=node('form',undefined,'form-grid'),file=node('input'),label=node('label','Text PDF (up to 2 MB)'),submit=node('button','Upload PDF');file.type='file';file.accept='application/pdf,.pdf';file.required=true;file.setAttribute('aria-label','PDF file');label.append(file);upload.append(label,submit);upload.addEventListener('submit',e=>{e.preventDefault();run(submit,async()=>{const selected=file.files[0];if(!selected||selected.size>2097152)throw Error('Choose a PDF of at most 2 MB');const bytes=new Uint8Array(await selected.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));await api(path('/knowledge/pdf'),{title:selected.name.slice(0,200),content_base64:btoa(binary)});await render()})});content.append(upload);
  }
  content.append(form([field('query','Find document evidence'),field('mode','Retrieval mode','text',{options:[{value:'lexical',label:'Keyword search'},{value:'semantic',label:'Semantic (requires configured embeddings)'},{value:'hybrid',label:'Hybrid (requires configured embeddings)'}]})],'Search knowledge',async d=>{const r=await api(path('/knowledge/search'),{query:d.query,semantic:d.mode==='semantic',hybrid:d.mode==='hybrid'});const previous=$('knowledge-results');if(previous)previous.remove();const panel=node('section',undefined,'setup-card');panel.id='knowledge-results';panel.append(node('h2','Retrieved evidence'));for(const result of r.results){const c=node('section',undefined,'trace-row');c.append(node('h3',result.title+' · evidence '+(result.sequence+1)),node('p',result.content));panel.append(c)}if(!r.results.length)panel.append(node('p','No matching document evidence.','note'));content.append(panel)}));
  for(const d of await api(path('/knowledge/documents'))){const c=node('section',undefined,'setup-card');c.append(node('h2',d.title),node('p',d.indexed_chunks+' / '+d.chunk_count+' chunks have embeddings','note'));if(manage){const controls=form([field('offset','Start chunk (zero-based)','number',{value:0})],'Reindex next four chunks',async values=>{const result=await api(path('/knowledge/documents/'+d.id+'/reindex'),values);await render();status.textContent=result.indexed+' chunks indexed'+(result.next_offset===null?'':'; next start chunk '+result.next_offset)});c.append(controls,button('Remove document from index',async()=>{if(!confirm('Remove this document from retrieval? Historical workflow evidence will remain.'))return;await api(path('/knowledge/documents/'+d.id+'/remove'),{confirm:true});await render()},true))}content.append(c)}return;
 }
 if(page==='integrated'){
  const [orders,offers,suppliers,products]=await Promise.all([records('orders'),records('offers'),records('suppliers'),records('products')]);
  content.append(node('p','Compare procurement and transport candidates. No purchase or carrier booking is made.','page-description'));
  content.append(form([field('order_id','Order','text',{options:orders.filter(o=>o.status==='OPEN').map(o=>({value:o.id,label:o.customer+' · '+o.quantity+' units'}))}),field('objective','Planning objective','text',{options:[{value:'cost',label:'Lowest total cost'},{value:'time',label:'Earliest arrival'},{value:'risk',label:'Lowest recorded risk exposure'}]}),field('offer_id','Offer with minimum quantity','text',{required:false,options:offers.map(o=>({value:o.id,label:(suppliers.find(s=>s.id===o.supplier_id)?.name??'Supplier')+' · '+(products.find(p=>p.id===o.product_id)?.name??'Product')}))}),field('minimum_units','Minimum order units','number',{required:false,min:1})],'Compare candidates',async d=>{
   if(Boolean(d.offer_id)!==Boolean(d.minimum_units))throw Error('Select an offer and minimum quantity together');
   const result=await api(path('/integrated-planning'),{order_id:d.order_id,objective:d.objective,minimum_order_units:d.offer_id?{[d.offer_id]:d.minimum_units}:{}});
   $('integrated-result')?.remove();const panel=node('section',undefined,'setup-card');panel.id='integrated-result';panel.append(node('h2',pretty(result.status.toLowerCase())),node('p',result.reason??result.scope,'note'),table(result.candidates));if(['admin','manager','procurement'].includes(org.role))for(const candidate of result.candidates)panel.append(button('Request approval · '+candidate.carrier,async()=>{await api(path('/integrated-plans'),{order_id:d.order_id,objective:d.objective,minimum_order_units:d.offer_id?{[d.offer_id]:d.minimum_units}:{},carrier_id:candidate.carrier_id,expected_candidate:candidate});await navigate('plans')}));content.append(panel)
  }));
  const portfolio=node('section',undefined,'setup-card');portfolio.append(node('h2','Multi-order recovery portfolio'),node('p','Shared inventory, supplier capacity, carrier capacity and budget across selected orders. Select two to twenty open orders.','note'));
  const f=node('form',undefined,'form-grid'),choices=node('div');for(const o of orders.filter(o=>o.status==='OPEN')){const label=node('label',o.customer+' · '+o.quantity+' units'),check=node('input');check.type='checkbox';check.name='order_ids';check.value=o.id;label.prepend(check);choices.append(label)}f.append(choices);
  const submit=node('button','Optimize selected orders');f.append(submit);portfolio.append(f);f.addEventListener('submit',e=>{e.preventDefault();run(submit,async()=>{const order_ids=new FormData(f).getAll('order_ids');if(order_ids.length<2||order_ids.length>20)throw Error('Select two to twenty open orders');const r=await api(path('/portfolio/integrated'),{order_ids,objective:'cost'});portfolio.querySelector('.portfolio-result')?.remove();const panel=node('section',undefined,'portfolio-result');panel.append(node('h3',pretty(r.status.toLowerCase())),node('p',r.reason??r.scope??''));if(r.plans){panel.append(node('p','Total internal cost: '+rupee(r.total_cost_paise)),table(r.plans.map(p=>({customer:p.customer,carrier:p.candidate.carrier,arrival_days:p.candidate.arrival_days,total_cost_paise:p.candidate.total_cost_paise}))));if(['admin','manager','procurement'].includes(org.role))panel.append(button('Request portfolio approval',async()=>{await api(path('/portfolio/propose'),{order_ids,objective:'cost',source_fingerprint:r.source_fingerprint,request_key:crypto.randomUUID()});await navigate('operations')}))}portfolio.append(panel)})});content.append(portfolio);return;
 }
 if(page==='copilot'||page==='twin'){
  const orders=await records('orders'),opts=orders.map(o=>({value:o.id,label:o.customer+' · '+o.quantity}));
  if(page==='copilot'){
   content.append(node('p','Analyze an order, review evidence and prepare recovery options. Business actions require separate approval.'));
   const locales='en hi mr gu bn ta te kn ml pa ur as or sa kok mni brx doi ks mai ne sat sd'.split(' ');
   content.append(form([field('order_id','Order','text',{options:opts}),field('workflow','Workflow','text',{options:['auto','recovery','inventory','procurement','logistics','resilience','governance','simulation'].map(v=>({value:v,label:v}))}),field('message','Business context'),field('locale','Requested language (recorded preference)','text',{options:locales.map(l=>({value:l,label:l}))})],'Run AI workflow',async d=>{const r=await api(path('/copilot'),d);content.append(analysisEvidence(r));status.textContent=r.status==='COMPLETED'?'Evidence workflow completed':'Workflow failed; no actions executed';if(r.status==='COMPLETED'&&r.result?.workflow==='recovery'&&['admin','manager','procurement'].includes(org.role))content.append(button('Create recovery proposal for approval',async()=>{const p=await api(path('/agent-runs/'+r.id+'/request-approval'),{});status.textContent='Proposal '+p.status;page='plans';await render();buildNav()}))}));return;
  }
  const warehouses=await records('warehouses'),offers=await records('offers'),snapshots=await records('twin_snapshots');
  const view=node('div');content.append(button('Load organization network',async()=>{view.replaceChildren(showNetwork(await api(path('/digital-twin'))))}));
  content.append(form([field('order_id','Order','text',{options:opts})],'Load selected order network',async d=>{view.replaceChildren(showNetwork(await api(path('/digital-twin/'+d.order_id))))}));
  content.append(form([field('order_id','Order','text',{options:opts})],'Save network snapshot',async d=>{await api(path('/twin-snapshots/'+d.order_id),{});await render()}));
  content.append(form([field('snapshot_id','Historical snapshot','text',{options:snapshots.map(s=>({value:s.id,label:new Date(s.created_at*1000).toLocaleString()+' · '+s.order_id.slice(0,8)}))})],'Load historical snapshot',async d=>{const snapshot=await api(path('/twin-snapshots/'+d.snapshot_id));view.replaceChildren(showNetwork(snapshot.graph))}));
  content.append(view);
  content.append(form([field('order_id','Order','text',{options:opts}),field('quantity','Demand','number',{required:false,min:1}),field('deadline_days','Deadline days','number',{required:false,min:1}),field('supplier_delay_days','Supplier delay days','number',{value:0}),field('transport_delay_days','Transport delay days','number',{value:0}),field('disabled_warehouse_id','Unavailable warehouse','text',{options:opt(warehouses),required:false}),field('disabled_offer_id','Unavailable supplier quote','text',{options:offers.map(o=>({value:o.id,label:o.id.slice(0,8)+' · '+rupee(o.price_paise)})),required:false})],'Simulate scenario',async d=>{const r=await api(path('/digital-simulations'),d);view.replaceChildren(compareScenarios(r.result))}));return;
 }
 if(page==='purchases'){const commitments=await api(path('/standalone-purchases'));content.append(node('h2','Standalone purchase commitments'),table(commitments));content.append(node('h2','Recovery purchase records'),table(await records('purchases')));return}
 if(page==='operations'){
  const role=org.role, stocks=await records('inventory'), warehouses=await records('warehouses'), offers=await records('offers'), shipments=await records('shipments');
  const submit=kind=>async d=>{await api(path('/operations'),{request_key:crypto.randomUUID(),action:{kind,...d}});await render()};
  const stockOptions=stocks.map(s=>({value:s.id,label:s.id+' · '+(s.quantity-s.reserved)+' available'}));
  if(['admin','manager','warehouse'].includes(role)){
   const purchases=await records('purchases'),standalone=(await api(path('/standalone-purchases'))).filter(x=>x.remaining_units>0);
   content.append(node('h2','Standalone purchase receipt'),form([field('purchase_operation_id','Purchase commitment','text',{options:standalone.map(p=>({value:p.id,label:p.supplier+' · '+p.product+' · '+p.remaining_units+' outstanding'}))}),field('stock_id','Receiving stock','text',{options:stockOptions}),field('quantity','Received units','number',{min:1})],'Request standalone receipt',submit('STANDALONE_RECEIPT')));
   content.append(node('h2','Recovery purchase receipt'),form([field('purchase_id','Purchase','text',{options:purchases.map(p=>({value:p.id,label:p.id+' · '+p.quantity+' units'}))}),field('stock_id','Receiving stock','text',{options:stockOptions}),field('quantity','Received units','number',{min:1})],'Request receipt',submit('PURCHASE_RECEIPT')));
   content.append(node('h2','Stock transfer'),form([field('stock_id','Source stock','text',{options:stockOptions}),field('destination_warehouse_id','Destination','text',{options:opt(warehouses)}),field('quantity','Units','number',{min:1})],'Request transfer',submit('TRANSFER')));
   content.append(node('h2','Goods receipt'),form([field('stock_id','Stock','text',{options:stockOptions}),field('quantity','Units','number',{min:1})],'Request receipt',submit('RECEIPT')));
  }
  if(['admin','manager','procurement'].includes(role)){
   const pending=(await api(path('/standalone-purchases'))).filter(p=>p.remaining_units>0);
   content.append(node('h2','Cancel outstanding purchase units'),form([field('purchase_operation_id','Purchase commitment','text',{options:pending.map(p=>({value:p.id,label:p.supplier+' · '+p.product+' · '+p.remaining_units+' outstanding'}))}),field('reason','Cancellation reason')],'Request cancellation approval',submit('PURCHASE_CANCELLATION')));
  }
  if(['admin','manager','procurement'].includes(role))content.append(node('h2','Purchase request'),form([field('offer_id','Offer','text',{options:offers.map(o=>({value:o.id,label:o.id+' · '+rupee(o.price_paise)}))}),field('quantity','Units','number',{min:1})],'Request purchase',submit('PROCUREMENT_DRAFT')));
  if(['admin','manager','logistics'].includes(role))content.append(node('h2','Shipment update'),form([field('shipment_id','Shipment','text',{options:shipments.map(s=>({value:s.id,label:s.id+' · '+s.status}))}),field('status','Status','text',{options:['IN_TRANSIT','DELAYED','DELIVERED'].map(v=>({value:v,label:v}))})],'Request shipment update',submit('SHIPMENT_STATUS')));
  const roles={PORTFOLIO_RECOVERY:['admin','manager','procurement'],PURCHASE_CANCELLATION:['admin','manager','procurement'],STANDALONE_RECEIPT:['admin','manager','warehouse'],PURCHASE_RECEIPT:['admin','manager','warehouse'],TRANSFER:['admin','manager','warehouse'],RECEIPT:['admin','manager','warehouse'],PROCUREMENT_DRAFT:['admin','manager','procurement'],SHIPMENT_STATUS:['admin','manager','logistics']};
  for(const op of (await records('operations')).filter(o=>o.kind!=='SHIPMENT_SCHEDULE')){
   const c=node('section',undefined,'plan');c.append(node('h2',op.kind+' · '+op.status),node('pre',JSON.stringify(op.payload,null,2)));
   if(op.status==='AWAITING_APPROVAL'&&['admin','finance'].includes(role)&&op.creator_id!==me.id)for(const action of ['approve','reject'])c.append(button(action,async()=>{await api(path('/operations/'+op.id+'/'+action),{});await render()}));
   if(op.status==='APPROVED'&&roles[op.kind]?.includes(role))c.append(button('Execute approved operation',async()=>{await api(path('/operations/'+op.id+'/execute'),{});await render()}));
   if(op.result)c.append(evidence(op.result));content.append(c);
  }return;
 }
 if(page==='transport-providers'){
  if(['admin','manager','logistics'].includes(org.role))content.append(form([field('name','Name'),field('capacity','Capacity','number',{min:1}),field('cost','Cost ₹','number',{step:.01}),field('lead_days','Lead days','number')],'Add transport provider',async d=>{d.cost_paise=Math.round(d.cost*100);delete d.cost;await api(path('/transport-providers'),d);await render()}));
  content.append(table(await records('transport-providers')));return;
 }
 if(page==='disruptions'){
  const manage=['admin','manager'].includes(org.role),triage=manage||['procurement','warehouse','logistics'].includes(org.role);
  if(['admin','manager','procurement'].includes(org.role))content.append(button('Detect disruptions',async()=>{await api(path('/disruptions/detect'),{});await render()}));
  const incidents=await api(path('/disruption-register')),members=manage?await api(path('/team-members')):[];
  for(const d of incidents){const c=node('section',undefined,'setup-card');c.append(node('h2',pretty(d.kind.toLowerCase())+' · '+d.customer),node('p',pretty(d.status.toLowerCase())+' · '+(d.assignee??'Unassigned')+(d.decision.escalated?' · Escalated':''),'note'));
   if(d.decision.reason)c.append(node('p',d.decision.reason));if(d.decision.resolution_basis)c.append(node('p','Resolution basis: '+pretty(d.decision.resolution_basis.toLowerCase())));
   const submit=action=>async data=>{await api(path('/disruptions/'+d.id+'/decision'),{action,...data});await render()};
   if(d.status!=='RESOLVED'){
    if(manage)c.append(form([field('assignee_id','Assigned member','text',{options:members.filter(m=>['admin','manager','procurement','warehouse','logistics'].includes(m.role)).map(m=>({value:m.user_id,label:(m.name??m.email??m.user_id)+' · '+m.role}))}),field('reason','Assignment reason','text',{maxLength:500})],'Assign incident',submit('assign')));
    if(triage&&!d.decision.escalated&&(manage||d.decision.assignee_id===me.id))c.append(form([field('reason','Escalation reason','text',{maxLength:500})],'Escalate incident',submit('escalate')));
    if(manage)c.append(form([field('reason','Resolution evidence or reference','text',{maxLength:500})],'Resolve incident',submit('resolve')));
   }content.append(c)
  }if(!incidents.length)content.append(node('p','No disruptions recorded.','empty-state'));return;
 }
 if(page==='customers'){
  const editable=['admin','manager','procurement'].includes(org.role);
  if(editable)content.append(form([field('name','Customer name'),field('code','Customer code')],'Create customer',async d=>{await api(path('/customers'),d);await render()}));
  const paged=await pageRecords('customers');content.append(pagination('customers',paged));
  for(const c of paged.items){
   let section=node('section',undefined,'plan');section.append(node('h2',c.name),node('p',c.code+' · '+(c.active?'Active':'Inactive')));
   if(editable)section.append(form([field('name','Name','text',{value:c.name}),field('code','Code','text',{value:c.code}),field('active','Status','text',{options:[{value:'true',label:'Active'},{value:'false',label:'Inactive'}]})],'Save changes',async d=>{d.active=d.active==='true';await api(path('/customers/'+c.id),d);await render()}));
   section.querySelector('select')?.setAttribute('data-current',String(c.active));if(section.querySelector('select'))section.querySelector('select').value=String(c.active);
   content.append(section);
  }return;
 }
 if(page==='plans'){let orders=await records('orders');if(['admin','manager','procurement'].includes(org.role))content.append(form([field('order_id','Order','text',{options:orders.filter(o=>o.status==='OPEN').map(o=>({value:o.id,label:o.customer+' · '+o.quantity+' units'}))})],'Calculate recovery proposal',async d=>{await api(path('/plans'),d);await render()}));for(let p of await records('plans')){let c=node('section',undefined,'plan');c.append(node('h2',p.status+' · '+p.proposal.solver_status),node('p','Demand: '+p.proposal.demand+' · Stock: '+p.proposal.available_allocated+' · Shortage: '+p.proposal.shortage+' · Procurement: '+rupee(p.proposal.procurement_cost_paise)),evidence(p.proposal));let a=node('div',undefined,'actions');if(p.status==='AWAITING_APPROVAL'&&p.creator_id===me.id&&['admin','manager','procurement'].includes(org.role)){a.append(node('p',p.proposal.auto_resume?'Approved internal execution is enabled.':'Manual execution after approval.','note'),button(p.proposal.auto_resume?'Require manual execution':'Allow automatic internal execution after approval',async()=>{await api(path('/plans/'+p.id+'/resume-policy'),{enabled:!p.proposal.auto_resume});await render()},true));}if(p.status==='AWAITING_APPROVAL'&&['admin','finance'].includes(org.role)&&p.creator_id!==me.id){for(let k of ['approve','reject'])a.append(button(k,async()=>{await api(path('/plans/'+p.id+'/'+k),{});await render()}))}if(['admin','manager','procurement'].includes(org.role)&&p.status==='APPROVED')a.append(button('Execute approved plan',async()=>{let r=await api(path('/plans/'+p.id+'/execute'),{});await render();status.textContent=r.verification?.verified?'Verified internal transactions.':'Plan '+r.plan.status}));if(p.status==='VERIFIED')a.append(button('Verify persisted records',async()=>{let r=await api(path('/plans/'+p.id+'/verify'));status.textContent=JSON.stringify(r,null,2)},true));c.append(a);content.append(c)}return}
 if(page==='tools'){let tools=await api(path('/tools')),orders=await records('orders');content.append(node('p','Select a real read-only business tool. Results use recorded business data and configured workflow capabilities.'));content.append(form([field('name','Tool','text',{options:tools.map(t=>({value:t.name,label:t.agent_group+' · '+t.name}))}),field('order_id','Order','text',{options:orders.map(o=>({value:o.id,label:o.customer+' · '+o.quantity}))})],'Execute tool',async d=>{let r=await api(path('/tools/execute'),{name:d.name,arguments:{order_id:d.order_id}});let old=$('tool-result');if(old)old.remove();let result=node('pre',JSON.stringify(r,null,2));result.id='tool-result';content.append(result)}));return}
 if(page==='simulations'){let orders=await records('orders');content.append(node('p','Adjust quantities, deadline or budget without modifying operational records. Scenario calculations are isolated from operational records.'));content.append(form([field('order_id','Order','text',{options:orders.map(o=>({value:o.id,label:o.customer+' · '+o.quantity}))}),field('quantity','Demand units','number',{required:false,min:1}),field('deadline_days','Deadline days','number',{required:false,min:1}),field('budget','Budget ₹','number',{required:false})],'Compare scenario',async d=>{if(d.budget!==undefined)d.budget_paise=d.budget*100;delete d.budget;let r=await api(path('/simulations'),d);let old=$('comparison');if(old)old.remove();let result=node('pre',JSON.stringify(r,null,2));result.id='comparison';content.append(result)}));return}
 let fields=null,role=org.role;let write=page==='warehouses'?['admin','manager','warehouse'].includes(role):['admin','manager','procurement'].includes(role);if(write&&['products','warehouses','suppliers'].includes(page)){fields=[field('name','Name')];if(page==='products')fields.push(field('sku','SKU'))}if(page==='inventory'&&['admin','manager','warehouse'].includes(role))fields=[field('product_id','Product','text',{options:opt(await records('products'))}),field('warehouse_id','Warehouse','text',{options:opt(await records('warehouses'))}),field('quantity','Total quantity','number')];if(page==='offers'&&['admin','manager','procurement'].includes(role))fields=[field('supplier_id','Supplier','text',{options:opt(await records('suppliers'))}),field('product_id','Product','text',{options:opt(await records('products'))}),field('price','Unit price ₹','number',{min:.01,step:.01}),field('capacity','Capacity','number'),field('lead_days','Lead days','number')];if(page==='orders'&&['admin','manager','procurement'].includes(role))fields=[field('customer_id','Customer','text',{options:opt((await records('customers')).filter(c=>c.active))}),field('product_id','Product','text',{options:opt(await records('products'))}),field('quantity','Quantity','number',{min:1}),field('deadline_days','Deadline days','number',{min:1})];if(fields){const panel=node('details',undefined,'setup-card');panel.open=true;const names={products:'Add product',suppliers:'Add supplier',inventory:'Record stock',offers:'Record quotation',orders:'Create customer order'};panel.append(node('summary',names[page]??'Add record'),form(fields,names[page]??'Save record',async d=>{if('price'in d){d.price_paise=Math.round(d.price*100);delete d.price}await api(path('/'+page),d);await render();status.textContent='Record saved.'}));content.append(panel)}
 const paged=pagingConfig[page]?await pageRecords(page):null;const rows=paged?paged.items:await records(page);if(paged)content.append(pagination(page,paged));if(page==='inventory'){const [products,warehouses]=await Promise.all([records('products'),records('warehouses')]);for(const row of rows){row.product=products.find(x=>x.id===row.product_id)?.name??'Unavailable product';row.warehouse=warehouses.find(x=>x.id===row.warehouse_id)?.name??'Unavailable warehouse';row.available=row.quantity-row.reserved;}}const panel=node('section',undefined,'setup-card');panel.append(node('h2',views[page]),node('p',rows.length+' records','note'),table(rows));content.append(panel);
 if(write&&['products','suppliers'].includes(page))for(const row of rows){const edit=node('details',undefined,'setup-card');let f=[field('name','Name','text',{value:row.name,maxLength:120})];if(page==='products')f.push(field('sku','SKU','text',{value:row.sku,maxLength:60}));else f.push(field('active','Status','text',{options:[{value:'true',label:'Active'},{value:'false',label:'Inactive'}]}));edit.append(node('summary','Edit '+row.name),form(f,'Save changes',async d=>{if('active'in d)d.active=d.active==='true';await api(path('/'+page+'/'+row.id),d);await render();status.textContent='Record updated.'}));if(page==='suppliers')edit.querySelector('select').value=String(row.active);content.append(edit)}
}
bind('login',async d=>{await api('/auth/login',d);await init(true);$('login').reset()});bind('register',async d=>{await api('/auth/register',d);await init(true);$('register').reset()});bind('organization',async d=>{let r=await api('/organizations',{name:d.name,budget_paise:Number(d.budget)*100,demo:true});org={id:r.id};page='dashboard';await init()});bind('accept',async d=>{let r=await api('/invitations/accept',d);org={id:r.org_id};page='dashboard';await init()});$('logout').addEventListener('click',()=>run($('logout'),async()=>{await api('/auth/logout',{});org=null;page='dashboard';await init()}));$('org').addEventListener('change',()=>{if(busy){$('org').value=org?.id??'';return}org=me.organizations.find(o=>o.id===$('org').value);resetRecordQuery();page='dashboard';buildNav();run($('org'),render)});status.textContent='Connecting to backend and checking session…';init().then(()=>{if(status.textContent==='Connecting to backend and checking session…')status.textContent=''}).catch(e=>status.textContent=e.message);

bind('request-reset',async d=>{let r=await api('/auth/request-password-reset',d);status.textContent=r.message});bind('reset-password',async d=>{await api('/auth/reset-password',d);status.textContent='Password reset. Sign in again.'});bind('request-verification',async()=>{await api('/auth/request-verification',{});status.textContent='Verification request processed.'});bind('verify-email',async d=>{await api('/auth/verify-email',d);status.textContent='Email verified.'});
