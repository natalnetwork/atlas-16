"""ROMBANK9j: exact source-pinned, opt-in eight-page desktop-scene host candidate."""
import argparse,hashlib,json,re,shutil,struct
from pathlib import Path
from atlas_dos_native_check import build as native
from package_atlas_dir_glob import profile_source
from package_atlas_dos_app_proof_candidate import app_labels
from package_atlas_crc_owner_candidate import file_labels
from package_atlas_modal_alert_candidate import ROM_PIN as BASE,HTML_PIN as BASE_HTML,OPTS
ROM_PIN='6cd1cf0b23a75426d6c7c6a63d7a427670e6dd19b61d0d76ffcd481df0fcc7ee'
HTML_PIN="5f5d199f47981a6b86196eec6678917154c0fab3c58154576ee651477e441fe3"
ALERT_ROM="7bf7731a0f60d1bf059cd011f0ac6d82bcf45474b7669ede809091d692dbaa49"
ALERT_HTML="08f094e7975fdbfb0faff5d00f71b221b1b05a30b0b63d9f55de1ad4b3c5891f"

def sha(x):return hashlib.sha256(x).hexdigest()
def create(previous,font,out,alert=False):
    src=profile_source(font,True)
    old,_,ol,_,og=native(src,**OPTS,modal_candidate=True,scene_candidate=alert)
    new,manifest,nl,rep,ng=native(src,**OPTS,modal_candidate=True,scene_candidate=True,desktop_alert_font=font if alert else None)
    assert sha(old)==(ROM_PIN if alert else BASE) and old==(previous/'instruction_store.rom16le').read_bytes() and ol==json.loads((previous/'labels.json').read_text())
    assert sha(new)==(ALERT_ROM if alert else ROM_PIN)
    assert rep['common_linked_words']<=(23000 if alert else 22055) and rep['gate_count']==(57 if alert else 56) and nl['GFX_RUN_CLEAR'][0]==6
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    html=(previous/'candidate.html').read_text();assert sha(html.encode())==(HTML_PIN if alert else BASE_HTML)
    def once(x,y):
        nonlocal html
        if html.count(x)!=1:raise ValueError('scene host anchor drift: '+x[:100])
        html=html.replace(x,y,1)
    pack=lambda z:json.dumps(list(z),separators=(',',':'))
    returns=['DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE','COLD_RETURN_WRITE','AES_MODAL_RETURN_WRITE']+(['SCENE_STAGE_RETURN_WRITE'] if alert else [])
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+json.dumps([ol[k][1] for k in returns])+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+json.dumps([nl[k][1] for k in returns+(['DESKTOP_ALERT_RETURN_WRITE'] if alert else ['SCENE_STAGE_RETURN_WRITE'])])+',8);')
    # Exactly list all host common observer PCs and all relocatable observer
    # tables, not global text substitution. Page3/4 sites stay in place.
    names=('FS_HEADER_BEGIN','SHELL_MOUNT','LOOKUP_BEGIN','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY','SHELL_MOUNT_OK','SHELL_OUTPUT_DONE','LOOKUP_RESULT','DOS1D_CHECK_BOUNDARY','DOS1D_CHECK_RETURN','DOS1D_LOOKUP_BOUNDARY','DOS1D_LOOKUP_RETURN','BP_PHASE_ENTER','DOS1D_CALL_QUERY','DOS1D_CALL_FILE','DOS1D_APP_BOUNDARY')
    remap={ol[k][1]:nl[k][1] for k in names}
    remap[ol['BP_PHASE_RELEASE_STORE'][1]+1]=nl['BP_PHASE_RELEASE_STORE'][1]+1
    remap[ol['SHELL_APP_RENDER_OK'][1]+4]=nl['SHELL_APP_RENDER_OK'][1]+4
    start=html.index(' #observeMountHook(){');end=html.index('\n retireMedia(){',start);body=html[start:end];seen=set()
    def pc(m):
        n=int(m[1]);seen.add(n);return 'pc==='+str(remap[n])
    mapped=re.sub(r'pc===(\d+)',pc,body)
    if seen!=set(remap):raise ValueError(('complete mount/owner observer inventory drift',seen-set(remap),set(remap)-seen))
    once(body,mapped)
    assert all(ol[k]==nl[k] for k in ('RECHECK_READ','RECHECK_COMMIT','PUBLISH_READ','PUBLISH_COMMIT','APP_READ','APP_COMMIT','SNAP_READ_RECORD'))
    if alert:
        for tail in ('+7+4*i','+27'):once(f'this.pc!=={ol["LOOKUP_RESULT"][1]}{tail}',f'this.pc!=={nl["LOOKUP_RESULT"][1]}{tail}')
    else:assert ol['LOOKUP_RESULT']==nl['LOOKUP_RESULT']
    basic=lambda l:json.dumps({'postChar':l['SHELL_POST_CHAR'][1],'basicEntry':l['SHELL_BASIC']})
    once('const BASIC_TEST_PROFILE='+basic(ol)+';','const BASIC_TEST_PROFILE='+basic(nl)+';')
    once('const APP_PREVIEW_RENDER_OK='+str(ol['SHELL_APP_RENDER_OK'][1])+';','const APP_PREVIEW_RENDER_OK='+str(nl['SHELL_APP_RENDER_OK'][1])+';')
    q=lambda l:'const ATLAS_APP_PROOF_LABELS=Object.freeze('+json.dumps(app_labels(l),separators=(',',':'))+');'
    once(q(ol),q(nl))
    q=lambda l,w:'const ATLAS_FILE_PROOF_LABELS=Object.freeze('+json.dumps(file_labels(l,w),separators=(',',':'))+');'
    once(q(ol,old),q(nl,new))
    allowed=lambda l:[l['OVERLAY_GATE_AES_MODAL_ENTER'][1]+5,l['OVERLAY_GATE_AES_MODAL_DECORATE'][1]+5]
    def rule(l,scene=False,alert=False):
        x='(profile===8&&v>4&&!(v===5&&this.mem[3832]===1&&'+json.dumps(allowed(l))+'.includes(this.pc))'
        if scene:x+='&&!(v===6&&this.mem[3526]===3&&this.pc==='+str(l['OVERLAY_GATE_SCENE_STAGE_PAGE'][1]+5)+')'
        if alert:x+='&&!(v===7&&this.mem[3526]===4&&this.pc==='+str(l['OVERLAY_GATE_DESKTOP_ALERT_PAGE'][1]+5)+')'
        return x+')'
    once(rule(ol,alert),rule(nl,True,alert))
    if alert:
        once('ROMBANK9j banked desktop scene + AES1b help (test only)','AES1c desktop missing-app alert (test only)')
        once('Files öffnet DIR in TEXT, Terminal kehrt zu TEXT zurück.','Files öffnet DIR in TEXT. Terminal und fehlende Apps zeigen einen nativen Dialog; Escape oder OK schließt ihn.')
        once('if(cpu.mem[3832]===1&&!cpu.mem[9926]&&cpu.mem[155]===14){\n  const visible=cpu.mem[3706]===2;', 'if((cpu.mem[3832]===1&&!cpu.mem[9926]&&cpu.mem[155]===14)||cpu.mem[14104]!==0){\n  const visible=cpu.mem[14104]===2||cpu.mem[3706]===2;')
        once('if(appActive()||(cpu.mem[155]===19&&cpu.mem[5866]===6))','if(appActive()||cpu.mem[14104]===2||(cpu.mem[155]===19&&cpu.mem[5866]===6))')
    else:once('AES1b linked F2 help candidate (test only)','ROMBANK9j banked desktop scene + AES1b help (test only)')
    if alert and ALERT_HTML is not None:assert sha(html.encode())==ALERT_HTML
    if not alert:assert sha(html.encode())==HTML_PIN
    out.mkdir(parents=True,exist_ok=True)
    for n in ('APPS32.IMG','ALT.IMG'):shutil.copyfile(previous/n,out/n)
    (out/'candidate.html').write_text(html);(out/'labels.json').write_text(json.dumps(nl));(out/'instruction_store.rom16le').write_bytes(new)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS linked desktop scene candidate',sha(new),sha(html.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('previous',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);p.add_argument('--alert',action='store_true');a=p.parse_args();create(a.previous,a.font,a.out,a.alert)
