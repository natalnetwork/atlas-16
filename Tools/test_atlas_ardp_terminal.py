#!/usr/bin/env python3
"""End-to-end ARDP frames over local subprocess pipes; no SSH/network."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/'Software/tools/atlas_ardp_terminal.py'
def frame(seq,cmd,args=None):
 return json.dumps(dict(v=1,seq=seq,cmd=cmd,args=args or {}))
def main(html,disk):
 common=[sys.executable,str(CLI),str(html),str(disk)]
 r=subprocess.run([sys.executable,str(CLI),'/nonexistent/sdk.html','/nonexistent/disk.img'],input=frame(1,'status')+'\n',text=True,capture_output=True,timeout=10)
 assert r.returncode==0,r.stderr
 assert json.loads(r.stdout)['error']=='DISABLED'
 commands=[frame(1,'capabilities'),frame(2,'editor.open',{'name':'../CYCLE.BAS'}),frame(2,'shell'),frame(2,'editor.open',{'name':'CYCLE.BAS'}),frame(3,'editor.snapshot'),frame(4,'editor.compile'),frame(5,'editor.run'),frame(6,'editor.close'),frame(6,'editor.close'),frame(7,'status'),frame(8,'editor.new',{'name':'ARDPTEST.BAS'}),frame(9,'editor.type',{'text':'APP TEXT\nDIM N\nON START\nN=42\nENDON\nDRAW TEXT\nLABEL 0,0,N\nENDDRAW'}),frame(10,'editor.compile'),frame(11,'editor.run'),frame(12,'editor.close'),frame(13,'editor.new',{'name':'ARDPTEST.BAS'}),frame(14,'editor.type',{'text':'NOT A VALID APP'}),frame(15,'editor.compile'),frame(16,'editor.close'),frame(17,'trace.arm',{'target':'preview','pc':20339,'budget':65}),frame(17,'trace.arm',{'target':'preview','pc':20339,'budget':8}),frame(18,'editor.open',{'name':'CYCLE.BAS'}),frame(19,'editor.run'),frame(20,'trace.read'),frame(21,'editor.close')]
 r=subprocess.run(common+['--enable-test-session'],input='\n'.join(commands)+'\n',text=True,capture_output=True,timeout=90)
 assert r.returncode==0,r.stderr
 replies=list(map(json.loads,r.stdout.splitlines()));assert len(replies)==len(commands),replies
 assert all(x['provider']=='simulator-sdk32' and x['generation']==1 for x in replies)
 assert 'editor.run' in replies[0]['result'];assert replies[1]['error']=='ARGUMENT';assert replies[2]['error']=='UNSUPPORTED'
 assert replies[3]['ok'];assert 'APP ' in replies[4]['result']['text'];assert replies[5]['result']['provenance']=='sdk32-browser-crosscompiler'
 assert any('58' in s for s in replies[6]['result']['rows']);assert replies[6]['result']['provenance']=='native-sdk32-guest-preview'
 assert replies[7]['ok'];assert replies[8]['error']=='SEQUENCE';assert replies[9]['ok']
 assert replies[10]['ok'] and 'N=42' in replies[11]['result']['text'];assert replies[12]['ok'];assert any('42' in s for s in replies[13]['result']['rows']);assert replies[14]['ok'];assert replies[15]['ok'];assert replies[16]['ok'];assert replies[17]['error']=='COMPILER_REJECTED';assert replies[18]['ok'];assert replies[19]['error']=='ARGUMENT';assert replies[20]['ok'];assert replies[21]['ok'];assert replies[22]['ok'];trace=replies[23]['result'];assert trace['target']=='preview' and trace['trigger_hit'] and trace['complete'] and len(trace['events'])==8 and trace['events'][0]['before']['pc']==20339;assert replies[24]['ok']
 print('PASS default-off local ARDP terminal, exact native SDK32 IDE compile/run 58 and typed 42, bounded typed rejects and replay refusal; no network')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('disk',type=Path);a=p.parse_args();main(a.html,a.disk)
