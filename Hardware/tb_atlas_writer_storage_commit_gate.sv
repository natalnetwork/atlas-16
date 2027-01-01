`timescale 1ns/1ps
// Exact linked ROM bytes, real eight-page transactional instruction overlay,
// synchronous CPU, IRQ controller and delayed bank window. Synthetic call
// entry/context, not the complete boot or a physical access.
module tb_atlas_writer_storage_commit_gate #(
 parameter GUI_PC=0,SKIP_PC=0,RESUME_PC=0,OBSERVE_PC=0,SCRUB_PC=0,TIMER_PC=0,STOP_PC=0
);
 localparam TOTAL=90112,CASES=6;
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
 logic [15:0] fixture[0:TOTAL-1],writer[0:1479],frame[0:399],ram[0:32767],font[0:2002],ext[0:4095],markers[0:CASES*16-1],expected[0:CASES*16-1];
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
 integer font_reads=0,target_reads=0,target_writes=0,requests=0,receipt_writes=0,font_writes=0;
 wire mem_ready=!waiting&&!response&&cycles%4!=1;
 atlas_bank_window window(.clk(clk),.rst(core_rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),
  .cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mem_ready),
  .mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(response),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(rsp_error));

 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d page=%0d frame=%0d font=%0d target r/w=%0d/%0d IRQ=%0d/%0d",msg,c,pc,selected,reads,font_reads,target_reads,target_writes,accepted,returned);
 endtask
 function logic local_allowed(input [15:0] a);
   local_allowed=(a>=5500&&a<=5692)||(a>=5911&&a<=6005)||(a>=3523&&a<=3526)||(a>=3760&&a<=3763)||a==9998||(a>=13800&&a<=13815)||a==21||a==22||a==16'h6423;
 endfunction
 function integer slot(input integer i);
   if(i<8)slot=8+i;else slot=88+i-8;
 endfunction
 function logic [15:0] receipt(input integer i);
   case(i)
    0:receipt=21079;1:receipt=1;2:receipt=8;3:receipt=8;4:receipt=1;
    5:receipt=(c==3?2:1);6:receipt=0;7:receipt=2;8:receipt=65;9:receipt=84;
    default:receipt=0;
   endcase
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
         observed++;ck(ram[5916]===0&&ram[5917]==2&&ram[5918]==65&&ram[5919]==84,"exact AT from active frame");
         for(integer j=5920;j<=5973;j++)ck(ram[j]===0,"frame padding");
         ck(ram[6001]===0&&ram[6002]===0&&ram[6003]===0,"entry scrubbed forged reserve");
         if(c!=0)begin ram[6001]<=16'h5b22;ram[6002]<=16'ha4dd;ram[6003]<=(c==1?9:8);end
       end
       if(pc==SCRUB_PC&&selected==4)begin scrubbed++;for(integer j=5911;j<=6005;j++)if(j<=5995||j>=6000)ck(ram[j]===0,"temporary frame/fixture scratch scrubbed");end
       if(pc==RESUME_PC)begin
         proof_seen++;ck(cpu.reg_d===16'(c==2||c==3?2:1),"exact transient proof result");ck(selected==0,"instruction selector restored");
       end
     end
     if(accept)begin ck(retire&&!hold&&irq_source==2&&!context_valid,"precise actual timer accept");accepted++;end
     if(return_commit)begin ck(service&&context_valid,"precise actual timer return");returned++;end
     if(qv&&qr&&qa==16'h6430&&qw)begin ck(qd==16'h40d3||qd==16'h400b||qd==16'h40d5||qd==16'h00de||qd==16'h40de,"exact selector range");selectors++;end
     if(legacy_we&&!owned)begin
       if(selreg)ck(pc<24576&&!context_valid,"common non-IRQ selector change");
       else if(irqreg)ck(addr==16'h6473||addr==16'h6475,"only timer ACK/return IRQ writes");
       else begin ck(local_allowed(addr),"only temporary local/gate/timer words written");ram[addr]<=alu;end
     end
     if(response&&rr)response<=0;
     if(waiting)begin if(delay_count==0)begin waiting<=0;response<=1;end else delay_count<=delay_count-1;end
     if(mv&&mem_ready)begin
       if(requests==10||requests==150||requests==300)events<=8'h04;
       requests++;rsp_error<=0;
       if(ma[25:12]==14'd211)begin ck(!mw&&window.write_protect&&ma[11:0]<400&&reads<155,"protected frame source");reads++;rsp_data<=frame[ma[11:0]];end
       else if(ma[25:12]==14'd213)begin
         ck(c>=2&&!mw&&window.write_protect&&ma[11:0]<2003,"protected font source");font_reads++;rsp_data<=font[ma[11:0]];
       end else begin
         ck(c>=2&&ma[25:12]==14'd222,"synthetic reserve only");
         if(mw)begin
           ck(c==2||c==3||c==5,"unexpected write after bad font");
           ck(!window.write_protect,"only selected writable target");
           if(ma[11:0]>=200&&ma[11:0]<2203)begin ck(c!=3&&font_writes<2003&&ma[11:0]==12'(200+font_writes)&&md==font[font_writes],"exact font snapshot");font_writes++;end
           else begin ck(receipt_writes<64&&ma[11:0]==12'(slot(receipt_writes))&&md==receipt(receipt_writes),"exact receipt record");receipt_writes++;end
           target_writes++;if(c==5)rsp_error<=1;else ext[ma[11:0]]<=md;rsp_data<=0;
         end else begin ck(window.write_protect,"protected storage readback");target_reads++;rsp_data<=ext[ma[11:0]];end
       end
       waiting<=1;delay_count<=cycles%5+2;
     end
   end
 end
 integer n;
 initial begin
   $readmemh("live_rom.hex",fixture);$readmemh("writer.hex",writer);$readmemh("frame.hex",frame);$readmemh("font.hex",font);$readmemh("markers.hex",markers);$readmemh("expected.hex",expected);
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
     for(integer j=0;j<4096;j++)ext[j]=16'hface;
     if(c==3||c==4)for(integer j=0;j<2003;j++)ext[200+j]=font[j];
     if(c==4)ext[1200]^=1;
     for(integer j=0;j<16;j++)ram[13800+j]=markers[c*16+j];
     ram[20]=2;ram[155]=13;ram[2785]=1;ram[2804]=1;ram[2805]=2;ram[2806]=1;ram[3610]=8;ram[3611]=8;ram[9905]=2;ram[14109]=2;ram[13722]=1;ram[13746]=0;ram[13744]=0;ram[13747]=0;ram[24709]=16'h8004;ram[16'h620a]=0;ram[16'h6007]=0;ram[21]=16'hffff;ram[22]=7;ram[3000]=1;ram[3001]=0;ram[3034]=font[6];ram[3035]=font[7];
     reads=0;font_reads=0;target_reads=0;target_writes=0;requests=0;receipt_writes=0;font_writes=0;selectors=0;accepted=0;returned=0;retired=0;proof_seen=0;observed=0;scrubbed=0;
     cpu_reset=0;window.bank_index=14'd11;window.write_protect=1;controller.enable=1;controller.mask=4;controller.vectors[2]=15'(TIMER_PC);
     running=1;n=0;
     while(pc!=15'(SKIP_PC)&&pc!=15'(STOP_PC)&&!fault&&n<700000)begin tick;n++;end
     running=0;
     if(c==5)begin ck(fault&&target_writes==1&&proof_seen==0&&scrubbed==0,"actual response error cannot commit");end
     else if(c==4)begin ck(!fault&&pc==15'(STOP_PC)&&target_writes==0&&proof_seen==0&&scrubbed==0,"compare mismatch fail-stop");for(integer j=5540;j<=5692;j++)ck(ram[j]===0,"uncertain path scrubbed");end
     else begin
       ck(!fault&&pc==15'(SKIP_PC)&&!waiting&&!response&&!select_fault&&!irq_fault,"clean linked gate return");
       ck(reads==155&&accepted==(c<2?2:3)&&returned==accepted&&!context_valid&&!service,"counts and actual IRQ returns");
       ck(observed==1&&scrubbed==1&&proof_seen==1,"complete observations and proof");
       ck(selected==0&&window.bank_index==14'd11&&window.write_protect,"both original selectors restored");
       ck(ram[3523]===0&&ram[3524]===0&&ram[3525]===0&&ram[3526]===0&&ram[3760]===0&&ram[3761]===0&&ram[3762]===0&&ram[3763]===0,"no persistent gate grant");
       if(c<2)ck(font_reads==0&&target_reads==0&&target_writes==0&&selectors==2,"no unqualified external use");
       if(c==2)ck(font_reads==4014&&target_reads==4070&&target_writes==2067&&font_writes==2003&&receipt_writes==64,"full font capture and receipt readback");
       if(c==3)ck(font_reads==2011&&target_reads==2067&&target_writes==64&&font_writes==0&&receipt_writes==64,"warm compare-only font and receipt readback");
     end
     for(integer j=0;j<16;j++)ck(ram[13800+j]===expected[c*16+j],"exact marker outcome");
     for(integer j=0;j<4096;j++)begin
       logic [15:0] value;value=16'hface;
       if((c==2||c==3||c==4)&&j>=200&&j<2203)value=font[j-200]^(c==4&&j==1200?16'd1:16'd0);
       if(c==2||c==3)begin if(j>=8&&j<16)value=receipt(j-8);else if(j>=88&&j<144)value=receipt(j-80);end
       ck(ext[j]===value,"exact synthetic bank, other words preserved");
     end
     for(integer j=0;j<1480;j++)ck(ram[14752+j]===writer[j],"executable immutable");
     $display("PASS linked storage case %0d clocks=%0d retired=%0d font_reads=%0d target r/w=%0d/%0d IRQ=%0d/%0d fault=%0d",c,cycles,retired,font_reads,target_reads,target_writes,accepted,returned,fault);
   end
   $display("PASS exact eight-page Writer storage commit gate %0d cases, %0d checks, complete ROM readback",CASES,checks);$finish;
 end
 initial begin #200000000;$fatal(1,"live storage gate timeout");end
endmodule
