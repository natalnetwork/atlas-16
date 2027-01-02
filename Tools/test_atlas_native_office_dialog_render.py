"""Cold source-only native file chooser: actual app/video/keys, independent pixel oracle."""
import argparse,hashlib,struct
from pathlib import Path
from atlas_graphics_font import import_font
from atlas_native_office_identity import expected_image
from test_atlas_native_office_link import gui_cpu
from test_atlas_native_office_dialog_page import make_page_fixture
from test_atlas_native_office_intent_client import Notice,BOOT,GEN
from test_atlas_graphics_execute import A,B,SPAN

BASE=3616;END=3732
def pixels(m):
    base=A if m.front==0 else B
    return bytes(v for i in range(SPAN) for v in (m.writes[base+i]>>8,m.writes[base+i]&255))
def expected(font,names,selected,save):
    w,h=854,480;p=bytearray([219])*(w*h)
    def rect(x,y,ww,hh,c):
        for yy in range(y,y+hh):p[yy*w+x:yy*w+x+ww]=bytes([c])*ww
    def text(x,y,s):
        baseline=y+font.ascent
        for ch in s:
            g=font.glyphs[ord(ch)]
            for dy,mask in enumerate(g.rows[:g.height]):
                for dx in range(g.width):
                    if mask>>dx&1:p[(baseline+g.top+dy)*w+x+g.left+dx]=0
            x+=g.advance
    rect(180,64,494,352,182);rect(200,120,454,236,255)
    text(204,82,'SAVE' if save else 'OPEN')
    text(204,374,'Enter/Esc')
    for i,s in enumerate(names):
        y=138+50*i
        if i==selected:rect(204,y-4,446,32,182)
        text(220,y,s)
    return bytes(p)
def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--screenshot',type=Path);p.add_argument('--trace',type=Path);p.add_argument('--capture-profile',action='store_true');p.add_argument('--admission-trace',action='store_true');p.add_argument('--profile',type=int,choices=(1,2,3),default=1);p.add_argument('--case',choices=('normal','empty','bad','owner','save','save-choose','close-owner','unowned'),default='normal');a=p.parse_args()
    from atlas_native_office_dialog_link import build
    if a.capture_profile:
        from atlas_native_office_dialog_capture_link import build
    old,new=build(a.font);rom,labels=new[0],new[2];font=import_font(a.font,size=14,codepoints=range(32,127));name=('sheet','db','db2')[a.profile-1]
    m,_=gui_cpu(expected_image(name),rom,labels,font,a.profile)
    initial_pixels=pixels(m);initial_front=m.front;initial_regs={i:m.ram[i] for i in (13722,13744,13746,13747,2804,2785,2805,2806)};banks={k:v[:] for k,v in m.banks.items()};requests=m.requests[:];writes=m.mode_requests[:];sel=m.sel
    assert sel==0 and m.ram[155]==14
    # Existing common and pages1..7 bit-identical; page0 original initialized
    # prefix untouched except the unreachable trailing two-word guard.
    prior=old[0];original_page0=old[3]['page0_words']
    if a.capture_profile:
        prior_words=struct.unpack("<90112H",prior);candidate_words=struct.unpack("<90112H",rom);old_gates={v[1]:k for k,v in old[2].items() if k.startswith("OVERLAY_GATE_")}
        assert all(prior_words[i]==candidate_words[i] or (prior_words[i] in old_gates and new[2][old_gates[prior_words[i]]][1]==candidate_words[i]) for i in range(24576,32768))
        assert new[3]["common_linked_words"]==old[3]["common_linked_words"]+16
    else:assert rom[:2*(24576+original_page0-2)]==prior[:2*(24576+original_page0-2)] and rom[65536:]==prior[65536:]
    assert isinstance(initial_pixels, bytes) and len(initial_pixels)==854*480, "framebuffer oracle overwritten before modal entry"
    # Without active file authority. Explicit test-only modal ownership;
    # the actual page source/authorization is a separate integration gate.
    for k in (3521,3527,3528,3529,3254,3341):m.ram[k]=0
    assert not any(m.ram[BASE:END])
    ext='.ASH' if a.profile==1 else '.ADB';names=() if a.case=='empty' else ('A'+ext,'B_2'+ext,'C-3'+ext,'Z'+ext)
    save=int(a.case in ('save','save-choose'));n=Notice(BOOT,GEN,7,m.ram[3610],9,a.profile,2,m.ram[2806],save)
    data=list(struct.unpack('<104H',make_page_fixture(n,{s:b'a' for s in names})))
    if a.case=='bad':data[36]^=1
    m.ram[BASE:3720]=data;m.ram[3720:3724]=[7,0,0,a.profile];m.ram[25]=146+save;m.ram[156]=9;m.ram[24]=9;m.keyboard=146+save;m.ram[3525]=32;m.ram[3526]=16
    if a.case=='unowned':m.ram[3526]=0
    trace=None
    if a.trace:
        from atlas_native_office_dialog_trace import Trace
        trace=Trace(m,n,len(names),rom,a.trace,capture_profile=a.capture_profile or a.admission_trace)
    def finish_trace():
        if trace:trace.close()
    def step_until(wanted,limit=4_000_000):
        pc={labels[x][1]:x for x in wanted}
        for i in range(limit):
            m.step_native()
            if m.pc in pc:return pc[m.pc],i+1
        raise AssertionError(('modal timeout',m.pc,m.sel,m.ram[3724:3732]))
    def key(k,stops=('ADP_GUI_POLL',)):
        m.keyboard=k
        return step_until(stops)
    m.pc=labels['ADP_GUI_ENTRY'][1];stop,opening=step_until(('ADP_GUI_POLL','ADP_GUI_DENIED','ADP_GUI_TRAP'))
    if a.case=='unowned':
        assert stop=='ADP_GUI_TRAP' and pixels(m)==initial_pixels and m.banks==banks and m.requests==requests
        finish_trace();print('PASS unowned modal entry denied before render');return
    if a.case=='bad':
        assert stop=='ADP_GUI_DENIED' and pixels(m)==initial_pixels
        stop,nsteps=step_until(('KEY_POLL',));assert not any(m.ram[BASE:END]) and m.ram[155]==14 and m.requests==requests and m.banks==banks
        finish_trace();print('PASS malformed page denied before native render',opening+nsteps);return
    assert stop=='ADP_GUI_POLL' and pixels(m)==expected(font,names,0,save),('wrong native pixels',stop,hashlib.sha256(pixels(m)).hexdigest(),hashlib.sha256(expected(font,names,0,save)).hexdigest())
    viewhash=hashlib.sha256(pixels(m)).hexdigest();
    if a.screenshot:
        from PIL import Image
        rgb=bytes(v for color in pixels(m) for v in (((color>>5)&7)*255//7,((color>>2)&7)*255//7,(color&3)*255//3))
        Image.frombytes('RGB',(854,480),rgb).save(a.screenshot)
    assert m.mode_requests[:len(writes)]==writes and all(v==1 for v in m.mode_requests[len(writes):]),m.mode_requests
    key(146+save);assert pixels(m)==expected(font,names,0,save)  # held opening hotkey
    key(0)
    if a.case=='owner':
        m.ram[3610]+=1;stop,_=key(133,('ADP_GUI_STOP',));assert stop=='ADP_GUI_STOP' and m.ram[13747]==1 and m.requests==requests
        finish_trace();print('PASS owner drift quarantined visible dialog');return
    if a.case=='empty':
        key(128);assert pixels(m)==expected(font,names,0,save)
        key(0);stop,_=key(140,('ADP_GUI_CANCEL',));assert stop=='ADP_GUI_CANCEL'
    else:
        key(133);assert pixels(m)==expected(font,names,1,save)
        key(133);assert pixels(m)==expected(font,names,1,save)
        key(0);key(133);assert pixels(m)==expected(font,names,2,save)
        key(0);key(131);assert pixels(m)==expected(font,names,1,save)
        key(0)
        if a.case=='save':stop,_=key(140,('ADP_GUI_CANCEL',));assert stop=='ADP_GUI_CANCEL'
        else:stop,_=key(128,('ADP_GUI_CHOICE',));assert stop=='ADP_GUI_CHOICE' and m.ram[3726]==1
    if a.case=='close-owner':
        # Retire the actual decision marker and its jump before withdrawing
        # the owner while the modal is still waiting for key release.
        m.step_native();m.step_native();assert m.pc==labels['ADP_GUI_CLOSE'][1]
        m.ram[3610]+=1;stop,_=step_until(('ADP_GUI_STOP',));assert stop=='ADP_GUI_STOP' and m.ram[13747]==1 and m.requests==requests and m.banks==banks
        finish_trace();print('PASS owner drift while closing quarantined, no app return');return
    for _ in range(30):m.step_native()
    assert m.ram[3526]==16 and m.ram[155]==14  # held decision never leaks to scheduler
    m.keyboard=0
    stop,closing=step_until(('KEY_POLL','ADP_GUI_TRAP'));assert stop=='KEY_POLL'
    finish_trace()
    for _ in range(10):
        if m.ram[155]==14:break
        m.poll()
    assert m.ram[155]==14 and not any(m.ram[BASE:END]) and m.ram[3525]==m.ram[3526]==0
    assert pixels(m)==initial_pixels and m.banks==banks and m.requests==requests and m.mode_requests[:len(writes)]==writes and all(v==1 for v in m.mode_requests[len(writes):]) and m.sel==sel, (pixels(m)==initial_pixels,m.banks==banks,m.requests==requests,m.mode_requests[:len(writes)]==writes,all(v==1 for v in m.mode_requests[len(writes):]),m.sel,sel,m.pc,initial_front,m.front,initial_regs,{i:m.ram[i] for i in initial_regs},sum(a!=b for a,b in zip(pixels(m),initial_pixels)))
    print('PASS actual native modal',name,a.case,'open/close retired',opening,closing,'ROM',hashlib.sha256(rom).hexdigest(),'visible RGB332 SHA',viewhash,'common/page0',new[3]['common_linked_words'],new[3]['page0_words'])
if __name__=='__main__':main()
