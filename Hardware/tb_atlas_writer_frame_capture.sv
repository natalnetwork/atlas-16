// Isolated read-only Writer frame extraction on actual synchronous CPU,
// bank bridge/window and delayed synthetic memory. No physical allocation.
`timescale 1ns/1ps
module tb_atlas_writer_frame_capture #(parameter ROM_WORDS=512,CASES=1);
 logic clk=0,rst=1,plus=1;
 wire [14:0] pc;
 wire [15:0] addr,alu,bank_data,inst;
 wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
 wire qv,qr,qw,sv,sr,se,mv,mw,rr;
 wire [15:0] qa,qd,sd,md;
 wire [25:0] ma;
 logic response=0,waiting=0,rsp_error=0;
 logic [15:0] rsp_data=0,rom[0:ROM_WORDS-1],ram[0:32767],ext[0:4095];
 logic [15:0] vectors[0:CASES*485-1];
 assign inst=rom[pc];
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(0)) cpu(.clk(clk),.rst(rst),.hold(hold),
  .instruction(inst),.mem_in(owned?bank_data:ram[addr]),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),
  .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
  .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'b0),.irq_accept(),.irq_return_request(1'b0),.irq_return_commit(),.irq_context_valid());
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(rst),.hack_plus(plus),.instruction_valid(valid),
  .mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),
  .bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
  .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 integer cycles=0;
 wire mem_ready=!waiting&&!response&&cycles%4!=1;
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(plus),.cpu_req_valid(qv),.cpu_req_ready(qr),
  .cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
  .mem_req_valid(mv),.mem_req_ready(mem_ready),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
  .mem_rsp_valid(response),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(rsp_error));

 integer checks=0,c,target,initial_sel,fixture_fault,expected_reads,expected_selects,reads,selectors,retired,clocks,delay_count,steps,max_clocks=0,max_retired=0;
 logic running=0;
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d reads=%0d status=%h",msg,c,pc,reads,ram[12416]);
 endtask
 function logic local_allowed(input [15:0] a);
   local_allowed=(a>=12412&&a<=12495)||a==20||a==155||a==2785||a==2805||a==2806||a==3610||a==3611||a==9905||a==14109||a==13722||a==13746||a==13744||a==13747||a==24709||a==16'h6470||a==16'h620a||a==16'h6007||a==16'h6474||a==16'h6471||a==16'h647a;
 endfunction
 always @(posedge clk)begin
   if(rst)begin waiting<=0;response<=0;rsp_error<=0;cycles<=0;end
   else if(running)begin
     cycles<=cycles+1;clocks++;
     if(hold)ck(!retire&&!legacy_we,"held CPU no side effect");
     if(retire)begin retired++;if(ri&&!owned)ck(local_allowed(addr),"bounded local read");end
     if(qv&&qr&&qa==16'h6430&&qw)begin
       ck(selectors<expected_selects,"no unexpected selector write");
       if(selectors==0)ck(qd==16'(16'h40d2+target),"select active frame with write protection");
       else ck(qd==16'(initial_sel),"restore original selector");
       selectors++;
     end
     if(legacy_we&&!owned)begin ck(addr>=12416&&addr<=12495,"only private output/scratch written");ram[addr]<=alu;end
     if(response&&rr)response<=0;
     if(waiting)begin if(delay_count==0)begin waiting<=0;response<=1;end else delay_count<=delay_count-1;end
     if(mv&&mem_ready)begin
       ck(!mw&&ma[25:12]==14'(210+target)&&ma[11:0]<400,"read-only bounded active frame");
       ck(reads<expected_reads,"no unexpected backend read");
       rsp_error<=(fixture_fault==1&&reads==0)||(fixture_fault==2&&reads==154);
       rsp_data<=ext[ma[11:0]];reads++;
       waiting<=1;delay_count<=cycles%5;
     end
   end
 end
 initial begin
   $readmemh("extract.hex",rom);$readmemh("cases.hex",vectors);
   for(c=0;c<CASES;c++)begin
     rst=1;tick;rst=0;
     target=int'(vectors[c*485+400]);initial_sel=int'(vectors[c*485+423]);expected_reads=int'(vectors[c*485+424]);expected_selects=int'(vectors[c*485+425]);fixture_fault=int'(vectors[c*485+426]);
     for(integer j=0;j<400;j++)ext[j]=vectors[c*485+j];
     ram[12412]=16'd2;for(integer j=0;j<3;j++)ram[12413+j]=vectors[c*485+400+j];
     for(integer j=12416;j<=12495;j++)ram[j]=16'hbeef;
     ram[20]=vectors[c*485+403];ram[155]=vectors[c*485+404];ram[2785]=vectors[c*485+405];ram[2805]=vectors[c*485+406];ram[2806]=vectors[c*485+407];ram[3610]=vectors[c*485+408];ram[3611]=vectors[c*485+409];ram[9905]=vectors[c*485+410];ram[14109]=vectors[c*485+411];ram[13722]=vectors[c*485+412];ram[13746]=vectors[c*485+413];ram[13744]=vectors[c*485+414];ram[13747]=vectors[c*485+415];ram[24709]=vectors[c*485+416];ram[16'h6470]=vectors[c*485+417];ram[16'h620a]=vectors[c*485+418];ram[16'h6007]=vectors[c*485+419];ram[16'h6474]=vectors[c*485+420];ram[16'h6471]=vectors[c*485+421];ram[16'h647a]=vectors[c*485+422];
     window.bank_index=14'(initial_sel);window.write_protect=(initial_sel&16384)!=0;
     reads=0;selectors=0;retired=0;clocks=0;running=1;steps=0;
     while(pc!=15'd2&&!fault&&steps<30000)begin tick;steps++;end
     running=0;
     if(fixture_fault!=0)begin
       ck(fault&&pc!=15'd2&&ram[12416]!==0,"actual backend fault must fail-stop");
       ck(reads==expected_reads&&selectors==1,"no extra read or false restoration");
       ck(window.bank_index==14'(210+target)&&window.write_protect,"protected selected bank retained after bus fault");
     end else begin
       ck(!fault&&pc==15'd2&&!waiting&&!response,"bounded drained return");
       ck(reads==expected_reads&&selectors==expected_selects,"expected counts");
       ck(window.bank_index==14'(initial_sel)&&window.write_protect==((initial_sel&16384)!=0),"selector restored");
       ck(ram[12412]==16'd2,"return pointer preserved");
       for(integer j=0;j<3;j++)ck(ram[12413+j]===vectors[c*485+400+j],"input preserved");
       for(integer j=0;j<58;j++)ck(ram[12416+j]===vectors[c*485+427+j],"exact status length and text output");
       for(integer j=12474;j<=12495;j++)ck(ram[j]===0,"scratch cleared");
     end
     for(integer j=0;j<400;j++)ck(ext[j]===vectors[c*485+j],"no source mutation");
     if(clocks>max_clocks)max_clocks=clocks;if(retired>max_retired)max_retired=retired;
   end
   $display("PASS actual synchronous frame extractor %0d cases, %0d checks, max %0d clocks / %0d retires",CASES,checks,max_clocks,max_retired);$finish;
 end
 initial begin #200000000;$fatal(1,"frame extractor timeout");end
endmodule
