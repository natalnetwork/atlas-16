// Isolated capture-only Writer receipt store on actual synchronous CPU,
// bank bridge/window and delayed synthetic memory. No physical allocation.
`timescale 1ns/1ps
module tb_atlas_writer_receipt_store #(parameter ROM_WORDS=512,CASES=1);
 logic clk=0,rst=1,plus=1;
 wire [14:0] pc;
 wire [15:0] addr,alu,bank_data,inst;
 wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
 wire qv,qr,qw,sv,sr,se,mv,mw,rr;
 wire [15:0] qa,qd,sd,md;
 wire [25:0] ma;
 logic response=0,waiting=0,rsp_error=0;
 logic [15:0] rsp_data=0,rom[0:ROM_WORDS-1],ram[0:32767],ext[0:4095];
 logic [15:0] vectors[0:CASES*90-1];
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
 integer checks=0,c,target,initial_sel,fixture_fault,expected_status,expected_writes,expected_reads,expected_selects;
 integer writes,reads,selectors,retired,clocks,delay_count,steps,max_clocks=0,max_retired=0;
 logic running=0;
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d writes=%0d reads=%0d status=%h",msg,c,pc,writes,reads,ram[12112]);
 endtask
 function integer slot(input integer i);
   if(i<8)slot=target*8+i;else slot=32+target*56+(i-8);
 endfunction
 function logic local_allowed(input [15:0] a);
   local_allowed=(a>=12040&&a<=12125)||a==13722||a==13746||a==13747||a==13744||a==3610||a==9905||a==14109||a==2785||a==2805||a==24709||a==16'h6470||a==16'h620a||a==16'h6007;
 endfunction
 always @(posedge clk)begin
   if(rst)begin waiting<=0;response<=0;rsp_error<=0;cycles<=0;end
   else if(running)begin
     cycles<=cycles+1;clocks++;
     if(hold)ck(!retire&&!legacy_we,"held CPU no side effect");
     if(retire)begin retired++;if(ri&&!owned)ck(local_allowed(addr),"bounded local read");end
     if(qv&&qr&&qa==16'h6430&&qw)begin
       ck(selectors<expected_selects,"no unexpected selector write");
       if(selectors==0)ck(qd==16'h00de,"select only proposed bank");
       else if(selectors==1)ck(qd==16'h40de,"protect proposed bank for verification");
       else ck(qd==16'(initial_sel),"restore original selector");
       selectors++;
     end
     if(legacy_we&&!owned)begin ck(addr>=12112&&addr<=12125,"only private capture outputs written");ram[addr]<=alu;end
     if(response&&rr)response<=0;
     if(waiting)begin if(delay_count==0)begin waiting<=0;response<=1;end else delay_count<=delay_count-1;end
     if(mv&&mem_ready)begin
       ck(ma[25:12]==14'd222,"only candidate bank in synthetic memory");
       if(mw)begin
         rsp_error<=fixture_fault==4&&writes==0;
         ck(writes<expected_writes&&writes<64&&ma[11:0]==12'(slot(writes)),"exact receipt target offset");
         ck(md==vectors[c*90+writes],"exact receipt word");if(fixture_fault!=4)ext[ma[11:0]]<=md;writes++;rsp_data<=0;
       end else begin
         rsp_error<=fixture_fault==5&&reads==0;
         ck(reads<expected_reads&&reads<64&&ma[11:0]==12'(slot(reads)),"exact readback offset");
         rsp_data<=ext[ma[11:0]]^(fixture_fault==1&&reads==0?16'h1:16'h0);reads++;
       end
       waiting<=1;delay_count<=cycles%5;
     end
   end
 end
 initial begin
   $readmemh("capture.hex",rom);$readmemh("cases.hex",vectors);
   for(c=0;c<CASES;c++)begin
     rst=1;tick;rst=0;
     target=int'(vectors[c*90+1]);initial_sel=int'(vectors[c*90+84]);fixture_fault=int'(vectors[c*90+85]);expected_status=int'(vectors[c*90+86]);expected_writes=int'(vectors[c*90+87]);expected_reads=int'(vectors[c*90+88]);expected_selects=int'(vectors[c*90+89]);
     for(integer j=0;j<4096;j++)ext[j]=16'hface;
     for(integer j=0;j<64;j++)ram[12040+j]=vectors[c*90+j];
     ram[12104]=16'd2;for(integer j=0;j<7;j++)ram[12105+j]=vectors[c*90+64+j];
     for(integer j=12112;j<=12125;j++)ram[j]=16'hbeef;
     ram[13722]=vectors[c*90+71];ram[13746]=vectors[c*90+72];ram[13747]=vectors[c*90+73];ram[13744]=vectors[c*90+74];ram[3610]=vectors[c*90+75];ram[9905]=vectors[c*90+76];ram[14109]=vectors[c*90+77];ram[2785]=vectors[c*90+78];ram[2805]=vectors[c*90+79];ram[24709]=vectors[c*90+80];ram[16'h6470]=vectors[c*90+81];ram[16'h620a]=vectors[c*90+82];ram[16'h6007]=vectors[c*90+83];
     window.bank_index=14'(initial_sel);window.write_protect=(initial_sel&16384)!=0;
     writes=0;reads=0;selectors=0;retired=0;clocks=0;running=1;steps=0;
     while(pc!=15'd2&&!fault&&steps<20000)begin tick;steps++;end
     running=0;
     if(fixture_fault>=4)begin
       ck(fault&&pc!=15'd2&&ram[12112]!==0,"actual bus error fail-stop, no successful receipt");
       ck(writes==expected_writes&&reads==expected_reads&&selectors==expected_selects,"no replay after uncertain backend response");
       ck(window.bank_index==14'd222&&window.write_protect==(fixture_fault==5),"no fictitious selector restoration after fault");
     end else begin
       ck(!fault&&pc==15'd2&&!waiting&&!response,"bounded drained return");
       ck(ram[12112]==16'(expected_status)&&writes==expected_writes&&reads==expected_reads&&selectors==expected_selects,"expected terminal status/counts");
       ck(window.bank_index==14'(initial_sel)&&window.write_protect==((initial_sel&16384)!=0),"selector restored");
     end
     for(integer j=0;j<64;j++)ck(ram[12040+j]==vectors[c*90+j],"original record immutable");
     ck(ram[12104]==2,"return pointer immutable");for(integer j=0;j<7;j++)ck(ram[12105+j]==vectors[c*90+64+j],"witness immutable");
     if(fixture_fault<4)for(integer j=12113;j<=12125;j++)ck(ram[j]==0,"scratch cleared");
     for(integer j=0;j<4096;j++)begin
       integer k;logic [15:0] expected;k=-1;
       if(j>=target*8&&j<target*8+8)k=j-target*8;
       else if(j>=32+target*56&&j<32+target*56+56)k=8+j-(32+target*56);
       expected=(expected_writes==64&&k>=0)?vectors[c*90+k]:16'hface;
       ck(ext[j]==expected,"other slot and global words preserved");
     end

     if(clocks>max_clocks)max_clocks=clocks;if(retired>max_retired)max_retired=retired;
   end
   $display("PASS actual synchronous capture-only receipt store %0d cases, %0d checks, max %0d modeled clocks/%0d retired",CASES,checks,max_clocks,max_retired);$finish;
 end
 initial begin #200000000;$fatal(1,"receipt test timeout");end
endmodule
