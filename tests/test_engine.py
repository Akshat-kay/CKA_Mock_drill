import unittest,tempfile,os,json,subprocess,sys,pathlib
from unittest.mock import patch
from kubedrill import engine as e,cli,mcp,live
class EngineTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'KUBEDRILL_HOME':self.tmp.name});self.env.start()
 def tearDown(self):self.env.stop();self.tmp.cleanup()
 def test_curriculum(self):
  self.assertEqual(sum(s['points'] for s in e.scenarios()),100)
  for s in e.scenarios():
   self.assertEqual(sum(c['points'] for c in s['checks']),s['points']);self.assertEqual(s['points'],e.WEIGHTS[s['domain']]);self.assertLess(e.grade(e.initial(s['id']))['earned'],s['points'])
 def test_all_reference_solutions(self):
  for sc in e.scenarios():
   with self.subTest(sc=sc['id']):
    s=e.initial(sc['id'])
    for cmd in sc['solution']:
     if cmd.startswith('kubectl'):e.command(s,cmd)
    for c in sc['checks']:
     if 'probe' in c:
      p=c['probe']
      for target in [p['target']]+c.get('direct',[]):e.command(s,f"kubectl -n {p['namespace']} exec {p['source']} -- curl --max-time 3 http://{target}:{p['port']}")
    self.assertEqual(e.grade(s)['earned'],sc['points'],e.grade(s))
 def test_multi_fault_and_evidence(self):
  s=e.initial('CKA-TRB-001');probe='kubectl -n payments exec probe -- wget -O- http://checkout.payments.svc.cluster.local:8080'
  self.assertIn('refused',e.command(s,probe));e.command(s,'kubectl patch svc checkout -n payments -p \'{"spec":{"selector":{"app":"checkout"}}}\'');self.assertIn('refused',e.command(s,probe));e.command(s,e.scenario(s['id'])['solution'][0]);self.assertEqual(e.grade(s)['earned'],20);self.assertIn('200',e.command(s,probe));self.assertEqual(e.grade(s)['earned'],30)
  e.command(s,'kubectl patch svc checkout -n payments -p \'{"spec":{"selector":{"app":"checkout"}}}\'');self.assertEqual(e.grade(s)['earned'],20)
 def test_network_denial_must_be_policy_not_broken_port(self):
  s=e.initial('CKA-NET-001');self.assertEqual(e.connectivity(s,'storefront','test-client','catalog-api.catalog.svc.cluster.local',80),'refused');e.command(s,e.scenario(s['id'])['solution'][0]);self.assertEqual(e.connectivity(s,'storefront','web-client','catalog-api.catalog.svc.cluster.local',80),'timeout');e.command(s,e.scenario(s['id'])['solution'][1]);self.assertEqual(e.connectivity(s,'storefront','web-client','10.244.2.20',80),'ok');self.assertEqual(e.connectivity(s,'sandbox','rogue-client','10.244.2.20',80),'timeout')
 def test_broad_policy_fails_negative(self):
  s=e.initial('CKA-NET-001');e.command(s,e.scenario(s['id'])['solution'][0]);e.command(s,'kubectl -n catalog patch netpol catalog-ingress --type=merge -p \'{"spec":{"ingress":[{}]}}\'');self.assertEqual(e.connectivity(s,'sandbox','rogue-client','10.244.2.20',80),'ok');self.assertLess(e.grade(s)['earned'],20)
 def test_safety(self):
  s=e.initial('CKA-TRB-001')
  for c in ['rm -rf /','kubectl delete pod checkout-a -n payments','kubectl --context prod get pods','kubectl -n payments patch svc checkout --type=merge -p \'{"spec":{"clusterIP":"1.2.3.4"}}\'','kubectl -n payments patch pod checkout-a --type=merge -p \'{"spec":{}}\'']:
   with self.assertRaises(e.DrillError):e.command(s,c)
 def test_persistence_and_duplicate(self):
  s=e.initial('CKA-TRB-001');e.save(s);s=e.load_state();r=e.submit(s);self.assertEqual(e.history(),[r]);self.assertTrue(e.load_state()['submitted']);self.assertRaises(e.DrillError,e.submit,e.load_state())
 def test_cli_mock(self):
  self.assertEqual(cli.main(['mock']),0)
  for _ in range(5):self.assertEqual(cli.main(['submit']),0);self.assertEqual(cli.main(['mock-next']),0)
  self.assertEqual(len(e.history()),5);self.assertTrue(json.loads((e.home()/'mock.json').read_text())['finished'])
 def test_dashboard(self):
  path=pathlib.Path(self.tmp.name)/'report.html';cli.dashboard(path);self.assertIn('No data',path.read_text());e.submit(e.initial('CKA-TRB-001'));cli.dashboard(path);self.assertIn('CKA-TRB-001',path.read_text())
 def test_mcp_stdio(self):
  msgs=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'get_brief','arguments':{'id':'CKA-TRB-001'}}}];r=subprocess.run([sys.executable,'-m','kubedrill','mcp'],input='\n'.join(map(json.dumps,msgs))+'\n',capture_output=True,text=True,check=True);lines=[json.loads(x) for x in r.stdout.splitlines()];self.assertEqual(len(lines),3);self.assertEqual(lines[0]['result']['protocolVersion'],'2025-11-25');self.assertNotIn('targetPort',lines[-1]['result']['content'][0]['text'])
 def test_live_guard_missing(self):
  with self.assertRaises(e.DrillError):live.guard()
 def test_live_requires_confirmation(self):self.assertEqual(cli.main(['live-start']),1);self.assertEqual(cli.main(['live-cleanup']),1)
 def test_live_rejects_unowned_context(self):
  e.write_json(live.meta_path(),{'name':'production','server':'x'})
  with self.assertRaises(e.DrillError):live.guard()
if __name__=='__main__':unittest.main()
