"""ERR1: opt-in native BASIC diagnostic queue, on cold error path only."""
from pathlib import Path
import hashlib,json
from atlas_dos_revoke_compact import components,build as prior_build
from build_atlas_os_overlay_candidate import partition
from atlas_instruction_image import sha
ROOT=Path(__file__).resolve().parents[1]
BASE_SHA='857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047'
REGION_SHA='567a797b2d6472d8254d9cea83ae9bc0f3c47608b6405a96a939ddccaff4189d'
HEADLINES={2:'SYNTAX',3:'NUMBER RANGE',4:'UNDEFINED VAR',5:'STACK FULL',
           6:'CAPACITY',7:'BUDGET LIMIT',8:'DIVIDE BY ZERO',9:'FOR STEP ZERO',
           10:'BAD BOUNDS',11:'INPUT CANCEL'}

def line(text,start=193):
    # Group fixed ASCII literal writes by value. No dynamic pointers.
    code=[];groups={}
    for i,c in enumerate(text):groups.setdefault(ord(c),[]).append(start+i)
    for c,addrs in groups.items():
        code += [f'@{c}','D=A']
        for a in addrs:code += [f'@{a}','M=D']
    return code

def patch(h):
    left='(SB_ERROR)\n';right='(SB_ERROR_LINE)\n'
    if h.count(left)!=1 or h.count(right)!=1:raise ValueError('BASIC error boundary drift')
    a,b=h.index(left),h.index(right)
    if hashlib.sha256(h[a:b].encode()).hexdigest()!=REGION_SHA:raise ValueError('unreviewed BASIC error source')
    table=json.loads((ROOT/'Spec/atlas_error_catalog_v1.json').read_text())
    codes={r['raw']:r['code'] for r in table['entries'] if r['domain']=='BAS' and r['kind'] in ('error','cancelled')}
    if set(codes)!=set(HEADLINES):raise ValueError('unreviewed BASIC code set')
    if any(codes[n]!=f'BAS-{n:03d}' for n in HEADLINES):raise ValueError('native stable code drift')
    # Only a valid bounded error number can enter the local jump table.
    # Jump target is fixed same bank plus 2*(status-2), no arbitrary raw PC.
    c=['(SB_ERROR)','@74','D=A','@188','M=D',
       '@4482','D=M','@ERR_BAS_UNKNOWN','D;JLT','@2','D=D-A','@ERR_BAS_UNKNOWN','D;JLT',
       '@9','D=D-A','@ERR_BAS_UNKNOWN','D;JGT','@9','D=D+A','@4685','M=D']
    c += line('BAS-0')+['@4685','D=M','D=D+M','@ERR_BAS_TABLE','A=D+A','0;JMP','(ERR_BAS_TABLE)']
    for n in sorted(HEADLINES):c += [f'@ERR_BAS_{n}','0;JMP']
    for n in [*sorted(HEADLINES),None]:
        text=(codes[n]+' '+HEADLINES[n] if n is not None else 'SYS-000 BASIC ERROR')
        if len(text)+6+3+9>=41:raise ValueError('diagnostic response exceeds queue')
        c += ['(ERR_BAS_UNKNOWN)' if n is None else f'(ERR_BAS_{n})']+line(text if n is None else text[5:],193 if n is None else 198)
        c += [f'@{193+len(text)}','D=A','@4685','M=D','@ERR_BAS_SUFFIX','0;JMP']
    c += ['(ERR_BAS_SUFFIX)']
    for char in ' LINE ':c += [f'@{ord(char)}','D=A','@4685','A=M','M=D','@4685','M=M+1']
    c += ['(ERR_BAS_LINE)','@4485','D=M','@ERR_BAS_LINE_UNKNOWN','D;JLE',
          '@256','D=D-A','@ERR_BAS_LINE_UNKNOWN','D;JGT','@4485','D=M','@4676','M=D',
          '@SB_ERROR_LINE','D=A','@4677','M=D','@SB_FORMAT','0;JMP',
          '(ERR_BAS_LINE_UNKNOWN)','@63','D=A','@4685','A=M','M=D','@4685','M=M+1','@SB_PROMPT','0;JMP']
    return h[:a]+'\n'.join(c)+'\n'+h[b:]

def build(source):
    base,_,_,_,_=prior_build(source)
    if sha(base)!=BASE_SHA:raise ValueError('unreviewed predecessor')
    h,c,p,m=components(source)
    return partition(patch(h),extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m)
