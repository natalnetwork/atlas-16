"""AES1b exact opt-in linked help; prior private host observers unchanged."""
import argparse,hashlib,json,shutil,struct
from pathlib import Path
from atlas_dos_native_check import build as native
from package_atlas_dir_glob import profile_source
from atlas_modal_alert_link import BASE
BASE_HTML='544e10abfe2db133b88084c58fa7c4134fa8f989e0c915ee48ffdc169bd378aa'
ROM_PIN='0a2d36958d9f4fa05ca81c75d2ddaed6b5fdcddadd2a0af4b27fa20ac4a01715'
HTML_PIN='f1291e1a91343375e50807675c62e84abc28536372aad951681f7e02477f235e'
OPTS=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True)
def sha(x):return hashlib.sha256(x).hexdigest()
def create(previous,font,out):
    src=profile_source(font,True)
    old,_,ol,_,og=native(src,**OPTS);new,manifest,nl,rep,ng=native(src,**OPTS,modal_candidate=True)
    assert sha(old)==BASE and old==(previous/'instruction_store.rom16le').read_bytes() and ol==json.loads((previous/'labels.json').read_text())
    if ROM_PIN is not None:assert sha(new)==ROM_PIN
    # Every old named routine/observation PC remains bit-identical in
    # location; only generated gates and overwritten reserved page5 move.
    shifted=[k for k in ol if ol[k]!=nl.get(k)]
    assert all(k.startswith('OVERLAY_GATE_') or k=='IR2_RESERVED_5' for k in shifted),shifted
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    # Old pages 0..4 and 6..7 exact except changed far-gate address words.
    old_gate={ol[k][1]:k for k in ol if k.startswith('OVERLAY_GATE_')}
    anchor_changes={ol['DOS1D_COLD_DONE'][1]+i for i in range(3)}|{ol['APP_KEY_NEXT_8'][1]+10,ol['AG_CLEAR'][1]+18}
    actual_anchors=set()
    for i,(x,y) in enumerate(zip(a,b)):
        if i<23456 or 24576<=i<24576+8192*5 or i>=24576+8192*6:
            if x==y:continue
            if i in anchor_changes:actual_anchors.add(i);continue
            assert x in old_gate and y==nl[old_gate[x]][1],(i,x,y)
    assert actual_anchors==anchor_changes,(actual_anchors,anchor_changes)
    html=(previous/'candidate.html').read_text();assert sha(html.encode())==BASE_HTML
    def once(x,y):
        nonlocal html
        if html.count(x)!=1:raise ValueError('modal host anchor drift: '+x[:100])
        html=html.replace(x,y,1)
    pack=lambda z:json.dumps(list(z),separators=(',',':'))
    returns=['DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE','COLD_RETURN_WRITE']
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+json.dumps([ol[k][1] for k in returns])+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+json.dumps([nl[k][1] for k in returns+['AES_MODAL_RETURN_WRITE']])+',8);')
    allowed=[nl['OVERLAY_GATE_AES_MODAL_ENTER'][1]+5,nl['OVERLAY_GATE_AES_MODAL_DECORATE'][1]+5]
    once('(profile===8&&v>4)', '(profile===8&&v>4&&!(v===5&&this.mem[3832]===1&&'+json.dumps(allowed)+'.includes(this.pc)))')
    once('Delete:139,F1:141};','Delete:139,F1:141,F2:142};')
    # Route only the actual key mailbox during the private modal lifetime.
    # Stage/restore discard queued type-ahead; no direct guest RAM write.
    once('function feed(){\n if(cpu.mem[155]===1)appInput=[];', '''function feed(){
 if(cpu.mem[3832]===1&&!cpu.mem[9926]&&cpu.mem[155]===14){
  const visible=cpu.mem[3706]===2;
  if(!visible){appInput=[];if(keyPhase===1){cpu.keyboard=0;keyPhase=2;}}
  if(keyPhase===1&&cpu.mem[156]!==oldKeyCount){cpu.keyboard=0;keyPhase=2;}
  if(keyPhase===2&&cpu.mem[23]===0)keyPhase=0;
  if(visible&&keyPhase===0&&!queue.length&&appInput.length){oldKeyCount=cpu.mem[24];cpu.keyboard=appInput.shift();keyPhase=1;}
  return;
 }
 if(cpu.mem[155]===1)appInput=[];''')
    once('DOS1f4b2c exact private file payload proof (test only)','AES1b linked F2 help candidate (test only)')
    if HTML_PIN is not None:assert sha(html.encode())==HTML_PIN
    out.mkdir(parents=True,exist_ok=True)
    for n in ('APPS32.IMG','ALT.IMG'):shutil.copyfile(previous/n,out/n)
    (out/'candidate.html').write_text(html);(out/'labels.json').write_text(json.dumps(nl));(out/'instruction_store.rom16le').write_bytes(new)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS linked native modal candidate',sha(new),sha(html.encode()),rep,'old shifted gates',len(shifted))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('previous',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.previous,a.font,a.out)
