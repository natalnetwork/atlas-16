// AES1a synchronous CPU + actual protected bank window, deterministic delayed peer.
`timescale 1ns/1ps
module tb_atlas_modal_alert_install;
  logic clk=0,rst=1,cpu_rst=1;
  wire [14:0] pc;
  wire [15:0] inst,addr,data,bank_data;
  wire ri,wi,retire,we,valid,hold,owned,fault;
  wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;
  wire [15:0] qa,qd,sd,md;
  wire [25:0] ma;
  reg [15:0] ram[0:16383],ram_data=0,external[0:8191],expected_frame[0:363],request[0:88];
  integer offsets[0:164];
  reg pending=0,response=0,saved_error=0,resp_error=0;reg [15:0] saved_read=0,resp_data=0;
  integer delay_count=0,clocks=0,checks=0,retired=0,transfers=0,phase=0,count=0,trace_count=0;
  integer f,rows,row,j,k,active,gen,inject,variant,expect_status,entry,init_pc,install_pc,return_pc,cycles,total=0,total_writes=0,total_reads=0,ok_cases=0,failstop_cases=0,rejected_cases=0;
  reg [1023:0] fixture,romfile;
  hack_rom rom(.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
  hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(rst|cpu_rst),.hold(hold),.instruction(inst),.mem_in(owned?bank_data:ram_data),
    .mem_out(data),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
    .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
  atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(data),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
  atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(resp_data),.mem_rsp_error(re));
  assign mr=!pending&&!response&&clocks%3!=0;assign rv=response;assign re=resp_error;
  task ck(input logic good,input string msg);begin checks++;if(good!==1'b1)$fatal(1,"%s row=%0d phase=%0d pc=%0d index=%0d",msg,row,phase,pc,trace_count);end endtask
  task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
  task launch(input integer target);begin ram[31]=target;cpu_rst=1;tick;cpu_rst=0;cycles=0;while(pc!==return_pc&&!fault&&cycles<150000)begin tick;cycles++;end ck(cycles<150000,"bounded return or failstop");total+=cycles;end endtask
  function automatic [15:0] canary(input integer word);canary=16'hbeef^word;endfunction
  always @(posedge clk)begin
    clocks<=clocks+1;
    if(addr<16384)ram_data<=ram[addr];else ram_data<=16'hxxxx;
    if(rst)begin pending<=0;response<=0;resp_error<=0;end else begin
      if(mv&&mr)begin
        ck(phase==2&&!cpu_rst&&expect_status==1&&trace_count<2*count,"unexpected external transfer");
        ck(ma[25:12]==211-active&&ma[11:0]==offsets[trace_count%count],"exact inactive frame span");
        ck(mw==(trace_count<count)&&window.write_protect==!mw,"write then verified protected read");
        if(mw)begin ck(md===expected_frame[ma[11:0]],"exact staged write data");total_writes++;end else total_reads++;
        k=(ma[25:12]-210)*4096+ma[11:0];
        // Inject a failed transfer with no write committed, or commit a
        // write before reporting failure (ambiguous transport result).
        if(mw&&(inject!=trace_count+1||variant==5))external[k]<=md;
        saved_read<=mw?0:external[k];saved_error<=(inject==trace_count+1);
        pending<=1;delay_count<=2+clocks%3;trace_count++;transfers++;
      end
      if(pending)begin if(delay_count>0)delay_count<=delay_count-1;else begin pending<=0;response<=1;resp_data<=saved_read;resp_error<=saved_error;end end
      if(rv&&rr)response<=0;
    end
    if(!rst&&!cpu_rst)begin
      if(hold)ck(!retire&&!we,"no retire during wait");
      if(retire)begin
        retired++;
        if(ri&&!owned)ck(addr==31||(addr>=32&&addr<=152)||(addr>=512&&addr<=875)||addr==2806,"local read bound");
        if(we&&!owned)begin
          ck((addr>=121&&addr<=152)||(phase==1&&addr>=512&&addr<=875),"only native scratch/stage write");
          if(addr==141&&data==1)ck(phase==2&&!fault&&trace_count==2*count&&window.write_protect&&window.bank_index==14'h567,"receipt after all protected reads and restored selector");
          ram[addr]<=data;
        end
      end
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry)||!$value$plusargs("install_pc=%d",install_pc)||!$value$plusargs("return_pc=%d",return_pc)||!$value$plusargs("init_pc=%d",init_pc))$fatal(1,"args");
    $readmemh(romfile,rom.rom_mem);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",rows)!=1)$fatal(1,"fixture");
    for(row=0;row<rows;row++)begin
      rst=1;cpu_rst=1;tick;rst=0;phase=0;trace_count=0;
      for(j=0;j<16384;j++)ram[j]=16'hdead;
      for(j=0;j<8192;j++)external[j]=canary(j);
      if($fscanf(f,"%d %d %d %d %d",active,gen,inject,variant,expect_status)!=5)$fatal(1,"header");
      for(j=0;j<89;j++)begin if($fscanf(f,"%h",request[j])!=1)$fatal(1,"request");ram[32+j]=request[j];end
      for(j=0;j<364;j++)if($fscanf(f,"%h",expected_frame[j])!=1)$fatal(1,"frame");
      ram[122]=0;ram[123]=gen;ram[124]=0;ram[125]=0;ram[141]=0;ram[151]=0;ram[152]=0;ram[2806]=active;
      launch(init_pc);ck(!fault&&window.bank_index==14'h567&&window.write_protect,"selector init");
      phase=1;launch(entry);ck(!fault&&pc==return_pc&&ram[121]==1&&ram[122]==1&&ram[123]==gen+1,"actual native stage open");
      for(j=0;j<364;j++)ck(ram[512+j]===expected_frame[j],"stage exact independent oracle");
      count=0;for(j=0;j<4+8*expected_frame[0];j++)begin offsets[count]=j;count++;end
      for(j=0;j<expected_frame[1];j++)begin offsets[count]=260+j;count++;end
      ck(count<=163,"bounded used frame spans");
      ram[34]=gen+1;
      case(variant)
        1:ram[34]=gen;
        2:ram[2806]=2;
        3:ram[513]=16'hffff;
        4:ram[512]=16'hffff;
        default:;
      endcase
      phase=2;launch(install_pc);
      ck(ram[122]==1&&ram[123]==gen+1&&ram[124]==0&&ram[125]==request[1],"no modal lifecycle mutation by installer");
      if(inject!=0)begin ck(fault&&pc!=return_pc&&trace_count==inject&&ram[141]!=1&&ram[151]==0&&ram[152]==0,"failstop on delayed bank response with no receipt");failstop_cases++;end
      else begin
        ck(!fault&&pc==return_pc&&ram[141]==expect_status,"installer status");
        ck(window.bank_index==14'h567&&window.write_protect,"restored original selector");
        if(expect_status==1)begin
          ck(trace_count==2*count&&ram[151]==gen+1&&ram[152]==211-active,"exact verified receipt");ok_cases++;
          for(j=0;j<count;j++)ck(external[(1-active)*4096+offsets[j]]===expected_frame[offsets[j]],"exact final installed span");
        end else begin ck(trace_count==0&&ram[151]==0&&ram[152]==0,"invalid stage no transfer or receipt");rejected_cases++;end
      end
      // No other bank or words touched, including unused descriptor slots/tail.
      for(j=0;j<8192;j++)begin
        if(j/4096==active)ck(external[j]===canary(j),"active frame never touched");
        else begin
          logic touched;touched=0;
          for(integer o=0;o<count;o++)if(j%4096==offsets[o]&&o<trace_count&&!(inject==o+1&&variant!=5))touched=1;
          if(touched)ck(external[j]===expected_frame[j%4096],"bounded inactive write content");else ck(external[j]===canary(j),"unused or not reached word unchanged");
        end
      end
      ck(ram[2806]==(variant==2?2:active),"app selector never changed");
    end
    $display("PASS AES1a actual CPU and protected bank installer %0d rows (%0d good,%0d denied,%0d failstop), %0d checks, %0d retires, %0d clocks, %0d writes,%0d reads",rows,ok_cases,rejected_cases,failstop_cases,checks,retired,total,total_writes,total_reads);$finish;
  end
endmodule
