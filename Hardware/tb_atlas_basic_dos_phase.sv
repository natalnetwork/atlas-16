// BASIC1PHASE: real linked four-page synchronous CPU/store and native
// interpreter. Trusted fixture injects the completed file-unpack context;
// actual functional shell tests separately verify file/keyboard provenance.
`timescale 1ns/1ps
module tb_atlas_basic_dos_phase #(parameter integer PAGE_COUNT=4,HOST_RECHECK=0);
 localparam N=24576+PAGE_COUNT*8192,AW=$clog2(N+1),PW=$clog2(PAGE_COUNT+1),BW=$clog2(PAGE_COUNT),SEL=16'h64a0;
 logic clk=0,rst=1,cpu_rst=1,host_hold=1,running=0;
 logic [4:0] cmd=0;logic [AW-1:0] load_addr=0;logic [15:0] load_data=0;
 wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
 wire [AW-1:0] written,verified;wire [15:0] selector,inst,addr,alu;
 wire [PW-1:0] published;wire [BW-1:0] selected;wire [14:0] pc;
 wire ri,wi,retire,we,irq_forward,irq_accept,irq_return_commit,irq_context;
 reg [15:0] image[0:N-1],ram[0:32767],source[0:2047];
 reg [1023:0] romfile,fixture;
 integer entry_pc,release_pc,trap_pc,success_pc,error_pc,suspend_pc,key_pc,resume_pc,cancel_pc,fs_pc,console_pc,lookup_pc,lookup_ret,timer_pc,acquire_pc,release_store_pc,clear_pc;
 integer clocks=0,retires=0,checks=0,writes=0,reads=0,irq_count=0,irq_returns=0,acquired=0,released=0,clear_writes=0,index_writes=0;
 integer count,f,i,j,n,kind,old_irq,old_acq,old_release,old_clear,old_index,old_retires,old_clocks;
 wire irq_req=running&&(kind<4||kind==9)&&irq_count==old_irq&&!irq_context&&ram[9926]==1&&selected==1&&pc>=24576;
 wire irq_return=we&&addr==16'h6475&&alu==1;
 wire [15:0] din=addr==SEL ? selector : (addr==16'h6474 ? {15'd0,irq_context}:ram[addr[14:0]]);
 atlas_instruction_overlay #(.MAX_PAGES(PAGE_COUNT)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(PW'(PAGE_COUNT)),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(we&&addr==SEL),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(1'b0),.instruction(inst),.mem_in(din),.mem_out(alu),.mem_addr(addr),.mem_write(we),.instruction_valid(),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
 task ck(input logic ok,input string msg);checks++;if(ok!==1'b1)$fatal(1,"%s case=%0d kind=%0d pc=%0d selected=%0d phase=%0d",msg,i,kind,pc,selected,ram[9926]);endtask
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task command(input [4:0] op,input [AW-1:0] a,input [15:0] d);begin cmd=op;load_addr=a;load_data=d;tick;end endtask
 task load_rom;begin host_hold=1;cpu_rst=1;command(1,0,0);
  for(integer k=0;k<N;k++)begin command(2,k,image[k]);ck(written==k+1&&!ready,"loaded count");end
  for(integer k=0;k<N;k++)begin command(4,k,image[k]);ck(pending_verify,"verify pending");command(0,0,0);ck(verified==k+1&&!pending_verify&&!ready,"verified count");end
  command(8,0,0);ck(ready&&blocked&&published==PAGE_COUNT&&!load_fault,"explicit image published");cmd=0;host_hold=0;cpu_rst=0;end endtask
 task start(input integer entry);begin ck(!irq_context,"drained fixture PC placement");cpu.reg_pc=entry;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;end endtask
 task run_until(input integer target,input integer fallback);integer steps;begin steps=0;while(pc!==target&&pc!==fallback&&pc!==trap_pc&&steps<7000000)begin tick;steps++;end ck(steps<7000000&&!sel_fault&&!irq_fault&&!load_fault,"bounded native phase run");end endtask
 always @(posedge clk)if(running)begin
  clocks++;
  if(retire)begin retires++;ck(inst===image[pc+(pc>=24576?8192*selected:0)],"exact native fetched instruction");if(ri)begin reads++;ck(addr<28672,"no external bank read");end end
  if(irq_accept)irq_count++;if(irq_return_commit)irq_returns++;
  if(we)begin
   writes++;ck(addr<16384||addr==SEL||addr==16'h6423||addr==16'h6473||addr==16'h6475,"no external bank or HAL mutation");
   if(addr==9926&&alu==1)begin ck(selected==1&&pc==acquire_pc&&ram[9927]==16'hfffe&&ram[9928]==16'h8001&&ram[9929]==9&&ram[9930]==1&&ram[9931]==16'h7ffe&&ram[9932]==16'hfff6,"capture monotonic watermarks and complements before acquire");if(HOST_RECHECK)ck(ram[3521]==0&&ram[3522]==0&&ram[3254]==0&&ram[3250]==0&&ram[3525]==0,"inert proof cleared before acquire");acquired++;end
   if(ram[9926]==1&&addr>=3200&&addr<=3839)begin
    if(pc==clear_pc)begin ck(alu==0&&addr==3839-(clear_writes-old_clear),"exact full descending zero sweep after terminal");clear_writes++;end
    else if(addr==3340||addr==3546||addr==3611)begin
     if(clear_writes-old_clear==640)ck(alu==(addr==3340?16'hfffe:addr==3546?16'h8001:9),"restore exact high-water");else index_writes++;
    end else index_writes++;
   end
   if(addr==9926&&alu==0&&ram[9926]==1)begin
    ck(selected==1&&pc==release_store_pc&&clear_writes-old_clear==640,"phase clear only after full terminal sweep");
    for(integer z=3200;z<=3839;z++)ck(ram[z]==(z==3340?16'hfffe:z==3546?16'h8001:z==3611?9:0),"zeroed private state and monotonic highwaters");
    for(integer z=9927;z<=9933;z++)ck(ram[z]==0,"release backup cleared first");released++;
   end
   if(addr!=SEL)ram[addr[14:0]]<=alu;
  end
 end
 task setup;begin
  cpu_rst=1;tick;cpu_rst=0;store.bank=1;
  for(integer z=0;z<32768;z++)ram[z]=0;
  for(integer z=0;z<n;z++)ram[256+z]=source[z];
  // Existing verified file loader context (not a synthetic authority).
  ram[20]=2;ram[155]=6;ram[9664]=4;ram[44]=12;ram[31]=2;ram[92]=1;ram[189]=1;ram[131]=n;ram[16'h6481]=1;ram[24709]=16'h8000;
  ram[16'h6470]=1;ram[16'h6471]=4;ram[16'h647a]=timer_pc;ram[3340]=16'hfffe;ram[3546]=16'h8001;ram[3611]=9;
  ram[3000]=1;ram[3001]=1;ram[3034]=12;ram[3035]=17;ram[3199]=16'h0042;ram[3840]=16'hdead;
 end endtask
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("release=%d",release_pc)||!$value$plusargs("trap=%d",trap_pc)||!$value$plusargs("success=%d",success_pc)||!$value$plusargs("error=%d",error_pc)||!$value$plusargs("suspend=%d",suspend_pc)||!$value$plusargs("key=%d",key_pc)||!$value$plusargs("resume=%d",resume_pc)||!$value$plusargs("cancel=%d",cancel_pc)||!$value$plusargs("fs=%d",fs_pc)||!$value$plusargs("console=%d",console_pc)||!$value$plusargs("lookup=%d",lookup_pc)||!$value$plusargs("lookup_ret=%d",lookup_ret)||!$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("acquire=%d",acquire_pc)||!$value$plusargs("release_store=%d",release_store_pc)||!$value$plusargs("clear=%d",clear_pc))$fatal(1,"args");
  $readmemh(romfile,image);tick;rst=0;load_rom;f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"fixture count");
  for(i=0;i<count;i++)begin
   if($fscanf(f,"%d %d",kind,n)!=2)$fatal(1,"case input");for(j=0;j<n;j++)if($fscanf(f,"%h",source[j])!=1)$fatal(1,"source");
   setup;old_irq=irq_count;old_acq=acquired;old_release=released;old_clear=clear_writes;old_index=index_writes;old_retires=retires;old_clocks=clocks;
   if(kind==4)ram[3277]=16'h1234;if(kind==5)ram[3548]=7;if(kind==6)ram[16'h6481]=3;
   if(HOST_RECHECK&&kind>=9)begin
    ram[47]=88;ram[245]=88;ram[3521]=4;ram[3522]=88;
    if(kind==10)ram[3521]=3;
    if(kind==11)ram[3522]=87;
    if(kind==12)ram[3254]=4;
    if(kind==13)ram[3250]=8;
    if(kind==14)ram[3525]=10;
    if(kind==15)begin ram[47]=257;ram[245]=257;ram[3522]=257;end
   end
   running=1;start(entry_pc);
   if((kind>=4&&kind<=6)||(HOST_RECHECK&&kind>=10))begin run_until(trap_pc,success_pc);ck(pc==trap_pc&&acquired==old_acq&&released==old_release&&clear_writes==old_clear,"entry rejection not acquired and no sweep");if(kind==4)ck(ram[3277]==16'h1234,"unknown busy not cleared");
    if(kind==10)ck(ram[3521]==3&&ram[3522]==88,"unknown state preserved");
    if(kind==11)ck(ram[3521]==4&&ram[3522]==87,"mismatched count preserved");
    if(kind==12)ck(ram[3254]==4&&ram[3521]==4,"live marker preserved");
    if(kind==13)ck(ram[3250]==8&&ram[3521]==4,"live lease preserved");
    if(kind==14)ck(ram[3525]==10&&ram[3521]==4,"pending event preserved");
    if(kind==15)ck(ram[3522]==257&&ram[3521]==4,"oversized count preserved");end
   else if(kind==7||kind==8)begin
    run_until(release_pc,success_pc);ck(pc==release_pc&&ram[9926]==1,"actual native terminal boundary before mutation");if(kind==7)ram[9927]^=1;else ram[9926]=0;
    run_until(trap_pc,success_pc);ck(pc==trap_pc&&released==old_release&&clear_writes==old_clear,"corrupt phase backup never swept");
   end else begin
    if(kind==2||kind==3)begin
     run_until(suspend_pc,error_pc);ck(pc==suspend_pc&&ram[9926]==1&&ram[4482]==12&&released==old_release,"real native INPUT retains exclusive phase");
     run_until(key_pc,error_pc);ck(pc==key_pc&&ram[155]==19&&ram[9926]==1&&ram[3545]==(kind==3?1:0),"actual long indexed suspended state");
     start(fs_pc);run_until(console_pc,error_pc);ck(pc==console_pc&&ram[9926]==1,"both overwritten F.STATE values follow idle console only");
     if(kind==2)begin ram[5849]=7;start(resume_pc);end else start(cancel_pc);
    end
    run_until(success_pc,error_pc);
    ck(pc==(kind==1||kind==3?error_pc:success_pc)&&ram[9926]==0&&acquired==old_acq+1&&released==old_release+1,"actual native success/error/cancel terminal release");
    ck(clear_writes-old_clear==640&&index_writes-old_index>=640,"actual index region overwritten then exact cleanup");
    ck(ram[3340]==16'hfffe&&ram[3546]==16'h8001&&ram[3611]==9,"all watermarks retained");
    ck(ram[3000]==1&&ram[3001]==1&&ram[3034]==12&&ram[3035]==17,"font restored by original terminal path");
    if(kind==2)ck(ram[4483]==7,"native INPUT result");
    ck(irq_count==old_irq+1&&irq_returns==irq_count,"actual timer IRQ returned during exclusive execution");
    // Real native lookup gate, not a fixture clear of service scratch.
    start(lookup_pc);run_until(lookup_ret,error_pc);ck(pc==lookup_ret&&selected==1&&ram[3277]==0&&ram[3526]==0&&ram[3341]==0&&ram[3611]==9,"next native LOOKUP gate no trap/no reader grant");
   end
   running=0;$display("PHASE %0d %0d %0d %0d %0d",kind,clocks-old_clocks,retires-old_retires,index_writes-old_index,clear_writes-old_clear);
  end
  $display("PASS BASIC1PHASE native CPU/store %0d cases, %0d checks, %0d retires, %0d reads, %0d writes, %0d acquired, %0d released, %0d actual IRQs",count,checks,retires,reads,writes,acquired,released,irq_count);$finish;
 end
endmodule
