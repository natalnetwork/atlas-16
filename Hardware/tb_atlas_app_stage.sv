// DOS2r: actual linked SHELL_APP_BEGIN, synchronous CPU + verified IR2
// overlay. DDR is a bounded delayed memory model for START event only.
`timescale 1ns/1ps
module tb_atlas_app_stage;
 localparam integer N=90112;
 logic clk=0,rst=1,cpu_rst=1,host_hold=1,run_cpu=0;
 logic[4:0] cmd=0;logic[16:0] load_addr=0;logic[15:0] load_data=0;
 wire ready,blocked,load_fault,select_fault,irq_fault,vpending;
 wire[16:0] written,verified;wire[3:0] published;wire[2:0] selected;
 wire[15:0] selector,inst,addr,alu,bank_data;wire[14:0] pc;
 wire hold,owned,fault,valid,ri,wi,retire,we;
 wire irq_context,irq_forward,irq_accept,irq_return_commit;
 wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;
 wire[15:0] qa,qd,sd,md;wire[25:0] ma;
 reg[15:0] ram[0:16383],external[0:16383],image[0:N-1],source_words[0:2047];
 reg[15:0] want_state[0:2111],want_frame[0:3763],expected_stage[0:255],old_state[0:2111],old_frame[0:3763];
 integer commit_pc,stage_irq_pc,key_pc,key_done_pc,render_pc,key_poll_pc,scrub_lo,scrub_hi,restore_app_pc,restore_owner_done,stage_writes,mark1_writes,mark2_writes,expected_marker,expected_status,expected_index,expected_length,stage_irq_count;
 logic revoking=0;
 reg[1023:0] romfile,vecfile;
 reg pending=0,rv_q=0;reg[15:0] rd_q=0;reg[25:0] saved_addr;
 reg saved_write;reg[15:0] saved_data;integer delay_count=0, clocks=0, retired=0,checks=0;
 integer first_pc,body_pc,page_pc,restore_pc,loaded_pc,started_pc,trap_pc,fail_pc,timer_pc,owner_stop_pc,load_pc,error_pc,gate_pc,return_pc;
 integer f,rows,i,j,n,status,want,sel,kind,mode,heap,previous,inject,fault_case,banked,step_clocks;
 integer baseline_retires=0,entry_writes=0,restores=0,irq_count=0,irq_returns=0,case_irqs,case_retires;
 integer accept_count=0,event_count=0,trap_count=0,sum_loader=0,sum_event=0;
 integer code_writes=0,ddr_writes=0,ddr_reads=0,ddr_writes_base=0,ddr_reads_base=0;
 reg fault_touched=0,irq_sent=0,load_finished=0,active_case=0;
 reg[15:0] val;
 wire timer_sel=addr>=16'h6420&&addr<=16'h6423;
 wire irq_sel=addr>=16'h6470&&addr<=16'h647f;
 // Known timer-only interrupt configuration from actual kernel profile,
 // with deterministic injected timer source to exercise the precise IRQ.
 // No synthetic PC resume, only initial fixture launch/reset placement.
 wire known_irq=inject!=0;
 wire irq_req=active_case&&run_cpu&&known_irq&&!irq_sent&&!irq_context&&
     (banked&&selected==6&&pc==stage_irq_pc);
 wire[15:0] local_data=addr<16384?ram[addr]:
     addr==16'h64a0 ? selector:addr==24709?16'h8000:
     addr==16'h6470 ? 16'd1:addr==16'h6471 ? ((fault_case==7||(fault_case==14&&fault_touched))?16'd8:16'd4):
     addr==16'h6474 ? {15'd0,irq_context}:addr==16'h647a ? (fault_case==8?16'd1:timer_pc[15:0]):
     16'd0;
 wire suppress_sel=0;
 atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),
  .host_hold(host_hold),.load_cmd(cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),
  .image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(vpending),.loader_fault(load_fault),
  .written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),
  .pc(pc),.instruction(inst),.selector_write(we&&addr==16'h64a0&&!suppress_sel),.selector_wdata(alu),
  .selector_rdata(selector),.selected_page(selected),.selector_fault(select_fault),.irq_context_valid(irq_context),
  .irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(rst||cpu_rst||blocked),.hold(hold||!run_cpu),
  .instruction(inst),.mem_in(owned?bank_data:local_data),.mem_out(alu),.mem_addr(addr),.mem_write(we),
  .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
  .irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),
  .irq_return_request(we&&addr==25717&&alu==1),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.instruction_valid(valid&&run_cpu),
  .mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),
  .bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),
  .req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),
  .cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),
  .cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),
  .mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
 assign mr=!pending&&!rv_q&&clocks%3!=0;assign rv=rv_q;assign re=0;
 task ck(input logic ok,input string text);begin checks++;if(ok!==1'b1)$fatal(1,"%s case=%0d pc=%0d bank=%0d address=%0d",text,i,pc,selected,addr);end endtask
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task command(input[4:0] c,input[16:0] a,input[15:0] d);begin cmd=c;load_addr=a;load_data=d;tick;end endtask
 function automatic logic code_addr(input[15:0] a);begin code_addr=(a>=14752&&a<16384)||(a>=2368&&a<2784);end endfunction
 function automatic logic code_in_extent(input[15:0] a);integer w;begin w=n/2;code_in_extent=(a>=14752&&a<14752+(w<1632?w:1632))||(w>1632&&a>=2368&&a<2368+w-1632);end endfunction
 always @(posedge clk)begin
  clocks++;
  if(rst||cpu_rst)begin pending<=0;rv_q<=0;end else begin
   if(mv&&mr)begin
    ck(active_case&&load_finished&&kind==1,"DDR only after actual accepted loader");
    ck(ma[25:12]>=208&&ma[25:12]<=211,"bounded app DDR banks");
    ck(ma[11:0]<(ma[25:12]<210?64+heap:3764),"bounded app DDR extent");
    ck(!mw||(!window.write_protect&&(ma[25:12]==208+1-ram[2806]||ma[25:12]==210+1-ram[2806])),"inactive state/frame only");
    pending<=1;saved_addr<=ma;saved_write<=mw;saved_data<=md;delay_count<=2+clocks%3;
    if(mw)ddr_writes++;else ddr_reads++;
   end
   if(pending)begin
    if(delay_count>0)delay_count<=delay_count-1;else begin
     pending<=0;rv_q<=1;rd_q<=external[(saved_addr[25:12]-208)*4096+saved_addr[11:0]];
     if(saved_write)external[(saved_addr[25:12]-208)*4096+saved_addr[11:0]]<=saved_data;
    end
   end
   if(rv_q&&rr)rv_q<=0;
  end
  if(irq_accept)begin irq_count++;irq_sent<=1;end
  if(irq_return_commit)irq_returns++;
  if(run_cpu&&retire)begin
   retired++;ck(ready&&!blocked&&!fault&&!load_fault&&!select_fault&&!irq_fault,"actual published CPU healthy");
   ck(inst===image[pc+(pc>=24576?8192*selected:0)],"exact linked instruction");
   if(irq_context&&(ri||wi))ck(addr==21||addr==22||addr==25635||addr==25715||addr==25717,"timer IRQ private words only");
   if(!irq_context&&ri&&!owned&&banked&&selected==6&&pc>=body_pc&&!load_finished)
    ck(addr==20||addr==44||addr==131||(addr>=2784&&addr<2794)||(addr>=4096&&addr<4096+n/2&&addr<6144),"loader reads bounded source or own scratch");
  end
  if(run_cpu&&we&&!owned)begin
   if(addr<16384)begin
    if(code_addr(addr)&&!load_finished)begin
     ck(code_in_extent(addr),"bounded verified copy");
     ck(!banked||(selected==6&&ram[3526]==7&&ram[3525]==13),"copy only in exclusive loader bank");
     ck(code_writes<n/2&&addr==(code_writes<1632?14752+code_writes:2368+code_writes-1632)&&alu===source_words[code_writes],"ordered exact code copy");
     code_writes++;
    end
    if(!irq_context&&banked&&selected==6&&pc>=body_pc&&!load_finished)
     ck((addr>=2785&&addr<2794)||code_addr(addr),"loader body writes only checked code or own scratch");
    if(addr>=4992&&addr<5248)begin
      ck((load_finished&&selected==6&&ram[3526]==7&&ram[3525]==14)||((load_finished||revoking)&&pc>=scrub_lo&&pc<scrub_hi),"stage data written only by exclusive capture or scrub");
      stage_writes++;
    end else ck(!(addr>=4096&&addr<6144),"source immutable");
    if(addr==3640&&alu==1)begin ck(selected==6&&ram[3526]==7&&ram[3525]==14,"speculative marker last in protected stage");mark1_writes++;end
    if(addr==3640&&alu==2)begin ck(ram[3640]==1&&ram[2806]==0&&ram[2805]==1&&ram[2804]==0,"committed marker after state, before status");mark2_writes++;end
    ram[addr]<=alu;
   end else if(addr==16'h64a0)begin
    if(load_finished)begin
     ck(kind==1&&!irq_context&&alu<=7,"existing linked VM or protected stage far gate");
    end else begin
     ck(banked&&!irq_context,"only native loader selector writes");
     if(pc==restore_pc)begin restores++;ck(alu==sel,"restore exact prior selector");end
     else begin entry_writes++;ck(alu==6,"select only bank6 for loader");end
     if(suppress_sel)fault_touched<=1;
    end
   end else ck(irq_context&&(addr==25635||addr==25715||addr==25717),"no unrelated MMIO effects");
  end
  if(hold)ck(!retire&&!we,"DDR stalls do not retire");
 end
 task run_to(input integer p1,input integer p2);begin
   run_cpu=1;step_clocks=0;
   while(pc!=p1&&pc!=p2&&pc!=trap_pc&&pc!=fail_pc&&pc!=owner_stop_pc&&pc!=error_pc&&!fault&&step_clocks<2000000)begin
  if(fault_case==6&&pc==commit_pc&&ram[3640]==1&&!fault_touched)begin ram[3610]=9;fault_touched=1;end
  tick;step_clocks++;end
   run_cpu=0;ck(step_clocks<2000000&&!fault,"bounded actual CPU path");
 end endtask
 task expect_stage;begin
   ck(ram[3640]==expected_marker,"stage marker exact");
   if(expected_marker==2)begin
    ck(ram[3641]==expected_length&&ram[3642]==8&&ram[3643]==1&&ram[3644]==0&&ram[3645]==expected_index,"committed descriptor owner mode bank extent");
   end
   for(j=0;j<256;j++)ck(ram[4992+j]===expected_stage[j],"exact private captured or scrubbed stage bytes");
 end endtask
 initial begin
  ck($value$plusargs("rom=%s",romfile)&&$value$plusargs("vectors=%s",vecfile)&&
    $value$plusargs("first=%d",first_pc)&&$value$plusargs("load=%d",load_pc)&&
    $value$plusargs("body=%d",body_pc)&&$value$plusargs("page=%d",page_pc)&&$value$plusargs("restore=%d",restore_pc)&&
    $value$plusargs("loaded=%d",loaded_pc)&&$value$plusargs("started=%d",started_pc)&&$value$plusargs("trap=%d",trap_pc)&&
    $value$plusargs("fail=%d",fail_pc)&&$value$plusargs("timer=%d",timer_pc)&&$value$plusargs("owner_stop=%d",owner_stop_pc)&&
    $value$plusargs("error=%d",error_pc)&&$value$plusargs("gate=%d",gate_pc)&&$value$plusargs("return=%d",return_pc)&&
    $value$plusargs("commit=%d",commit_pc)&&$value$plusargs("stage_irq=%d",stage_irq_pc)&&$value$plusargs("key=%d",key_pc)&&$value$plusargs("key_done=%d",key_done_pc)&&
    $value$plusargs("render=%d",render_pc)&&$value$plusargs("key_poll=%d",key_poll_pc)&&
    $value$plusargs("scrub_lo=%d",scrub_lo)&&$value$plusargs("scrub_hi=%d",scrub_hi)&&$value$plusargs("restore_app=%d",restore_app_pc)&&$value$plusargs("restore_owner=%d",restore_owner_done),"arguments");
  banked=1;kind=1;mode=1;fault_case=0;inject=0;sel=3;
  $readmemh(romfile,image);tick;rst=0;
  command(1,0,0);
  for(j=0;j<N;j++)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loaded");end
  for(j=0;j<N;j++)begin command(4,j,image[j]);ck(vpending,"verify pending");command(0,0,0);ck(verified==j+1&&!vpending,"verified");end
  command(8,0,0);ck(ready&&blocked&&published==8,"published");
  cmd=0;host_hold=0;
  f=$fopen(vecfile,"r");ck(f!=0&&$fscanf(f,"%d",rows)==1,"vectors");
  for(i=0;i<rows;i++)begin
   ck($fscanf(f,"%d %d %d %d %d %d %d %d",n,heap,expected_status,expected_marker,expected_index,expected_length,fault_case,inject)==8,"row header");
   active_case=0;run_cpu=0;cpu_rst=1;tick;cpu_rst=0;
   sel=3;store.bank=sel[2:0];window.bank_index=14'h567;window.write_protect=1;
   for(j=0;j<16384;j++)begin ram[j]=0;external[j]=16'hdead;end
   for(j=0;j<2048;j++)begin ck($fscanf(f,"%h",source_words[j])==1,"source bytes");ram[4096+j]=source_words[j];end
   for(j=0;j<256;j++)ck($fscanf(f,"%h",expected_stage[j])==1,"expected stage");
   ram[20]=2;ram[44]=12;ram[131]=n;ram[9664]=1;ram[3000]=1;ram[3611]=7;
   cpu.reg_pc=first_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;
   entry_writes=0;restores=0;code_writes=0;fault_touched=0;irq_sent=0;load_finished=0;revoking=0;
   stage_writes=0;mark1_writes=0;mark2_writes=0;
   active_case=1;
   run_to(loaded_pc,32766);
   ck(pc==loaded_pc&&ram[2785]==1&&selected==sel&&entry_writes==1&&restores==1&&code_writes==n/2,"actual launch load accepted");
   load_finished=1;run_to(started_pc,32766);
   ck(pc==started_pc&&ram[2804]==1&&ram[2805]==1&&ram[2806]==1&&ram[3610]==8,"actual START and owner");
   for(j=0;j<64+heap;j++)old_state[j]=external[4096+j];
   for(j=0;j<3764;j++)old_frame[j]=external[12288+j];
   // The prior native grant is a trusted fixture assumption; the
   // payload and SYS instruction are produced only by real app bytecode.
   ram[3527]=8;ram[3529]=1;ram[3521]=2;ram[3254]=1;ram[3341]=1;
   cpu.reg_pc=render_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;
   run_to(key_poll_pc,32766);ck(pc==key_poll_pc&&ram[155]==14,"native render-complete dispatch");
   if(fault_case==1)ram[3527]=9;
   if(fault_case==2)ram[3529]=2;
   if(fault_case==3)ram[3254]=0;
   if(fault_case==4)ram[3616]=1;
   ram[24]=1;ram[156]=0;ram[25]=65;
   for(j=4992;j<5248;j++)ram[j]=16'hface;
   stage_writes=0;irq_sent=0;stage_irq_count=irq_count;
   cpu.reg_pc=key_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;
   run_to(key_done_pc,32766);
   if(fault_case>=1&&fault_case<=4)begin
    ck(pc==trap_pc&&!ram[3640]&&stage_writes==0,"scope denies before payload");
    trap_count++;
   end else if(fault_case==6)begin
    ck(fault_touched&&pc==trap_pc&&ram[3640]==1&&ram[2806]==1&&ram[2804]==0&&mark2_writes==0,"owner fault before state/marker publication");
    for(j=0;j<64+heap;j++)ck(external[4096+j]===old_state[j],"old state preserved on commit fault");
    for(j=0;j<3764;j++)ck(external[12288+j]===old_frame[j],"old frame preserved on commit fault");
    trap_count++;
   end else begin
    ck(pc==key_done_pc&&ram[2804]==expected_status,"actual native KEY event result");
    ck(ram[3523]==0&&ram[3524]==0&&ram[3525]==0&&ram[3526]==0&&ram[3616]==0,"no undrained gate or file ARM");
    ck(irq_returns==irq_count&&!irq_context,"precise IRQ context restored");
    if(inject)ck(irq_count-stage_irq_count==1,"actual injected IRQ in stage COPY");
    expect_stage();
    for(j=0;j<64+heap;j++)ck(external[4096+j]===old_state[j],"previous committed state not modified");
    for(j=0;j<3764;j++)ck(external[12288+j]===old_frame[j],"previous committed frame not modified");
    if(expected_marker==2)begin
     ck(mark1_writes==1&&mark2_writes==1&&external[64]==16'hface,"snapshot persists despite source write");
     ram[24]=2;ram[25]=66;cpu.reg_pc=key_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;
     run_to(key_done_pc,32766);ck(pc==key_done_pc&&ram[2804]==10,"unconsumed stage blocks next event");expect_stage();
     if(fault_case==5)begin
      // Stale launch must not scrub a potentially newly read file buffer.
      revoking=1;sel=selected;cpu.reg_pc=first_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;
      run_to(loaded_pc,32766);ck(pc==trap_pc&&ram[3640]==2,"stale launch traps before modifying new file data");
      expect_stage();
     end else begin
      // Actual restore/owner-teardown hook scrubs before the next read.
      revoking=1;sel=selected;cpu.reg_pc=restore_app_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;
      run_to(restore_owner_done,32766);
      ck(pc==restore_owner_done&&ram[3640]==0&&ram[3610]==0,"actual exit owner revoke");
      for(j=4992;j<5248;j++)ck(ram[j]==0,"revoked stage scrub");
      cpu.reg_pc=first_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;
      load_finished=0;code_writes=0;run_to(loaded_pc,32766);
      ck(pc==loaded_pc&&ram[3640]==0&&ram[2785]==1,"fresh launch after revoke");
     end
     accept_count++;
    end else ck(ram[2806]==1&&mark2_writes==0,"failed event no publication");
   end
   $display("PASS DOS2s stage %0d status %0d marker %0d writes %0d IRQs %0d",i,expected_status,expected_marker,stage_writes,irq_count-stage_irq_count);
   active_case=0;run_cpu=0;
  end
  $display("PASS DOS2s %0d actual CPU stage rows, %0d committed, %0d denied, %0d checks, %0d retires, %0d IRQs",rows,accept_count,trap_count,checks,retired,irq_count);
  $finish;
 end
endmodule
