#!/usr/bin/env python3
"""Offline protocol contract tests: provider fixture, zero real devices."""
import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Software/tools'))
from atlas_ardp_reference import Session,MemoryProvider,dispatch
def wire(seq,cmd,args=None,version=1):
 return (json.dumps(dict(v=version,seq=seq,cmd=cmd,args=args or {}))+'\n').encode()
class Contract(unittest.TestCase):
 def setUp(self):
  self.p=MemoryProvider();self.s=Session(provider_id=self.p.identity,generation=self.p.generation,now=10)
 def enable(self):self.s.enable(now=10)
 def send(self,seq,cmd,args=None,now=11,p=None):
  return dispatch(self.s,p or self.p,wire(seq,cmd,args),now=now)
 def rejected(self,r,code,calls=0):
  self.assertEqual(r['error'],code);self.assertFalse(r['ok']);self.assertEqual(len(self.p.calls),calls)
 def test_default_off(self):
  self.rejected(self.send(1,'status'),'DISABLED')
 def test_discovery(self):
  self.enable();r=self.send(1,'capabilities')
  self.assertTrue(r['ok']);self.assertEqual(r['provider'],'simulator-fixture');self.assertEqual(r['generation'],1)
  self.assertNotIn('shell',r['result']);self.assertNotIn('compile',r['result'])
 def test_version_command_shape(self):
  self.enable()
  self.rejected(dispatch(self.s,self.p,wire(1,'status',version=2),now=11),'VERSION')
  self.rejected(self.send(1,'shell'),'UNSUPPORTED')
  self.rejected(self.send(1,'status',{'oops':'x'}),'ARGUMENT')
 def test_oversize_and_duplicate_json(self):
  self.enable();self.rejected(dispatch(self.s,self.p,b'x'*65537,now=11),'FRAME')
  self.rejected(dispatch(self.s,self.p,b'{"v":1,"v":1,"seq":1,"cmd":"status","args":{}}\n',now=11),'FRAME')
 def test_path_escape_and_chunk(self):
  self.enable()
  for path in ('../x','a/../x','/a','a\\b','a//b','a/./b','C:foo','a\0b'):
   self.rejected(self.send(1,'file.write',{'path':path,'offset':0,'data':'00'}),'ARGUMENT')
  self.rejected(self.send(1,'file.write',{'path':'A.BAS','offset':0,'data':'00'*4097}),'ARGUMENT')
 def test_scoped_file_and_sequence(self):
  self.enable();r=self.send(1,'file.write',{'path':'A.BAS','offset':0,'data':'313233'})
  self.assertTrue(r['ok']);self.assertEqual(r['seq'],1)
  self.rejected(self.send(1,'file.write',{'path':'A.BAS','offset':0,'data':'39'}),'SEQUENCE',1)
  self.rejected(self.send(3,'status'),'SEQUENCE',1)
  r=self.send(2,'file.read',{'path':'A.BAS','offset':0,'length':3})
  self.assertEqual(r['result']['data'],'313233')
 def test_provider_mismatch_and_expiry(self):
  self.enable();other=MemoryProvider();other.generation=2
  self.rejected(self.send(1,'status',p=other),'PROVIDER')
  self.assertEqual(other.calls,[])
  self.s=Session(provider_id=self.p.identity,generation=1,now=10);self.enable()
  self.rejected(self.send(1,'status',now=41),'EXPIRED')
 def test_inactivity_and_absolute(self):
  self.enable()
  for seq,now in enumerate(range(30,130,20),1):self.assertTrue(self.send(seq,'status',now=now)['ok'])
  self.rejected(self.send(6,'status',now=131),'EXPIRED',5)
 def test_lost_reply_fences(self):
  self.enable();self.p.lose_reply=True
  self.rejected(self.send(1,'file.write',{'path':'A.BAS','offset':0,'data':'31'}),'UNCERTAIN',1)
  self.p.lose_reply=False
  self.rejected(self.send(2,'status'),'FENCED',1)
 def test_input_bounds_and_neutral(self):
  self.enable();self.rejected(self.send(1,'input.key',{'code':999,'down':True}),'ARGUMENT')
  self.rejected(self.send(1,'input.pointer',{'x':1280,'y':0,'buttons':0}),'ARGUMENT')
  self.assertTrue(self.send(1,'input.key',{'code':65,'down':True})['ok'])
  self.s.close(self.p);self.assertEqual(self.p.keys,set());self.assertTrue(self.p.neutralized)
  self.rejected(self.send(2,'status'),'DISABLED',1)
 def test_invalid_sequence_not_reflected(self):
  self.enable()
  r=dispatch(self.s,self.p,wire(['untrusted']*10,'status'),now=11)
  self.rejected(r,'SEQUENCE')
  self.assertIsNone(r['seq'])
 def test_no_reopen_after_close(self):
  self.enable();self.s.close(self.p)
  with self.assertRaises(ValueError):self.s.enable(now=12)
 def test_expiry_neutralizes_input(self):
  self.enable();self.assertTrue(self.send(1,'input.pointer',{'x':5,'y':9,'buttons':1})['ok'])
  self.rejected(self.send(2,'status',now=42),'EXPIRED',1)
  self.assertEqual(self.p.pointer,(5,9,0))
 def test_lost_input_neutralizes(self):
  self.enable();self.p.lose_reply=True
  self.rejected(self.send(1,'input.key',{'code':65,'down':True}),'UNCERTAIN',1)
  self.assertEqual(self.p.keys,set())
 def test_file_limit_and_no_sparse_write(self):
  self.enable()
  self.rejected(self.send(1,'file.write',{'path':'X','offset':1,'data':'00'}),'OFFSET',1)
  for i in range(64):
   self.assertTrue(self.send(i+2,'file.write',{'path':f'F{i}','offset':0,'data':'01'})['ok'])
  self.rejected(self.send(66,'file.write',{'path':'EXTRA','offset':0,'data':'00'}),'VOLUME_FULL',66)
 def test_missing_file_not_uncertain(self):
  self.enable()
  r=self.send(1,'file.read',{'path':'NO.BAS','offset':0,'length':4})
  self.rejected(r,'NOT_FOUND',1)
  self.assertTrue(self.send(2,'status')['ok'])
if __name__=='__main__':unittest.main(verbosity=2)
