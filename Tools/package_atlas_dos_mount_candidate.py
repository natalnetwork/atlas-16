"""DOS1f2 test-only exact ROM/immutable media mount observer, no guest lease."""
import argparse,hashlib,json
from pathlib import Path
from package_atlas_dos_media_candidate import build as prior
ROOT=Path(__file__).resolve().parents[1]
BASE_PIN='8f7d5cb5852e3c72dac4850078f3ec101408e59139e3284b6a707d1cbb5c3d49'
LABEL_PIN='d3e96475a9172188c71b4e35d41d53256cff79e24a81a3e4f0954d2a30384608'
HOOKS={'SHELL_MOUNT':6163,'FS_HEADER_BEGIN':1337,'DOS1D_CALL_ENTRY':22834,
       'DOS1D_CALL_VERIFY':22846,'SHELL_MOUNT_OK':6730,'SHELL_OUTPUT_DONE':5712,
       'KEY_POLL':969,'CONSOLE_STEP':2616,'LOOKUP_BEGIN':2267,'LOOKUP_RESULT':2339,
       'DIR_FAIL':2237,'FAIL':903,'SHELL_MOUNT_ERROR':6246,'SHELL_APP_QUARANTINE':20935}
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(html,labels):
    def once(a,b):
        nonlocal html
        if html.count(a)!=1:raise ValueError(f'Unexpected mount hook anchor: {a[:80]}')
        html=html.replace(a,b,1)
    if sha(html.encode())!=BASE_PIN or any(labels.get(n)!=[None,pc] for n,pc in HOOKS.items()):
        raise ValueError('unreviewed DOS1f1 base image or native hook addresses')
    provider=(ROOT/'Software/simulator/atlas_immutable_media.js').read_text()
    observer=(ROOT/'Software/simulator/atlas_verified_mount.js').read_text()
    once(provider,provider+'\n'+observer)
    once('#media=new AtlasImmutableMediaAPI.AtlasImmutableMedia();','#media=new AtlasVerifiedMountAPI.AtlasVerifiedMountMedia();')
    old=' isMediaReceiptCurrent(receipt){return this.#media.isVerified(receipt);}'
    new=old+'''
 // Host-only test API: arm one verified mount; never sets guest RAM.
 #mountIdle(){return !this.storageBusy&&!this.storageDone&&!this.storageBad&&!this.storageReject&&!this.storageValid&&!this.storageReadValid&&this.mem[27]===0&&this.mem[33]===0&&this.mem[31]!==1;}
 armNextVerifiedMount(receipt){
  if(this.#retired||!this.plus||this.mem[20]!==2||this.mem[155]!==1||this.mem[43]!==0||!this.#mountIdle())return this.#media.revokeEvidence();
  return this.#media.armNextMount(receipt);
 }
 currentVerifiedMount(){
  // Busy phases are never returned as a current usable mount receipt.
  if(!this.#media.currentMountReceipt())return null;
  if(this.#retired||!this.plus||this.mem[20]!==2||this.mem[189]!==1||this.storageBad||this.storageReject){this.#media.revokeEvidence();return null;}
  if(!this.#mountIdle()||this.mem[43]!==0)return null;
  return this.#media.validateCurrent(this.#mountObservation())?this.#media.currentMountReceipt():null;
 }
 isVerifiedMountCurrent(receipt){return !!receipt&&receipt===this.currentVerifiedMount();}
 verifiedMountMetadata(receipt){return this.isVerifiedMountCurrent(receipt)?this.#media.metadataSnapshot(receipt):null;}
 #mountObservation(){
  const m=this.mem,n=m[245];
  return {profile:m[20],state:m[155],command:m[43],status:m[44],operation:m[92],mounted:m[189],
    idle:this.#mountIdle(),raw:m[188],completion:m[187],
    header:Array.from(m.slice(45,50)),count:n,cachePointer:m[244],
    cache:n<=256?Array.from(m.slice(6912,6912+9*n)):[],
    query:[m[123],...m.slice(115,123)],result:Array.from(m.slice(110,115))};
 }
 #observeMountHook(){
  // These are exact common-ROM PCs in the independently pinned image.
  // Context is read only; guest-provided values can reject but never arm.
  const h=this.#media,pc=this.pc;
  if(this.storageBad||this.storageReject)h.revokeEvidence();
  if(pc===1337){
   if(this.storageBusy||this.storageDone){h.revokeEvidence();throw Error("Pending sector at mount boundary");}
   h.beginMount(this.#mountObservation());return;
  }
  if(!h.hasEvidence)return;
  if(pc===6163){h.observeMountRequest(this.#mountObservation());return;}
  if(pc===2267){h.beginLookup(this.#mountObservation());return;}
  if(pc===2237||pc===903||pc===6246||pc===20935){h.revokeEvidence();return;}
  if(pc===22834&&h.phase==="reading"){
   const pointer=this.mem[86],i=this.mem[245];
   h.observeEntry({index:i,pointer,words:pointer>=3840&&pointer<=4080?Array.from(this.mem.slice(pointer,pointer+16)):[]});return;
  }
  if(pc===22846&&h.phase==="reading"){h.observeDirectory(this.#mountObservation());return;}
  if(pc===6730&&h.operation==="mount"){h.observeMountOK(this.#mountObservation());return;}
  if(pc===5712&&h.operation==="mount"){h.observeOutputDone(this.#mountObservation());return;}
  if(pc===2339&&h.operation==="lookup"){h.observeLookupResult();return;}
  if(pc===969&&h.phase==="output-done"){h.observeIdle(this.#mountObservation());return;}
  if(pc===2616&&h.phase==="lookup-result"){h.observeLookupComplete(this.#mountObservation());return;}
 }
'''
    once(old,new)
    once('''  // Actual native new-mount entry, not guest-provided lease fields.
  // Common PC is shared across all instruction banks.
  if(this.plus&&this.pc===1337){
   if(this.storageBusy||this.storageDone)throw Error("Pending sector at mount boundary");
   this.#media.rotate();
  }''','''  if(this.plus)this.#observeMountHook();''')
    # Cancellation explicitly revokes evidence, even before a normal
    # shell-level error is returned; the original pin is still its own type.
    once('this.storageError=5;this.storageDelay=0;this.#requestToken=null;return;','this.storageError=5;this.storageDelay=0;this.#requestToken=null;this.#media.revokeEvidence();return;')
    once('DOS1f1 immutable media candidate (test only)','DOS1f2 verified mount evidence candidate (test only)')
    return html
def build(sdk,font,out):
    prior(sdk,font,out)
    labels=out/'labels.json'
    if sha(labels.read_bytes())!=LABEL_PIN:raise ValueError('unreviewed label map')
    path=out/'candidate.html';path.write_text(patch(path.read_text(),json.loads(labels.read_text())))
    print('PASS exact pinned ROM unchanged; host-only mount/lookup evidence adapter')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.sdk,a.font,a.out)
