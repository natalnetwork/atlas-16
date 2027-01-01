`timescale 1ns/1ps
// Real synchronous CPU, bank window, IRQ controller and actual TIMER_ISR.
// Synthetic font/receipt fixtures only; no physical memory or peripheral claim.
module tb_atlas_writer_storage_irq #(parameter ROM_WORDS=2048,TIMER_PC=0,DONE_PC=0);
 logic clk=0,rst=1,plus=1,running=0;
 wire [14:0] pc;
 wire [15:0] addr,alu,bank_data;
 logic [15:0] inst,rom[0:ROM_WORDS-1],ram[0:32767],ext[0:4095],font[0:2002],record[0:63];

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
  .mem_req_valid(mv),.mem_req_ready(mem_ready),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(response),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(1'b0));

 integer cycles=0,checks=0,reads=0,writes=0,source_reads=0,selectors=0,delay_count,accepted=0,returned=0,acks=0,timer_status=0,retired=0;
 integer mode,scenario;logic active_timer,success;
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s mode=%0d scenario=%0d pc=%0d src=%0d read=%0d write=%0d IRQ=%0d/%0d",msg,mode,scenario,pc,source_reads,reads,writes,accepted,returned);
 endtask
 function integer slot(input integer i);
  if(i<8)slot=8+i;else slot=88+i-8;
 endfunction
 always @(posedge clk)begin
   if(rst)begin waiting<=0;response<=0;events<=0;cycles<=0;end
   else if(running)begin
     cycles<=cycles+1;events<=0;
     if(hold)ck(!retire&&!legacy_we&&!accept,"no side effects while bank stalled");
     if(retire)retired++;
     if(accept)begin ck(retire&&!hold&&irq_source==2&&!context_valid,"precise timer IRQ accept");accepted++;end
     if(return_commit)begin ck(context_valid&&service,"precise return commit");returned++;end
     if(qv&&qr&&qa==16'h6430&&qw)begin ck(qd==16'h40d5||qd==16'h00de||qd==16'h40de||qd==16'h4567,"selector scope");selectors++;end
     if(legacy_we&&!owned)begin
       if(irqreg)begin
         ck(addr==16'h6473||addr==16'h6475,"only timer ACK/return IRQ writes");
         if(addr==16'h6473)begin ck(alu==4,"correct timer ACK");acks++;end
       end else begin
         ck((mode==2?(addr>=12112&&addr<=12125):(addr>=12144&&addr<=12192))||addr==21||addr==22||addr==16'h6423,"only helper scratch or timer fields written");
         if(addr==16'h6423)begin ck(alu==1,"timer status clear");timer_status++;end
         ram[addr]<=alu;
       end
     end
     if(response&&rr)response<=0;
     if(waiting)begin if(delay_count==0)begin waiting<=0;response<=1;end else delay_count<=delay_count-1;end
     if(mv&&mem_ready)begin
       ck(success,"no external access for unqualified IRQ");
       if(active_timer&&((source_reads+reads+writes)==10||(source_reads+reads+writes)==80))events<=8'h04;
       if(ma[25:12]==14'd213)begin
         ck(mode!=2&&!mw&&window.write_protect&&ma[11:0]<2003,"read-only font source");
         ck(ma[11:0]==12'(source_reads<8?source_reads:(source_reads-8)%2003),"ordered source");
         source_reads++;rsp_data<=font[ma[11:0]];
       end else begin
         ck(ma[25:12]==14'd222,"synthetic target only");
         if(mw)begin
           ck(mode!=1&&!window.write_protect,"no compare-mode writes");
           if(mode==2)begin ck(writes<64&&ma[11:0]==12'(slot(writes))&&md==record[writes],"exact receipt write");end
           else begin ck(writes<2003&&ma[11:0]==12'(200+writes)&&md==font[writes],"exact font write");end
           writes++;ext[ma[11:0]]<=md;rsp_data<=0;
         end else begin
           ck(window.write_protect,"protected target readback");
           if(mode==2)ck(reads<64&&ma[11:0]==12'(slot(reads)),"ordered receipt readback");
           else ck(ma[11:0]==12'(200+reads%2003),"ordered font readback");
           reads++;rsp_data<=ext[ma[11:0]];
         end
       end
       waiting<=1;delay_count<=cycles%5+2;
     end
   end
 end
 integer n;
 initial begin
   $readmemh("storage.hex",rom);$readmemh("font.hex",font);$readmemh("receipt.hex",record);
   for(mode=0;mode<3;mode++)for(scenario=0;scenario<5;scenario++)begin
     rst=1;tick;rst=0;window.bank_index=14'h567;window.write_protect=1;
     active_timer=scenario==0;success=scenario<=1;
     controller.enable=scenario!=1;controller.mask=scenario==2?8'h05:8'h04;
     controller.vectors[2]=scenario==3?15'(TIMER_PC+1):15'(TIMER_PC);
     controller.in_service=scenario==4;
     for(integer j=0;j<4096;j++)ext[j]=16'hface;
     if(mode==1)for(integer j=0;j<2003;j++)ext[200+j]=font[j];
     for(integer j=12040;j<=12192;j++)ram[j]=16'hbeef;
     ram[12139]=16'(mode);ram[12140]=16'(DONE_PC);ram[12141]=0;ram[12142]=8;ram[12143]=1;
     for(integer j=0;j<64;j++)ram[12040+j]=record[j];
     ram[12104]=16'(DONE_PC);for(integer j=0;j<6;j++)ram[12105+j]=record[j+1];ram[12111]=1;
     ram[3000]=1;ram[3001]=0;ram[3034]=font[6];ram[3035]=font[7];
     ram[20]=2;ram[155]=13;ram[2785]=1;ram[2805]=2;ram[3610]=8;ram[3611]=8;ram[9905]=2;ram[14109]=2;ram[13722]=1;ram[13746]=0;ram[13744]=0;ram[13747]=0;ram[24709]=16'h8004;ram[16'h620a]=0;ram[16'h6007]=0;ram[21]=16'hffff;ram[22]=7;
     reads=0;writes=0;source_reads=0;selectors=0;accepted=0;returned=0;acks=0;timer_status=0;retired=0;
     running=1;n=0;
     while(pc!=15'(DONE_PC)&&!fault&&n<500000)begin tick;n++;end
     running=0;
     ck(!fault&&pc==15'(DONE_PC)&&!hold&&!waiting&&!response,"drained terminal");
     ck(ram[mode==2?12112:12144]==(success?0:2),"qualified timer-only storage or safe rejection");
     ck(window.bank_index==14'h567&&window.write_protect,"exact original selector");
     ck(accepted==(active_timer?2:0)&&returned==accepted&&acks==accepted&&timer_status==accepted,"real timer interrupts complete");
     ck(ram[21]==(active_timer?1:16'hffff)&&ram[22]==(active_timer?8:7),"timer counter carry preserved");
     if(!success)ck(reads==0&&source_reads==0&&writes==0&&selectors==0,"rejected before any storage access");
     else if(mode==0)ck(source_reads==4014&&writes==2003&&reads==4006&&selectors==317,"exact full font capture counts");
     else if(mode==1)ck(source_reads==2011&&writes==0&&reads==2003&&selectors==128,"exact compare-only counts");
     else ck(source_reads==0&&writes==64&&reads==64&&selectors==3,"exact receipt read/write counts");
     for(integer j=0;j<4096;j++)begin
       logic [15:0] expected;expected=16'hface;
       if((mode==1||(mode==0&&success))&&j>=200&&j<2203)expected=font[j-200];
       if(mode==2&&success)begin if(j>=8&&j<16)expected=record[j-8];else if(j>=88&&j<144)expected=record[j-80];end
       ck(ext[j]===expected,"all other synthetic words preserved");
     end
     if(mode==2)for(integer j=12113;j<=12125;j++)ck(ram[j]===0,"receipt scratch scrubbed");
     else for(integer j=12145;j<=12192;j++)ck(ram[j]===0,"font scratch scrubbed");
     $display("PASS storage mode=%0d scenario=%0d clocks=%0d retires=%0d IRQ=%0d",mode,scenario,cycles,retired,accepted);
   end
   $display("PASS timer-qualified font and receipt storage %0d checks",checks);$finish;
 end
 initial begin #200000000;$fatal(1,"storage timeout");end
endmodule
