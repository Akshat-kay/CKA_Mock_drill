"""Opt-in disposable kind lab. Never reads or changes the user's default kubeconfig."""
import json, os, pathlib, secrets, shutil, subprocess, tempfile, re
from .engine import DrillError,home,scenario,write_json,history

def run(args,stdin=None,timeout=120):
 try:return subprocess.run(args,input=stdin,text=True,capture_output=True,timeout=timeout,check=False)
 except (OSError,subprocess.TimeoutExpired) as e:raise DrillError(str(e)) from e
def checked(args,stdin=None,timeout=120):
 r=run(args,stdin,timeout)
 if r.returncode:raise DrillError((r.stderr or r.stdout).strip() or 'Command failed')
 return r.stdout
def meta_path():return home()/'live.json'
def guard():
 try:m=json.loads(meta_path().read_text())
 except FileNotFoundError:raise DrillError('No owned lab. Run live-start first.')
 name=m['name'];path=home()/f'{name}.kubeconfig'
 if not re.fullmatch(r'kubedrill-[a-f0-9]{12}',name) or not path.is_file():raise DrillError('Invalid owned lab metadata')
 if name not in checked(['kind','get','clusters']).splitlines():raise DrillError('Owned kind cluster missing')
 cfg=json.loads(checked(['kubectl','--kubeconfig',str(path),'config','view','-o','json']))
 if cfg.get('current-context')!='kind-'+name or len(cfg.get('clusters',[]))!=1 or cfg['clusters'][0]['cluster']['server']!=m.get('server'):raise DrillError('Kubeconfig identity mismatch')
 return m,path

def kc(m,path,*args):return ['kubectl','--kubeconfig',str(path),'--context','kind-'+m['name'],*args]
def start(id):
 sc=scenario(id)
 if not sc.get('live'):raise DrillError('Live mode currently supports CKA-TRB-001 only')
 if meta_path().exists():raise DrillError('Existing lab; clean up first')
 for bin in ('docker','kind','kubectl'):
  if not shutil.which(bin):raise DrillError('Missing prerequisite: '+bin)
 checked(['docker','info'],timeout=30);home().mkdir(parents=True,exist_ok=True)
 name='kubedrill-'+secrets.token_hex(6);path=home()/f'{name}.kubeconfig'
 if name in checked(['kind','get','clusters']).splitlines():raise DrillError('Unexpected name collision')
 try:
  checked(['kind','create','cluster','--name',name,'--kubeconfig',str(path),'--wait','120s'],timeout=300)
  os.chmod(path,0o600);cfg=json.loads(checked(['kubectl','--kubeconfig',str(path),'config','view','-o','json']))
  m={'name':name,'id':id,'server':cfg['clusters'][0]['cluster']['server']};write_json(meta_path(),m);m,path=guard()
  items=[{'apiVersion':'v1','kind':'Namespace','metadata':{'name':'payments'}}]
  for r in sc['resources']:
   r=json.loads(json.dumps(r));r.pop('status',None)
   if r['kind']=='Service':r['spec'].pop('clusterIP',None)
   items.append(r)
  checked(kc(m,path,'apply','-f','-'),json.dumps({'apiVersion':'v1','kind':'List','items':items}));checked(kc(m,path,'-n','payments','wait','--for=condition=Ready','pod','--all','--timeout=180s'),timeout=200)
  service=json.loads(checked(kc(m,path,'-n','payments','get','svc','checkout','-o','json')));m['uid']=service['metadata']['uid'];m['ip']=service['spec']['clusterIP'];m['pods']={r['metadata']['name']:r['metadata']['uid'] for r in json.loads(checked(kc(m,path,'-n','payments','get','pods','-o','json')))['items']};write_json(meta_path(),m)
  return f"Lab ready. Run all candidate commands using:\n  kubectl --kubeconfig '{path}' --context kind-{name} -n payments ...\n{sc['brief']}"
 except Exception as e:
  raise DrillError(f'Lab setup failed: {e}. A partial kind cluster may exist: {name}. Inspect with kind get clusters; remove only that named cluster if needed.') from e

def grade():
 m,path=guard();s=json.loads(checked(kc(m,path,'-n','payments','get','svc','checkout','-o','json')));pods=json.loads(checked(kc(m,path,'-n','payments','get','pods','-o','json')))['items'];original=all(any(p['metadata']['name']==n and p['metadata']['uid']==uid for p in pods) for n,uid in m['pods'].items());identity=s['metadata']['uid']==m['uid'] and s['spec']['clusterIP']==m['ip'] and original
 slices=json.loads(checked(kc(m,path,'-n','payments','get','endpointslices','-l','kubernetes.io/service-name=checkout','-o','json')))['items'];ready={e.get('targetRef',{}).get('name') for sl in slices for e in sl.get('endpoints',[]) if e.get('conditions',{}).get('ready') is True}
 probe=run(kc(m,path,'-n','payments','exec','probe','--','wget','-T','5','-O-','http://checkout.payments.svc.cluster.local:8080'),timeout=20)
 checks=[('Selector and both ready backends',8,s['spec'].get('selector')=={'app':'checkout'} and ready=={'checkout-a','checkout-b'}),('Backend port',7,any(p['port']==8080 and p['targetPort']==80 for p in s['spec']['ports'])),('Service identity, port and original Pods',5,identity and any(p['port']==8080 for p in s['spec']['ports'])),('HTTP probe (grader executed)',10,probe.returncode==0 and 'Welcome to nginx' in probe.stdout)]
 report={'id':m['id'],'domain':'troubleshooting','backend':'live','earned':sum(p for _,p,ok in checks if ok),'possible':30,'checks':[{'label':l,'possible':p,'earned':p if ok else 0,'result':'pass' if ok else 'fail'} for l,p,ok in checks]};h=history();h.append(report);write_json(home()/'history.json',h);return report

def cleanup():
 m,path=guard();checked(['kind','delete','cluster','--name',m['name']],timeout=180);path.unlink(missing_ok=True);meta_path().unlink();return 'Owned kind lab removed.'
