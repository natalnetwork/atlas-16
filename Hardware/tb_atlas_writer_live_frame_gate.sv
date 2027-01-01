`timescale 1ns/1ps
// Exact linked ROM bytes, real eight-page transactional instruction overlay,
// synchronous CPU, IRQ controller and delayed bank window. Synthetic call
// entry/context, not the complete boot or a physical access.
module tb_atlas_writer_live_frame_gate #(
 parameter GUI_PC=0,SKIP_PC=0,RESUME_PC=0,OBSERVE_PC=0,SCRUB_PC=0,TIMER_PC=0
);
 localparam TOTAL=90112,CASES=7;
 logic clk=0,rst=1,cpu_reset=1,host_hold=1,running=0;
 logic [4:0] cmd=0;logic [3:0] load_pages=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;
 wire ready,blocked,active,verify_pending,load_fault,select_fault,irq_fault,irq_forward;
 wire [3:0] pages;wire [2:0] selected;wire [16:0] written,verified;
 wire [15:0] selector,overlay_ins,addr,alu,bank_data,inst;
 wire [14:0] pc;
 wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
 wire qv,qr,qw,sv,sr,se,mv,mw,rr;wire [15:0] qa,qd,sd,md;wire [25:0] ma;
 wire irq_valid,accept,service,return_request,return_commit,context_valid;
 wire [2:0] irq_source,active_source;wire [14:0] irq_vector;wire [15:0] irq_rdata;
 logic [7:0] events=0;
 logic response=0,waiting=0,rsp_error=0;logic [15:0] rsp_data=0;
 logic [15:0] fixture[0:TOTAL-1],writer[0:1479],frames[0:CASES*400-1],ram[0:32767],ext[0:399];
 logic [7:0] code_seen[0:1479];
 wire irqreg=(addr>=16'h6470&&addr<=16'h647f),selreg=(addr==16'h64a0);
 wire irqwrite=legacy_we&&!owned&&irqreg;
 wire core_rst=rst||cpu_reset||blocked;
 assign inst=pc==0?16'(GUI_PC):pc==1?16'hea87:overlay_ins;
 atlas_instruction_overlay #(.MAX_PAGES(8)) overlay(.clk(clk),.rst(rst),.cpu_reset(cpu_reset),.hack_plus(1'b1),.host_hold(host_hold),
  .load_cmd(cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),
  .load_active(active),.verify_pending(verify_pending),.loader_fault(load_fault),.written_words(written),.verified_words(verified),
  .verified_read_data(),.published_pages(pages),.pc(pc),.instruction(overlay_ins),.selector_write(legacy_we&&!owned&&selreg),
  .selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(select_fault),
  .irq_context_valid(context_valid),.irq_request(irq_valid),.irq_vector(irq_vector),.irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(core_rst),.hold(hold),.instruction(inst),
  .mem_in(owned?bank_data:selreg?selector:irqreg?irq_rdata:ram[addr]),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),
  .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),
  .irq_vector(irq_vector),.irq_accept(accept),.irq_return_request(return_request),.irq_return_commit(return_commit),.irq_context_valid(context_valid));
 atlas_irq_controller controller(.clk(clk),.rst(core_rst),.hack_plus(1'b1),.source_events(events),.mmio_write(irqwrite),
  .mmio_offset(addr[3:0]),.mmio_wdata(alu),.mmio_rdata(irq_rdata),.irq_valid(irq_valid),.irq_source(irq_source),.irq_vector(irq_vector),
  .irq_accept(accept),.in_service(service),.active_source(active_source),.return_request(return_request),.return_commit(return_commit));
 atlas_cpu_bank bridge(.clk(clk),.rst(core_rst),.cpu_rst(core_rst),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),
  .mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),
  .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 integer c,cycles=0,checks=0,reads=0,selectors=0,delay_count,accepted=0,returned=0,retired=0,proof_seen=0,observed=0,scrubbed=0;
 integer want_reads,want_selects,want_proof,want_status,want_irq,want_seen;
 wire mem_ready=!waiting&&!response&&cycles%4!=1;
 atlas_bank_window window(.clk(clk),.rst(core_rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),
  .cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mem_ready),
  .mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(response),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(rsp_error));
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d page=%0d reads=%0d status=%h IRQ=%0d/%0d",msg,c,pc,selected,reads,ram[5916],accepted,returned);
 endtask
 function logic local_allowed(input [15:0] a);
   local_allowed=(a>=5911&&a<=5995)||a==6000||(a>=3523&&a<=3526)||(a>=3760&&a<=3763)||a==9998||a==21||a==22||a==16'h6423;
 endfunction
 always @(posedge clk)begin
   if(core_rst)begin waiting<=0;response<=0;rsp_error<=0;events<=0;cycles<=0;end
   else if(running)begin
     cycles<=cycles+1;events<=0;
     if(hold)ck(!retire&&!legacy_we&&!accept,"held CPU no side effects");
     if(retire)begin
       retired++;
       ck(ready&&!blocked&&!select_fault&&!irq_fault,"valid published overlay");
       if(pc>1)ck(inst===fixture[pc+(pc>=24576?8192*selected:0)],"exact linked instruction at retirement");
       if(ri&&addr>=14752&&addr<16232)code_seen[addr-14752]++;
       if(pc==OBSERVE_PC&&selected==4)begin
         observed++;ck(selected==4&&ram[5916]===16'(want_status),"actual frame observation");
         if(want_status==0)begin ck(ram[5917]==2&&ram[5918]==65&&ram[5919]==84,"exact AT from active frame");for(integer j=5920;j<=5973;j++)ck(ram[j]===0,"frame padding");end
         else for(integer j=5917;j<=5973;j++)ck(ram[j]===0,"declined frame clears all output");
       end
       if(pc==SCRUB_PC&&selected==4)begin scrubbed++;for(integer j=5911;j<=5995;j++)ck(ram[j]===0,"temporary scratch scrubbed");ck(ram[6000]===0,"scratch return discarded");end
       if(pc==RESUME_PC)begin
         proof_seen++;ck(cpu.reg_d===16'(want_proof),"exact transient proof result");
         ck(selected==0,"instruction selector restored");
       end
     end
     if(accept)begin ck(retire&&!hold&&irq_source==2&&!context_valid,"precise actual timer accept");accepted++;end
     if(return_commit)begin ck(service&&context_valid,"precise actual timer return");returned++;end
     if(qv&&qr&&qa==16'h6430&&qw)begin ck(selectors<want_selects&&qd==(selectors==0?16'h40d3:16'h400b),"only active protected frame selection and restore");selectors++;end
     if(legacy_we&&!owned)begin
       if(selreg)ck(pc<24576&&!context_valid,"common non-IRQ selector change");
       else if(irqreg)ck(addr==16'h6473||addr==16'h6475,"only timer ACK/return IRQ writes");
       else begin ck(local_allowed(addr),"only temporary local/gate/timer words written");ram[addr]<=alu;end
     end
     if(response&&rr)response<=0;
     if(waiting)begin if(delay_count==0)begin waiting<=0;response<=1;end else delay_count<=delay_count-1;end
     if(mv&&mem_ready)begin
       ck(!mw&&ma[25:12]==14'd211&&ma[11:0]<400&&reads<want_reads,"read-only protected frame source");
       // Real timer pulses while delayed bank request is active. Suppress
       // on deliberate bus-fault cases; failure remains fail-stop.
       if(c<5&&(reads==10||reads==150))events<=8'h04;
       rsp_error<=(c==5&&reads==0)||(c==6&&reads==154);
       reads++;rsp_data<=ext[ma[11:0]];waiting<=1;delay_count<=cycles%5+2;
     end
   end
 end
 integer n;
 initial begin
   $readmemh("live_rom.hex",fixture);$readmemh("writer.hex",writer);$readmemh("frames.hex",frames);
   rst=1;tick;rst=0;
   cmd=1;load_pages=8;tick;ck(active&&!ready&&blocked,"begin exact full ROM load");
   for(integer j=0;j<TOTAL;j++)begin cmd=2;load_addr=17'(j);load_data=fixture[j];tick;ck(written==j+1,"full image word written");end
   for(integer j=0;j<TOTAL;j++)begin cmd=4;load_addr=17'(j);load_data=fixture[j];tick;ck(verify_pending,"readback pending");cmd=0;tick;ck(verified==j+1&&!verify_pending,"actual checked readback");end
   cmd=8;tick;ck(ready&&blocked&&pages==8&&!load_fault,"exact image publication");cmd=0;host_hold=0;
   for(c=0;c<CASES;c++)begin
     cpu_reset=1;tick;
     for(integer j=0;j<32768;j++)ram[j]=0;
     for(integer j=0;j<1480;j++)begin ram[14752+j]=writer[j];code_seen[j]=0;end
     for(integer j=5500;j<=6011;j++)ram[j]=16'hbeef;
     if(c==1)ram[14752+512]^=1;
     for(integer j=0;j<400;j++)ext[j]=frames[c*400+j];
     ram[20]=2;ram[155]=13;ram[2785]=1;ram[2804]=1;ram[2805]=2;ram[2806]=1;ram[3610]=8;ram[3611]=8;ram[9905]=2;ram[14109]=2;ram[13722]=1;ram[13746]=0;ram[13744]=0;ram[13747]=0;ram[24709]=16'h8004;ram[16'h620a]=0;ram[16'h6007]=0;ram[21]=16'hffff;ram[22]=7;ram[3000]=1;ram[3001]=0;
     if(c==3)ram[3738]=1;
     case(c)
      0:begin want_reads=155;want_selects=2;want_proof=1;want_status=0;want_irq=2;want_seen=1;end
      1:begin want_reads=0;want_selects=0;want_proof=0;want_status=-1;want_irq=0;want_seen=0;end
      2:begin want_reads=78;want_selects=2;want_proof=0;want_status=1;want_irq=1;want_seen=1;end
      3:begin want_reads=0;want_selects=0;want_proof=-1;want_status=-1;want_irq=0;want_seen=0;end
      4:begin want_reads=155;want_selects=2;want_proof=0;want_status=1;want_irq=2;want_seen=1;end
      5:begin want_reads=1;want_selects=1;want_proof=-1;want_status=-1;want_irq=0;want_seen=0;end
      6:begin want_reads=155;want_selects=1;want_proof=-1;want_status=-1;want_irq=0;want_seen=0;end
     endcase
     reads=0;selectors=0;accepted=0;returned=0;retired=0;proof_seen=0;observed=0;scrubbed=0;
     cpu_reset=0;window.bank_index=14'd11;window.write_protect=1;controller.enable=1;controller.mask=4;controller.vectors[2]=15'(TIMER_PC);
     running=1;n=0;
     while(pc!=15'(SKIP_PC)&&!fault&&n<50000)begin tick;n++;end
     running=0;
     if(c>=5)begin
       ck(fault&&pc!=15'(SKIP_PC)&&ram[5916]!==0&&proof_seen==0&&observed==0&&scrubbed==0,"actual bank fault cannot publish/return");
       ck(reads==want_reads&&selectors==1&&window.bank_index==14'd211&&window.write_protect,"no false selector restoration on fault");
     end else begin
       ck(!fault&&pc==15'(SKIP_PC)&&!waiting&&!response&&!select_fault&&!irq_fault,"clean linked gate return");
       ck(reads==want_reads&&selectors==want_selects&&accepted==want_irq&&returned==want_irq&&!context_valid&&!service,"counts and actual IRQ returns");
       ck(observed==want_seen&&scrubbed==want_seen&&proof_seen==(want_proof>=0?1:0),"expected complete observations");
       ck(selected==0&&window.bank_index==14'd11&&window.write_protect,"both original selectors restored");
       ck(ram[3523]===0&&ram[3524]===0&&ram[3525]===0&&ram[3526]===0&&ram[3760]===0&&ram[3761]===0&&ram[3762]===0&&ram[3763]===0,"no persistent gate grant");
       for(integer j=5500;j<=6011;j++)ck(ram[j]===((want_seen!=0&&((j>=5911&&j<=5995)||j==6000))?16'd0:16'hbeef),"only owned temporary scope scrubbed");
       if(want_irq!=0)ck(ram[21]==16'(want_irq-1)&&ram[22]==8,"real timer carry and ticks");
       else ck(ram[21]==16'hffff&&ram[22]==7,"no fabricated interrupt");
     end
     if(c==0)for(integer j=0;j<1480;j++)ck(code_seen[j]!=0,"all exact executable words observed");
     for(integer j=0;j<1480;j++)ck(ram[14752+j]==(c==1&&j==512?writer[j]^16'd1:writer[j]),"code source unchanged");
     for(integer j=0;j<400;j++)ck(ext[j]===frames[c*400+j],"frame source unchanged");
     $display("PASS linked render gate case %0d clocks=%0d retired=%0d bank_reads=%0d IRQ=%0d/%0d fault=%0d",c,cycles,retired,reads,accepted,returned,fault);
   end
   $display("PASS exact eight-page Writer live gate %0d cases, %0d checks, complete ROM readback",CASES,checks);$finish;
 end
 initial begin #200000000;$fatal(1,"live frame gate timeout");end
endmodule
