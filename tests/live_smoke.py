"""Opt-in integration test. Requires Docker, kind, kubectl; provisions a disposable lab."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from kubedrill import live
if __name__=='__main__':
 print(live.start('CKA-TRB-001'))
 try:
  before=live.grade();assert before['earned']<30,before
  m,path=live.guard()
  live.checked(live.kc(m,path,'-n','payments','patch','svc','checkout','--type=json','-p','[{"op":"replace","path":"/spec/selector/app","value":"checkout"},{"op":"replace","path":"/spec/ports/0/targetPort","value":80}]'))
  import time
  for _ in range(12):
   after=live.grade()
   if after['earned']==30:break
   time.sleep(5)
  assert after['earned']==30,after
 finally:print(live.cleanup())
