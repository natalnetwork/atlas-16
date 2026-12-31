"""Experimental native read-only status service SYS46: real VM plus model fixture.

Retained records here are fixture inputs, not persisted storage proof.
The separate stream integration exercises the same query after actual
C-peer responses and tests its effect on an actual application.
"""
import argparse,hashlib,struct,json
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_atx3_file_stream import builds as prior
from test_atlas_atx3_file_begin import launch,CPU
from atlas_app import encode,TEXT

BASE='5104d677ad0daad6947976e74ae7f9f97f3b1ad17e9fcf74298c3cea30f471b9'
FIELDS=(3659,3680,3681,3683,3707,3708,3670,3671,3720,3721,3722,3723)
def builds(font,red=False):
    old,l,b=prior(font);assert hashlib.sha256(old).hexdigest()==BASE
    if red:return old,l,b
    raw,_,l,b,_=build_rom(profile_source(font,True),**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True)
    return raw,l,b

def program(indices,start=False):
    key=[(18,35)]
    for i,field in enumerate(indices):key.extend([(1,i),(1,field),(18,46),(20,0)])
    key.extend([(18,39),(21,0)])
    if start:return encode(key,TEXT,0,65535,64,1000)
    return encode([(18,32),(14,2+len(key))]+key+[(18,35),(18,39),(21,0)],TEXT,0,65535,64,1000)

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--red',action='store_true');p.add_argument('--report',type=Path);a=p.parse_args()
    lop=builds(a.font,a.red);cases={}
    # Kernel-retained evidence is the fixture. The app only asks by
    # documented index then saves returned values into its own VM heap.
    for case in ('open','idle','committed','local-error','initial','bad-index','signed-index','foreign','wrong-mode','ungranted','pending','fenced'):
        indices=([12] if case=='bad-index' else [65535] if case=='signed-index' else list(range(12)))
        m,s=launch(program(indices),lop)
        assert s=='STARTED',('native loader rejects SYS46',s,m.ram[2785])
        expected=[2,1,0,0,257,1,515,1,3,0,0x0304,110]
        if case in ('committed','local-error'):expected=[0,1 if case=='committed' else 2,0 if case=='committed' else 46,1,515,1,515,1,3,0,0x0304,110]
        elif case in ('idle','initial'):expected=[0]*12
        if case=='pending':expected[0]=1
        if case=='fenced':expected[0]=3
        for field,v in zip(FIELDS,expected):m.ram[field]=v
        m.ram[3660]=0 if case in ('idle','initial') else 8;m.ram[3661]=1 if m.ram[3660] else 0
        # Poison private IDs/credentials; they are not in the field table.
        for addr in range(3662,3670):m.ram[addr]=0x9abc
        if case=='foreign':m.ram[3660]=9
        if case=='wrong-mode':m.ram[3661]=2
        if case=='ungranted':m.ram[3254]=0
        before=m.ram[3659:3732][:]
        oldbank=m.ram[2806];oldheap=m.banks[208+oldbank][:]
        s,n=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
        assert s=='SHELL_APP_KEY_DONE' and m.ram[3659:3732]==before and not m.ram[3616] and not m.ram[3640]
        if case in ('open','idle','committed','local-error','initial'):
            assert m.ram[2804]==1 and m.banks[208+m.ram[2806]][64:76]==expected,(case,m.ram[2804],m.banks[208+m.ram[2806]][64:76],expected)
        else:
            assert m.ram[2804]!=1 and m.ram[2806]==oldbank and m.banks[208+oldbank]==oldheap,(case,m.ram[2804])
        cases[case]={'retired':n,'result':m.ram[2804]}
        print('PASS DOS2aa',case,cases[case],flush=True)
    # A query in START has no established owner/grant. It cannot
    # disclose state or publish an app frame.
    app=program([0],start=True);m=CPU(struct.unpack('<90112H',lop[0]),lop[1])
    m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(app);m.ram[9664]=1;m.ram[3611]=7
    m.ram[4096:6144]=struct.unpack('<2048H',app.ljust(4096,b'\0'))
    s,_=m.execute('SHELL_APP_BEGIN',('SHELL_APP_STARTED','SHELL_APP_ERROR','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
    assert s=='SHELL_APP_STARTED' and m.ram[2804]==7 and not m.ram[3616] and not m.ram[3640]
    s,_=m.execute('SHELL_APP_STARTED',('SHELL_APP_ERROR','SHELL_APP_BACKED'))
    assert s=='SHELL_APP_ERROR'
    cases['start-rejected']={'result':s}
    if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(lop[0]).hexdigest(),budget=lop[2],cases=cases,scope='real VM instruction model with retained evidence fixtures'),indent=2)+'\n')
if __name__=='__main__':main()
