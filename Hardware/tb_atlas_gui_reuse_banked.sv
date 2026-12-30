// GFX1c: exact current linked four-page image, real synchronous CPU,
// overlay loader, protected bank window, delayed memory and timer IRQ.
// Entry placement and external graphics state are explicit fixtures.
`timescale 1ns/1ps
module tb_atlas_gui_reuse_banked;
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
  reg [15:0] image[0:57343],ram[0:32767],frames[0:8191];
  reg [25:0] trace[0:8000],saved_addr;
  reg pending=0,rv_q=0,err=0,saved_error=0;
  reg [15:0] rd_q=0;
  integer delay_count=0,clocks=0,reads=0,total_reads=0,retired=0,checks=0,irq_count=0,irq_returns=0,irq_goal=0,irq_phase=0;
  integer arm_pc,begin_pc,try_pc,arm_return,begin_return,try_return,timer_pc,trap_pc,fail_pc;
  integer f,n,i,j,kind,sel,mode,expect_status,expect_state,n_trace,irq_per_case,ret_pc,steps,irq_start,sel_writes;
  integer case_retires=0,case_stall=0,case_ri=0,case_wi=0;
  reg [1023:0] romfile,fixture;
  reg running=0;
  wire irq_forward,irq_accept,irq_return_commit,irq_context;
  wire irq_req=running&&irq_count<irq_goal&&!irq_context&&ram[3598]==1&&
              ((irq_phase==0&&pc<15'h6000&&selected!=3)||(irq_phase==1&&pc>=15'h6000&&selected==3));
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
  assign mr=!pending&&!rv_q&&clocks%3!=0;
  assign rv=rv_q;assign re=err;
  task ck(input logic ok,input string msg);
    begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s case=%0d pc=%h sel=%d reads=%d",msg,i,pc,selected,reads);end
  endtask
  task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
  task command(input [4:0] c,input [15:0] a,d);
    begin cmd=c;load_addr=a;load_data=d;pulse;end
  endtask
  always @(posedge clk)begin
    clocks<=clocks+1;
    if(rst)begin pending<=0;rv_q<=0;err<=0;end
    else begin
      if(mv&&mr)begin
        ck(running&&kind==2&&!mw&&window.write_protect&&ma[25:12]>=210&&ma[25:12]<=211&&ma[11:0]<3764,"protected bounded read");
        ck(reads<n_trace&&ma===trace[reads],"exact trace");
        reads=reads+1;total_reads=total_reads+1;
        saved_addr<=ma;pending<=1;delay_count<=2+clocks%3;
        saved_error<=mode==4&&reads==1;
        if(mode==3&&reads==1)ram[24583]<=2;
        if(mode==14&&reads==1)ram[9905]<=0; // Writer identity withdrawn during compare // VGA changes while DDR stalls
      end
      if(pending)begin
        if(delay_count>0)delay_count<=delay_count-1;
        else begin pending<=0;rv_q<=1;err<=saved_error;rd_q<=frames[(saved_addr[25:12]-210)*4096+saved_addr[11:0]];end
      end
      if(rv_q&&rr)rv_q<=0;
    end
    if(running)begin
      if(hold)begin case_stall=case_stall+1;ck(!retire&&!legacy_we,"stall prevents retirement");end
      if(retire)begin
        retired<=retired+1;case_retires=case_retires+1;
        if(ri)case_ri=case_ri+1;
        if(wi)case_wi=case_wi+1;
        ck(inst===image[pc+(pc>=15'h6000 ? 8192*selected : 0)],"exact banked instruction");
        if(pc>=15'h6000)ck(selected==3&&ram[3598]==1,"gate ownership");
      end
      if(irq_accept)begin irq_count<=irq_count+1;irq_phase<=1-irq_phase;end
      if(irq_return_commit)irq_returns<=irq_returns+1;
      if(legacy_we&&!owned)begin
        if(addr==16'h64a0)begin ck(!irq_context&&pc<15'h6000,"selector only in common foreground");sel_writes=sel_writes+1;end
        else begin
          ck((addr>=3580&&addr<3600)||addr==3603||addr==9998||(irq_context&&(addr==21||addr==22||addr==16'h6423||addr==16'h6473||addr==16'h6475)),"no writes to display/foreign state");
          ram[addr]<=alu;
        end
      end
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
      !$value$plusargs("arm=%d",arm_pc)||!$value$plusargs("begin=%d",begin_pc)||!$value$plusargs("try=%d",try_pc)||
      !$value$plusargs("ar=%d",arm_return)||!$value$plusargs("br=%d",begin_return)||!$value$plusargs("tr=%d",try_return)||
      !$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("trap=%d",trap_pc)||!$value$plusargs("fail=%d",fail_pc))$fatal(1,"missing fixture");
    $readmemh(romfile,image);pulse;rst=0;command(1,0,0);
    for(j=0;j<57344;j=j+1)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loader write");end
    for(j=0;j<57344;j=j+1)begin command(4,j,image[j]);ck(pending_verify,"verify request");command(0,0,0);ck(verified==j+1&&!ready,"loader verify");end
    command(8,0,0);ck(ready&&blocked&&published==4,"publication");cmd=0;host_hold=0;
    f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"bad fixture");
    for(i=0;i<n;i=i+1)begin
      cpu_rst=1;pulse;cpu_rst=0;reads=0;sel_writes=0;case_retires=0;case_stall=0;case_ri=0;case_wi=0;
      if($fscanf(f,"%d %d %d %d %d %d %d",kind,sel,mode,expect_status,expect_state,n_trace,irq_per_case)!=7)$fatal(1,"bad row");
      for(j=0;j<32768;j=j+1)ram[j]=0;
      for(j=0;j<8192;j=j+1)if($fscanf(f,"%h",frames[j])!=1)$fatal(1,"bad frame");
      for(j=0;j<n_trace;j=j+1)if($fscanf(f,"%h",trace[j])!=1)$fatal(1,"bad trace");
      store.bank=sel;window.bank_index=14'h567;window.write_protect=1;
      ram[20]=2;ram[2785]=1;ram[2805]=2;ram[2806]=kind==2;ram[13722]=0;
      ram[3000]=1;ram[3001]=0;ram[3034]=14;ram[3035]=17;ram[24709]=16'h8004;
      ram[155]=kind==1?14:13;ram[2801]=1;ram[2802]=2;ram[2804]=1;
      ram[3590]=kind==2?2:1;ram[3591]=0;ram[3592]=0;ram[3593]=0;ram[3594]=14;ram[3595]=17;
      ram[25712]=1;ram[25713]=(mode==2||mode==18)?1:4;ram[25722]=timer_pc;
      if(mode==1)ram[9905]=1; // editor context
      if(mode==5)ram[3598]=1; // stale gate
      if(mode>=6)begin
        ram[9905]=2;ram[3603]=2;
        if(mode==7)ram[3603]=0; // different receipt identity
        if(mode==8)ram[9909]=1; // unexpected syntax
        if(mode==9)ram[14460]=1; // pending font menu
        if(mode==11)ram[3001]=1; // font bank changed
        if(mode==15)ram[9905]=0; // old Writer receipt, generic now
        if(mode==17)ram[3603]=0; // ARM writes it from actual mode
        if(mode==19)ram[3035]=18; // font metrics changed
        if(mode==20)ram[9905]=1; // old Writer receipt, editor now
      end
      irq_start=irq_count;irq_goal=irq_count+irq_per_case;irq_phase=sel==3?1:0;
      cpu.reg_pc=kind==0?arm_pc:kind==1?begin_pc:try_pc;cpu.reg_d=0;cpu.reg_a=0;cpu.execute_phase=0;
      ret_pc=kind==0?arm_return:kind==1?begin_return:try_return;
      running=1;steps=0;
      while(pc!==ret_pc&&pc!==trap_pc&&pc!==fail_pc&&!fault&&steps<2000000)begin pulse;steps=steps+1;end
      running=0;
      ck(steps<2000000&&!load_fault&&!sel_fault&&!irq_fault,"bounded gate");
      if(mode==4)ck(fault&&reads==1&&ram[3589]==0&&ram[3590]==0,"adapter fail-stop");
      else if(mode==5)ck(pc==trap_pc&&ram[3590]==0&&sel_writes==0,"busy trap");
      else begin
        ck(pc==ret_pc&&!fault&&selected==sel&&window.bank_index==14'h567&&window.write_protect,"exact restored selectors");
        ck(ram[3597]==0&&ram[3598]==0&&ram[3599]==0,"gate retired");
        if(kind==2)ck(ram[3589]==expect_status,"exact decision");
        ck(ram[3590]==expect_state&&reads==n_trace,"receipt and read trace");
        ck(irq_count==irq_start+irq_per_case&&irq_count==irq_returns,"timer precise return");
        ck((mode==2||mode==18)?sel_writes==0:sel_writes==2,"checked selector count");
        if(mode==17)ck(ram[3603]==2,"ARM binds actual Writer identity");
      end
      // Reset bank adapter/window after bus fault, never resume faulted gate.
      if(mode>=6)$display("WRITER_GATE %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",i,kind,sel,mode,steps,case_retires,case_stall,case_ri,case_wi,reads,sel_writes,irq_count-irq_start,ram[3589]);
      if(mode==4)begin cpu_rst=1;pulse;cpu_rst=0;end
    end
    $display("PASS GFX1c actual overlay CPU/bank: %0d cases, %0d checks, %0d retires, %0d protected reads, %0d IRQs, %0d clocks",n,checks,retired,total_reads,irq_returns,clocks);
    $finish;
  end
endmodule
