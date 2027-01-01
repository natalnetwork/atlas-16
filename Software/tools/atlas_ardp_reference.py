"""Offline ARDP v1 reference. No transport, host filesystem or physical access.

Only a trusted local caller creates/enables a session and selects a provider.
The included provider is an in-memory fixture, NOT an Atlas CPU/IDE emulator.
Every wire reply identifies that fixture; capability absence is explicit.
"""
import json
import re
from dataclasses import dataclass,field
from typing import Optional

FRAME_MAX=65536
CHUNK_MAX=4096
FILE_MAX=256*1024
VOLUME_MAX=1024*1024
FILE_COUNT_MAX=64
IDLE=30
LIFETIME=120
BASE_COMMANDS=frozenset(('capabilities','status','file.write','file.read','input.key','input.pointer'))
IDE_COMMANDS=frozenset(('editor.open','editor.new','editor.type','editor.snapshot','editor.compile','editor.run','editor.close'))
TRACE_COMMANDS=frozenset(('trace.arm','trace.read'))
COMMANDS=BASE_COMMANDS|IDE_COMMANDS|TRACE_COMMANDS
def _int(v,lo,hi):return type(v) is int and lo<=v<=hi
def _path(v):
    return (isinstance(v,str) and 0<len(v)<=128 and
            all(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,31}',p) and p not in ('.','..')
                for p in v.split('/')))
def _pairs(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError('duplicate key')
        out[k]=v
    return out
def _constant(v):raise ValueError('nonfinite')
def _decode(raw):
    if type(raw) is not bytes or not 0<len(raw)<=FRAME_MAX or not raw.endswith(b'\n') or b'\n' in raw[:-1]:raise ValueError('frame')
    msg=json.loads(raw.decode('utf8','strict'),object_pairs_hook=_pairs,parse_constant=_constant)
    if type(msg) is not dict or set(msg)!={'v','seq','cmd','args'} or type(msg['args']) is not dict or type(msg['cmd']) is not str:raise ValueError('frame shape')
    return msg
def _valid(cmd,a):
    if cmd in ('status','capabilities','editor.snapshot','editor.compile','editor.run','editor.close','trace.read'):return not a
    if cmd in ('editor.open','editor.new'):
        return set(a)=={'name'} and type(a['name']) is str and re.fullmatch(r'[A-Z0-9][A-Z0-9_-]{0,11}\.BAS',a['name']) is not None
    if cmd=='trace.arm':
        return set(a) in ({'target','budget'},{'target','budget','pc'}) and a['target'] in ('editor','preview') and _int(a['budget'],1,64) and ('pc' not in a or _int(a['pc'],0,32767))
    if cmd=='editor.type':
        return set(a)=={'text'} and type(a['text']) is str and 0<len(a['text'])<=256 and all(c=='\n' or 32<=ord(c)<=126 for c in a['text'])
    if cmd in ('file.write','file.read'):
        fields={'path','offset','data'} if cmd=='file.write' else {'path','offset','length'}
        if set(a)!=fields or not _path(a['path']) or not _int(a['offset'],0,FILE_MAX):return False
        if cmd=='file.write':
            x=a['data']
            return type(x) is str and 0<len(x)<=2*CHUNK_MAX and len(x)%2==0 and re.fullmatch('[0-9a-fA-F]+',x) is not None and a['offset']+len(x)//2<=FILE_MAX
        return _int(a['length'],1,CHUNK_MAX) and a['offset']+a['length']<=FILE_MAX
    if cmd=='input.key':return set(a)=={'code','down'} and _int(a['code'],0,255) and type(a['down']) is bool
    if cmd=='input.pointer':return set(a)=={'x','y','buttons'} and _int(a['x'],0,1279) and _int(a['y'],0,719) and _int(a['buttons'],0,7)
    return False
class ProviderError(Exception):
    """Known operation error, with definitive no ambiguous side effect."""
    def __init__(self,code):self.code=code
@dataclass
class Session:
    provider_id:str
    generation:int
    now:int
    enabled:bool=field(default=False,init=False)
    fenced:bool=field(default=False,init=False)
    started:Optional[int]=field(default=None,init=False)
    last:int=field(init=False)
    seq:int=field(default=0,init=False)
    input_active:bool=field(default=False,init=False)
    def __post_init__(self):
        self.last=self.now
    def enable(self,*,now):
        if self.started is not None or self.fenced or now<self.last:raise ValueError('use a fresh local session')
        self.enabled=True;self.started=now;self.last=now
    def _neutral(self,p):
        if self.input_active:
            if p.identity!=self.provider_id or p.generation!=self.generation:
                self.fenced=True;return
            try:p.neutralize();self.input_active=False
            except Exception:self.fenced=True
    def close(self,p):
        self._neutral(p);self.enabled=False
    def fence(self,p):
        self.fenced=True;self._neutral(p)
def dispatch(s,p,raw,*,now):
    """Process one frame, serially. No automatic retry; local monotonic time."""
    seq=None
    def reply(error=None,result=None):
        return dict(v=1,seq=seq,provider=s.provider_id,generation=s.generation,
                    ok=error is None,error=error,result=result if error is None else None)
    if s.fenced:return reply('FENCED')
    if not s.enabled:return reply('DISABLED')
    if p.identity!=s.provider_id or p.generation!=s.generation:
        s.fenced=True;return reply('PROVIDER')
    if now<s.last or now-s.last>=IDLE or now-s.started>=LIFETIME:
        s.close(p);return reply('EXPIRED')
    try:m=_decode(raw)
    except (ValueError,UnicodeError,RecursionError,TypeError):return reply('FRAME')
    if _int(m['seq'],1,0xffffffff):seq=m['seq']
    if not _int(m['v'],1,1):return reply('VERSION')
    if seq is None or seq!=s.seq+1:return reply('SEQUENCE')
    cmd,a=m['cmd'],m['args']
    # Discovery is local metadata, not execution on any device.
    caps=COMMANDS & p.capabilities
    if cmd!='capabilities' and cmd not in caps:return reply('UNSUPPORTED')
    if not _valid(cmd,a):return reply('ARGUMENT')
    s.seq=seq;s.last=now
    if cmd=='capabilities':return reply(result=sorted(caps|{'capabilities'}))
    # Mark input active before dispatch: loss of reply could hide a press.
    if cmd.startswith('input.'):s.input_active=True
    try:
        result=p.invoke(cmd,a)
        if p.identity!=s.provider_id or p.generation!=s.generation:
            s.fence(p);return reply('UNCERTAIN')
        return reply(result=result)
    except ProviderError as e:return reply(e.code)
    except Exception:
        # Operation might have happened. Never retransmit.
        s.fence(p);return reply('UNCERTAIN')
class MemoryProvider:
    """Test-only in-memory volume and test input state, no device APIs."""
    identity='simulator-fixture'
    generation=1
    capabilities=BASE_COMMANDS
    def __init__(self):
        self.files={};self.keys=set();self.pointer=(0,0,0);self.calls=[]
        self.lose_reply=False;self.neutralized=False
    def neutralize(self):
        self.keys.clear();self.pointer=(*self.pointer[:2],0);self.neutralized=True
    def invoke(self,cmd,a):
        self.calls.append(cmd)
        if cmd=='status':r={'state':'fixture','volume':'test-only'}
        elif cmd=='file.read':
            if a['path'] not in self.files:raise ProviderError('NOT_FOUND')
            r={'data':self.files[a['path']][a['offset']:a['offset']+a['length']].hex()}
        elif cmd=='file.write':
            path=a['path'];old=self.files.get(path,b'');offset=a['offset'];data=bytes.fromhex(a['data'])
            if offset>len(old):raise ProviderError('OFFSET')
            updated=old[:offset]+data+old[offset+len(data):]
            if ((path not in self.files and len(self.files)>=FILE_COUNT_MAX) or
                sum(map(len,self.files.values()))-len(old)+len(updated)>VOLUME_MAX):
                raise ProviderError('VOLUME_FULL')
            self.files[path]=updated;r={'written':len(data)}
        elif cmd=='input.key':
            if a['down']:self.keys.add(a['code'])
            else:self.keys.discard(a['code'])
            r={'accepted':True}
        elif cmd=='input.pointer':
            self.pointer=(a['x'],a['y'],a['buttons']);r={'accepted':True}
        else:raise ProviderError('UNSUPPORTED')
        if self.lose_reply:raise ConnectionError('simulated lost reply after operation')
        return r
