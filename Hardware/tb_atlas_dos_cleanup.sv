// DOS1f0 actual synchronous logical CPU, instruction overlay and bank adapter.
// Private RAM and the timer interrupt are a deterministic fixture;
// no physical DDR timing or real storage/media authority.
`timescale 1ns/1ps
module tb_atlas_dos_cleanup;
  logic clk=0,rst=1,cpu_rst=1,host_hold=1;
  logic [4:0] cmd=0;
  logic [15:0] load_addr=0,load_data=0;
  wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
  wire [15:0] written,verified,selector,inst,addr,alu,bank_data;
  wire [2:0] published;
  wire [1:0] selected;
  wire [14:0] pc;
  wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
  wire qv,qr,qw,sv,sr,se,mv,mw,rr;
  wire [15:0] qa,qd,sd,md;
  wire [25:0] ma;
  reg [15:0] image[0:57343],ram[0:32767],want[0:32767];
  integer checks=0,clocks=0,retired=0,stalls=0,reads=0,writes=0,irq_count=0,irq_returns=0,sel_writes=0,bank_writes=0,read_intents=0,write_intents=0;
  integer f,i,j,sel,hook,mode,irq_goal,irq_trigger,entry_pc,stop_pc,timer_pc,steps,n,words,a,v,w;
  reg [1023:0] romfile,fixture;
  reg running=0;
  wire irq_forward,irq_accept,irq_return_commit,irq_context;
  wire irq_req=running&&irq_count<irq_goal&&!irq_context&&retired>=irq_trigger;
  wire irq_return=legacy_we&&addr==16'h6475&&alu==1;
  wire [15:0] local_data=addr==16'h64a0 ? selector : addr==16'h6474 ? {15'd0,irq_context} : ram[addr];
  atlas_instruction_overlay store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),
    .load_cmd(cmd),.load_pages(3'd4),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),
    .cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),
    .verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),
    .selector_write(legacy_we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),
    .selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),
    .irq_forward(irq_forward),.irq_fault(irq_fault));
  hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(hold),
    .instruction(inst),.mem_in(owned?bank_data:local_data),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),
    .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),
    .irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),
    .irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
  atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.instruction_valid(valid),
    .mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),
    .bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
    .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
  atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),
    .cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),
    .cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
    .mem_req_valid(mv),.mem_req_ready(1'b0),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
    .mem_rsp_valid(1'b0),.mem_rsp_ready(rr),.mem_rsp_rdata(16'b0),.mem_rsp_error(1'b0));

  task ck(input logic ok,input string msg);
    begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s case=%0d hook=%0d mode=%0d pc=%h sel=%d",msg,i,hook,mode,pc,selected);end
  endtask
  task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
  task command(input [4:0] c,input [15:0] a,d);
    begin cmd=c;load_addr=a;load_data=d;pulse;end
  endtask
  always @(posedge clk)begin
    if(running)begin
      clocks=clocks+1;
      ck(!mv,"no external DDR request");
      if(hold)begin stalls=stalls+1;ck(!retire&&!legacy_we,"stall cannot retire");end
      if(qv&&qr)begin
        ck(qa==16'h6430&&qw&&qd==0&&hook==5&&mode<2,"only original FAIL bank reset");
        bank_writes=bank_writes+1;
      end
      if(retire)begin
        retired=retired+1;
        if(ri)read_intents=read_intents+1;
        if(wi)write_intents=write_intents+1;
        ck(inst===image[pc+(pc>=15'h6000 ? 8192*selected : 0)],"exact linked instruction");
        ck(pc<15'h6000,"cleanup must remain common");
      end
      if(irq_accept)irq_count=irq_count+1;
      if(irq_return_commit)irq_returns=irq_returns+1;
      if(legacy_we&&!owned)begin
        if(addr==16'h64a0)begin sel_writes=sel_writes+1;ck(0,"no instruction page switch");end
        else begin
          ck((addr>=3200&&addr<=3615)||(addr==16&&hook==5&&mode<2)||
            (irq_context&&(addr==21||addr==22||addr==16'h6423||addr==16'h6473||addr==16'h6475)),"no foreign write");
          ram[addr]<=alu;writes=writes+1;
        end
      end
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
      !$value$plusargs("timer=%d",timer_pc))$fatal(1,"missing fixture");
    $readmemh(romfile,image);pulse;rst=0;command(1,0,0);
    for(j=0;j<57344;j=j+1)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loader write");end
    for(j=0;j<57344;j=j+1)begin command(4,j,image[j]);ck(pending_verify,"verify request");command(0,0,0);ck(verified==j+1&&!ready,"loader verify");end
    command(8,0,0);ck(ready&&blocked&&published==4,"publication");cmd=0;host_hold=0;
    f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"bad fixture");
    for(i=0;i<n;i=i+1)begin
      cpu_rst=1;pulse;cpu_rst=0;
      if($fscanf(f,"%d %d %d %d %d %d %d %d",sel,hook,mode,irq_goal,irq_trigger,entry_pc,stop_pc,words)!=8)$fatal(1,"bad row");
      for(j=0;j<32768;j=j+1)begin ram[j]=0;want[j]=0;end
      for(j=0;j<words;j=j+1)begin
        if($fscanf(f,"%d %h %h",a,v,w)!=3)$fatal(1,"bad word");
        ram[a]=v;want[a]=w;
      end
      clocks=0;retired=0;stalls=0;irq_count=0;irq_returns=0;sel_writes=0;bank_writes=0;read_intents=0;write_intents=0;writes=0;
      store.bank=sel;window.bank_index=14'h567;window.write_protect=1;
      cpu.reg_pc=entry_pc;cpu.reg_d=16'h9abc;cpu.reg_a=0;cpu.execute_phase=0;
      running=1;steps=0;
      while(pc!==stop_pc&&!fault&&steps<5000)begin pulse;steps=steps+1;end
      running=0;
      ck(pc==stop_pc&&steps<5000&&!load_fault&&!sel_fault&&!irq_fault&&!fault,"bounded exact CPU path");
      ck(selected==sel&&sel_writes==0,"unchanged instruction selector");
      ck(bank_writes==(hook==5&&mode<2?1:0),"same bank-reset work");
      ck(window.bank_index==(hook==5&&mode<2?0:14'h567)&&window.write_protect==!(hook==5&&mode<2),"bank state");
      ck(irq_count==irq_goal&&irq_returns==irq_count&&!irq_context,"one timer IRQ exactly returned");
      if(mode<2)ck(cpu.reg_d==(hook==5?5887:16'h9abc),"preserved caller D");
      for(j=0;j<16384;j=j+1)ck(ram[j]===want[j],"exact local RAM");
      $display("PERF %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",i,clocks,retired,stalls,read_intents,write_intents,writes,sel_writes,bank_writes,irq_returns);
    end
    $display("PASS DOS cleanup actual RTL cases=%0d checks=%0d",n,checks);$finish;
  end
endmodule
