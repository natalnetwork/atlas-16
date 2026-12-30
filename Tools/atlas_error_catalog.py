"""ERR1 offline diagnostic reference.

This is not a trusted status producer, an OS API, or live device access.
A caller must prove a fresh completion from the appropriate producer;
the exact ROM-site mapping is an additional fixture guard, not authority.
"""
from dataclasses import dataclass,replace
import json,re
from pathlib import Path
from types import MappingProxyType

DOMAINS={'SHELL','BAS','ATX','SECTOR','FS','PRESENT','DOSFILE','DOSFIND','HPSLOAD','NET','FONT','ATXLOAD','ATXTEXT','ATXGUI','FILL'}
KINDS={'info','pending','error','busy','cancelled'}
CERTAINTY={'known','uncertain'}
CODE=re.compile(r'[A-Z]{2,5}-[0-9]{3}(?:-[A-Z]{1,8})?\Z',re.ASCII)
TAG=re.compile(r'[A-Z][A-Z0-9_]{0,40}\Z',re.ASCII)
PIN=re.compile(r'[0-9a-f]{64}\Z',re.ASCII)

def uint(x,maximum=65535):return type(x) is int and 0<=x<=maximum

@dataclass(frozen=True)
class Diagnostic:
    code:str
    kind:str
    certainty:str
    problem:str
    recovery:str
    data:str
    domain:str|None=None
    raw:int|None=None
    line:int|None=None
    page:int|None=None
    pc:int|None=None

UNKNOWN=Diagnostic('SYS-000','unknown','uncertain',
    'The status or its completion context is unknown.',
    'Stop the affected operation; check the producer and verified state before retrying.',
    'No successful result or data validity is confirmed.')

@dataclass(frozen=True)
class Observation:
    rom_pin:str
    page:int|None
    pc:int
    raw:int
    complete:bool
    basic:tuple|None=None

def inventory(rom,labels):
    """Enumerate every direct @188; M=D site in exact four-page ROM.

    All such exact-ROM stores are reviewed. The one D=1 HELP writer
    uses D=1 rather than @1; D=A. Reject other dynamic write forms.
    Other indirect stores are not an authorization to decode.
    """
    if len(rom)!=57344:raise ValueError('expected four-page image')
    sites=[]
    for i in range(len(rom)-1):
        if rom[i]!=188 or rom[i+1]!=0xe308:continue
        page=None if i<24576 else (i-24576)//8192
        pc=i if page is None else 24576+(i-24576)%8192
        tag=next((x for x,v in sorted(labels.items(),key=lambda z:z[1][1],reverse=True) if v[1]<=pc and v[0]==page),None)
        if rom[i-1]==0xec10:raw=rom[i-2]
        elif rom[i-1]==0xefd0 and tag=='SHELL_HELP':raw=1
        else:raise ValueError('unreviewed shell status writer')
        if not uint(raw) or not tag:raise ValueError('invalid status source')
        sites.append(dict(page=page,pc=pc+1,raw=raw,tag=tag))
    return sites

class Catalog:
    def __init__(self,table,site_table):
        if table.get('schema')!='atlas-error-catalog-v1' or table.get('language')!='en':
            raise ValueError('catalogue schema')
        if site_table.get('schema')!='atlas-error-shell-sites-v1' or not PIN.fullmatch(site_table.get('rom_pin','')):
            raise ValueError('site schema')
        self.pin=site_table['rom_pin']
        by_key={};codes=set();raw_index={}
        required={'domain','raw','tag','code','kind','certainty','problem','recovery','data'}
        for row in table['entries']:
            if set(row)!=required or row['domain'] not in DOMAINS or not uint(row['raw']) or not TAG.fullmatch(row['tag']) or not CODE.fullmatch(row['code']) or row['kind'] not in KINDS or row['certainty'] not in CERTAINTY:
                raise ValueError('invalid catalogue row')
            for field in ('problem','recovery','data'):
                v=row[field]
                if not isinstance(v,str) or not 1<=len(v)<=200 or not v.isascii() or not all(32<=ord(c)<=126 for c in v):
                    raise ValueError('invalid printable diagnostic')
            domain,raw,tag=row['domain'],row['raw'],row['tag']
            key=(domain,raw,tag)
            if key in by_key or row['code'] in codes:raise ValueError('duplicate diagnostic')
            d=Diagnostic(**{k:row[k] for k in ('code','kind','certainty','problem','recovery','data')},domain=domain,raw=raw)
            by_key[key]=d;codes.add(row['code']);raw_index.setdefault((domain,raw),[]).append(d)
        sites={};mapped=set()
        for row in site_table['sites']:
            if set(row)!= {'page','pc','raw','tag'}:raise ValueError('invalid site fields')
            p,pc,raw,tag=row['page'],row['pc'],row['raw'],row['tag']
            if not uint(pc,32767) or not (p is None and pc<24576 or uint(p,3) and pc>=24576) or not uint(raw):
                raise ValueError('invalid site address')
            key=('SHELL',raw,tag)
            if (p,pc) in sites or key not in by_key or key in mapped:raise ValueError('ambiguous site')
            sites[(p,pc)]=key;mapped.add(key)
        if mapped!={key for key in by_key if key[0]=='SHELL'}:raise ValueError('incomplete shell inventory')
        if any(len(values)!=1 for (d,_),values in raw_index.items() if d!='SHELL'):
            raise ValueError('ambiguous domain result')
        self._by_key=MappingProxyType(by_key)
        self._raw=MappingProxyType({k:tuple(v) for k,v in raw_index.items()})
        self._sites=MappingProxyType(sites)
        self.sites=[dict(page=p,pc=pc,raw=key[1],tag=key[2]) for (p,pc),key in sites.items()]
    @classmethod
    def load(cls,table,sites):
        return cls(json.loads(Path(table).read_text()),json.loads(Path(sites).read_text()))
    def lookup(self,domain,raw,*,complete):
        # A caller's validated phase/terminal observation is indispensable.
        if complete is not True or not isinstance(domain,str) or domain=='SHELL' or not uint(raw):
            return UNKNOWN
        rows=self._raw.get((domain,raw),())
        return rows[0] if len(rows)==1 else UNKNOWN
    def shell(self,obs):
        if not isinstance(obs,Observation) or obs.complete is not True or obs.rom_pin!=self.pin or not uint(obs.pc,32767) or not uint(obs.raw) or not (obs.page is None or uint(obs.page,3)):
            return UNKNOWN
        key=self._sites.get((obs.page,obs.pc))
        if key is None or key[1]!=obs.raw:return UNKNOWN
        d=self._by_key[key]
        if key[2]=='SB_ERROR':
            # 9990..9993 are committed by the BASIC shell only after
            # program termination. On failure result/count must be zero.
            b=obs.basic
            if type(b) is tuple and len(b)==4 and all(uint(x) for x in b) and b[1:3]==(0,0) and b[3]<=256:
                basic=self.lookup('BAS',b[0],complete=True)
                if basic.kind in ('error','cancelled'):
                    d=replace(basic,line=b[3] or None)
        elif key[2]=='SB_SUCCESS' and obs.basic is not None:
            b=obs.basic
            if not (type(b) is tuple and len(b)==4 and all(uint(x) for x in b) and b[0]==1 and b[3]==0):
                return UNKNOWN
        return replace(d,page=obs.page,pc=obs.pc)

def format_diagnostic(d,*,developer=False):
    """Only catalogue phrases plus bounded numeric context. No guest text."""
    suffix=f' (line {d.line})' if d.line is not None else ''
    result=f'{d.code}{suffix}: {d.problem}\nAction: {d.recovery}\nData: {d.data}'
    if d.certainty=='uncertain':result+='\nCause: not confirmed.'
    if developer is True and d.raw is not None:
        result+=f'\nDiagnostic context: {d.domain} status {d.raw}'
        if d.pc is not None:result+=f', '+('common' if d.page is None else f'page {d.page}')+f', PC {d.pc}'
    return result
