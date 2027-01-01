// Isolated actual synchronous Hack CPU + bank bridge + real bank window.
// A delayed single-open-word backend checks address and data, no FPGA fit.
`timescale 1ns/1ps
module tb_atlas_writer_dirty_word #(parameter PACKET=0);
 logic clk=0,rst=1,plus=1;
 wire [14:0] pc;
 wire [15:0] addr,alu,bank_data,inst;
 wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
 wire qv,qr,qw,sv,sr,se,mv,mw,rr;
 wire [15:0] qa,qd,sd,md;
 wire [25:0] ma;
 logic response=0,waiting=0;
 logic [15:0] rsp_data=0,rom[0:32767],ram[0:32767];
 assign inst=rom[pc];
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(0)) cpu(.clk(clk),.rst(rst),.hold(hold),
  .instruction(inst),.mem_in(owned?bank_data:ram[addr]),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),
  .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
  .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'b0),.irq_accept(),.irq_return_request(1'b0),.irq_return_commit(),.irq_context_valid());
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(rst),.hack_plus(plus),.instruction_valid(valid),
  .mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),
  .bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
  .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 integer clocks=0,cycles=0;
 wire mem_ready=!waiting&&!response&&cycles%4!=1;
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(plus),.cpu_req_valid(qv),.cpu_req_ready(qr),
  .cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
  .mem_req_valid(mv),.mem_req_ready(mem_ready),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
  .mem_rsp_valid(response),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(1'b0));
 integer checks=0,case_no=0,count,fi,delay_count,reads,writes,stalls,retired,selectors;
 integer t,f,b,o,m,v,guard,cap,busy,status,original,expected,expected_addr,expected_reads,quarantine,token,mode,vs,irq;
 integer stop_pc,steps,sel;
 integer pkt_low,pkt_flags,prior_valid,prior_low,prior_hi,pkt_status;
 string romfile,fixture;
 logic [15:0] value;
 logic running=0;
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d",msg,case_no,pc);
 endtask
 always @(posedge clk)begin
   if(rst)begin waiting<=0;response<=0;cycles<=0;end
   else if(running)begin
     cycles<=cycles+1;clocks++;
     if(hold)begin stalls++;ck(!retire&&!legacy_we,"held CPU no retire");end
     if(retire)retired++;
     if(qv&&qr&&qa==16'h6430&&qw)selectors++;
     if(legacy_we&&!owned)begin
       ck((addr>=12008&&addr<=12015)||(PACKET!=0&&((addr>=12002&&addr<=12005)||addr==12020||(addr>=12027&&addr<=12036))),"private scratch only");
       ram[addr]<=alu;
     end
     if(response&&rr)response<=0;
     if(waiting)begin
       if(delay_count==0)begin waiting<=0;response<=1;end
       else delay_count<=delay_count-1;
     end
     if(mv&&mem_ready)begin
       ck(status==0&&ma==26'(expected_addr),"only exact selected back word");
       if(mw)begin
         ck(md==16'(expected),"exact packed word, neighbor preserved");
         writes++;value<=md;rsp_data<=0;
       end else begin reads++;rsp_data<=value;end
       waiting<=1;delay_count<=cycles%5;
     end
   end
 end
 initial begin
   if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("stop=%d",stop_pc))$fatal(1,"args");
   $readmemh(romfile,rom);fi=$fopen(fixture,"r");
   if(!fi||$fscanf(fi,"%d",count)!=1)$fatal(1,"bad fixture");
   for(case_no=0;case_no<count;case_no++)begin
     rst=1;tick;rst=0;
     if($fscanf(fi,"%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d",
        t,f,b,o,m,v,guard,cap,busy,quarantine,token,mode,vs,irq,status,original,expected,expected_addr,expected_reads,sel)!=20)$fatal(1,"bad case");
     if(PACKET!=0&&$fscanf(fi,"%d %d %d %d %d %d",pkt_low,pkt_flags,prior_valid,prior_low,prior_hi,pkt_status)!=6)$fatal(1,"bad packet");
     plus=cap!=0;ram[24709]=16'(mode);ram[16'h620a]=16'(busy);ram[16'h6007]=16'(vs);ram[16'h6470]=16'(irq);
     ram[12000]=16'(t);ram[12001]=16'(f);ram[12002]=16'(b);ram[12003]=16'(o);ram[12004]=16'(m);ram[12005]=16'(v);
     ram[12006]=16'(guard);ram[12007]=16'(stop_pc);
     if(PACKET!=0)begin
       for(integer j=12002;j<=12005;j++)ram[j]=16'hbeef;
       for(integer j=12020;j<=12036;j++)ram[j]=16'hf00d;
       ram[12021]=16'(pkt_low);ram[12022]=16'(pkt_flags);ram[12023]=16'(v);
       ram[12024]=16'(prior_valid);ram[12025]=16'(prior_low);ram[12026]=16'(prior_hi);
     end
     ram[13747]=16'(quarantine);ram[13744]=16'(token);
     for(integer j=12008;j<=12015;j++)ram[j]=16'hf00d;
     window.bank_index=14'(sel);window.write_protect=1;
     value=16'(original);reads=0;writes=0;stalls=0;retired=0;selectors=0;clocks=0;running=1;steps=0;
     while(pc!=15'(stop_pc)&&!fault&&steps<2000)begin tick;steps++;end
     running=0;
     ck(!fault&&pc==15'(stop_pc)&&!waiting&&!response,"bounded drained return");
     ck(ram[12008]==16'(status),"status");
     ck(reads==expected_reads&&writes==(status==0?1:0)&&value==16'(expected),"exact backend result");
     ck(window.bank_index==14'(sel)&&window.write_protect,"selector restored");
     ck(selectors==(status==0?2:0),"selector writes");
     ck(ram[12000]==16'(t)&&ram[12001]==16'(f)&&ram[12006]==16'(guard),"caller target/lease immutable");
     if(PACKET==0||pkt_status==0)ck(ram[12002]==16'(b)&&ram[12003]==16'(o)&&ram[12004]==16'(m)&&ram[12005]==16'(v),"exact decoded/ordinary inputs");
     else begin
       ck(ram[12002]==16'hbeef&&ram[12003]==16'hbeef&&ram[12004]==16'hbeef&&ram[12005]==16'hbeef,"denied packet never reaches word helper");
       ck(ram[12028]===0&&ram[12029]===0&&ram[12030]===0&&ram[12031]===0,"denied decoded outputs cleared");
     end
     if(PACKET!=0)begin
       ck(ram[12027]==16'(pkt_status),"packet status");
       ck(ram[12021]==16'(pkt_low)&&ram[12022]==16'(pkt_flags)&&ram[12023]==16'(v)&&ram[12024]==16'(prior_valid)&&ram[12025]==16'(prior_low)&&ram[12026]==16'(prior_hi),"packet input immutable");
       ck(ram[12034]===0&&ram[12035]===0&&ram[12036]===0,"decoder scratch cleared");
     end
     $display("WORD %0d %0d %0d %0d %0d %0d %0d",case_no,clocks,retired,stalls,reads,writes,selectors);
   end
   $display("PASS native masked-word helper cases=%0d checks=%0d",count,checks);$finish;
 end
endmodule
