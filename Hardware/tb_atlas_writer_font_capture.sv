// Isolated exact font snapshot on actual synchronous CPU/bank RTL.
// Font/source and proposed scratch backed by synthetic arrays only.
`timescale 1ns/1ps
module tb_atlas_writer_font_capture #(parameter ROM_WORDS=512,CASES=1);
 localparam N=2003,V=4033;
 logic clk=0,rst=1,plus=1;
 wire [14:0] pc;
 wire [15:0] addr,alu,bank_data,inst;
 wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
 wire qv,qr,qw,sv,sr,se,mv,mw,rr;
 wire [15:0] qa,qd,sd,md;
 wire [25:0] ma;
 logic response=0,waiting=0,rsp_error=0;
 logic [15:0] rsp_data=0,rom[0:ROM_WORDS-1],ram[0:32767],font[0:N-1],ext[0:4095];
 logic [15:0] vectors[0:CASES*V-1];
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
 integer checks=0,c,slot,initial_sel,fixture_fault,expected_status,expected_writes,expected_reads,expected_src,expected_selects,compare_only;
 integer writes,reads,src_reads,selectors,retired,clocks,delay_count,steps,max_clocks=0,max_retired=0;
 logic running=0,changed=0;
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d writes=%0d reads=%0d src=%0d status=%h",msg,c,pc,writes,reads,src_reads,ram[12144]);
 endtask
 function logic local_allowed(input [15:0] a);
   local_allowed=(a>=12139&&a<=12192)||a==3000||a==3001||a==3034||a==3035||a==3610||a==9905||a==14109||a==2785||a==2805||a==24709||a==16'h6470||a==16'h620a||a==16'h6007||a==13747||a==13744||a==13746;
 endfunction
 always @(posedge clk)begin
   if(rst)begin waiting<=0;response<=0;rsp_error<=0;cycles<=0;end
   else if(running)begin
     cycles<=cycles+1;clocks++;
     if(hold)ck(!retire&&!legacy_we,"held CPU no side effect");
     if(retire)begin retired++;if(ri&&!owned)ck(local_allowed(addr),"bounded local read");end
     if(qv&&qr&&qa==16'h6430&&qw)begin
       ck(selectors<expected_selects,"no unexpected selector write");
       ck(qd==16'(initial_sel)||qd==16'h00de||qd==16'h40de||qd==16'(16597+slot),"selector restricted to source, target or restore");selectors++;
     end
     if(legacy_we&&!owned)begin ck(addr>=12144&&addr<=12192,"only private capture outputs written");ram[addr]<=alu;end
     if(response&&rr)response<=0;
     if(waiting)begin if(delay_count==0)begin waiting<=0;response<=1;end else delay_count<=delay_count-1;end
     if(mv&&mem_ready)begin
       if(ma[25:12]==14'(213+slot))begin
         ck(!mw&&window.write_protect&&src_reads<expected_src,"source always read-only");
         ck(ma[11:0]==12'(src_reads<8?src_reads:(src_reads-8)%N),"source index order");
         if(fixture_fault==2&&writes==N&&reads>=N&&!changed)begin font[1000]<=font[1000]^16'd1;changed<=1;end
         rsp_error<=fixture_fault==4&&src_reads==0;rsp_data<=font[ma[11:0]];src_reads++;
       end else begin
         ck(ma[25:12]==14'd222,"only candidate target in synthetic memory");
         if(mw)begin
           ck(!window.write_protect&&writes<expected_writes&&writes<N&&ma[11:0]==12'(200+writes),"exact font snapshot offset");
           ck(md==vectors[c*V+writes],"exact source word");rsp_error<=fixture_fault==5&&writes==0;if(fixture_fault!=5)ext[ma[11:0]]<=md;writes++;rsp_data<=0;
         end else begin
           ck(window.write_protect&&reads<expected_reads&&ma[11:0]==12'(200+reads%N),"exact protected snapshot readback");
           rsp_error<=0;rsp_data<=ext[ma[11:0]]^(fixture_fault==1&&reads==0?16'h1:16'h0);reads++;
         end
       end
       waiting<=1;delay_count<=cycles%5;
     end
   end
 end
 initial begin
   $readmemh("capture.hex",rom);$readmemh("cases.hex",vectors);
   for(c=0;c<CASES;c++)begin
     rst=1;tick;rst=0;
     slot=int'(vectors[c*V+2003]);initial_sel=int'(vectors[c*V+2022]);fixture_fault=int'(vectors[c*V+2023]);expected_status=int'(vectors[c*V+2024]);expected_src=int'(vectors[c*V+2025]);expected_writes=int'(vectors[c*V+2026]);expected_reads=int'(vectors[c*V+2027]);expected_selects=int'(vectors[c*V+2028]);compare_only=int'(vectors[c*V+2029]);
     for(integer j=0;j<N;j++)font[j]=vectors[c*V+j];for(integer j=0;j<4096;j++)ext[j]=16'hface;
     if(compare_only!=0)for(integer j=0;j<N;j++)ext[200+j]=vectors[c*V+2030+j];
     ram[12139]=16'(compare_only);ram[12140]=16'd6;for(integer j=0;j<3;j++)ram[12141+j]=vectors[c*V+2003+j];
     for(integer j=12144;j<=12192;j++)ram[j]=16'hbeef;
     ram[3000]=vectors[c*V+2006];ram[3001]=vectors[c*V+2007];ram[3034]=vectors[c*V+2008];ram[3035]=vectors[c*V+2009];ram[3610]=vectors[c*V+2010];ram[9905]=vectors[c*V+2011];ram[14109]=vectors[c*V+2012];ram[2785]=vectors[c*V+2013];ram[2805]=vectors[c*V+2014];ram[24709]=vectors[c*V+2015];ram[16'h6470]=vectors[c*V+2016];ram[16'h620a]=vectors[c*V+2017];ram[16'h6007]=vectors[c*V+2018];ram[13747]=vectors[c*V+2019];ram[13744]=vectors[c*V+2020];ram[13746]=vectors[c*V+2021];
     window.bank_index=14'(initial_sel);window.write_protect=(initial_sel&16384)!=0;
     writes=0;reads=0;src_reads=0;selectors=0;retired=0;clocks=0;changed=0;running=1;steps=0;
     while(pc!=15'd6&&!fault&&steps<500000)begin tick;steps++;end
     running=0;
     if(fixture_fault>=4)begin
       ck(fault&&pc!=15'd6&&ram[12144]!==0,"actual bus error fail-stop, no successful snapshot");
       ck(src_reads==expected_src&&writes==expected_writes&&reads==expected_reads&&selectors==expected_selects,"no replay after uncertain backend response");
       ck(window.bank_index==14'(fixture_fault==4?213+slot:222)&&window.write_protect==(fixture_fault==4),"no fictitious selector restoration after fault");
     end else begin
       ck(!fault&&pc==15'd6&&!waiting&&!response,"bounded drained return");
       ck(ram[12144]==16'(expected_status)&&src_reads==expected_src&&writes==expected_writes&&reads==expected_reads&&selectors==expected_selects,"expected terminal status/counts");
       ck(window.bank_index==14'(initial_sel)&&window.write_protect==((initial_sel&16384)!=0),"selector restored");
     end
     ck(ram[12140]==6&&ram[12139]==16'(compare_only),"return/entry selector immutable");for(integer j=0;j<3;j++)ck(ram[12141+j]==vectors[c*V+2003+j],"witness immutable");
     if(fixture_fault<4)for(integer j=12145;j<=12192;j++)ck(ram[j]==0,"scratch cleared");
     for(integer j=0;j<4096;j++)begin
       logic [15:0] expected;if(compare_only!=0&&j>=200&&j<200+N)expected=vectors[c*V+2030+j-200];else expected=(fixture_fault!=5&&j>=200&&j<200+expected_writes)?vectors[c*V+j-200]:16'hface;
       ck(ext[j]==expected,"exact font snapshot and unrelated words preserved");
     end
     for(integer j=0;j<N;j++)ck(font[j]==(vectors[c*V+j]^((fixture_fault==2&&j==1000)?16'd1:16'd0)),"source unchanged except independent injected fault");
     if(clocks>max_clocks)max_clocks=clocks;if(retired>max_retired)max_retired=retired;
     if(expected_status==0)$display("FONT compare=%0d slot=%0d modeled clocks=%0d retired=%0d selectors=%0d src_reads=%0d writes=%0d reads=%0d",compare_only,slot,clocks,retired,selectors,src_reads,writes,reads);
   end
   $display("PASS actual synchronous exact font snapshot %0d cases, %0d checks, max %0d modeled clocks/%0d retired",CASES,checks,max_clocks,max_retired);$finish;
 end
 initial begin #200000000;$fatal(1,"font snapshot timeout");end
endmodule
