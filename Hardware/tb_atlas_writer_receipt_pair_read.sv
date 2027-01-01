`timescale 1ns/1ps
// Real synchronous CPU, bank window, IRQ controller and actual TIMER_ISR.
// Synthetic receipt pair only; no physical memory or peripheral claim.
module tb_atlas_writer_receipt_pair_read #(parameter ROM_WORDS=2048,TIMER_PC=0,CASES=1);
 logic clk=0,rst=1,plus=1,running=0;
 wire [14:0] pc;
 wire [15:0] addr,alu,bank_data;
 logic [15:0] inst,rom[0:ROM_WORDS-1],ram[0:32767],ext[0:4095],vectors[0:CASES*139-1];

 wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
 wire qv,qr,qw,sv,sr,se,mv,mw,rr;
 wire [15:0] qa,qd,sd,md;
 wire [25:0] ma;
 logic response=0,waiting=0;
 logic [15:0] rsp_data=0,irq_rdata;
 wire irq_valid,accept,service,return_request,return_commit,context_valid;
 wire [2:0] irq_source,active_source;
 wire [14:0] irq_vector;
 logic [7:0] events=0;
 wire irqreg=(addr>=16'h6470&&addr<=16'h647f);
 wire irqwrite=legacy_we&&!owned&&irqreg;
 always @(posedge clk)inst<=rom[pc];
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(rst),.hold(hold),
  .instruction(inst),.mem_in(owned?bank_data:irqreg?irq_rdata:ram[addr]),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),
  .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
  .irq_mode(1'b1),.irq_valid(irq_valid),.irq_vector(irq_vector),.irq_accept(accept),.irq_return_request(return_request),.irq_return_commit(return_commit),.irq_context_valid(context_valid));
 atlas_irq_controller controller(.clk(clk),.rst(rst),.hack_plus(plus),.source_events(events),.mmio_write(irqwrite),.mmio_offset(addr[3:0]),.mmio_wdata(alu),.mmio_rdata(irq_rdata),
  .irq_valid(irq_valid),.irq_source(irq_source),.irq_vector(irq_vector),.irq_accept(accept),.in_service(service),.active_source(active_source),.return_request(return_request),.return_commit(return_commit));
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(rst),.hack_plus(plus),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),
  .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 wire mem_ready=!waiting&&!response&&cycles%4!=1;
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(plus),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
  .mem_req_valid(mv),.mem_req_ready(mem_ready),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(response),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(bus_error));

 integer c,cycles=0,checks=0,reads=0,selectors=0,delay_count,accepted=0,returned=0,acks=0,timer_status=0,retired=0;
 logic bus_error=0,expected_irq;
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case=%0d pc=%0d read=%0d IRQ=%0d/%0d",msg,c,pc,reads,accepted,returned);
 endtask
 function integer off(input integer i);
   if(i<64)off=i<8?i:32+i-8;
   else off=i<72?8+i-64:88+i-72;
 endfunction
 always @(posedge clk)begin
   if(rst)begin waiting<=0;response<=0;events<=0;cycles<=0;end
   else if(running)begin
     cycles<=cycles+1;events<=0;
     if(hold)ck(!retire&&!legacy_we&&!accept,"no side effects while bank stalled");
     if(retire)retired++;
     if(accept)begin ck(retire&&!hold&&irq_source==2&&!context_valid,"precise timer IRQ accept");accepted++;end
     if(return_commit)begin ck(context_valid&&service,"precise return commit");returned++;end
     if(qv&&qr&&qa==16'h6430&&qw)begin ck(qd==(selectors==0?16'h40de:16'h4567),"protected selection and exact restore");selectors++;end
     if(legacy_we&&!owned)begin
       if(irqreg)begin
         ck(addr==16'h6473||addr==16'h6475,"only timer ACK/return IRQ writes");
         if(addr==16'h6473)begin ck(alu==4,"correct timer ACK");acks++;end
       end else begin
         ck((addr>=12610&&addr<=12749)||addr==21||addr==22||addr==16'h6423,"only reader scratch or timer fields written");
         if(addr==16'h6423)begin ck(alu==1,"timer status clear");timer_status++;end
         ram[addr]<=alu;
       end
     end
     if(response&&rr)response<=0;
     if(waiting)begin if(delay_count==0)begin waiting<=0;response<=1;end else delay_count<=delay_count-1;end
     if(mv&&mem_ready)begin
       ck(!mw&&window.write_protect&&ma[25:12]==14'd222&&reads<128&&ma[11:0]==12'(off(reads)),"read-only exact pair source");
       if(expected_irq&&(reads==10||reads==100))events<=8'h04;
       bus_error<=(c==CASES-1&&reads==127);
       reads++;rsp_data<=ext[ma[11:0]];waiting<=1;delay_count<=cycles%5+2;
     end
   end
 end
 integer n;
 initial begin
   $readmemh("irq_extract.hex",rom);$readmemh("pairs.hex",vectors);
   for(c=0;c<CASES;c++)begin
     for(integer j=12600;j<=12749;j++)ram[j]=16'hbeef;
     ram[12600]=2;for(integer j=0;j<9;j++)ram[12601+j]=vectors[c*139+j];
     for(integer j=0;j<4096;j++)ext[j]=16'hface;
     for(integer j=0;j<128;j++)ext[off(j)]=vectors[c*139+9+j];
     ram[21]=16'hffff;ram[22]=7;rst=1;tick;rst=0;window.bank_index=14'h567;window.write_protect=1;
     expected_irq=(vectors[c*139+137]==0&&c!=CASES-1);
     controller.enable=expected_irq;controller.mask=4;controller.vectors[2]=15'(TIMER_PC);
     reads=0;selectors=0;accepted=0;returned=0;acks=0;timer_status=0;retired=0;bus_error=0;
     running=1;n=0;
     while(pc!=15'd2&&!fault&&n<50000)begin tick;n++;end
     running=0;
     if(c==CASES-1)ck(fault&&pc!=15'd2&&ram[12610]!==0&&reads==128&&selectors==1,"actual final response failure cannot return success");
     else begin
       ck(!fault&&pc==15'd2&&!hold&&!waiting&&!response,"drained terminal");
       ck(accepted==(expected_irq?2:0)&&returned==accepted&&acks==accepted&&timer_status==accepted&&!service&&!context_valid,"real timer interrupts complete");
       ck(ram[12610]===vectors[c*139+137],"exact reader result");
       ck(reads==(vectors[c*139+137]==2?0:128)&&selectors==(vectors[c*139+137]==2?0:2)&&window.bank_index==14'h567&&window.write_protect,"read count and exact original selector");
       for(integer j=0;j<128;j++)ck(ram[12611+j]===(vectors[c*139+137]==0?vectors[c*139+9+j]:0),"exact qualified output or zero on rejection");
       for(integer j=12739;j<=12749;j++)ck(ram[j]===0,"scratch scrubbed");
     end
     for(integer j=0;j<128;j++)ck(ext[off(j)]===vectors[c*139+9+j],"all stored receipt words immutable");
     if(c==0)$display("PAIR valid timer modeled clocks=%0d retires=%0d",cycles,retired);
   end
   $display("PASS actual synchronous read-only receipt pair %0d cases %0d checks",CASES,checks);$finish;
 end
 initial begin #200000000;$fatal(1,"pair reader timeout");end
endmodule
