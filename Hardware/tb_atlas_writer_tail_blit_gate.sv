`timescale 1ns/1ps
// Exact linked ROM bytes, real eight-page transactional instruction overlay,
// synchronous CPU, IRQ controller and delayed bank window. Synthetic call
// entry/context, not the complete boot or a physical access.
module tb_atlas_writer_tail_blit_gate #(
 parameter GUI_PC=0,SKIP_PC=0,FIX_PC=0,TAIL_PC=0,TIMER_PC=0,STOP_PC=0
);
 localparam TOTAL=90112,CASES=2;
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
 logic [15:0] fixture[0:TOTAL-1],marker[0:15],pair[0:127],expected_marker[0:15],ram[0:32767],ext[0:4095],font[0:2002],writer[0:1479],frame[0:399],back_initial[0:204959],front_initial[0:204959],back_expected[0:204959],back[0:204959];

 wire irqreg=(addr>=16'h6470&&addr<=16'h647f),selreg=(addr==16'h64a0);
 wire irqwrite=legacy_we&&!owned&&irqreg;
 wire blitreg=addr>=16'h6200&&addr<=16'h620a;
 wire [15:0] blit_rdata;
 wire bv,bw,br,ba,berr,bid,bie;wire [26:0] baddr;wire [15:0] bdata,brdata;logic request_blit=0;
 wire core_rst=rst||cpu_reset||blocked;
 assign inst=pc==0?16'(GUI_PC):pc==1?16'hea87:overlay_ins;
 atlas_instruction_overlay #(.MAX_PAGES(8)) overlay(.clk(clk),.rst(rst),.cpu_reset(cpu_reset),.hack_plus(1'b1),.host_hold(host_hold),
  .load_cmd(cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),
  .load_active(active),.verify_pending(verify_pending),.loader_fault(load_fault),.written_words(written),.verified_words(verified),
  .verified_read_data(),.published_pages(pages),.pc(pc),.instruction(overlay_ins),.selector_write(legacy_we&&!owned&&selreg),
  .selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(select_fault),
  .irq_context_valid(context_valid),.irq_request(irq_valid),.irq_vector(irq_vector),.irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(core_rst),.hold(hold),.instruction(inst),
  .mem_in(owned?bank_data:selreg?selector:irqreg?irq_rdata:blitreg?blit_rdata:ram[addr]),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),
  .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),
  .irq_vector(irq_vector),.irq_accept(accept),.irq_return_request(return_request),.irq_return_commit(return_commit),.irq_context_valid(context_valid));
 atlas_irq_controller controller(.clk(clk),.rst(core_rst),.hack_plus(1'b1),.source_events(events),.mmio_write(irqwrite),
  .mmio_offset(addr[3:0]),.mmio_wdata(alu),.mmio_rdata(irq_rdata),.irq_valid(irq_valid),.irq_source(irq_source),.irq_vector(irq_vector),
  .irq_accept(accept),.in_service(service),.active_source(active_source),.return_request(return_request),.return_commit(return_commit));
 atlas_cpu_bank bridge(.clk(clk),.rst(core_rst),.cpu_rst(core_rst),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),
  .mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),
  .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));

 localparam A=262144,SPAN=204960;
 integer c,cycles=0,checks=0,retired=0,selectors=0,delay_count,accepted=0,returned=0,requests=0,tail_hits=0,fixture_hits=0,frame_reads=0,font_reads=0,snapshot_reads=0,pair_reads=0,bank_pixel_writes=0,blit_writes=0,blit_starts=0;
 wire backend_ready=!waiting&&!response&&cycles%4!=1;
 wire mem_ready=backend_ready&&!bv;
 assign br=backend_ready&&!mv;
 assign ba=response&&request_blit;assign berr=rsp_error&&ba;assign brdata=rsp_data;
 blitter #(.NATIVE_854(1)) blit(.clk(clk),.rst(core_rst),.reg_addr(addr[3:0]),.reg_wdata(alu),.reg_write(legacy_we&&!owned&&blitreg),.reg_rdata(blit_rdata),.sdram_addr(baddr),.sdram_we(bw),.sdram_wdata(bdata),.sdram_rdata(brdata),.sdram_req(bv),.sdram_ready(br),.sdram_ack(ba),.sdram_error(berr),.irq_done(bid),.irq_error(bie));
 atlas_bank_window window(.clk(clk),.rst(core_rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),
  .cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mem_ready),
  .mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(response&&!request_blit),.mem_rsp_ready(rr),.mem_rsp_rdata(rsp_data),.mem_rsp_error(rsp_error));
 task tick; #1;clk=1;#1;clk=0;#1;endtask
 task ck(input logic ok,input string msg);
   checks++;if(ok!==1'b1)$fatal(1,"%s case %0d pc=%0d page=%0d requests=%0d blits=%0d/%0d",msg,c,pc,selected,requests,blit_starts,blit_writes);
 endtask
 function integer off(input integer i);
   if(i<64)off=i<8?i:32+i-8;
   else off=i<72?8+i-64:88+i-72;
 endfunction
 function logic tail_address(input integer a);
   integer row,col;row=(a-A)/427;col=(a-A)%427;
   tail_address=a>=A&&a<A+SPAN&&row>=66&&row<83&&col>=24&&col<=45;
 endfunction
 always @(posedge clk)begin
   if(core_rst)begin waiting<=0;response<=0;rsp_error<=0;events<=0;cycles<=0;request_blit<=0;end
   else if(running)begin
     cycles<=cycles+1;events<=0;
     if(hold)ck(!retire&&!legacy_we&&!accept,"held CPU no side effects");
     if(retire)begin
       retired++;ck(ready&&!blocked&&!select_fault&&!irq_fault,"valid published overlay");
       if(pc>1)ck(inst===fixture[pc+(pc>=24576?8192*selected:0)],"exact linked instruction");
       if(pc==FIX_PC&&selected==2)begin
         fixture_hits++;ck(ram[6006]===0&&ram[6007]===0&&ram[6008]===0,"entry scrubbed forged reserve");
         ram[6006]<=16'h5b23;ram[6007]<=16'ha4dc;ram[6008]<=8;
       end
       if(pc==TAIL_PC&&selected==2)begin tail_hits++;ck(c==0&&ram[13744]===1&&ram[13721]===0&&ram[13722]===1,"completed retained back draw");end
     end
     if(accept)begin ck(retire&&!hold&&irq_source==2&&!context_valid,"precise real timer accept");accepted++;end
     if(return_commit)begin ck(service&&context_valid,"precise real timer return");returned++;end
     if(qv&&qr&&qa==16'h6430&&qw)selectors++;
     if(legacy_we&&!owned)begin
       if(selreg)ck(pc<24576&&!context_valid,"common selector change");
       else if(irqreg)ck(addr==16'h6473||addr==16'h6475,"only timer ACK/return IRQ writes");
       else if(blitreg)begin if(addr==16'h6209)begin ck(ram[13812]===1&&ram[13806]===2&&ram[13722]===1,"target invalidated before real blitter start");blit_starts++;end end
       else ram[addr]<=alu;
     end
     if(response&&(request_blit||rr))response<=0;
     if(waiting)begin if(delay_count==0)begin waiting<=0;response<=1;end else delay_count<=delay_count-1;end
     ck(!(mv&&bv),"no simultaneous requests in serialized fixture");
     if((mv&&mem_ready)||(bv&&br))begin
       integer a;logic wr;logic [15:0] data;
       a=bv?int'(baddr):int'(ma);wr=bv?bw:mw;data=bv?bdata:md;
       if(requests==10||requests==1000||requests==4200)events<=8'h04;
       requests++;request_blit<=bv;rsp_error<=0;
       if(a>=A&&a<A+SPAN)begin
         ck(tail_address(a)&&ram[13812]===1&&ram[13806]===2&&ram[13722]===1,"only invalidated inactive tail region touched");
         if(wr)begin
           if(bv)begin blit_writes++;if(c==1&&blit_writes==1)rsp_error<=1;else back[a-A]<=data;end
           else begin bank_pixel_writes++;back[a-A]<=data;end
           rsp_data<=0;
         end else rsp_data<=back[a-A];
       end else begin
         ck(!bv&&!wr&&window.write_protect,"proof sources read-only");
         if(ma[25:12]==14'd213)begin ck(ma[11:0]<2003,"font source extent");font_reads++;rsp_data<=font[ma[11:0]];end
         else if(ma[25:12]==14'd211)begin ck(ma[11:0]<400,"current frame extent");frame_reads++;rsp_data<=frame[ma[11:0]];end
         else begin
           ck(ma[25:12]==14'd222,"synthetic receipt/font snapshot only");
           if(ma[11:0]>=200&&ma[11:0]<2203)snapshot_reads++;else pair_reads++;
           rsp_data<=ext[ma[11:0]];
         end
       end
       waiting<=1;delay_count<=cycles%5+1;
     end
   end
 end
 integer n;
 initial begin
   $readmemh("live_rom.hex",fixture);$readmemh("marker.hex",marker);$readmemh("pair.hex",pair);$readmemh("expected_marker.hex",expected_marker);$readmemh("font.hex",font);$readmemh("writer.hex",writer);$readmemh("frame.hex",frame);$readmemh("back.hex",back_initial);$readmemh("front.hex",front_initial);$readmemh("expected_back.hex",back_expected);
   rst=1;tick;rst=0;
   cmd=1;load_pages=8;tick;ck(active&&!ready&&blocked,"begin exact full ROM load");
   for(integer j=0;j<TOTAL;j++)begin cmd=2;load_addr=17'(j);load_data=fixture[j];tick;ck(written==j+1,"full image word written");end
   for(integer j=0;j<TOTAL;j++)begin cmd=4;load_addr=17'(j);load_data=fixture[j];tick;ck(verify_pending,"readback pending");cmd=0;tick;ck(verified==j+1&&!verify_pending,"actual checked readback");end
   cmd=8;tick;ck(ready&&blocked&&pages==8&&!load_fault,"exact image publication");cmd=0;host_hold=0;
   for(c=0;c<CASES;c++)begin
     cpu_reset=1;tick;
     for(integer j=0;j<32768;j++)ram[j]=0;
     for(integer j=5500;j<=6011;j++)ram[j]=16'hbeef;
     for(integer j=0;j<4096;j++)ext[j]=16'hface;
     for(integer j=0;j<128;j++)ext[off(j)]=pair[j];
     for(integer j=0;j<2003;j++)ext[200+j]=font[j];
     for(integer j=0;j<1480;j++)ram[14752+j]=writer[j];
     for(integer j=0;j<16;j++)ram[13800+j]=marker[j];
     for(integer j=0;j<SPAN;j++)back[j]=back_initial[j];
     ram[20]=2;ram[155]=13;ram[2785]=1;ram[2804]=1;ram[2805]=2;ram[2806]=1;ram[3610]=8;ram[3611]=8;ram[9905]=2;ram[14109]=2;ram[13722]=1;ram[13746]=0;ram[13744]=0;ram[13747]=0;ram[24709]=16'h8004;ram[16'h6007]=0;ram[3000]=1;ram[3001]=0;ram[3034]=font[6];ram[3035]=font[7];ram[21]=16'hffff;ram[22]=7;
     selectors=0;accepted=0;returned=0;retired=0;requests=0;tail_hits=0;fixture_hits=0;frame_reads=0;font_reads=0;snapshot_reads=0;pair_reads=0;bank_pixel_writes=0;blit_writes=0;blit_starts=0;
     cpu_reset=0;window.bank_index=14'd11;window.write_protect=1;controller.enable=1;controller.mask=4;controller.vectors[2]=15'(TIMER_PC);
     running=1;n=0;
     while(pc!=15'(SKIP_PC)&&pc!=15'(STOP_PC)&&!fault&&n<900000)begin tick;n++;end
     running=0;
     ck(fixture_hits==1&&snapshot_reads==2003&&pair_reads==128&&frame_reads==156&&font_reads>=2011,"actual exact current proof inputs");
     ck(accepted==3&&returned==3&&!context_valid&&!service,"actual real timer IRQs");
     if(c==0)begin
       ck(!fault&&pc==15'(SKIP_PC)&&tail_hits==1&&!waiting&&!response&&selected==0&&ram[13744]===1&&ram[3041]===0&&ram[13722]===1,"clean partial draw before present");
       for(integer j=0;j<SPAN;j++)ck(back[j]===back_expected[j],"all inactive surface pixels exact");
     end else begin
       ck(!fault&&pc==15'(STOP_PC)&&tail_hits==0&&ram[13744]===0&&ram[13722]===1&&ram[13747]===1,"real blitter response error no false present");
       for(integer j=0;j<SPAN;j++)if(!tail_address(A+j))ck(back[j]===back_initial[j],"outside partial damage unchanged on failure");
     end
     for(integer j=0;j<16;j++)ck(ram[13800+j]===expected_marker[j],"target marker invalid before any draw");
     for(integer j=0;j<128;j++)ck(ext[off(j)]===pair[j],"stored receipts immutable");
     for(integer j=0;j<2003;j++)ck(ext[200+j]===font[j],"font snapshot immutable");
     for(integer j=5860;j<=5873;j++)ck(ram[j]===0,"plan scrubbed");
     $display("PASS native real blitter retained-tail case %0d clocks=%0d retired=%0d bank_pixel_writes=%0d blit_writes=%0d starts=%0d",c,cycles,retired,bank_pixel_writes,blit_writes,blit_starts);
   end
   $display("PASS exact retained-tail with real four-state blitter %0d checks",checks);$finish;
 end
 initial begin #200000000;$fatal(1,"tail gate timeout");end
endmodule
