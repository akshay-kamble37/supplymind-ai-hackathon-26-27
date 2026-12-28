"""Browser regression test of both UI implementations against disposable local data.

Run after npm install and SUPPLYMIND_BACKEND_URL=http://127.0.0.1:8765 npm run build
in frontend/. No hosted credentials or database are used.
"""
import os,sys,subprocess,tempfile,time,urllib.request,re,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
BACKEND='http://127.0.0.1:8765'
FRONTEND='http://127.0.0.1:8766'

def ready(url,proc):
    for _ in range(160):
        if proc.poll() is not None:raise RuntimeError('Server exited before readiness')
        try:
            with urllib.request.urlopen(url,timeout=1) as response:
                if response.status==200:return
        except Exception:time.sleep(.25)
    raise RuntimeError('Server readiness timed out')

def nav(page,label):
    page.locator('nav[aria-label="Main navigation"] button').filter(has_text=re.compile(re.escape(label)+'$')).click()
def tab(page,label):
    page.locator('[aria-label="Section pages"]').get_by_role('button',name=label,exact=True).click()
def fill_form(page,button,fields):
    form=page.locator('form').filter(has=page.get_by_role('button',name=button,exact=True)).first
    for label,value in fields.items():form.get_by_label(label,exact=True).fill(value)
    form.get_by_role('button',name=button,exact=True).click()
def wait_ui(page):
    expect(page.locator('body')).not_to_have_attribute('aria-busy','true',timeout=20000)
    expect(page.locator('.loading-panel')).to_have_count(0,timeout=20000)
def audit_accessibility(page,label):
    axe=ROOT/'frontend'/'node_modules'/'axe-core'/'axe.min.js'
    if not axe.is_file():raise RuntimeError(f'axe-core is not installed: {axe}')
    asset='/axe.min.js' if ':8766' in page.url else '/static/axe.min.js'
    origin='/'.join(page.url.split('/')[:3])
    page.add_script_tag(url=origin+asset)
    result=page.evaluate("""async () => {
      const report = await axe.run(document, {
        runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}
      });
      return {
        passes: report.passes.length,
        violations: report.violations.map(v => ({
          id: v.id, impact: v.impact, help: v.help,
          nodes: v.nodes.slice(0, 8).map(n => ({
            target: n.target, summary: n.failureSummary
          }))
        }))
      };
    }""")
    serious=[v for v in result['violations'] if v['impact'] in ('critical','serious')]
    print(f'A11Y {label}: {result["passes"]} rules passed; {len(result["violations"])} violations; {len(serious)} serious/critical',flush=True)
    if serious:raise AssertionError(f'{label} accessibility violations: {serious}')

def browser_flow(browser,url,tag):
    context=browser.new_context(viewport={'width':1440,'height':900})
    warehouse_group='Products & partners' if tag=='render' else 'Inventory'
    warehouse_tab='Warehouses'
    page=context.new_page();errors=[];http_errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.on('response',lambda response:http_errors.append((response.status,response.url)) if '/api/v1/' in response.url and response.status>=400 and '/auth/me' not in response.url else None)
    page.goto(url,wait_until='networkidle')
    expect(page.get_by_text('Workspace 0.3.1',exact=False)).to_be_visible()
    # Use local, fictitious accounts and business records only.
    page.locator('summary').filter(has_text=re.compile('^(Create an account|Register)$')).click()
    form=page.locator('form').filter(has=page.get_by_role('button',name='Register',exact=True)).first
    form.get_by_label('Name',exact=True).fill('Local reviewer '+tag)
    form.get_by_label('Email',exact=True).fill(tag+'@example.test')
    form.locator('input[type=password]').fill('local-test-password-12345')
    form.get_by_role('button',name='Register',exact=True).click()
    expect(page.get_by_role('heading',name='Set up your workspace')).to_be_visible(timeout=20000)
    page.get_by_text('Create an organization',exact=True).click()
    fill_form(page,'Create organization',{'Name':'Local operations '+tag,'Budget (₹)' if tag=='render' else 'Budget ₹':'500000'})
    expect(page.locator('nav[aria-label="Main navigation"] button')).to_have_count(11,timeout=20000)
    wait_ui(page)
    expect(page.get_by_text('Open orders',exact=True)).to_be_visible()
    assert not page.get_by_role('button',name=re.compile('Load .* (example|dataset)',re.I)).count()
    expect(page.locator('.workflow-guide')).to_be_visible()
    page.locator('.workflow-guide summary').click()
    expect(page.locator('.workflow-links').get_by_role('button',name='3. Create product',exact=True)).to_have_count(1)
    page.locator('.workflow-links').get_by_role('button',name='3. Create product',exact=True).click()
    wait_ui(page)
    expect(page.get_by_role('heading',level=1,name='Product catalog',exact=True)).to_be_visible()
    expect(page.locator('.workflow-guide')).to_have_count(0)
    nav(page,'Overview');wait_ui(page);page.locator('.workflow-guide summary').click();page.locator('.workflow-links').get_by_role('button',name='4. Create warehouse',exact=True).click();wait_ui(page)
    expect(page.get_by_role('heading',name='Warehouse directory')).to_be_visible()
    fill_form(page,'Create warehouse',{'Warehouse name':'North distribution center'})
    expect(page.get_by_role('heading',name='North distribution center')).to_be_visible(timeout=20000)
    page.get_by_text('Edit warehouse',exact=True).click()
    fill_form(page,'Save changes',{'Warehouse name':'North logistics center'})
    expect(page.get_by_role('heading',name='North logistics center')).to_be_visible(timeout=20000)
    wait_ui(page)
    nav(page,'Products & partners');wait_ui(page);tab(page,'Product catalog');wait_ui(page)
    fill_form(page,'Add product' if tag=='render' else 'Create product',{'Name' if tag=='render' else 'Product name':'Test component','SKU':'LOCAL-001'})
    expect(page.get_by_role('cell',name='Test component',exact=True)).to_be_visible(timeout=20000)
    wait_ui(page)
    page.get_by_text('Search and filter records',exact=True).click()
    search=page.get_by_label('Search records',exact=True)
    search.fill('Test component')
    page.get_by_role('button',name='Apply filters',exact=True).click()
    wait_ui(page)
    expect(page.get_by_role('cell',name='Test component',exact=True)).to_be_visible()
    nav(page,'Inventory');wait_ui(page);tab(page,'Stock overview');wait_ui(page)
    stock=page.locator('form').filter(has=page.get_by_role('button',name='Record stock' if tag=='render' else 'Save stock',exact=True)).first
    stock.get_by_label('Product',exact=True).select_option(label='Test component')
    stock.get_by_label('Warehouse',exact=True).select_option(label='North logistics center')
    stock.get_by_label('Total quantity' if tag=='render' else 'Quantity',exact=True).fill('120')
    stock.get_by_role('button',name='Record stock' if tag=='render' else 'Save stock',exact=True).click()
    expect(page.get_by_role('row').filter(has=page.get_by_role('cell',name='Test component',exact=True)).get_by_role('cell',name='120',exact=True).first).to_be_visible(timeout=20000)
    wait_ui(page);nav(page,warehouse_group);wait_ui(page);tab(page,warehouse_tab);wait_ui(page)
    expect(page.get_by_text('1 product lines · 120 available · 0 reserved',exact=True)).to_be_visible()
    # Existing account must sign in after logout, and in a fresh browser context.
    page.get_by_role('button',name='Sign out',exact=True).click()
    expect(page.get_by_role('button',name='Sign in',exact=True)).to_be_visible(timeout=20000)
    fill_form(page,'Sign in',{'Email':tag+'@example.test','Password':'local-test-password-12345'})
    expect(page.locator('nav[aria-label="Main navigation"] button')).to_have_count(11,timeout=20000)
    wait_ui(page)
    audit_accessibility(page,tag+' authenticated overview')
    nav(page,warehouse_group);wait_ui(page);tab(page,warehouse_tab);wait_ui(page)
    audit_accessibility(page,tag+' warehouse directory')
    nav(page,'Logistics');wait_ui(page);tab(page,'Route planning');wait_ui(page)
    audit_accessibility(page,tag+' route planning')
    context.close()
    context=browser.new_context(viewport={'width':1440,'height':900})
    page=context.new_page()
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.on('response',lambda response:http_errors.append((response.status,response.url)) if '/api/v1/' in response.url and response.status>=400 and '/auth/me' not in response.url else None)
    page.goto(url,wait_until='networkidle')
    fill_form(page,'Sign in',{'Email':tag+'@example.test','Password':'local-test-password-12345'})
    expect(page.locator('nav[aria-label="Main navigation"] button')).to_have_count(11,timeout=20000)
    wait_ui(page);nav(page,warehouse_group);wait_ui(page);tab(page,warehouse_tab);wait_ui(page)
    expect(page.get_by_role('heading',name='North logistics center')).to_be_visible(timeout=20000)
    expect(page.get_by_text('1 product lines · 120 available · 0 reserved',exact=True)).to_be_visible()
    nav(page,'Logistics');wait_ui(page);tab(page,'Route planning');wait_ui(page)
    fill_form(page,'Save route matrix',{'Matrix name':'Local route','Vehicle capacity':'10','Deadline minutes':'60','Depot name':'Main depot','Stop 2 name':'Customer stop','Stop 2 demand':'5','Travel minutes 1 to 2':'12','Travel minutes 2 to 1':'15'})
    expect(page.get_by_role('heading',name='Local route',exact=True)).to_be_visible(timeout=20000)
    wait_ui(page)
    page.get_by_role('button',name='Optimize route',exact=True).click()
    expect(page.get_by_text('27 travel minutes',exact=True)).to_be_visible(timeout=20000)
    wait_ui(page)
    # Visit every exposed contextual page, checking navigation and API errors.
    visited=[]
    for group in ('Overview','Getting started','Products & partners','Inventory','Orders','Procurement','AI planning','Approvals','Logistics','Analytics','Administration'):
        nav(page,group);wait_ui(page)
        tabs=page.locator('[aria-label="Section pages"] button')
        names=tabs.all_text_contents()
        for name in names:
            tab(page,name.strip());wait_ui(page)
            expect(page.get_by_role('heading',level=1)).to_have_text(name.strip(),timeout=15000)
            visited.append(name.strip())
    # Exercise narrow phones, common phones, tablet and compact desktop widths.
    for width,height in ((320,740),(360,800),(390,844),(430,932),(768,1024),(1024,768)):
        page.set_viewport_size({'width':width,'height':height})
        if width==320 and tag=='next':
            toggle=page.get_by_role('button',name='Open navigation menu',exact=True)
            if toggle.is_visible(): toggle.click()
        nav(page,warehouse_group);wait_ui(page);tab(page,warehouse_tab);wait_ui(page)
        expect(page.get_by_role('heading',name='Warehouse directory')).to_be_visible()
        overflow=page.evaluate('({viewport:window.innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth})')
        assert overflow['document']<=width+1 and overflow['body']<=width+1, f'{width}px viewport has horizontal document overflow: {overflow}'
        for selector in ('header','nav[aria-label="Main navigation"]','[aria-label="Section pages"]','main','h1:visible'):
            element=page.locator(selector).first
            if element.is_visible():
                box=element.bounding_box()
                assert box and box['x']>=-3 and box['x']+box['width']<=width+3, f'{width}px viewport element exceeds viewport: {selector} {box}'
    if tag=='render':
        # The separately served intelligence workspace is part of the legacy frontend too.
        page.goto(url+'/static/intelligence.html',wait_until='networkidle')
        expect(page.get_by_role('heading',name='Intelligence Workspace')).to_be_visible()
        expect(page.locator('#intel-status')).to_be_visible()
        audit_accessibility(page,'legacy intelligence workspace')
        assert page.locator('button:not([type])').count()==0, 'Intelligence workspace controls must declare button type explicitly'
        for width,height in ((320,740),(360,800),(390,844),(768,1024)):
            page.set_viewport_size({'width':width,'height':height})
            overflow=page.evaluate('({viewport:window.innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth})')
            assert overflow['document']<=width+1 and overflow['body']<=width+1, f'Intelligence workspace overflows at {width}px: {overflow}'
            for selector in ('header','main','.intel-grid'):
                box=page.locator(selector).first.bounding_box()
                assert box and box['x']>=-3 and box['x']+box['width']<=width+3, f'Intelligence workspace element exceeds {width}px: {selector} {box}'
    if tag=='next':
        assert page.locator('button:not([type])').count()==0, 'Next.js controls must declare button type explicitly'
    assert not errors,errors
    assert not http_errors,http_errors
    print(f'{tag}: PASS — registration, existing-account re-login, organization, 11 groups, warehouse create/edit, stock, {len(visited)} contextual pages, responsive layout'+(', intelligence workspace' if tag=='render' else ''),flush=True)
    context.close()

def main():
    with tempfile.TemporaryDirectory() as tmp:
        axe_source=ROOT/'frontend'/'node_modules'/'axe-core'/'axe.min.js'
        if not axe_source.is_file():raise RuntimeError('axe-core dependency is missing')
        axe_targets=[ROOT/'frontend'/'public'/'axe.min.js',ROOT/'app'/'static'/'axe.min.js']
        for target in axe_targets:
            if target.exists():raise RuntimeError(f'Refusing to overwrite existing test asset: {target}')
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(axe_source,target)
        env={**os.environ,'APP_ENV':'test','DATABASE_URL':'sqlite:///'+(Path(tmp)/'ui.db').as_posix(),'SUPPLYMIND_BACKEND_URL':BACKEND,'RENDER':'false','ENABLE_LOCAL_MODEL':'false','ENABLE_ACCOUNT_EMAIL':'false','REQUIRE_VERIFIED_EMAIL':'false','ENABLE_EMBEDDED_WORKER':'false','ENABLE_HOSTED_MCP':'false','ENABLE_WORKFLOW_WORKER':'false','PYTHONUTF8':'1'}
        try:
            with open(Path(tmp)/'backend.log','w+',encoding='utf-8',errors='replace') as backlog,open(Path(tmp)/'frontend.log','w+',encoding='utf-8',errors='replace') as frontlog:
                backend=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8765'],cwd=ROOT,env=env,stdout=backlog,stderr=backlog)
                frontend=None
                try:
                    ready(BACKEND+'/api/v1/health/ready',backend)
                    frontend=subprocess.Popen(['node','node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port','8766'],cwd=ROOT/'frontend',env=env,stdout=frontlog,stderr=frontlog)
                    ready(FRONTEND,frontend)
                    with sync_playwright() as p:
                        browser=p.chromium.launch()
                        browser_flow(browser,BACKEND,'render')
                        browser_flow(browser,FRONTEND,'next')
                        browser.close()
                except Exception:
                    for log in (backlog,frontlog):
                        log.flush();log.seek(0);print(log.read()[-7000:])
                    raise
                finally:
                    for proc in (frontend,backend):
                        if proc:proc.terminate();proc.wait(timeout=15)
        finally:
            for target in axe_targets:
                target.unlink(missing_ok=True)
if __name__=='__main__':main()
