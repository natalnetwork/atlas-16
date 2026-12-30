"""ERR2a: opt-in, exact ERR1 ROM plus passive trusted-host receipts."""
import argparse,hashlib,json,re,struct
from pathlib import Path
from dataclasses import asdict
from atlas_error_catalog import Catalog,Observation,UNKNOWN,inventory
from package_atlas_gui_reuse_candidate import write
ROOT=Path(__file__).resolve().parents[1]
HTML_SHA='5e74a9083dea57c5dc1bc80ef73c078dd2ee29003b9be7b745e1399ef95f9179'
LABEL_SHA='46ab5bf0dbaf94d2ce72c6787f612d673562958a87120c3aae4108a13e640cd3'
PIN='84a26a5f3e74311fe486938018dc7a90de147d9802b945a9b9b7906a2ec02ad3'
def sha(b):return hashlib.sha256(b).hexdigest()
def profile(html,labels):
    if sha(html.encode())!=HTML_SHA or sha(json.dumps(labels).encode())!=LABEL_SHA:raise ValueError('unreviewed ERR1 host or labels')
    rom=json.loads(re.search(r'bankedDesktop\((\[[0-9,]+\]),25760,9998,',html)[1])
    if sha(struct.pack(f'<{len(rom)}H',*rom))!=PIN:raise ValueError('unreviewed ROM')
    cat=Catalog.load(ROOT/'Spec/atlas_error_catalog_v1.json',ROOT/'Spec/atlas_error_shell_sites_basic_candidate_v1.json')
    if cat.pin!=PIN or inventory(rom,labels)!=cat.sites:raise ValueError('unreviewed status sites')
    names='SHELL_DISPATCH SHELL_INIT SHELL_APP_BEGIN SHELL_APP_RESTORE SHELL_APP_QUARANTINE SB_EXEC_RETURN SHELL_OUTPUT_DONE KEY_POLL FAIL IDLE DOS_OWNER_TRAP DOS_OWNER_STOP DOS1D_FATAL DOS1D_TRAP'.split()
    if any(labels[n][0]!=(1 if n=='SB_EXEC_RETURN' else None) for n in names):raise ValueError('hook page drift')
    hooks={n:labels[n][1] for n in names}
    detail=[]
    for addr in range(9990,9994):
        pairs=[i+1-8192 for i in range(hooks['SB_EXEC_RETURN']+8192,labels['SB_SUCCESS'][1]+8192) if rom[i]==addr and rom[i+1]==0xe308]
        if len(pairs)!=1:raise ValueError('unreviewed BASIC commit writer')
        detail+=pairs
    # Counter and terminal jump instructions, not just inferred labels.
    d=hooks['SHELL_OUTPUT_DONE']
    if rom[d+4:d+10]!=[187,0xfdc8,155,0xefc8,hooks['KEY_POLL'],0xea87]:raise ValueError('output commit drift')
    for n in ('IDLE','DOS_OWNER_STOP','DOS1D_TRAP'):
        at=hooks[n]
        if rom[at:at+2]!=[at,0xea87]:raise ValueError('terminal loop drift')
    sites=[dict(s,diagnostic=asdict(cat.shell(Observation(PIN,s['page'],s['pc'],s['raw'],True)))) for s in cat.sites]
    basic={i:asdict(cat.lookup('BAS',i,complete=True)) for i in range(2,12)}
    terminal=json.loads((ROOT/'Spec/atlas_error_terminal_catalog_v1.json').read_text())
    if terminal['schema']!='atlas-error-terminal-catalog-v1':raise ValueError('terminal catalogue version')
    t=terminal['entries']
    if {k:v.get('code') for k,v in t.items()}!={'boot':'SYS-001','quarantine':'SYS-002','gate':'SYS-003','owner':'SYS-004'}:raise ValueError('terminal catalogue identity')
    for v in t.values():
        if set(v)!={'code','kind','certainty','problem','recovery','data','domain'} or v['kind']!='error' or v['certainty']!='uncertain' or v['domain']!='KERNEL':raise ValueError('terminal catalogue fields')
        if any(not isinstance(x,str) or not x.isascii() or not 1<=len(x)<=200 or not all(32<=ord(c)<=126 for c in x) for x in v.values()):raise ValueError('unreviewed terminal text')
    return dict(hooks=hooks,sites=sites,basic=basic,detailPCs=detail,terminal=dict(t,unknown=asdict(UNKNOWN)))
def patch(src,labels):
    p=profile(src,labels)
    def once(a,b):
        nonlocal src
        if src.count(a)!=1:raise ValueError('ERR2a host anchor drift: '+a[:60])
        src=src.replace(a,b,1)
    # Install immediately after the already-pinned banked class assignment
    # in the same classic script used by browser, Node, and SDK fixtures.
    a=src.index('globalThis.AtlasDesktopRuntime.AtlasDesktopCPU=globalThis.AtlasInstructionOverlay.bankedDesktop(')
    end=src.index(');',a)+2
    body=(ROOT/'Software/simulator/atlas_error_receipt.js').read_text()
    original=src[a:end]
    once(original,original+'\n'+body+'\nglobalThis.AtlasDesktopRuntime.AtlasDesktopCPU=globalThis.AtlasErrorReceiptAPI.wrap(globalThis.AtlasDesktopRuntime.AtlasDesktopCPU,'+json.dumps(p,separators=(',',':'))+');')
    once('function reset(){commandBrowse=0;', 'function reset(){if(cpu)cpu.retireDiagnosticSession();commandBrowse=0;')
    once('ERR1 BASIC diagnostic candidate (test only)','ERR2a scoped diagnostic receipts (test only)')
    return src
def build(sdk,font,out):
    write(sdk,font,out,dos_cleanup=True,basic_errors=True)
    file=out/'candidate.html';file.write_text(patch(file.read_text(),json.loads((out/'labels.json').read_text())))
    print('PASS ERR2a exact ERR1 ROM and pinned observer')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.sdk,a.font,a.out)
