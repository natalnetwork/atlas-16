// GFX2b: actual CPU/bridge/window; each accepted word request checked
// against an independent ordered fixture. Backend has deterministic delays.
`timescale 1ns/1ps
module tb_atlas_writer_dirty_strip;
 logic clk=0,rst=1,plus=1;
 wire [14:0] pc;
 wire [15:0] addr,alu,bank_data,inst;
 wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
 wire qv,qr,qw,sv,sr,se,mv,mw,rr;
 wire [15:0] qa,qd,sd,md;
 wire [25:0] ma;
 logic response=0,waiting=0,rsp_error=0;
 logic [15:0] rsp_data=0,rom[0:32767],ram[0:32767];
 assign inst=rom[pc];
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(0)) cpu(.clk(clk),.rst(rst),.hold(hold),
  .instruction(inst),.mem_in(owned?bank_data:ram[addr[14:0]]),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),
  .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
  .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'b0),.irq_accept(),.irq_return_request(1'b0),.irq_return_commit(),.irq_context_valid());
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(rst),.hack_plus(plus),.instruction_valid(valid),
  .mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),
  .bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
  .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 integer clocks=0,cycles=0;
 wire mem_ready=!waiting&&!response&&cycles%4!=1;
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(plus),.cpu_req_valid(qv),.cpu_req_ready(qr),
  .cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),
  .cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mem_ready),.mem_req_addr(ma),
  .mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(response),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(rsp_error));
 integer checks=0,case_no=0,count,fi,delay_count,reads,writes,stalls,retired,selectors;
 integer t,f,x,y,h,op,lease,quarantine,token,mode,vs,irq,irq_status,busy,status,sel,nreq,err_req,req_no;
 integer stop_pc,steps,expected_selectors,selector_fault,actual_target;
 logic inject_pending=0;
 integer req_addr[0:127],req_write[0:127],req_data[0:127];
 integer buf_in[0:63],buf_out[0:63];
 string romfile,fixture;
 logic running=0;
 task tick; #1;clk=1;#1;
   if(inject_pending)begin window.bank_index=window.bank_index^14'h0001;inject_pending=0;end
   clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d req=%0d",msg,case_no,pc,req_no);
 endtask
 always @(posedge clk)begin
   if(rst)begin waiting<=0;response<=0;rsp_error<=0;cycles<=0;end
   else if(running)begin
     cycles<=cycles+1;clocks++;
     if(hold)begin stalls++;ck(!retire&&!legacy_we,"held CPU no retire");end
     if(retire)retired++;
     if(qv&&qr&&qa==16'h6430&&qw)begin
       selectors++;
       ck(ram[12007]==5||ram[12007]==4,"no success before selector restoration");
       if(selectors==selector_fault)inject_pending=1;
     end
     if(legacy_we&&!owned)begin
       ck((addr>=12007&&addr<=12031)||(addr>=12032&&addr<=12095)||(addr>=13700&&addr<=13714),"isolated scratch only");
       ram[addr[14:0]]<=alu;
     end
     if(response&&rr)response<=0;
     if(waiting)begin
       if(delay_count==0)begin waiting<=0;response<=1;end
       else delay_count<=delay_count-1;
     end
     if(mv&&mem_ready)begin
       ck(ram[12007]==5,"pending throughout backend work");
       ck(req_no<nreq,"no extra request");
       ck(ma==26'(req_addr[req_no])&&mw==1'(req_write[req_no]),"exact inactive surface address and direction");
       if(mw)begin ck(md==16'(req_data[req_no]),"exact word including neighbor byte");writes++;rsp_data<=0;end
       else begin reads++;rsp_data<=16'(req_data[req_no]);end
       rsp_error<=req_no==err_req;req_no++;
       waiting<=1;delay_count<=cycles%5;
     end
   end
 end
 initial begin
   if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("stop=%d",stop_pc))$fatal(1,"args");
   $readmemh(romfile,rom);fi=$fopen(fixture,"r");
   if(fi==0||$fscanf(fi,"%d",count)!=1)$fatal(1,"bad fixture");
   for(case_no=0;case_no<count;case_no++)begin
     rst=1;tick;rst=0;
     if($fscanf(fi,"%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d",
        t,f,x,y,h,op,lease,quarantine,token,mode,vs,irq,irq_status,busy,status,sel,nreq,err_req,expected_selectors,selector_fault,actual_target)!=21)$fatal(1,"bad case");
     for(integer j=0;j<64;j++)begin
       if($fscanf(fi,"%d %d",buf_in[j],buf_out[j])!=2)$fatal(1,"bad buffer");
       ram[12032+j]=16'(buf_in[j]);
     end
     for(integer j=0;j<nreq;j++)if($fscanf(fi,"%d %d %d",req_addr[j],req_write[j],req_data[j])!=3)$fatal(1,"bad request");
     ram[24709]=16'(mode);ram[15'h620a]=16'(busy);ram[15'h6007]=16'(vs);ram[15'h6470]=16'(irq);ram[25716]=16'(irq_status);
     ram[12000]=16'(x);ram[12001]=16'(y);ram[12002]=16'(h);ram[12003]=16'(op);
     ram[12004]=16'(lease);ram[12005]=16'(stop_pc);ram[12006]=16'(t);
     for(integer j=12007;j<=12031;j++)ram[j]=16'hf00d;
     ram[13721]=16'(actual_target);ram[13722]=16'(f);ram[13747]=16'(quarantine);ram[13744]=16'(token);
     window.bank_index=14'(sel);window.write_protect=1;
     reads=0;writes=0;stalls=0;retired=0;selectors=0;clocks=0;req_no=0;running=1;steps=0;
     while(pc!=15'(stop_pc)&&!fault&&steps<20000)begin tick;steps++;end
     if(err_req>=0)begin
       ck(fault&&hold&&ram[12007]==5&&req_no==err_req+1,"error fail-stop leaves pending receipt");
       repeat(24)tick;
       ck(fault&&hold&&req_no==err_req+1,"no access or return after fail-stop");
     end else begin
       ck(!fault&&pc==15'(stop_pc)&&!waiting&&!response,"bounded drained return");
       ck(ram[12007]==16'(status),"status");
       ck(req_no==nreq,"all exact requests consumed");
       ck(window.bank_index==14'(sel^(selector_fault==expected_selectors&&selector_fault>0?1:0))&&window.write_protect,"selector restored including WP or detected failure");
       ck(selectors==expected_selectors,"selector writes only when needed");
       for(integer j=0;j<64;j++)ck(ram[12032+j]==16'(buf_out[j]),"exact underlay and untouched tail");
     end
     running=0;
     ck(ram[12000]==16'(x)&&ram[12001]==16'(y)&&ram[12002]==16'(h)&&ram[12003]==16'(op)&&ram[12004]==16'(lease)&&ram[12006]==16'(t),"immutable inputs");
     $display("STRIP %0d %0d %0d %0d %0d %0d %0d",case_no,clocks,retired,stalls,reads,writes,selectors);
   end
   $display("PASS native strip cases=%0d checks=%0d",count,checks);$finish;
 end
endmodule
