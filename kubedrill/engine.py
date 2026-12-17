"""Bounded deterministic practice model. Never executes user commands on the host."""
import copy, json, pathlib, shlex, time, os, tempfile, re
from urllib.parse import urlsplit
DATA=pathlib.Path(__file__).parent/'scenarios'
ALIASES={'po':'Pod','pod':'Pod','pods':'Pod','svc':'Service','service':'Service','services':'Service','deploy':'Deployment','deployment':'Deployment','deployments':'Deployment','netpol':'NetworkPolicy','networkpolicy':'NetworkPolicy','networkpolicies':'NetworkPolicy','role':'Role','roles':'Role','rolebinding':'RoleBinding','rolebindings':'RoleBinding','sa':'ServiceAccount','serviceaccount':'ServiceAccount','serviceaccounts':'ServiceAccount','pv':'PersistentVolume','persistentvolume':'PersistentVolume','persistentvolumes':'PersistentVolume','pvc':'PersistentVolumeClaim','persistentvolumeclaim':'PersistentVolumeClaim','persistentvolumeclaims':'PersistentVolumeClaim','ep':'EndpointSlice','endpoints':'EndpointSlice','endpointslice':'EndpointSlice','endpointslices':'EndpointSlice','ns':'Namespace','namespace':'Namespace','namespaces':'Namespace'}
WEIGHTS={'troubleshooting':30,'architecture':25,'networking':20,'workloads':15,'storage':10}
class DrillError(Exception):pass

def scenarios():return [json.loads(f.read_text()) for f in sorted(DATA.glob('*.json'))]
def scenario(id):
 for s in scenarios():
  if s['id']==id:return s
 raise DrillError('Unknown scenario ID')
def home():return pathlib.Path(os.environ.get('KUBEDRILL_HOME',str(pathlib.Path.home()/'.kubedrill'))).expanduser()
def write_json(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.tmp-')
 try:
  with os.fdopen(fd,'w') as f:json.dump(data,f,indent=2);f.write('\n')
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def load_state():
 try:return json.loads((home()/'session.json').read_text())
 except FileNotFoundError:raise DrillError('No session. Run start first.')
def save(s):write_json(home()/'session.json',s)
def history():
 p=home()/'history.json'
 return json.loads(p.read_text()) if p.exists() else []
def initial(id):
 sc=scenario(id);return {'id':id,'resources':copy.deepcopy(sc['resources']),'observed':[],'hints':0,'start':time.time(),'submitted':False,'revision':0}
def brief(s):
 sc=scenario(s['id']);return f"{sc['id']} | {sc['title']} | {sc['difficulty']} | {sc['minutes']} min | {sc['points']} pts\n{sc['brief']}\nSimulation only; use supported kubectl commands. Submit when ready."
def find(s,k,n,ns):return next((x for x in s['resources'] if x['kind']==k and x['metadata']['name']==n and x['metadata'].get('namespace','')==ns),None)
def matches(labels,selector):return all(labels.get(k)==v for k,v in selector.items())
def value(obj,path):
 try:
  for k in path.split('.'):obj=obj[int(k)] if isinstance(obj,list) else obj[k]
  return obj
 except (KeyError,IndexError,TypeError,ValueError):return None
def merge(a,b):
 if not isinstance(b,dict):return copy.deepcopy(b)
 if not isinstance(a,dict):a={}
 for k,v in b.items():
  if v is None:a.pop(k,None)
  else:a[k]=merge(a.get(k),v)
 return a
def patch(obj,changes,typ):
 out=copy.deepcopy(obj)
 if typ=='json':
  for op in changes:
   if op['op'] not in ('add','replace','remove'):raise DrillError('Unsupported JSON patch operation')
   parts=[p.replace('~1','/').replace('~0','~') for p in op['path'].split('/')[1:]]
   if not parts:raise DrillError('Root replacement not supported')
   parent=out
   for p in parts[:-1]:parent=parent[int(p)] if isinstance(parent,list) else parent[p]
   key=int(parts[-1]) if isinstance(parent,list) else parts[-1]
   if op['op']=='remove':del parent[key]
   elif isinstance(parent,list) and op['op']=='add':parent.insert(key,op['value'])
   else:parent[key]=op['value']
 elif typ=='merge':out=merge(out,changes)
 elif typ=='strategic' and obj['kind']=='Service' and isinstance(changes,dict):
  changes=copy.deepcopy(changes);ports=changes.get('spec',{}).get('ports')
  if ports is not None:
   existing=copy.deepcopy(obj['spec']['ports'])
   for incoming in ports:
    match=next((i for i,p in enumerate(existing) if p['port']==incoming.get('port')),None)
    if match is None:existing.append(incoming)
    else:existing[match]=merge(existing[match],incoming)
   changes['spec']['ports']=existing
  out=merge(out,changes)
 else:raise DrillError('Use --type=merge or --type=json (Service also supports a limited strategic patch)')
 if out.get('metadata')!=obj.get('metadata') or out.get('kind')!=obj.get('kind') or out.get('apiVersion')!=obj.get('apiVersion'):raise DrillError('Identity changes are not supported')
 if obj['kind']=='Service' and out['spec'].get('clusterIP')!=obj['spec'].get('clusterIP'):raise DrillError('ClusterIP is immutable')
 return out

def backends(s,svc):return [p for p in s['resources'] if p['kind']=='Pod' and p['metadata']['namespace']==svc['metadata']['namespace'] and svc['spec'].get('selector') and matches(p['metadata'].get('labels',{}),svc['spec']['selector'])]
def policy_allows(s,src,dst,port):
 policies=[p['spec'] for p in s['resources'] if p['kind']=='NetworkPolicy' and p['metadata']['namespace']==dst['metadata']['namespace'] and matches(dst['metadata'].get('labels',{}),p['spec']['podSelector'].get('matchLabels',{})) and 'Ingress' in p['spec'].get('policyTypes',['Ingress'])]
 if not policies:return True
 for p in policies:
  for rule in p.get('ingress',[]):
   if rule.get('ports') and not any(x.get('port',port)==port and x.get('protocol','TCP')=='TCP' for x in rule['ports']):continue
   if not rule.get('from'):return True
   for peer in rule['from']:
    if set(peer)-{'namespaceSelector','podSelector'}:continue
    ns=src['metadata']['namespace']; nsel=peer.get('namespaceSelector'); psel=peer.get('podSelector')
    if nsel is not None and not matches({'kubernetes.io/metadata.name':ns},nsel.get('matchLabels',{})):continue
    if nsel is None and psel is not None and ns!=dst['metadata']['namespace']:continue
    if psel is not None and not matches(src['metadata'].get('labels',{}),psel.get('matchLabels',{})):continue
    return True
 return False

def connectivity(s,ns,source,target,port):
 src=find(s,'Pod',source,ns)
 if not src:return 'missing source'
 dst=next((p for p in s['resources'] if p['kind']=='Pod' and value(p,'status.podIP')==target),None)
 if dst:dest=[dst];targetport=port
 else:
  parts=target.rstrip('.').split('.'); valid=len(parts) in (1,2) or parts[2:] in (['svc'],['svc','cluster','local']); svc=next((r for r in s['resources'] if r['kind']=='Service' and (r['spec']['clusterIP']==target or (valid and parts[0]==r['metadata']['name'] and (parts[1] if len(parts)>1 else ns)==r['metadata']['namespace']))),None)
  if not svc:return 'DNS failure'
  match=next((p for p in svc['spec']['ports'] if p['port']==port),None)
  if not match:return 'refused'
  dest=backends(s,svc);targetport=match['targetPort']
 if not dest:return 'refused'
 if not all(targetport in [p['containerPort'] for c in d['spec']['containers'] for p in c.get('ports',[])] for d in dest):return 'refused'
 if not all(policy_allows(s,src,d,targetport) for d in dest):return 'timeout'
 return 'ok'
def auth(s,verb):
 role=find(s,'Role','reader','ops');binding=find(s,'RoleBinding','reader','ops')
 if not role or not binding or binding.get('roleRef',{}).get('name')!='reader' or not any(x.get('name')=='reporter' and x.get('namespace')=='ops' for x in binding.get('subjects',[])):return False
 return any(('' in r['apiGroups'] or '*' in r['apiGroups']) and ('pods' in r['resources'] or '*' in r['resources']) and (verb in r['verbs'] or '*' in r['verbs']) for r in role.get('rules',[]))
def bound(s):
 pv=find(s,'PersistentVolume','data-pv','');pvc=find(s,'PersistentVolumeClaim','data','storage')
 if not pv or not pvc:return False
 try:return pv['spec']['storageClassName']==pvc['spec']['storageClassName'] and set(pvc['spec']['accessModes'])<=set(pv['spec']['accessModes']) and int(pv['spec']['capacity']['storage'].removesuffix('Gi'))>=int(pvc['spec']['resources']['requests']['storage'].removesuffix('Gi'))
 except (KeyError,ValueError):return False

def grade(s):
 sc=scenario(s['id']);rows=[]
 for c in sc['checks']:
  if 'probe' in c:
   p=c['probe'];targets=[p['target']]+c.get('direct',[]); expected='ok' if p['allowed'] else 'timeout'
   ok=all(connectivity(s,p['namespace'],p['source'],t,p['port'])==expected for t in targets)
   evidence=all([p['namespace'],p['source'],t,p['port'],expected,s['revision']] in s['observed'] for t in targets)
   result='pass' if ok and evidence else 'unverified' if ok else 'fail'
  elif 'auth' in c:
   role=find(s,'Role','reader','ops');least=all(set(r['apiGroups'])=={''} and set(r['resources'])=={'pods'} and set(r['verbs'])<={'get','list'} for r in role['rules'])
   result='pass' if auth(s,c['auth']['verb'])==c['auth']['allowed'] and (c['auth']['verb']!='delete' or least) else 'fail'
  elif 'binding' in c:result='pass' if bound(s) else 'fail'
  else:result='pass' if value(find(s,c['resource'],c['name'],c['namespace']),c['path'])==c['equals'] else 'fail'
  rows.append({'label':c['label'],'result':result,'earned':c['points'] if result=='pass' else 0,'possible':c['points']})
 return {'id':s['id'],'domain':sc['domain'],'earned':sum(r['earned'] for r in rows),'possible':sc['points'],'elapsed_seconds':max(0,int(time.time()-s['start'])),'hints':s['hints'],'checks':rows,'backend':'simulation'}

def validate_mutation(old,new):
 k=old['kind']; permitted={'Service':{'selector','ports'},'NetworkPolicy':{'ingress'},'Deployment':{'replicas','template'},'PersistentVolume':{'storageClassName','persistentVolumeReclaimPolicy'}}
 if k=='Role':
  if any(old.get(x)!=new.get(x) for x in set(old)|set(new) if x!='rules'):raise DrillError('Only Role rules may change')
  for r in new['rules']:
   if set(r)!={'apiGroups','resources','verbs'} or not all(isinstance(r[x],list) and all(isinstance(y,str) for y in r[x]) for x in r):raise DrillError('Unsupported Role rule')
  return
 if k not in permitted:raise DrillError('Resource is read-only in this drill')
 if any(old.get(x)!=new.get(x) for x in set(old)|set(new) if x!='spec'):raise DrillError('Only selected spec fields may change')
 if any(old['spec'].get(x)!=new['spec'].get(x) for x in set(old['spec'])|set(new['spec']) if x not in permitted[k]):raise DrillError('Field is protected by drill constraints')
 if k=='Service':
  spec=new['spec']; ports=spec['ports']
  if not isinstance(spec['selector'],dict) or not all(isinstance(x,str) for x in spec['selector'].values()) or len(ports)!=1 or set(ports[0])-{'port','targetPort','protocol','name'} or not all(type(ports[0].get(x)) is int and 1<=ports[0][x]<=65535 for x in ('port','targetPort')) or ports[0].get('protocol','TCP')!='TCP':raise DrillError('Model supports one numeric TCP port and exact-match selectors')
 if k=='NetworkPolicy':
  for rule in new['spec']['ingress']:
   if set(rule)-{'from','ports'}:raise DrillError('Unsupported ingress rule')
   for peer in rule.get('from',[]):
    if set(peer)-{'namespaceSelector','podSelector'}:raise DrillError('Unsupported peer')
    for sel in peer.values():
     if set(sel)-{'matchLabels'} or not all(isinstance(v,str) for v in sel.get('matchLabels',{}).values()):raise DrillError('Only matchLabels is modeled')
   for port in rule.get('ports',[]):
    if set(port)-{'port','protocol'} or ('port' in port and type(port['port']) is not int):raise DrillError('Only numeric ports are modeled')
 if k=='Deployment':
  a=copy.deepcopy(old['spec']); b=copy.deepcopy(new['spec']);a.pop('replicas');rep=b.pop('replicas');
  if type(rep) is not int or rep<0:raise DrillError('Invalid replica count')
  a['template']['spec']['containers'][0]['resources']['requests'].pop('cpu');b['template']['spec']['containers'][0]['resources']['requests'].pop('cpu');
  if a!=b:raise DrillError('Only replica count and CPU request may change')

def parse(tokens):
 opts={};rest=[];i=0
 while i<len(tokens):
  t=tokens[i];i+=1
  if t=='--':return opts,rest,tokens[i:]
  if t in ('-A','--all-namespaces','--show-labels'):opts[t]=True
  elif t in ('-n','--namespace','-o','-p','--patch','--type','--replicas','--as','-l','--selector'):
   if i==len(tokens):raise DrillError('Missing flag value: '+t)
   opts[t]=tokens[i];i+=1
  elif t.startswith('--') and '=' in t:
   k,v=t.split('=',1)
   if k not in ('--namespace','--patch','--type','--replicas','--as','--selector'):raise DrillError('Unsupported flag '+k)
   opts[k]=v
  elif t.startswith('-'):raise DrillError('Unsupported flag '+t)
  else:rest.append(t)
 return opts,rest,[]
def render_resource(s,r):
 r=copy.deepcopy(r)
 if r['kind'] in ('PersistentVolume','PersistentVolumeClaim'):r['status']={'phase':'Bound' if bound(s) else ('Pending' if r['kind']=='PersistentVolumeClaim' else 'Available')}
 return r
def command(s,line):
 if s['submitted']:raise DrillError('Session submitted; start a new drill')
 try:t=shlex.split(line)
 except ValueError as e:raise DrillError(str(e)) from e
 if not t or t[0] not in ('kubectl','k'):raise DrillError('Only modeled kubectl commands are accepted; no host shell')
 opts,rest,remote=parse(t[1:]);ns=opts.get('-n',opts.get('--namespace','default'));allns=bool(opts.get('-A') or opts.get('--all-namespaces'))
 if not rest:raise DrillError('Missing command')
 verb,*args=rest
 if verb=='auth':
  if len(args)!=3 or args[0]!='can-i' or args[2]!='pods' or ns!='ops' or opts.get('--as')!='system:serviceaccount:ops:reporter':raise DrillError('Use auth can-i VERB pods --as=system:serviceaccount:ops:reporter -n ops')
  return 'yes' if auth(s,args[1]) else 'no'
 if verb=='exec':
  if len(args)!=1 or not remote or remote[0] not in ('curl','wget','nslookup'):raise DrillError('Modeled exec: curl, wget, nslookup with an explicit destination; no interactive shell')
  source=args[0].removeprefix('pod/');
  if not find(s,'Pod',source,ns):raise DrillError('Pod not found')
  if remote[0]=='nslookup':
   if len(remote)!=2:raise DrillError('Use nslookup HOST')
   target=remote[1];parts=target.split('.');r=next((x for x in s['resources'] if x['kind']=='Service' and x['metadata']['name']==parts[0] and x['metadata']['namespace']==(parts[1] if len(parts)>1 else ns)),None)
   return f"Name: {target}\nAddress: {r['spec']['clusterIP']}" if r else 'nslookup: NXDOMAIN'
  urls=[x for x in remote[1:] if x.startswith('http://')]
  if len(urls)!=1:raise DrillError('Use one explicit http:// URL; only HTTP is modeled')
  u=urlsplit(urls[0]);target=u.hostname;port=u.port or 80
  if not target:raise DrillError('Missing destination')
  outcome=connectivity(s,ns,source,target,port);s['observed'].append([ns,source,target,port,outcome,s['revision']]);
  return {'ok':'HTTP/1.1 200 OK\nWelcome to nginx!','refused':'Connection refused','timeout':'Connection timed out (simulated)','DNS failure':'Could not resolve host','missing source':'Pod not found'}[outcome]
 if verb not in ('get','describe','patch','scale') or not args:raise DrillError('Supported: get, describe, patch, scale, exec, auth can-i')
 resource,*names=args
 if '/' in resource:
  resource,name=resource.split('/',1);names=[name]+names
 kinds=[ALIASES.get(x) for x in resource.split(',')]
 if None in kinds:raise DrillError('Unsupported resource type')
 if verb in ('patch','scale'):
  if len(kinds)!=1 or len(names)!=1:raise DrillError('Specify one resource')
  k=kinds[0];r=find(s,k,names[0],'' if k=='PersistentVolume' else ns)
  if not r:raise DrillError('Resource not found')
  try:
   if verb=='scale':
    if k!='Deployment':raise DrillError('Only Deployment scaling is modeled')
    new=patch(r,{'spec':{'replicas':int(opts['--replicas'])}},'merge')
   else:new=patch(r,json.loads(opts.get('-p',opts.get('--patch',''))),opts.get('--type','strategic'))
   validate_mutation(r,new)
  except (KeyError,TypeError,IndexError,ValueError,AttributeError) as e:raise DrillError('Invalid or unsupported patch: '+str(e)) from e
  s['resources'][s['resources'].index(r)]=new;s['revision']+=1
  return f'{resource}/{names[0]} '+('scaled' if verb=='scale' else 'patched')
 rows=[]
 for k in kinds:
  if k=='Namespace':
   rows.extend({'kind':'Namespace','metadata':{'name':n,'labels':{'kubernetes.io/metadata.name':n}}} for n in sorted({r['metadata']['namespace'] for r in s['resources'] if r['metadata'].get('namespace')}))
  elif k=='EndpointSlice':
   for r in s['resources']:
    if r['kind']=='Service' and (allns or r['metadata']['namespace']==ns):rows.append({'kind':'EndpointSlice','metadata':{'name':r['metadata']['name']+'-sim','namespace':r['metadata']['namespace'],'labels':{'kubernetes.io/service-name':r['metadata']['name']}},'ports':[{'port':p['targetPort']} for p in r['spec']['ports']],'endpoints':[{'addresses':[p['status']['podIP']],'conditions':{'ready':True}} for p in backends(s,r)]})
  else:rows.extend(render_resource(s,r) for r in s['resources'] if r['kind']==k and (allns or k=='PersistentVolume' or r['metadata']['namespace']==ns))
 if names:rows=[r for r in rows if r['metadata']['name'] in names]
 selector=opts.get('-l',opts.get('--selector'))
 if selector:
  if '=' not in selector:raise DrillError('Only key=value selectors modeled')
  key,val=selector.split('=',1);rows=[r for r in rows if r['metadata'].get('labels',{}).get(key)==val]
 if not rows:return 'No resources found.'
 if verb=='describe' or opts.get('-o') in ('json','yaml'):return json.dumps(rows[0] if len(rows)==1 and names else {'items':rows},indent=2)
 out=['NAMESPACE\tKIND\tNAME\tDETAILS'+('\tLABELS' if opts.get('--show-labels') else '')]
 for r in rows:
  m=r['metadata'];k=r['kind'];detail={'Pod':f"Running 1/1 {value(r,'status.podIP')}",'Service':f"{value(r,'spec.clusterIP')} {value(r,'spec.ports.0.port')}/TCP",'EndpointSlice':str(r.get('endpoints')),'Deployment':f"desired={value(r,'spec.replicas')}",'PersistentVolume':str(value(r,'status.phase')),'PersistentVolumeClaim':str(value(r,'status.phase'))}.get(k,'')
  out.append(f"{m.get('namespace','-')}\t{k}\t{m['name']}\t{detail}"+('\t'+','.join(f'{a}={b}' for a,b in m.get('labels',{}).items()) if opts.get('--show-labels') else ''))
 return '\n'.join(out)

def submit(s):
 if s['submitted']:raise DrillError('Already submitted')
 report=grade(s);s['submitted']=True;s['report']=report;save(s);h=history();h.append(report);write_json(home()/'history.json',h);return report
