"""Command-line interface; core operation needs only Python."""
import argparse, html, json, pathlib, sys, urllib.request, random
from . import __version__, engine as e

def show_report(r):
 print(f"{r['id']} [{r['backend']}] {r['earned']}/{r['possible']}")
 for c in r['checks']:print(f"  {c['result']:10} {c['earned']}/{c['possible']} {c['label']}")
 if 'elapsed_seconds' in r:print(f"Elapsed: {r['elapsed_seconds']}s | Hints: {r['hints']}")
def start(id,replace=False):
 if (e.home()/'session.json').exists() and not e.load_state()['submitted'] and not replace:raise e.DrillError('Active session; submit it or explicitly use --replace')
 s=e.initial(id);e.save(s);return s
def shell():
 print(e.brief(e.load_state()));print('Local simulator. Type submit, hint, brief, or exit. No host shell execution.')
 while True:
  try:line=input('kubedrill> ').strip()
  except (EOFError,KeyboardInterrupt):print();return
  if line=='exit':return
  if not line:continue
  try:
   s=e.load_state()
   if line=='submit':show_report(e.submit(s));return
   if line=='hint':s['hints']+=1;e.save(s);print(e.scenario(s['id'])['hint']);continue
   if line=='brief':print(e.brief(s));continue
   print(e.command(s,line));e.save(s)
  except (e.DrillError,ValueError,KeyError,TypeError) as err:print('error:',err)
def dashboard(path):
 h=e.history();rows=''.join(f'<tr><td>{html.escape(str(r["id"]))}</td><td>{html.escape(str(r["backend"]))}</td><td>{r["earned"]}/{r["possible"]}</td></tr>' for r in h)
 bars=''
 for d,w in e.WEIGHTS.items():
  records=[r for r in h if r['domain']==d];pct=round(100*sum(r['earned'] for r in records)/sum(r['possible'] for r in records)) if records else 0
  bars+=f'<p>{d.title()} · {len(records)} attempts · {str(pct)+"%" if records else "No data"}<br><progress max="100" value="{pct}">{pct}%</progress></p>'
 path.write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>KubeDrill Progress</title><style>body{{font:16px system-ui;max-width:800px;margin:48px auto;padding:0 20px;color:#17243b;background:#f5f8fc}}section{{background:white;border:1px solid #d9e1ee;border-radius:12px;padding:24px;margin:18px 0}}h1{{color:#2456a6}}progress{{width:100%;height:18px;accent-color:#326ce5}}table{{width:100%;border-collapse:collapse}}td,th{{padding:10px;border-bottom:1px solid #ddd;text-align:left}}small{{color:#526077}}</style><h1>KubeDrill</h1><p>Local CKA practice · {len(h)} recorded attempts</p><section><h2>Domain performance</h2>{bars}<small>Practice scores combine simulated and live attempts; not official exam predictions.</small></section><section><h2>Attempt history</h2><table><thead><tr><th>Scenario</th><th>Backend</th><th>Score</th></tr></thead><tbody>{rows}</tbody></table></section></html>''',encoding='utf-8');return path

def recommend():
 h=e.history();avg={d:sum(r['earned'] for r in h if r['domain']==d)/sum(r['possible'] for r in h if r['domain']==d) for d in e.WEIGHTS if any(r['domain']==d for r in h)}
 d=min(e.WEIGHTS,key=lambda d:(avg.get(d,-1),-e.WEIGHTS[d]));return next(s['id'] for s in e.scenarios() if s['domain']==d)
def mentor(model,question):
 # fixed loopback, no proxy, no redirects; user installs and selects local model.
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*args,**kw):raise e.DrillError('Redirect refused')
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
 payload=json.dumps({'model':model,'stream':False,'prompt':'You are a CKA practice mentor. Explain only Kubernetes learning topics, never claim live execution, do not use recalled exam items. Do not grade. Question: '+question}).encode()
 req=urllib.request.Request('http://127.0.0.1:11434/api/generate',data=payload,headers={'Content-Type':'application/json'})
 try:
  with opener.open(req,timeout=120) as r:return json.load(r)['response']
 except (OSError,ValueError,KeyError) as err:raise e.DrillError('Local Ollama request failed: '+str(err)) from err

def main(argv=None):
 p=argparse.ArgumentParser(prog='kubedrill');p.add_argument('--version',action='version',version=__version__);sub=p.add_subparsers(dest='action',required=True)
 ls=sub.add_parser('list');ls.add_argument('--domain',choices=e.WEIGHTS);ls.add_argument('--difficulty',choices=['beginner','intermediate','advanced'])
 st=sub.add_parser('start');st.add_argument('id',nargs='?',default='CKA-TRB-001');st.add_argument('--replace',action='store_true');st.add_argument('--incident',action='store_true')
 cmd=sub.add_parser('run');cmd.add_argument('command',nargs=argparse.REMAINDER)
 for c in ['shell','brief','hint','submit','solution','progress','recommend','mock','mock-next','mock-results','live-grade','mcp']:sub.add_parser(c)
 da=sub.add_parser('dashboard');da.add_argument('--output',default='kubedrill-progress.html')
 me=sub.add_parser('mentor');me.add_argument('--model',required=True);me.add_argument('question')
 lv=sub.add_parser('live-start');lv.add_argument('id',default='CKA-TRB-001',nargs='?');lv.add_argument('--confirm-disposable',action='store_true')
 lc=sub.add_parser('live-cleanup');lc.add_argument('--confirm',action='store_true')
 a=p.parse_args(argv)
 try:
  if a.action=='list':
   for s in e.scenarios():
    if (not a.domain or s['domain']==a.domain) and (not a.difficulty or s['difficulty']==a.difficulty):print(f"{s['id']:12} {s['difficulty']:13} {s['domain']:16} {s['title']}")
  elif a.action=='start':
   if a.incident:print('Incident drill: minimize changes, preserve identity, verify recovery before closing the incident.')
   print(e.brief(start(a.id,a.replace)))
  elif a.action=='shell':shell()
  elif a.action=='run':
   s=e.load_state();line=' '.join(a.command) if len(a.command)==1 else __import__('shlex').join(a.command);print(e.command(s,line));e.save(s)
  elif a.action=='brief':print(e.brief(e.load_state()))
  elif a.action=='hint':
   s=e.load_state();s['hints']+=1;e.save(s);print(e.scenario(s['id'])['hint'])
  elif a.action=='submit':show_report(e.submit(e.load_state()))
  elif a.action=='solution':
   s=e.load_state()
   if not s['submitted']:raise e.DrillError('Submit before viewing solutions')
   print('\n'.join(e.scenario(s['id'])['solution']))
  elif a.action=='progress':print(json.dumps(e.history(),indent=2))
  elif a.action=='recommend':print(recommend())
  elif a.action=='dashboard':print(dashboard(pathlib.Path(a.output)))
  elif a.action=='mentor':
   # Explicitly independent of examiner session; never sends cluster or history.
   print(mentor(a.model,a.question))
  elif a.action=='mock':
   if (e.home()/'mock.json').exists() and not json.loads((e.home()/'mock.json').read_text())['finished']:raise e.DrillError('Mock already active')
   ids=[s['id'] for s in sorted(e.scenarios(),key=lambda s:-e.WEIGHTS[s['domain']])];s=start(ids[0]);e.write_json(e.home()/'mock.json',{'ids':ids,'index':0,'reports':[],'finished':False});print('Mini mock: 5 tasks, 51 minutes, 100 practice points; submit then mock-next.');print(e.brief(s))
  elif a.action in ('mock-next','mock-results'):
   m=json.loads((e.home()/'mock.json').read_text())
   if a.action=='mock-results':print(json.dumps({'finished':m['finished'],'earned':sum(r['earned'] for r in m['reports']),'possible':100,'reports':m['reports']},indent=2))
   else:
    if m['finished']:raise e.DrillError('Mock finished')
    s=e.load_state()
    if not s['submitted'] or s['id']!=m['ids'][m['index']]:raise e.DrillError('Submit current mock task first')
    m['reports'].append(s['report']);m['index']+=1;m['finished']=m['index']==len(m['ids'])
    if not m['finished']:print(e.brief(start(m['ids'][m['index']])))
    else:print('Mini mock complete:',sum(r['earned'] for r in m['reports']),'/100')
    e.write_json(e.home()/'mock.json',m)
  elif a.action.startswith('live-'):
   from . import live
   if a.action=='live-start':
    if not a.confirm_disposable:raise e.DrillError('Explicit --confirm-disposable required')
    print(live.start(a.id))
   elif a.action=='live-grade':show_report(live.grade())
   else:
    if not a.confirm:raise e.DrillError('Explicit --confirm required')
    print(live.cleanup())
  elif a.action=='mcp':
   from .mcp import serve
   serve()
  return 0
 except (e.DrillError,ValueError,KeyError,TypeError,OSError) as err:print('error:',err,file=sys.stderr);return 1
