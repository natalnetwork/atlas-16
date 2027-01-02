"""Actual instruction-model retirement projection for independent choice scope.

Only relevant events and changes of independent fixture context are retained;
omitted instructions have no scope-visible effects. This is not full CPU
RTL or physical display evidence.
"""
import json,struct,hashlib
from pathlib import Path
def parameters(labels,raw):
    # Exact checked source locations rather than inferred event values.
    l=lambda k:labels[k][1]
    p=dict(ENTRY=l('ADP_GUI_ENTRY'),VALID_START=l('ADP_VALIDATE')+1,
           VALID_OK=l('ADP_RETURN')-1,INIT_SELECTED=l('ADP_GUI_DRAW')-3,
           PRESENTED=l('ADP_GUI_PRESENTED'),KEY_SAMPLE=l('ADP_GUI_POLL_OK')+1,
           UP_WRITE=l('ADP_GUI_UP_RELEASE')-3,DOWN_WRITE=l('ADP_GUI_UP')-3,
           CHOICE=l('ADP_GUI_CHOICE'),CANCEL=l('ADP_GUI_CANCEL'),DENIED=l('ADP_GUI_DENIED'),TRAP=l('ADP_GUI_TRAP'))
    rom=struct.unpack('<90112H',raw)
    # A-instruction immediately before each exact retired memory event.
    for k,addr in (('VALID_START',3724),('VALID_OK',3724),('INIT_SELECTED',3726),('UP_WRITE',3726),('DOWN_WRITE',3726),('KEY_SAMPLE',24576)):
        assert rom[p[k]-1]==addr,(k,p[k],rom[p[k]-1])
        assert rom[p[k]]>>13==7 and (rom[p[k]]&8 if k!='KEY_SAMPLE' else rom[p[k]]&0x1000)
    return p
class Trace:
    def __init__(self,m,notice,rows,raw,filepath,*,capture_profile=False,ticket=0x12345678):
        self.m=m;self.n=notice;self.rows=rows
        p=parameters(m.labels,raw);self.p=p;self.markers=set(p.values())
        extra={}
        if capture_profile:
            scrub=m.labels["ADP_GUI_CLEAR"][1];extra={"SCRUB_WRITE":scrub+2,"SCRUB_READ":scrub+3};self.markers.update(extra.values())
            words=struct.unpack("<90112H",raw);assert words[scrub:scrub+4]==(3731,0xfc20,0xea88,0xfc10),words[scrub:scrub+4]
        self.f=Path(filepath).open('w');self.count=0;self.last=None;self.closed=False
        Path(str(filepath)+'.json').write_text(json.dumps({'parameters':p,**({'admission_parameters':extra} if capture_profile else {}),'serial':notice.serial,'owner':notice.owner,'profile':notice.profile,'mode':notice.mode,'bank':notice.bank,'save':notice.save,'first':0,'rows':rows,'ticket':ticket,'keyseq':notice.key_sequence,'page_sha256':hashlib.sha256(struct.pack('<104H',*m.ram[3616:3720])).hexdigest()},sort_keys=True))
        self.oldread=m.read;self.oldwrite=m.write;self.oldstep=m.step
        m.read=self.on_read;m.write=self.on_write;m.step=self.on_step
    def context(self):
        m=self.m;n=self.n
        live=int(m.ram[3610]==n.owner and m.ram[3611]==n.owner and m.ram[2805]==n.mode and m.ram[2806]==n.bank)
        gate=int(m.ram[3525]==32 and m.ram[3526]==16)
        present=int(m.mode and m.ram[13746]==0 and m.ram[13744]==0 and m.ram[13747]==0 and m.front==m.ram[13722])
        return live,gate,present
    def on_read(self,a):
        v=self.oldread(a);self.read=(a&32767,v&65535);return v
    def on_write(self,a,v):
        self.write=(a&32767,v&65535);return self.oldwrite(a,v)
    def on_step(self,word):
        m=self.m;pc=m.pc;page=m.sel;ctx=self.context();self.read=None;self.write=None
        self.oldstep(word)
        read,write=self.read,self.write
        relevant=pc in self.markers or ctx!=self.last or (write and 3616<=write[0]<=3731)
        if relevant:
            if write:addr,wdata=write;rdata=read[1] if read else 0
            elif read:addr,rdata=read;wdata=0
            else:addr=wdata=rdata=0
            want=1 if pc==self.p['CHOICE'] else 2 if pc==self.p['CANCEL'] else -1
            row=m.ram[3726] if want==1 else 511 if want==2 else 0
            self.f.write(' '.join(map(str,(pc,page,int(bool(read)),int(bool(write)),addr,wdata,rdata,*ctx,want,row)))+'\n')
            self.count+=1
        self.last=ctx
    def close(self):
        if not self.closed:
            self.m.read=self.oldread;self.m.write=self.oldwrite;self.m.step=self.oldstep
            self.f.close();self.closed=True
            print('actual retired dialog scope events',self.count,flush=True)
