// GFX1d: actual CPU/overlay/DDR bridge, same cold cursor work before/after.
// DDR response is a deterministic fixture, not routed board timing.
`timescale 1ns/1ps
module tb_atlas_cursor_overlay;
  logic clk=0,rst=1,cpu_rst=1,host_hold=1;
  logic [4:0] cmd=0;
  logic [15:0] load_addr=0,load_data=0;
  wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
  wire [15:0] written,verified,selector,inst,addr,alu,bank_data;
  wire [2:0] published;
  wire [1:0] selected;
  wire [14:0] pc;
  wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
  wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;
  wire [15:0] qa,qd,sd,md;
  wire [25:0] ma;
  reg [15:0] image[0:57343],ram[0:32767],tile[0:127],expected[0:127];
  reg pending=0,rv_q=0,err=0;
  reg [15:0] rd_q=0;
  integer delay_count=0,checks=0,clocks=0,retired=0,stalls=0,reads=0,writes=0,irq_count=0,irq_returns=0,sel_writes=0,commits=0,read_intents=0,write_intents=0;
  integer entry_pc,update_pc,ret_pc,timer_pc,trap_pc,fail_pc,candidate;
  integer f,i,j,sel,cap,fail_offset,irq_goal,steps,n,return_kind,desk_pc,app_pc,kind;
  reg [1023:0] romfile,fixture,tilefile;
  reg running=0;
  wire irq_forward,irq_accept,irq_return_commit,irq_context;
  wire irq_req=running&&irq_count<irq_goal&&!irq_context&&writes>=2;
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
    .cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),
    .cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),
    .mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
  assign mr=!pending&&!rv_q;
  assign rv=rv_q;assign re=err;

  task ck(input logic ok,input string msg);
    begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s case=%0d pc=%h sel=%d reads=%d writes=%d",msg,i,pc,selected,reads,writes);end
  endtask
  task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
  task command(input [4:0] c,input [15:0] a,d);
    begin cmd=c;load_addr=a;load_data=d;pulse;end
  endtask
  always @(posedge clk)begin
    if(rst)begin pending<=0;rv_q<=0;err<=0;end
    else begin
      if(mv&&mr)begin
        ck(running&&ma[25:12]==192&&ma[11:0]<128&&!window.write_protect,"only checked tile bank");
        if(mw)begin
          ck(writes==reads&&ma[11:0]==writes&&md===expected[writes],"ordered tile write");
          tile[writes]<=md;writes=writes+1;rd_q<=0;
        end else begin
          ck(reads+1==writes&&ma[11:0]==reads,"immediately verify same tile word");
          rd_q<=tile[reads]^(reads==fail_offset?16'h1:16'h0);reads=reads+1;
        end
        pending<=1;delay_count<=3;
      end
      if(pending)begin
        if(delay_count>0)delay_count<=delay_count-1;
        else begin pending<=0;rv_q<=1;end
      end
      if(rv_q&&rr)rv_q<=0;
    end
    if(running)begin
      clocks=clocks+1;
      if(hold)begin stalls=stalls+1;ck(!retire&&!legacy_we,"stall cannot retire");end
      if(retire)begin
        retired=retired+1;
        if(ri)read_intents=read_intents+1;
        if(wi)write_intents=write_intents+1;
        ck(inst===image[pc+(pc>=15'h6000 ? 8192*selected : 0)],"exact banked instruction");
        if(pc>=15'h6000)ck(candidate==1&&selected==2&&ram[3601]==1,"relocated code is gated");
      end
      if(irq_accept)irq_count=irq_count+1;
      if(irq_return_commit)irq_returns=irq_returns+1;
      if(legacy_we&&!owned)begin
        if(addr==16'h64a0)begin ck(!irq_context&&pc<15'h6000,"selector only common foreground");sel_writes=sel_writes+1;end
        else begin
          ck((addr>=14085&&addr<=14093)||(addr>=3600&&addr<=3602)||addr==9998||
            (addr>=16'h6100&&addr<=16'h6106)||(irq_context&&(addr==21||addr==22||addr==16'h6423||addr==16'h6473||addr==16'h6475)),
            "no foreign writes");
          if(addr==16'h6106)begin ck(alu==16'hc016&&(kind>=4||ram[16'h6104]==0)&&writes==0,"descriptor commit");commits=commits+1;end
          ram[addr]<=alu;
        end
      end
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("tile=%s",tilefile)||
      !$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("update=%d",update_pc)||!$value$plusargs("desktop=%d",desk_pc)||!$value$plusargs("app=%d",app_pc)||
      !$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("trap=%d",trap_pc)||!$value$plusargs("fail=%d",fail_pc)||
      !$value$plusargs("candidate=%d",candidate))$fatal(1,"missing fixture");
    $readmemh(romfile,image);$readmemh(tilefile,expected);pulse;rst=0;command(1,0,0);
    for(j=0;j<57344;j=j+1)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loader write");end
    for(j=0;j<57344;j=j+1)begin command(4,j,image[j]);ck(pending_verify,"verify request");command(0,0,0);ck(verified==j+1&&!ready,"loader verify");end
    command(8,0,0);ck(ready&&blocked&&published==4,"publication");cmd=0;host_hold=0;
    f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"bad fixture");
    for(i=0;i<n;i=i+1)begin
      cpu_rst=1;pulse;cpu_rst=0;
      if($fscanf(f,"%d %h %d %d %d %d",sel,cap,fail_offset,irq_goal,return_kind,kind)!=6)$fatal(1,"bad row");
      if(kind==0||kind>=4||candidate)begin
      for(j=0;j<32768;j=j+1)ram[j]=0;
      for(j=0;j<128;j=j+1)tile[j]=16'hffff;
      reads=0;writes=0;clocks=0;retired=0;stalls=0;irq_count=0;irq_returns=0;sel_writes=0;commits=0;read_intents=0;write_intents=0;
      store.bank=sel;window.bank_index=14'h123;window.write_protect=1;
      ram[16'h6107]=cap;ram[16'h6470]=irq_goal>0||kind==1;ram[16'h6471]=kind==1?1:4;ram[16'h647a]=timer_pc;
      ret_pc=return_kind?app_pc:desk_pc;ram[14087]=kind==3?entry_pc:ret_pc;
      if(kind==2)ram[3601]=1;
      if(kind>=4)begin
        ram[14088]=1;ram[14091]=1;ram[14089]=7;ram[14090]=9;
        ram[14076]=kind==4?23:7;ram[14077]=kind==4?45:9;ram[14078]=kind==6?0:1;
        ram[16'h6100]=7;ram[16'h6101]=9;ram[16'h6104]=1;
      end
      cpu.reg_pc=kind>=4?update_pc:entry_pc;cpu.reg_d=16'h9abc;cpu.reg_a=0;cpu.execute_phase=0;
      running=1;steps=0;
      while(pc!==ret_pc&&pc!==trap_pc&&pc!==fail_pc&&!fault&&steps<50000)begin pulse;steps=steps+1;end
      running=0;
      ck(steps<50000&&!load_fault&&!sel_fault&&!irq_fault&&!fault,"bounded exact CPU path");
      if(kind>0&&kind<4)ck(pc==trap_pc&&writes==0&&sel_writes==0,"invalid context traps before tile");
      else if(kind>=4)begin
        ck(pc==ret_pc&&selected==sel&&window.bank_index==14'h123&&window.write_protect,"hot update leaves selectors");
        ck(reads==0&&writes==0&&sel_writes==0&&commits==(kind==5?0:1),"hot update work");
        ck(ram[16'h6100]==(kind==4?23:7)&&ram[16'h6101]==(kind==4?45:9)&&ram[16'h6104]==(kind==6?0:1),"hot descriptor");
        $display("PERF %0d %0d %0d %0d %0d %0d %0d %0d %04x %0d %0d",i,clocks,retired,stalls,reads,writes,sel_writes,irq_returns,cpu.reg_d,read_intents,write_intents);
      end
      else begin
        ck(pc==ret_pc&&selected==sel&&window.bank_index==14'h123&&window.write_protect,"exact selector restoration");
        ck(ram[3600]==0&&ram[3601]==0&&ram[3602]==0&&ram[9998]==0,"scratch clear");
        ck(reads==writes&&writes==(cap!=16'hc016 ?0:fail_offset<0?128:fail_offset+1),"exact read/write count");
        ck(ram[14088]==(cap==16'hc016&&fail_offset<0)&&ram[14092]==!(cap==16'hc016&&fail_offset<0),"exact cursor support/fault flags");
        ck(commits==(cap==16'hc016 ?1:0),"single disable commit or unsupported");
        ck(irq_count==irq_goal&&irq_returns==irq_count,"timer completes exactly");
        ck(sel_writes==((candidate&&cap==16'hc016) ? 2:0),"cold selector count");
        for(j=0;j<writes;j=j+1)ck(tile[j]===expected[j],"exact tile contents");
        $display("PERF %0d %0d %0d %0d %0d %0d %0d %0d %04x %0d %0d",i,clocks,retired,stalls,reads,writes,sel_writes,irq_returns,cpu.reg_d,read_intents,write_intents);
      end
    end
    end
    $display("PASS cursor actual RTL profile=%0d checks=%0d",candidate,checks);$finish;
  end
endmodule
