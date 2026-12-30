"""CODE2b: explicit private CRC ROM/host-observer candidate; never release SDK."""
import argparse,hashlib,json,shutil,struct
from pathlib import Path
from package_atlas_dos_app_proof_candidate import app_labels
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as native
from test_atlas_crc32_owner_rtl import BASE,CANDIDATE,OPTS
BASE_HTML='544e10abfe2db133b88084c58fa7c4134fa8f989e0c915ee48ffdc169bd378aa'
HTML_PIN='267776bd09cc54a55dca6d9da3476f04ebc5e275bf545453f42260584b9f675a'
def sha(data):return hashlib.sha256(data).hexdigest()
def file_labels(labels,raw):
    w=struct.unpack('<90112H',raw)
    def pc(n,off=0,page=None):
        p,a=labels[n];assert p==page,(n,p,page);return a+off
    def instruction(n,off,word,page=None):
        a=pc(n,off,page);assert w[a+(page or 0)*8192]==word,(n,off);return a
    l=dict(entry=pc('DOS1D_CALL_FILE'),query=pc('DOS1D_CALL_QUERY'),after=pc('DOS1D_AFTER_FILE'),returnJump=instruction('DOS1D_RESUME_FILE',10,60039),
      match=pc('FILE_MATCH_DONE',page=3),recordRead=instruction('SNAP_READ_RECORD',2,64528,3),success=pc('DATA_SUCCESS',page=3),
      submit=instruction('DATA_SUBMIT',261,58120,3),strobe=instruction('SECTOR_CHECK_DEVICE',40,58120),index=instruction('SECTOR_INDEX',11,58120),
      halRead=instruction('SECTOR_FETCH',15,64528),halStore=instruction('SECTOR_FETCH',18,58120),
      dataRead=instruction('DATA_WORD',2,64528,3),dataStore=instruction('DATA_STORE_WORD',4,58120,3),
      backLocal=instruction('DATA_READBACK',2,64528,3),backRead=instruction('DATA_READBACK',5,62672,3),
      fetch=pc('DATA_FETCH',page=3),fetchRead=instruction('DATA_FETCH',317,64528,3),fetchDone=pc('DATA_FETCH_DONE',page=3))
    for n,ofs in [('DATA_SUCCESS',251),('DATA_SUCCESS',253),('DATA_SUCCESS',257),('DATA_SUCCESS',261),('DATA_SUCCESS',265),('DATA_SUCCESS',519),('DATA_FETCH',585),('DATA_FETCH',589),('DATA_FETCH',593),('DATA_FETCH',597),('DATA_FETCH',615),('DATA_FETCH_DONE',253)]:
        instruction(n,ofs,64984 if ofs==251 else 58120,3)
    return l

def patch(html,labels,rom,font):
    assert sha(html.encode())==BASE_HTML and sha(rom)==BASE
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError('CRC host anchor drift: '+a[:120])
        html=html.replace(a,b,1)
    src=profile_source(font,True)
    old,_,ol,_,og=native(src,**OPTS)
    new,manifest,nl,rep,ng=native(src,**OPTS,crc_candidate=True)
    assert old==rom and ol==labels and sha(new)==CANDIDATE
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',new)
    pack=lambda w:json.dumps(list(w),separators=(',',':'))
    once('const ROM='+pack(a[:32768])+';','const ROM='+pack(b[:32768])+';')
    returns=lambda l:json.dumps([l[n][1] for n in ('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE','CURSOR_OVERLAY_RETURN_WRITE','COLD_RETURN_WRITE')])
    once('bankedDesktop('+pack(a)+',25760,9998,'+json.dumps(og)+','+returns(ol)+',8);','bankedDesktop('+pack(b)+',25760,9998,'+json.dumps(ng)+','+returns(nl)+',8);')
    # All common and page1 observation boundaries unchanged; only page3/4
    # shifted observer sites below are updated. Pin each previous string.
    names=('FS_HEADER_BEGIN','SHELL_MOUNT','LOOKUP_BEGIN','DIR_FAIL','FAIL','SHELL_MOUNT_ERROR','SHELL_APP_QUARANTINE','DOS1D_CALL_ENTRY','DOS1D_AFTER_ENTRY','DOS1D_CALL_VERIFY','DOS1D_AFTER_VERIFY','SHELL_MOUNT_OK','SHELL_OUTPUT_DONE','LOOKUP_RESULT','DOS1D_CHECK_BOUNDARY','DOS1D_CHECK_RETURN','DOS1D_LOOKUP_BOUNDARY','DOS1D_LOOKUP_RETURN','BP_PHASE_ENTER','DOS1D_CALL_QUERY','DOS1D_CALL_FILE','DOS1D_APP_BOUNDARY','BP_PHASE_RELEASE_STORE','SHELL_APP_RENDER_OK','SHELL_POST_CHAR','SHELL_BASIC')
    assert all(ol[k]==nl[k] for k in names) and app_labels(ol)==app_labels(nl)
    for offs in (2,3,5):
        k='READ' if offs==2 else 'COMMIT'
        q=lambda l:f'this.pc!==(s.phase==="rechecking"?{l["RECHECK_"+k][1]+offs}:{l["PUBLISH_"+k][1]+offs})||this.instructionPage!==4'
        once(q(ol),q(nl))
    once(f'this.pc!=={ol["APP_READ"][1]+2}||this.instructionPage!==4',f'this.pc!=={nl["APP_READ"][1]+2}||this.instructionPage!==4')
    once(f'this.pc!=={ol["APP_COMMIT"][1]}+expected[0]',f'this.pc!=={nl["APP_COMMIT"][1]}+expected[0]')
    once(f'this.instructionPage===3&&pc==={ol["SNAP_READ_RECORD"][1]+2}',f'this.instructionPage===3&&pc==={nl["SNAP_READ_RECORD"][1]+2}')
    def desc(labels,raw):return 'const ATLAS_FILE_PROOF_LABELS=Object.freeze('+json.dumps(file_labels(labels,raw),separators=(',',':'))+');'
    once(desc(ol,old),desc(nl,new))
    once('DOS1f4b2c exact private file payload proof (test only)','CODE2b CRC optional private owner candidate (test only)')
    if HTML_PIN is not None:assert sha(html.encode())==HTML_PIN
    return html,nl,rep,new,manifest
def create(previous,font,out):
    old=(previous/'instruction_store.rom16le').read_bytes()
    html,labels,rep,rom,manifest=patch((previous/'candidate.html').read_text(),json.loads((previous/'labels.json').read_text()),old,font)
    out.mkdir(parents=True,exist_ok=True)
    for n in ('APPS32.IMG','ALT.IMG'):shutil.copyfile(previous/n,out/n)
    (out/'candidate.html').write_text(html);(out/'labels.json').write_text(json.dumps(labels));(out/'instruction_store.rom16le').write_bytes(rom)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'partition.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('PASS explicit CRC ROM/observer remap',sha(rom),sha(html.encode()),rep)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('previous',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.previous,a.font,a.out)
