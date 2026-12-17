"""Experimental read-only MCP stdio adapter, legacy 2025-11-25 protocol."""
import json,sys
from . import engine as e
TOOLS=[{'name':'list_drills','description':'List candidate-facing CKA drill metadata without answers','inputSchema':{'type':'object','properties':{},'additionalProperties':False}},{'name':'get_brief','description':'Read a candidate-facing scenario brief','inputSchema':{'type':'object','properties':{'id':{'type':'string'}},'required':['id'],'additionalProperties':False}},{'name':'progress','description':'Read local practice results (may contain private learning data)','inputSchema':{'type':'object','properties':{},'additionalProperties':False}}]
def dispatch(req):
 m=req.get('method');params=req.get('params',{})
 if m=='initialize':return {'protocolVersion':'2025-11-25','capabilities':{'tools':{}},'serverInfo':{'name':'kubedrill','version':'0.1.0'}}
 if m=='ping':return {}
 if m=='tools/list':return {'tools':TOOLS}
 if m=='tools/call':
  name=params.get('name');a=params.get('arguments',{})
  try:
   if name=='list_drills':result=[{k:s[k] for k in ('id','title','domain','difficulty','minutes','points')} for s in e.scenarios()]
   elif name=='get_brief':result=e.brief({'id':a['id']})
   elif name=='progress':result=e.history()
   else:raise e.DrillError('Unknown tool')
   return {'content':[{'type':'text','text':result if isinstance(result,str) else json.dumps(result)}]}
  except (e.DrillError,KeyError,TypeError) as err:return {'isError':True,'content':[{'type':'text','text':str(err)}]}
 raise NotImplementedError(m)
def serve():
 for line in sys.stdin:
  try:req=json.loads(line)
  except ValueError:print(json.dumps({'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}),flush=True);continue
  if not isinstance(req,dict):print(json.dumps({'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}),flush=True);continue
  if 'id' not in req:continue
  response={'jsonrpc':'2.0','id':req['id']}
  try:response['result']=dispatch(req)
  except NotImplementedError:response['error']={'code':-32601,'message':'Method not found'}
  except (TypeError,ValueError,KeyError,AttributeError):response['error']={'code':-32602,'message':'Invalid params'}
  print(json.dumps(response),flush=True)
