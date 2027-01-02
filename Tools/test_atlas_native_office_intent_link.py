"""Exact ROM ordinary F6/F7 guest event markers; no grant or file effect."""
import argparse,hashlib,struct
from pathlib import Path
from atlas_native_office_intent_link import build,KEY_OPEN,KEY_SAVE,DENY
from atlas_native_office_identity import expected_image
from test_atlas_native_office_link import cpu,gui_cpu,edit,gui_edit
from test_atlas_native_document_lease import drive
from atlas_graphics_font import import_font
from atlas_app import TEXT,GUI

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);a=p.parse_args()
    old,new=build(a.font);raw=new[0];rom=struct.unpack('<90112H',raw);prior=struct.unpack('<90112H',old[0]);labels=new[2]
    names=['sheet','db','db2'];markers=tuple(f'OFFICE_INTENT_{op}_{pr}' for pr in range(1,4) for op in ('OPEN','SAVE'))
    marker_pc={labels[k][1]:k for k in markers}
    for pr,name in enumerate(names,1):
        image=expected_image(name)
        m,n=cpu(image,rom,labels);b,q=cpu(image,prior,old[2]);assert n==q and m.banks==b.banks
        # Ordinary printable entry: identical retired cycles and banks.
        assert edit(m,ord('E'))==edit(b,ord('E')) and m.banks==b.banks
        for key,op in ((KEY_OPEN,'OPEN'),(KEY_SAVE,'SAVE')):
            banks={k:v[:] for k,v in m.banks.items()};before=m.ram[:];m.ram[24]+=1;m.ram[25]=key;old_sel=m.sel
            stop,n=drive(m,'SHELL_APP_KEY',markers+(DENY,'KEY_POLL'))
            assert stop==f'OFFICE_INTENT_{op}_{pr}',(name,stop)
            stop,n2=drive(m,None,('KEY_POLL',));assert stop=='KEY_POLL' and m.sel==old_sel
            assert m.ram[156]==m.ram[24] and all(m.ram[i]==v for i,v in enumerate(before) if i not in (24,25,156))
            assert m.banks==banks
            # Same consumed key sequence is never a second intent.
            stop,n=drive(m,'SHELL_APP_KEY',markers+(DENY,'KEY_POLL'));assert stop=='KEY_POLL'
        for key in (148,149,152):
            m.ram[24]+=1;m.ram[25]=key
            stop,_=drive(m,'SHELL_APP_KEY',markers+(DENY,'KEY_POLL'));assert stop==DENY
        # Guard refusals: shape alone is not authority and no gate changes.
        for field,value in ((3610,0),(3611,9),(155,13),(20,1),(2805,0),(2805,3),(2806,2),(3526,1),(14756,0),(14760,0)):
            m,_=cpu(image,rom,labels);m.ram[field]=value
            before=m.ram[:];m.ram[24]+=1;m.ram[25]=KEY_OPEN
            stop,_=drive(m,'SHELL_APP_KEY',markers+(DENY,'KEY_POLL'));assert stop==DENY,(name,field,stop)
            assert all(m.ram[i]==v for i,v in enumerate(before) if i not in (24,25,156))
        # Real GUI scheduler input path, not direct entry to the key handler.
        font=import_font(a.font,size=14,codepoints=range(32,127))
        m,_=gui_cpu(image,raw,labels,font,pr);b,_=gui_cpu(image,old[0],old[2],font,pr)
        assert gui_edit(m,ord('E'))==gui_edit(b,ord('E')) and m.banks==b.banks
        seen=[];step=m.step_native
        def trace():
            if m.pc in marker_pc:seen.append(marker_pc[m.pc])
            step()
        m.step_native=trace
        banks={k:v[:] for k,v in m.banks.items()};surface=m.writes.copy();mode_trace=m.mode_requests[:]
        for key,op in ((KEY_OPEN,'OPEN'),(KEY_SAVE,'SAVE')):
            m.keyboard=key
            for _ in range(4):m.poll()
            m.keyboard=0
            for _ in range(2):m.poll()
        assert seen==[f'OFFICE_INTENT_OPEN_{pr}',f'OFFICE_INTENT_SAVE_{pr}'],(name,seen)
        assert m.banks==banks and m.writes==surface and m.mode_requests==mode_trace and m.ram[155]==14
        print('PASS',name,'TEXT + actual GUI scheduler F6/F7, held suppression, ten context refusals, unchanged ordinary cycles/banks',flush=True)
    print('ROM',hashlib.sha256(raw).hexdigest(),new[3])
if __name__=='__main__':main()
