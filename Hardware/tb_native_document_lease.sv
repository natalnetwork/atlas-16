`timescale 1ns/1ps
// Actual synchronous CPU, overlay instruction selection fixture, real
// CPU bank bridge/window and delayed read-only state bank backend.
// Local RAM/state at entry is exported from actual linked instruction
// model launch/key execution; boot trampoline and HPS ACK are fixtures.
module tb_native_document_lease;
 logic clk=0,rst=1;
 logic [2:0] sel;
 wire [14:0] pc;
 wire [15:0] addr,dout,bank_data;
 wire we,retire,ri,wi,valid,hold,owned,fault;
 logic [15:0] rom[0:90111],ram[0:16383],state[0:8191];
 logic [15:0] insn;
 always_ff @(posedge clk)insn<=rom[pc+(pc>=24576?8192*int'(sel):0)];
 wire [15:0] local_data=addr<16384?ram[addr]:addr==25760?{13'd0,sel}:addr==25712?16'd1:addr==25713?16'd4:addr==25716?16'd0:addr==25722?16'(timer_pc):16'hxxxx;
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(hold),.instruction(insn),.mem_in(owned?bank_data:local_data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.mem_write_intent(wi),.instruction_valid(valid),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 wire qv,qr,qw,sv,sr,se;wire [15:0] qa,qd,sd;
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(1'b0),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(dout),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 wire mv,mr,mw,rv,rr,re;wire [25:0] ma;wire [15:0] md,rd;
 logic pending=0;logic [25:0] pa;logic response=0;logic [15:0] data;int delay_count=0;
 assign mr=!pending&&!response;assign rv=response;assign rd=data;assign re=0;
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
 reg [1023:0] romfile,fixture;int f,cases,i,j,kind,initial_sel,active_bank,expected_v,expected_len,timer_pc,entry_pc,wait_pc,verify_pc,done_pc,stop_pc,cycles,total=0,retired=0,external_reads=0,word_checks=0;
 logic [15:0] expected[0:511];logic [15:0] w;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task run_to(input int target,input int page);begin
   cycles=0;while(!(pc==target&&(page<0||sel==page))&&cycles<500000&&!fault)begin tick;cycles++;end
   if(pc!=target||(page>=0&&sel!=page)||fault)$fatal(1,"native lease timeout case %d target %d pc %d page %d fault %b",i,target,pc,sel,fault);
   total+=cycles;
 end endtask
 always @(posedge clk)begin
   if(rst)begin pending<=0;response<=0;end
   else begin
     if(mv&&mr)begin
       if(mw||ma[25:12]!=208+active_bank||!window.write_protect||ma[11:0]>=1088)$fatal(1,"native lease bank access %h",ma);
       pa<=ma;pending<=1;delay_count<=3;external_reads++;
     end
     if(pending)begin
       if(delay_count>0)delay_count<=delay_count-1;
       else begin data<=state[(pa[25:12]-208)*4096+pa[11:0]];pending<=0;response<=1;end
     end
     if(response&&rr)response<=0;
     if(retire)retired++;
     if(we&&!owned)begin
       if(addr==25760)begin if(dout>7)$fatal(1,"selector range");sel<=dout[2:0];end
       else begin
         if(!((addr>=3523&&addr<=3526)||(addr>=3732&&addr<=3772)||(addr>=5500&&addr<=6011)||addr==9998))$fatal(1,"unexpected native lease write %d pc=%d",addr,pc);
         ram[addr]<=dout;
       end
     end
   end
 end
 initial begin
   if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("wait_pc=%d",wait_pc)||!$value$plusargs("verify_pc=%d",verify_pc)||!$value$plusargs("done=%d",done_pc)||!$value$plusargs("stop=%d",stop_pc)||!$value$plusargs("timer=%d",timer_pc))$fatal;
   $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",cases)!=1)$fatal;
   // Fixture bootstrap sets original data selector using real CPU/MMIO;
   // jump into the exact linked native cold gate. It changes no gate code.
   rom[0]=16'd17767;rom[1]=16'hec10;rom[2]=16'd25648;rom[3]=16'he308;rom[4]=16'(entry_pc);rom[5]=16'hea87;
   for(i=0;i<cases;i++)begin
     if($fscanf(f,"%d %d %d %d %d",kind,initial_sel,active_bank,expected_v,expected_len)!=5)$fatal;
     for(j=0;j<16384;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;ram[j]=w;end
     for(j=0;j<8192;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;state[j]=w;end
     for(j=0;j<512;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;expected[j]=w;end
     sel=initial_sel;rst=1;tick;rst=0;
     run_to(wait_pc,5);
     if(ram[3738]!=1||ram[3732]!=1||ram[3739]!=expected_len||{ram[3734],ram[3733]}!=expected_v||ram[3744]!=active_bank||window.bank_index!=14'h567||!window.write_protect||ram[3526]!=10)$fatal(1,"native lease ready metadata");
     for(j=0;j<512;j++)begin if(ram[5500+j]!==expected[j])$fatal(1,"packed mismatch case=%d word=%d",i,j);word_checks++;end
     // While HPS is not ready the scheduler must remain cold; queued key
     // input is harmless. No snapshot read/write of guest memory occurs.
     ram[24]=ram[24]+1;ram[25]=90;for(j=0;j<200;j++)begin tick;if(sel!=5||ram[3738]!=1)$fatal(1,"lease escaped before ack");end
     if(kind==2)begin ram[3771]=16'hffff;ram[3772]=255;end
     else begin ram[3768]=ram[3733];ram[3769]=ram[3734];ram[3770]=ram[3610];if(kind==1)ram[3768]=ram[3768]^1;ram[3767]=1;end
     if(kind==3)begin run_to(verify_pc,5);ram[5500]=1;end
     run_to(kind==0?done_pc:stop_pc,-1);
     if(ram[3738]!=0)$fatal(1,"snapshot ready leaked on return");
     if(kind!=3)for(j=5500;j<6012;j++)begin if(ram[j]!==0)$fatal(1,"not scrubbed case=%d word=%d",i,j);word_checks++;end
     if(kind==0)begin
       if(sel!=initial_sel||dut.reg_d!=1||ram[3526]!=0||ram[3732]!=0)$fatal(1,"verified release return");
     end else if(ram[3526]!=10)$fatal(1,"fault resumed scheduler");
   end
   $fclose(f);$display("PASS linked native lease actual CPU/bank RTL %d cases, %d clocks, %d retires, %d external reads, %d word checks",cases,total,retired,external_reads,word_checks);$finish;
 end
endmodule
