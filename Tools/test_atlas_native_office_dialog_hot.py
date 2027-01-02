"""Actual native scheduler F6/F7 -> hot metadata -> capture -> GUI.

Relative ports and independently generated stage data are fixtures.
No page words or metadata are preseeded in native RAM. Actual retired
notice/metadata traces are replayed against independently wired RTL.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from atlas_native_office_dialog_hot_link import build
from atlas_native_office_identity import expected_image
from test_atlas_native_office_link import gui_cpu,gui_edit,cpu,edit
from test_atlas_native_document_lease import drive
from atlas_graphics_font import import_font
from test_atlas_native_office_dialog_page import make_page_fixture
from test_atlas_native_office_intent_client import Notice
from test_atlas_native_office_dialog_render import pixels,expected
PIN='8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02'
BASE=26336;HOT=26340
def params(labels):
    l=lambda k:labels[k][1]
    p={'KEY_READ_PC':l('KEY_POLL')+1,'KEY_STORE_PC':l('KEY_POLL')+15,'KEY_SEQ_PC':l('KEY_POLL')+17}
    for k,v in {'APP_KEY_PC':'SHELL_APP_KEY','APP_EVENT_PC':'SHELL_APP_EVENT','APP_TOGGLE_PC':'SHELL_APP_TOGGLE','APP_EXIT_PC':'SHELL_APP_EXIT',**{f'{op}{pr}':f'OFFICE_INTENT_{op}_{pr}'for op in ('OPEN','SAVE')for pr in range(1,4)}}.items():p[k]=l(v)
    p.update({'ARM':l('ADPH_ARM'),'ABORT_PC':l('ADPH_ABORT'),'META_READ0':l('ADPH_META_READ_0'),'META_STORE0':l('ADPH_META_STORE_0'),'META_CHECK0':l('ADPH_META_CHECK_0'),'EVENT_PC':l('ADPH_EVENT'),'TOKEN_PC':l('ADPH_TOKEN'),'RECEIVER_PC':l('ADPC_ENTRY'),'STOP_PC':l('ADPH_STOP')})
    return p
class Stage:
    def __init__(self,m,profile,case,filepath):
        self.m=m;self.pr=profile;self.case=case;self.labels=m.labels;self.p=params(m.labels);self.markers=set(self.p.values())
        self.marker_names={m.labels[f'OFFICE_INTENT_{op}_{pr}'][1]:(pr,op) for op in ('OPEN','SAVE')for pr in range(1,4)}
        self.notice=None;self.words=None;self.pub=False;self.polls=0;self.pos=0;self.pending=None;self.acks=0;self.deferred=False
        self.trace=[];self.filepath=filepath;self.record=True;self.oldread=m.read;self.oldwrite=m.write;self.oldstep=m.step;m.read=self.read;m.write=self.write;m.step=self.step
        self.names=() if case=='empty' else tuple(chr(65+i)+('.ASH' if profile==1 else '.ADB') for i in range(4))
    def read(self,a):
        a&=32767;m=self.m
        if a==HOT:
            self.polls+=1
            if self.case=='refused':v=2
            elif self.case=='timeout':v=0
            elif m.ram[3525:3527]==[32,16]:v=4 if m.ram[3720:3724]==[1,0,0,self.pr] else 2
            else:
                self.pub=self.polls>=5 and self.notice is not None
                v=int(self.pub)
        elif HOT<a<=HOT+4:
            assert self.pub and self.notice is not None
            v=[1,0,0,self.pr][a-HOT-1]
            if self.case=='bad-meta' and a==HOT+2:v^=1
        elif a==BASE:
            assert self.pub
            v=4 if self.acks==104 else 2 if self.pending is not None else 1
        elif a==BASE+2:
            assert self.pending is not None and self.words is not None
            v=self.words[self.pending]
        else:v=self.oldread(a)
        self.r=(a,v&65535);return v
    def write(self,a,v):
        a&=32767;v&=65535;m=self.m
        self.w=(a,v)
        if a==BASE+1:
            assert self.pending is None and v==self.pos and self.notice is not None
            self.pending=v;return
        if a==BASE+3:
            assert self.pending==v and m.ram[3616+v]==self.words[v]
            self.pos+=1;self.acks+=1;self.pending=None;return
        self.oldwrite(a,v)
    def step(self,word):
        m=self.m;pc=m.pc;page=m.sel;self.r=None;self.w=None
        live=m.ram[3610]!=0 and m.ram[3610]==m.ram[3611] and m.ram[2805]==2
        free=not any(m.ram[3523:3527]);owned=m.ram[3525:3527]==[32,16]
        if pc in self.marker_names:
            pr,op=self.marker_names[pc];assert self.notice is None and pr==self.pr
            self.notice=Notice(77,88,1,m.ram[3610],m.ram[24],pr,2,m.ram[2806],int(op=='SAVE'))
            self.words=list(struct.unpack('<104H',make_page_fixture(self.notice,{name:b'a'for name in self.names})))
        # Shorten only the timeout fault vector at the last native loop
        # iteration. All other vectors run without altered CPU state.
        if self.case=='timeout' and pc==self.labels['ADPH_WAIT'][1] and not self.deferred:
            assert m.ram[3728:3730]==[64,32767]
            m.ram[3728:3730]=[1,1];self.deferred=True
        self.oldstep(word)
        if self.record and (pc in self.markers or (self.r and HOT<=self.r[0]<=HOT+4) or
           (self.w and (3720<=self.w[0]<=3723 or self.w[0] in (156,3525,3526))) or
           (page==5 and self.r and 3720<=self.r[0]<=3723)):
            addr,wd=self.w if self.w else (self.r[0],0) if self.r else (0,0)
            rv=self.r[1] if self.r else 0
            self.trace.append((pc,page,int(self.r is not None),int(self.w is not None),addr,wd,rv,int(live),int(free),int(owned),int(self.pub)))
        if pc==self.p['RECEIVER_PC'] and page==5:self.record=False
    def save(self):
        if self.filepath:
            Path(self.filepath).write_text(''.join(' '.join(map(str,x))+'\n'for x in self.trace))
            n=self.notice;assert n
            Path(str(self.filepath)+'.json').write_text(json.dumps(dict(params=self.p,owner=n.owner,seq=n.key_sequence,serial=n.serial,profile=n.profile,
                 mode=n.mode,bank=n.bank,save=n.save,rows=len(self.names),case=self.case),sort_keys=True))
    def close(self):
        self.m.read=self.oldread;self.m.write=self.oldwrite;self.m.step=self.oldstep
def run_until(m,stops,limit=2_000_000):
    labels={m.labels[k][1]:k for k in stops}
    for i in range(limit):
        m.step_native()
        if m.pc in labels:return labels[m.pc],i+1
    raise AssertionError(('timeout',m.pc,m.sel,m.ram[3525:3527],m.ram[3720:3732]))
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--traces',type=Path);a=p.parse_args()
 old,new=build(a.font);raw=new[0];labels=new[2];font=import_font(a.font,size=14,codepoints=range(32,127))
 assert hashlib.sha256(old[0]).hexdigest()=="887d70afbd652fa51c363da0d0e43f80e9388a3bd39dff85f89c8474347d1ffd"
 assert hashlib.sha256(raw).hexdigest()==PIN and new[2]['ADPH_ENTRY'][0]==5 and new[2]['ADPC_ENTRY'][0]==5
 assert new[3]['common_linked_words']<=24576 and new[3]['page5_words']<=8192
 if a.traces:a.traces.mkdir(parents=True,exist_ok=True)
 for pr,case,key in ((1,'normal',146),(2,'save',147),(3,'empty',146),(1,'refused',146),(2,'timeout',146),(3,'bad-meta',146)):
    image=expected_image(('sheet','db','db2')[pr-1]);m,_=gui_cpu(image,raw,labels,font,pr)
    if case=='normal':
        b,_=gui_cpu(image,old[0],old[2],font,pr)
        assert gui_edit(m,ord('E'))==gui_edit(b,ord('E')) and m.banks==b.banks,"ordinary printable cycles"
    before=pixels(m);banks={k:v[:] for k,v in m.banks.items()};requests=m.requests[:];mode=m.mode_requests[:]
    for k in (3521,3527,3528,3529,3254,3341):m.ram[k]=0
    assert not any(m.ram[3616:3732]) and m.sel==0
    fixture=Stage(m,pr,case,a.traces/(case+'.trace') if a.traces else None)
    m.keyboard=key;m.pc=labels['KEY_POLL'][1]
    stop,cycles=run_until(m,('KEY_POLL','ADP_GUI_ENTRY','ADPH_STOP','ADPC_STOP','ADP_GUI_TRAP'))
    fixture.save();fixture.close()
    assert fixture.notice and fixture.notice.save==int(key==147)
    if case in ('refused','timeout'):
        assert stop=='KEY_POLL' and m.sel==0 and pixels(m)==before and not any(m.ram[3616:3732]) and not any(m.ram[3523:3527]) and not fixture.acks
    elif case=='bad-meta':
        assert stop=='ADPH_STOP' and not fixture.acks and pixels(m)==before
    else:
        assert stop=='ADP_GUI_ENTRY' and fixture.acks==104 and m.ram[3616:3720]==fixture.words
        gui_trace=None
        if a.traces:
            from atlas_native_office_dialog_trace import Trace
            gui_trace=Trace(m,fixture.notice,len(fixture.names),raw,a.traces/(case+'.gui.trace'),capture_profile=True,ticket=1)
        opened,nsteps=run_until(m,('ADP_GUI_POLL','ADP_GUI_TRAP','ADP_GUI_DENIED'));assert opened=='ADP_GUI_POLL';cycles+=nsteps
        assert pixels(m)==expected(font,fixture.names,0,int(key==147))
        # Held opening key cannot itself choose anything.
        assert run_until(m,('ADP_GUI_POLL',))[0]=='ADP_GUI_POLL' and pixels(m)==expected(font,fixture.names,0,int(key==147))
        m.keyboard=0;assert run_until(m,('ADP_GUI_POLL',))[0]=='ADP_GUI_POLL'
        if case=='empty':
            m.keyboard=128;assert run_until(m,('ADP_GUI_POLL',))[0]=='ADP_GUI_POLL'
            m.keyboard=0;assert run_until(m,('ADP_GUI_POLL',))[0]=='ADP_GUI_POLL'
            m.keyboard=140;assert run_until(m,('ADP_GUI_CANCEL',))[0]=='ADP_GUI_CANCEL'
        else:
            m.keyboard=133;assert run_until(m,('ADP_GUI_POLL',))[0]=='ADP_GUI_POLL' and pixels(m)==expected(font,fixture.names,1,int(key==147))
            m.keyboard=0;assert run_until(m,('ADP_GUI_POLL',))[0]=='ADP_GUI_POLL'
            m.keyboard=128;assert run_until(m,('ADP_GUI_CHOICE',))[0]=='ADP_GUI_CHOICE' and m.ram[3726]==1
        m.keyboard=0;assert run_until(m,('KEY_POLL',))[0]=='KEY_POLL'
        if gui_trace:gui_trace.close()
        for _ in range(10):
            if m.ram[155]==14:break
            m.poll()
        assert pixels(m)==before and m.sel==0 and not any(m.ram[3616:3732]) and not any(m.ram[3523:3527])
    assert m.banks==banks and m.requests==requests and m.mode_requests[:len(mode)]==mode and all(v==1 for v in m.mode_requests[len(mode):])
    print('PASS ordinary actual scheduler',pr,case,'retires',cycles,'metadata/capture',fixture.acks,'trace',len(fixture.trace),flush=True)
 # Independent common-path preservation: text context and nonzero
 # previous selector have no new catalog admission, and compact shape
 # checks reject the same invalid fields without RAM side effects.
 text_checks=0
 for pr,name in enumerate(('sheet','db','db2'),1):
    image=expected_image(name);words=struct.unpack('<90112H',raw);oldwords=struct.unpack('<90112H',old[0])
    m,_=cpu(image,words,labels);b,_=cpu(image,oldwords,old[2]);assert edit(m,ord('E'))==edit(b,ord('E')) and m.banks==b.banks
    for prior_selector in (0,2):
      for key,op in ((146,'OPEN'),(147,'SAVE')):
        m,_=cpu(image,words,labels);m.sel=prior_selector
        m.ram[24]+=1;m.ram[25]=key;before=m.ram[:];banks={k:v[:]for k,v in m.banks.items()}
        stop,_=drive(m,'SHELL_APP_KEY',(f'OFFICE_INTENT_{op}_{pr}','KEY_POLL'));assert stop==f'OFFICE_INTENT_{op}_{pr}'
        stop,_=drive(m,None,('KEY_POLL',));assert stop=='KEY_POLL' and m.sel==prior_selector
        assert all(m.ram[i]==v for i,v in enumerate(before) if i not in (156,9998)) and m.banks==banks
        text_checks+=1
    for field,value in ((3610,0),(3611,9),(155,13),(20,1),(2805,0),(2805,3),(2805,65535),(2806,2),(2806,32768),(3526,1),(14756,0),(14760,0)):
        m,_=cpu(image,words,labels);m.ram[field]=value;m.ram[24]+=1;m.ram[25]=146;before=m.ram[:]
        stop,_=drive(m,'SHELL_APP_KEY',('OFFICE_INTENT_IGNORED','KEY_POLL'));assert stop=='OFFICE_INTENT_IGNORED',(pr,field,value,stop)
        assert all(m.ram[i]==v for i,v in enumerate(before) if i!=156)
        text_checks+=1
 print('PASS text mode, prior nonzero selector, compact context guards:',text_checks,'cases; printable cycles invariant')
 print('ROM',hashlib.sha256(raw).hexdigest(),new[3])
if __name__=='__main__':main()
