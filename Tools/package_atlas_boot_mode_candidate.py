"""BOOTMODE1 exact native boot preference test profile, separate from AES1d."""
import argparse,hashlib,json,re,shutil,struct
from pathlib import Path
from atlas_dos_native_check import build as native
from package_atlas_dir_glob import profile_source
from package_atlas_dos_app_proof_candidate import app_labels
from package_atlas_crc_owner_candidate import file_labels
from package_atlas_modal_alert_candidate import OPTS
from package_atlas_desktop_direct_candidate import ROM_PIN as BASE,HTML_PIN as BASE_HTML
ROM_PIN='986856d25955f53785f5f2b689d0bc100432d83c77be3023fb2389c537682564'
HTML_PIN="a8b7c2ef155242e19e4f5adbe47ca4b0d9c696ad86cffc467df1fd925f7fe8f6"

def sha(x):return hashlib.sha256(x).hexdigest()
def create(previous,font,out):
    src=profile_source(font,True)
    opts=dict(**OPTS,modal_candidate=True,scene_candidate=True,desktop_alert_font=font,direct_candidate=True)
    old,_,ol,_,og=native(src,**opts);new,manifest,nl,rep,ng=native(src,**opts,boot_mode_candidate=True)
    assert sha(old)==BASE and old==(previous/'instruction_store.rom16le').read_bytes() and ol==json.loads((previous/'labels.json').read_text())
    assert sha(new)==ROM_PIN and rep['common_linked_words']<24576 and rep['gate_count']==57
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    html=(previous/'candidate.html').read_text();assert sha(html.encode())==BASE_HTML
    def once(x,y):
        nonlocal html
        if html.count(x)!=1:raise ValueError('direct launch host anchor drift: '+x[:100])
        html=html.replace(x,y,1)
    pack=lambda z:json.dumps(list(z),separators=(',',':'))
    returns=['DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE','COLD_RETURN_WRITE','AES_MODAL_RETURN_WRITE','SCENE_STAGE_RETURN_WRITE','DESKTOP_ALERT_RETURN_WRITE']
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+json.dumps([ol[k][1] for k in returns])+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+json.dumps([nl[k][1] for k in returns])+',8);')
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
    assert all(ol[k]==nl[k] for k in ('RECHECK_READ','RECHECK_COMMIT','PUBLISH_READ','PUBLISH_COMMIT','APP_READ','APP_COMMIT','SNAP_READ_RECORD','LOOKUP_RESULT'))
    basic=lambda l:json.dumps({'postChar':l['SHELL_POST_CHAR'][1],'basicEntry':l['SHELL_BASIC']})
    once('const BASIC_TEST_PROFILE='+basic(ol)+';','const BASIC_TEST_PROFILE='+basic(nl)+';')
    once('const APP_PREVIEW_RENDER_OK='+str(ol['SHELL_APP_RENDER_OK'][1])+';','const APP_PREVIEW_RENDER_OK='+str(nl['SHELL_APP_RENDER_OK'][1])+';')
    q=lambda l:'const ATLAS_APP_PROOF_LABELS=Object.freeze('+json.dumps(app_labels(l),separators=(',',':'))+');'
    once(q(ol),q(nl))
    q=lambda l,w:'const ATLAS_FILE_PROOF_LABELS=Object.freeze('+json.dumps(file_labels(l,w),separators=(',',':'))+');'
    once(q(ol,old),q(nl,new))
    allowed=lambda l:[l['OVERLAY_GATE_AES_MODAL_ENTER'][1]+5,l['OVERLAY_GATE_AES_MODAL_DECORATE'][1]+5]
    def rule(l):return '(profile===8&&v>4&&!(v===5&&this.mem[3832]===1&&'+json.dumps(allowed(l))+'.includes(this.pc))&&!(v===6&&this.mem[3526]===3&&this.pc==='+str(l['OVERLAY_GATE_SCENE_STAGE_PAGE'][1]+5)+')&&!(v===7&&this.mem[3526]===4&&this.pc==='+str(l['OVERLAY_GATE_DESKTOP_ALERT_PAGE'][1]+5)+'))'
    once(rule(ol),rule(nl))
    once('AES1d direct graphical desktop launcher (test only)','BOOTMODE1 native boot configuration (test only)')
    once('const DEFAULT_ATLAS_CONF="DEFAULT_PARTITION=APPS32.IMG\\nAUTO_MOUNT=1";', 'const DEFAULT_ATLAS_CONF="DEFAULT_PARTITION=APPS32.IMG\\nAUTO_MOUNT=1\\nBOOT_MODE=TEXT";')
    once('["DEFAULT_PARTITION","AUTO_MOUNT"].includes(m[1])','["DEFAULT_PARTITION","AUTO_MOUNT","BOOT_MODE"].includes(m[1])')
    old_conf=''' if(!/^[A-Za-z0-9_.-]{1,64}\\.img$/i.test(keys.DEFAULT_PARTITION||"")||!["0","1"].includes(keys.AUTO_MOUNT))throw Error("ATLAS.CONF: DEFAULT_PARTITION=Name.IMG und AUTO_MOUNT=0/1 benötigt");
 return Object.freeze({partition:keys.DEFAULT_PARTITION,auto:keys.AUTO_MOUNT==="1"});'''
    new_conf=''' if(keys.DEFAULT_PARTITION===undefined&&keys.AUTO_MOUNT===undefined&&keys.BOOT_MODE!==undefined){keys.DEFAULT_PARTITION="APPS32.IMG";keys.AUTO_MOUNT="1";}
 if(!/^[A-Za-z0-9_.-]{1,64}\\.img$/i.test(keys.DEFAULT_PARTITION||"")||!["0","1"].includes(keys.AUTO_MOUNT)||!["TEXT","DESKTOP"].includes(keys.BOOT_MODE??"TEXT"))throw Error("ATLAS.CONF: DEFAULT_PARTITION, AUTO_MOUNT=0/1, BOOT_MODE=TEXT/DESKTOP prüfen");
 return Object.freeze({partition:keys.DEFAULT_PARTITION,auto:keys.AUTO_MOUNT==="1",boot:keys.BOOT_MODE??"TEXT"});'''
    once(old_conf,new_conf)
    once('cpu.mem[14463]=atlasBootConfig.auto&&match?23130:0;','cpu.mem[14463]=atlasBootConfig.auto&&match?(atlasBootConfig.boot==="DESKTOP"?23131:23130):(!atlasBootConfig.auto&&atlasBootConfig.boot==="DESKTOP"?23132:0);')
    once('$("demo").onclick=()=>{diskBytes=DEMO;','$("demo").onclick=()=>{diskBytes=DEMO;atlasDiskName="APPS32.IMG";atlasDiskExplicit=true;')
    once('+(match?atlasDiskName:"Bitte "+atlasBootConfig.partition+" auswählen");','+(match?atlasDiskName:"Bitte "+atlasBootConfig.partition+" auswählen")+" · Boot-Vorgabe: "+atlasBootConfig.boot;')
    if HTML_PIN is not None:assert sha(html.encode())==HTML_PIN
    out.mkdir(parents=True,exist_ok=True)
    for n in ('APPS32.IMG','ALT.IMG'):shutil.copyfile(previous/n,out/n)
    (out/'candidate.html').write_text(html);(out/'labels.json').write_text(json.dumps(nl));(out/'instruction_store.rom16le').write_bytes(new)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS native boot configuration candidate',sha(new),sha(html.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('previous',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.previous,a.font,a.out)
