// Actual synchronous CPU/bank guard transition matrix. MMIO and DDR
// contents are fixture inputs; no physical display or scheduler claim.
`timescale 1ns/1ps
module tb_atx3_reuse_guard;
  logic clk=0,rst=1,cpu_rst=1;
  logic [14:0] pc;
  logic [15:0] inst,addr,alu,bank_data;
  logic hold,owned,fault,valid,ri,wi,retire,legacy_we;
  logic qv,qr,qw,sv,sr,se;
  logic [15:0] qa,qd,sd;
  logic mv,mr,mw,rv,rr,re;
  logic [25:0] ma,saved_addr;
  logic [15:0] md,rd;
  logic pending=0,saved_error;
  integer delay_count=0,clock_count=0,read_count=0,total_reads=0,retired=0;
  integer n_cases,f,i,j,kind,inject,mutate,n_trace,n_inputs,ret,arm_entry,begin_entry,try_entry,init,cycles,total_cycles,phase,field;
  reg [15:0] wordval,expected[0:6];
  reg allowed[0:32767];
  reg [15:0] localram[0:32767],external[0:8191];
  reg [25:0] trace[0:8000];
  reg [1023:0] romfile,fixture;
  wire [15:0] local_data=localram[addr];
  hack_rom rom(.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
  hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(rst|cpu_rst),
    .hold(hold),.instruction(inst),.mem_in(owned?bank_data:local_data),
    .mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),.instruction_valid(valid),
    .mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc));
  atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),
    .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),
    .mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),
    .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
    .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
  atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),
    .cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),
    .cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
    .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
    .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
  assign mr=!pending&&!rv&&clock_count%3!=0;
  task pulse; begin #1;clk=1;#1;clk=0;#1;end endtask
  task run;
    begin
      cpu_rst=1;pulse;cpu_rst=0;cycles=0;
      while(pc!==ret&&!fault&&cycles<2000000)begin pulse;cycles=cycles+1;end
      total_cycles=total_cycles+cycles;
    end
  endtask
  always @(posedge clk) begin
    clock_count<=clock_count+1;
    if(rst)begin pending<=0;rv<=0;rd<=0;re<=0;end
    else begin
      if(qv&&qr&&qw&&qa[15:12]==4'h7)$fatal(1,"attempted bank data write");
      if(mv&&mr)begin
        if(phase!=1||mw||!window.write_protect||ma[25:12]<210||ma[25:12]>211||
           ma[11:0]>=3764||read_count>=n_trace||ma!==trace[read_count])
          $fatal(1,"read trace violation case=%d index=%d addr=%h want=%h",i,read_count,ma,trace[read_count]);
        saved_addr<=ma;pending<=1;delay_count<=2+(clock_count%3);
        saved_error<=inject!=0&&read_count+1==inject;
        read_count=read_count+1;total_reads=total_reads+1;
        if(mutate&&read_count==1)localram[24583]<=16'h0002;
      end
      if(pending)begin
        if(delay_count>0)delay_count<=delay_count-1;
        else begin
          pending<=0;rv<=1;re<=saved_error;
          rd<=external[(saved_addr[25:12]-210)*4096+saved_addr[11:0]];
        end
      end
      if(rv&&rr)rv<=0;
    end
    if(!rst&&!cpu_rst)begin
      if(retire)retired<=retired+1;
      if(hold&&(retire||legacy_we))$fatal(1,"retire during hold");
      if(retire&&ri&&!owned&&!(addr==143||(phase==1&&(allowed[addr]||(addr>=3500&&addr<=3516)))))
        $fatal(1,"local read escape %h",addr);
      if(legacy_we&&!owned)begin
        if(phase!=1||addr<3500||addr>3516)$fatal(1,"local write escape %h",addr);
        localram[addr]<=alu;
      end
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
       !$value$plusargs("return_pc=%d",ret)||!$value$plusargs("arm_pc=%d",arm_entry)||
       !$value$plusargs("begin_pc=%d",begin_entry)||!$value$plusargs("try_pc=%d",try_entry)||
       !$value$plusargs("init_pc=%d",init))$fatal(1,"missing fixture");
    $readmemh(romfile,rom.rom_mem);
    f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",n_cases)!=1)$fatal(1,"bad fixture");
    total_cycles=0;
    for(i=0;i<n_cases;i=i+1)begin
      rst=1;cpu_rst=1;pulse;rst=0;phase=0;read_count=0;
      for(j=0;j<32768;j=j+1)begin localram[j]=16'hdead;allowed[j]=0;end
      if($fscanf(f,"%d %d %d %d %d",kind,inject,mutate,n_trace,n_inputs)!=5||n_trace<0||n_trace>8001||kind<0||kind>2||n_inputs!=28)
        $fatal(1,"bad case");
      for(j=0;j<n_inputs;j=j+1)begin
        if($fscanf(f,"%h %h",field,wordval)!=2||field<0||field>=32768)$fatal(1,"bad input");
        localram[field]=wordval;allowed[field]=1;
      end
      for(j=0;j<7;j=j+1)if($fscanf(f,"%h",expected[j])!=1)$fatal(1,"bad expected");
      for(j=0;j<8192;j=j+1)if($fscanf(f,"%h",external[j])!=1)$fatal(1,"bad data");
      for(j=0;j<n_trace;j=j+1)if($fscanf(f,"%h",trace[j])!=1)$fatal(1,"bad trace");
      localram[143]=init;run;
      if(fault||pc!==ret||window.bank_index!=14'h567||!window.write_protect)
        $fatal(1,"selector init");
      phase=1;localram[143]=kind==0?arm_entry:kind==1?begin_entry:try_entry;localram[3508]=ret;run;
      if(inject)begin
        if(!fault||pc===ret||read_count!=inject||localram[3509]!==0||localram[3510]!==0)
          $fatal(1,"expected bus fail-stop case %d",i);
      end else begin
        if(fault||pc!==ret||read_count!=n_trace||window.bank_index!=14'h567||!window.write_protect)
          $fatal(1,"result/restore mismatch case %d: reads=%d exp=%d",i,read_count,n_trace);
        for(j=0;j<7;j=j+1)if(localram[3509+j]!==expected[j])
          $fatal(1,"state mismatch case %d kind=%d at %d actual=%h expected=%h",i,kind,3509+j,localram[3509+j],expected[j]);
      end
    end
    $display("PASS actual CPU/bank reuse guard %d cases, %d retires, %d protected reads, %d clocks",n_cases,retired,total_reads,total_cycles);
    $finish;
  end
endmodule
