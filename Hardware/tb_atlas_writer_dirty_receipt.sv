// GFX2c: actual linked eight-page CPU, bank store, protected data window,
// capture-only gate and original native PRESENT. Testbench provides the
// full-render entry context and models coherent ACK/two distinct VBlanks.
`timescale 1ns/1ps
module tb_atlas_writer_dirty_receipt;
 localparam N=90112, AW=17, SEL=16'h64a0;
 logic clk=0,rst=1,cpu_rst=1,host_hold=1;
 logic [4:0] cmd=0; logic [3:0] pages=8; logic [AW-1:0] load_addr=0; logic [15:0] load_data=0;
 wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
 wire [AW-1:0] written,verified;wire [3:0] published;wire [2:0] selected;
 wire [15:0] selector,inst,addr,alu,bank_data;wire [14:0] pc;
 wire hold,owned,fault,valid,ri,wi,retire,legacy_we,qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;
 wire [15:0] qa,qd,sd,md;wire [25:0] ma;
 reg [15:0] expected[0:N-1],ram[0:32767];
 reg [1023:0] romfile;
 logic pending=0,response=0,rsp_error=0,run_enable=0,inject_selector=0;
 logic [15:0] rsp_data=0;integer wait_count=0,clocks=0,retires=0,checks=0,requests=0,irq_count=0,irq_returns=0,selector_writes=0,commits=0,present_requests=0,vblank_acks=0;
 integer ack_delay=0,mode_delay=0,vblank_delay=0,vblank_seen=0;
 integer case_no=0,kind,t,x,y,h,nreq,idx,slot,buffer,other_slot,other_buffer,original_bank,old_checks,base_addr;
 integer capture_call,fill_pc,present_pc,presented_pc,gui_ok,error_pc,quarantine_pc,commit_pc,timer_pc,fail_pc,v1_pc,v2_pc;
 integer capture_reads,old_irqs,old_retires,old_clocks,old_commit,old_selector,old_requests;
 wire irq_forward,irq_accept,irq_return_commit,irq_context;
 wire irq_req=run_enable&&kind==0&&irq_count==old_irqs&&!irq_context&&selected==4&&ram[3811]==1;
 wire irq_return=legacy_we&&addr==16'd25717&&alu==1;
 wire [15:0] local_data=addr==SEL ? selector : (addr==16'h6474 ? {15'd0,irq_context} : ram[addr[14:0]]);
 atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(pages),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(legacy_we&&addr==SEL),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(hold),.instruction(inst),.mem_in(owned?bank_data:local_data),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(re));
 assign mr=!pending&&!response&&clocks%4!=1;assign rv=response;assign re=rsp_error;
 function automatic [15:0] paper(input integer a);paper=(a*17+16'h9abc)&16'hffff;endfunction
 function automatic integer address_of(input integer k);address_of=base_addr+(y+(x%2?k/2:k))*427+x/2+(x%2?k%2:0);endfunction
 function automatic [15:0] mask_of(input integer k);mask_of=x%2?(k%2?16'hff00:16'h00ff):16'hffff;endfunction
 task ck(input logic ok,input string msg);checks++;if(ok!==1'b1)$fatal(1,"%s case=%0d kind=%0d pc=%0d bank=%0d requests=%0d",msg,case_no,kind,pc,selected,idx);endtask
 task tick;begin #1;clk=1;#1;if(inject_selector)begin window.bank_index=window.bank_index^1;inject_selector=0;end clk=0;#1;end endtask
 task command(input [4:0] op,input [AW-1:0] a,input [15:0] d);begin cmd=op;load_addr=a;load_data=d;tick;end endtask
 task load_rom(input integer np);integer total;begin host_hold=1;cpu_rst=1;pages=np;total=24576+8192*np;command(1,0,0);
   for(integer k=0;k<total;k++)begin command(2,k,expected[k]);ck(written==k+1&&!ready,"load exact count");end
   for(integer k=0;k<total;k++)begin command(4,k,expected[k]);ck(pending_verify,"verify pending");command(0,0,0);ck(verified==k+1&&!pending_verify&&!ready,"verify exact count");end
   command(8,0,0);ck(ready&&blocked&&published==np&&!load_fault,"explicit profile published");cmd=0;host_hold=0;cpu_rst=0;end endtask
 task start(input integer entry);begin ck(!hold&&!pending&&!response&&!irq_context,"drained fixture PC placement");cpu.reg_pc=entry;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;end endtask
 task run_until(input integer target,input integer fallback);integer steps;begin steps=0;while(pc!==target&&pc!==fallback&&pc!==quarantine_pc&&pc!==fail_pc&&!fault&&steps<100000)begin tick;steps++;end ck(steps<100000,"bounded native run");end endtask
 always @(posedge clk)begin
  if(rst||cpu_rst)begin pending<=0;response<=0;rsp_error<=0;ack_delay<=0;mode_delay<=0;vblank_delay<=0;end
  else if(run_enable)begin
   clocks++;if(hold)ck(!retire&&!legacy_we,"held core never retires");
   if(retire)begin retires++;ck(inst===expected[pc+(pc>=24576?8192*selected:0)],"exact native fetched word");if(pc>=24576)ck(selected==4&&ram[3811]==1,"bank4 only active gate");if(pc==v1_pc||pc==v2_pc)begin ck((ram[16'h6472]&8)==8&&vblank_delay==0&&vblank_acks==vblank_seen+1,"actual distinct VBlank pending event before continuation");vblank_seen++;end end
   if(irq_accept)irq_count++;if(irq_return_commit)irq_returns++;
   if(qv&&qr&&qa==16'h6430&&qw)begin selector_writes++;if(kind==7&&selector_writes==old_selector+1)inject_selector=1;end
   if(mv&&mr)begin
    ck(!mw&&window.write_protect&&ram[3623]==5,"exclusive read-only capture with pending status");
    ck(idx<nreq&&ma==address_of(idx),"ordered exact inactive surface address");ck(ram[13721]!=ram[13722],"never reads active front");
    rsp_data<=paper(ma);rsp_error<=kind==8&&idx==2;idx++;requests++;pending<=1;wait_count<=clocks%5;
   end
   if(pending)begin if(wait_count==0)begin pending<=0;response<=1;end else wait_count<=wait_count-1;end
   if(response&&rr)response<=0;
   if(ack_delay>0)begin ack_delay<=ack_delay-1;if(ack_delay==1)ram[16'h6007]<=kind==5?2:0;end
   if(mode_delay>0)begin mode_delay<=mode_delay-1;if(mode_delay==1)ram[24709]<=16'h8004;end
   if(vblank_delay>0)begin vblank_delay<=vblank_delay-1;if(vblank_delay==1)ram[16'h6472]<=ram[16'h6472]|8;end
   if(legacy_we&&!owned&&addr!=SEL)begin
    if(addr==16'h6006)begin ck(alu==1&&ram[13744]==0,"present consumes token before commit");present_requests++;ram[16'h6007]<=1;ack_delay<=5;end
    else if(addr==16'h6473)begin ram[16'h6472]<=ram[16'h6472]&~alu;if(alu==8)begin vblank_acks++;vblank_delay<=41;end end
    else if(addr==24708)begin ck(vblank_acks==2&&vblank_seen==2,"mode write after cleared and distinct VBlank events");ram[24709]<=16'h8005;mode_delay<=4;end
    else begin
     if(addr==slot&&alu==1)begin ck(pc<24576&&selected==original_bank&&ram[3811]==0&&ram[3808]==0&&ram[13746]==0&&ram[13722]==t&&vblank_acks==2&&vblank_seen==2&&ram[24709]==16'h8004,"receipt status last only after real PRESENT/ACK/2 VBlank/mode");commits++;end
     ram[addr[14:0]]<=alu;
    end
   end
  end
 end
 task one(input integer k,input integer target,input integer xx,input integer yy,input integer hh);
  begin
   kind=k;t=target;x=xx;y=yy;h=hh;slot=t?3792:3776;other_slot=t?3776:3792;buffer=t?3712:3648;other_buffer=t?3648:3712;base_addr=t?524288:262144;
   nreq=h*(x%2?2:1);idx=0;vblank_acks=0;vblank_seen=0;present_requests=0;old_irqs=irq_count;old_retires=retires;old_clocks=clocks;old_commit=commits;old_selector=selector_writes;old_requests=requests;
   cpu_rst=1;tick;cpu_rst=0;original_bank=case_no%4;store.bank=original_bank;window.bank_index=14'h567;window.write_protect=1;
   for(integer j=0;j<32768;j++)ram[j]=0;
   for(integer j=0;j<64;j++)begin ram[buffer+j]=16'hdead;ram[other_buffer+j]=16'hbeef;end
   ram[other_slot]=1;ram[3809]=4;ram[20]=2;ram[155]=13;ram[2785]=1;ram[2805]=2;ram[9905]=2;ram[3000]=1;ram[3001]=1;ram[3034]=12;ram[3035]=h;ram[2806]=1;
   ram[3610]=7;ram[3611]=7;ram[13700]=x;ram[13701]=y;ram[13702]=2;ram[13703]=h;ram[13704]=22;ram[13721]=t;ram[13722]=1-t;ram[24709]=16'h8004;ram[3086]=0;ram[3090]=56;ram[3091]=20;ram[3095]=14;
   if(k==0)begin ram[16'h6470]=1;ram[16'h6471]=4;ram[16'h647a]=timer_pc;end
   if(k==1)ram[3611]=8;if(k==4)ram[24709]=16'h8000;if(k==9)ram[3809]=16'hffff;
   run_enable=1;start(capture_call);run_until(fill_pc,quarantine_pc);
   if(k==8)begin ck(fault&&hold&&idx==3&&ram[slot]==0&&ram[3808]==0,"backend error fail-stops before receipt");repeat(20)tick;ck(fault&&idx==3,"no further access after backend error");end
   else if(k==10)ck(pc==fail_pc&&sel_fault&&idx==0&&ram[slot]==0&&ram[3808]==0,"missing fifth bank fail-stop before capture");
   else if(k==7)ck(pc==quarantine_pc&&idx==0&&ram[slot]==0&&ram[other_slot]==0,"selector fault quarantine and both invalid");
   else begin
    ck(pc==fill_pc&&!fault&&!sel_fault&&!irq_fault&&!load_fault,"capture returned through checked common gate");ck(selected==original_bank&&window.bank_index==14'h567&&window.write_protect,"both selectors restored");ck(ram[slot]==0,"capture alone cannot publish");
    if(k==1||k==2||k==4||k==9)begin ck(idx==0&&ram[3808]==0&&ram[other_slot]==0,"invalid context/geometry/exhaustion no access no receipt");end
    else begin
     ck(idx==nreq&&ram[3808]==t+1&&ram[slot+1]==7&&ram[slot+6]==x&&ram[slot+7]==y&&ram[slot+8]==h&&ram[slot+9]==nreq&&ram[slot+14]==5,"exact pending record metadata");
     for(integer j=0;j<64;j++)begin ck(ram[buffer+j]==(j<nreq?(paper(address_of(j))&mask_of(j)):16'hdead),"exact mask and untouched tail");ck(ram[other_buffer+j]==16'hbeef,"front buffer untouched");end
     if(k==3)ram[3808]=2-t;if(k==6)ram[slot+6]^=1;
     // Renderer paints normally outside this fixture. Actual native
     // PRESENT, ACK, VBlank and mode control execute from linked ROM.
     ram[13744]=1;ram[13745]=presented_pc;start(present_pc);run_until(gui_ok,error_pc);
     ck(present_requests==1,"actual native present request");
     if(k==5)ck(pc==error_pc&&ram[13746]==4&&ram[13722]==3&&ram[13747]==1&&ram[slot]==0&&ram[other_slot]==0,"VGA reject no receipt");
     else begin ck(pc==gui_ok&&vblank_acks==2&&ram[13722]==t&&ram[3808]==0,"real drain/ack/checked return");if(k==0)ck(ram[slot]==1&&ram[other_slot]==1&&commits==old_commit+1&&irq_count==old_irqs+1&&irq_returns==irq_count,"positive status last and actual timer IRQ");else ck(ram[slot]==0&&ram[other_slot]==0&&commits==old_commit,"wrong pending or geometry discards both");end
    end
   end
   run_enable=0;$display("RECEIPT %0d %0d %0d %0d %0d",case_no,clocks-old_clocks,retires-old_retires,requests-old_requests,commits-old_commit);case_no++;
  end
 endtask
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("capture=%d",capture_call)||!$value$plusargs("fill=%d",fill_pc)||!$value$plusargs("present=%d",present_pc)||!$value$plusargs("presented=%d",presented_pc)||!$value$plusargs("gui_ok=%d",gui_ok)||!$value$plusargs("error=%d",error_pc)||!$value$plusargs("quarantine=%d",quarantine_pc)||!$value$plusargs("commit=%d",commit_pc)||!$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("fail=%d",fail_pc)||!$value$plusargs("v1=%d",v1_pc)||!$value$plusargs("v2=%d",v2_pc))$fatal(1,"args");
  $readmemh(romfile,expected);tick;rst=0;load_rom(8);
  one(0,0,0,0,1);one(0,1,505,9,32);one(0,0,851,479,1);one(0,1,852,448,32);
  one(1,1,505,9,32);one(2,0,853,479,1);one(3,1,505,9,17);one(4,0,1,1,17);one(5,1,35,66,17);one(6,0,35,66,17);one(7,1,505,9,32);one(9,0,1,0,32);one(8,1,505,9,32);
  rst=1;cpu_rst=1;tick;rst=0;load_rom(4);one(10,0,35,66,17);
  $display("PASS GFX2c actual IR2 CPU/receipt/PRESENT %0d cases, %0d checks, %0d retires, %0d protected reads, %0d committed receipts, %0d actual IRQs, %0d data selector writes",case_no,checks,retires,requests,commits,irq_count,selector_writes);$finish;
 end
endmodule
