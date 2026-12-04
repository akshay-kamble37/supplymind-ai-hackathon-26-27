"""Optional real-browser smoke test: python tests/browser_smoke.py.
Requires Python Playwright and Chromium; starts an isolated local server.
"""
import os, sys, subprocess, tempfile, time, urllib.request, socket
from pathlib import Path
from playwright.sync_api import sync_playwright

def run():
 with tempfile.TemporaryDirectory() as folder:
  with socket.socket() as sock: sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
  env={**os.environ,'DATABASE_URL':'sqlite:///'+str(Path(folder)/'browser.db'),'APP_ENV':'test'}
  root=Path(__file__).resolve().parents[1]; proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port)],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  base=f'http://127.0.0.1:{port}'
  try:
   for i in range(80):
    try: urllib.request.urlopen(base+'/api/v1/health/ready',timeout=1);break
    except Exception: time.sleep(.1)
   else: raise RuntimeError('Local server did not start')
   with sync_playwright() as p:
    import shutil
    browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox']); a=browser.new_page(); f=browser.new_page(); errors=[];a.on('pageerror',lambda e:errors.append(str(e)));f.on('pageerror',lambda e:errors.append(str(e)))
    def reg(page,name,email):
     page.goto(base);page.get_by_text('Create an account',exact=True).click();form=page.locator('#register');form.get_by_label('Name',exact=True).fill(name);form.get_by_label('Email',exact=True).fill(email);form.get_by_label('Password (12 or more characters)',exact=True).fill('local-demo-password-123');form.get_by_role('button',name='Register').click();page.get_by_text('Create a demo organization or accept an invitation').wait_for()
    reg(a,'Administrator','admin@example.test');a.get_by_text('New organization',exact=True).click();a.locator('#organization').get_by_label('Name').fill('Electronics demo');a.get_by_role('button',name='Create demo organization').click();a.get_by_role('button',name='Load laptop disruption example').click();a.get_by_text('Demonstration records created.').wait_for()
    a.get_by_role('button',name='Team invitations').click();a.get_by_label('Staff email').fill('finance@example.test');a.get_by_label('Role',exact=True).select_option('finance');a.get_by_role('button',name='Create invitation').click();a.get_by_text('Invitation code (valid 24 hours):').wait_for();token=a.locator('#status').inner_text().split(': ',1)[1]
    reg(f,'Finance reviewer','finance@example.test');f.get_by_text('Accept staff invitation',exact=True).click();f.get_by_label('Invitation code').fill(token);f.get_by_role('button',name='Join organization').click();f.get_by_role('button',name='Recovery & approvals').wait_for()
    a.get_by_role('button',name='Recovery & approvals').click();a.get_by_role('button',name='Calculate recovery proposal').click();a.get_by_text('AWAITING_APPROVAL · OPTIMAL').wait_for();f.get_by_role('button',name='Recovery & approvals').click();f.get_by_role('button',name='approve',exact=True).click();f.get_by_text('APPROVED · OPTIMAL').wait_for();a.get_by_role('button',name='Control tower').click();a.get_by_role('button',name='Recovery & approvals').click();a.get_by_role('button',name='Execute approved plan').click();a.get_by_text('VERIFIED · OPTIMAL').wait_for();a.get_by_role('button',name='Verify persisted records').click();a.get_by_text('"verified": true',exact=False).wait_for();a.get_by_role('button',name='Tool console').click();a.get_by_role('button',name='Execute tool').click();a.locator('#tool-result').wait_for();assert 'trace_id' in a.locator('#tool-result').inner_text();assert not errors,errors;browser.close();print('Browser smoke PASS: signup, organization, invitation, approval, execution, verification, tool console')
  finally: proc.terminate();proc.wait(timeout=10)
if __name__=='__main__': run()
