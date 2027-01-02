`timescale 1ns/1ps
// Exact linked overlay and actual synchronous CPU, only the scheduler hop.
// Initial scheduler / already qualified context are test fixtures.
// No native cold grant, AFSB request, data/file or physical action.
module tb_atlas_native_office_open_scheduler_link #(
 parameter integer READ_PC=-1,ENTRY_PC=-1,BASE=-1
);
 logic clk=0,rst=1,run_cpu=0,store_hold=1;
 logic [15:0] rom[0:90111];
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;
 wire [14:0] pc;wire [15:0] insn,data,addr,dout,verified_data,selector_data;
 wire image_ready,store_blocked,load_active,store_fault,selector_fault,retire,ri,wi,we;
 wire [2:0] selected;wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 atlas_instruction_overlay #(.MAX_PAGES(8)) iram(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(store_hold),
  .load_cmd(load_cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(store_blocked),
  .load_active(load_active),.loader_fault(store_fault),.written_words(written_words),.verified_words(verified_words),
  .verified_read_data(verified_data),.published_pages(published_pages),.pc(pc),.instruction(insn),
  .selector_write(1'b0),.selector_wdata(16'd0),.selector_rdata(selector_data),.selected_page(selected),
  .selector_fault(selector_fault),.irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(!run_cpu||store_blocked),.instruction(insn),
  .mem_in(data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),
  .mem_read_intent(ri),.mem_write_intent(wi),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 localparam [225:0] CTX={64'd1,64'd88,16'd8,8'd2,8'd2,1'b0,1'b0,32'd1,32'd1};
 localparam [127:0] GRANT={64'd1,32'd1,32'd1};
 logic offer_valid=0;logic [225:0] offer_ctx=CTX;
 wire ready,accepted,permit,entry,active,fault,revoke;wire[15:0] rd;
 atlas_office_open_scheduler #(.READ_PC(READ_PC),.ENTRY_PC(ENTRY_PC),.BASE(BASE),.WAIT_LIMIT(64)) gate(
  .clk(clk),.reset(rst),.core_live(image_ready&&!store_fault&&!selector_fault),.post_rearmed(1'b1),.gate_free(1'b1),
  .result_closed(1'b1),.grant_live(1'b1),.dispatch_selected(1'b1),.live_context(CTX),.live_grant(GRANT),
  .offer_valid(offer_valid),.offer_context(offer_ctx),.offer_grant(GRANT),.offer_ready(ready),.offer_accepted(accepted),
  .cpu_retire(retire),.cpu_ri(ri),.cpu_wi(wi),.irq_context(1'b0),.cpu_pc(pc),.cpu_page(selected),.cpu_addr(addr),.cpu_rdata(rd),
  .entry_permit(permit),.entry_accepted(entry),.operation_active(active),.delivered(1'b0),.delivery_context(226'd0),.delivery_grant(128'd0),
  .withdrawn(1'b0),.drained(1'b0),.fault(fault),.revoke_request(revoke));
 assign data=addr==BASE?rd:16'd0;
 int checks=0,retires=0,reads=0,keyboard=0,permits=0,i,steps,case_id;
 reg [4095:0] rompath;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit value,input string msg);if(value!==1'b1)$fatal(1,"%s pc=%d fault=%b",msg,pc,fault);else checks++;endtask
 always @(posedge clk)if(retire)begin
  ck(run_cpu&&!we,"no native RAM/file write before gate entry");retires++;
  if(pc==READ_PC)begin
   ck(ri&&!wi&&addr==BASE&&rd==(case_id==1?1:0),"actual exact typed status read");reads++;
  end
  if(permit)begin ck(case_id==1&&pc==ENTRY_PC&&!ri&&!wi,"actual exact branch target retired");permits++;end
  if(ri&&addr==24576)begin ck(case_id!=1&&pc==READ_PC+4,"no offer returns to ordinary key read");keyboard++;end
 end
 initial begin
  if(!$value$plusargs("rom=%s",rompath)||!$value$plusargs("case=%d",case_id))$fatal;
  $readmemh(rompath,rom);repeat(4)tick;rst=0;tick;
  load_cmd=1;tick;ck(load_active,"opened actual overlay load");
  for(i=0;i<90112;i++)begin load_cmd=2;load_addr=i;load_data=rom[i];tick;end
  ck(written_words==90112&&!store_fault,"all words loaded");
  for(i=0;i<90112;i++)begin load_cmd=4;load_addr=i;load_data=rom[i];tick;load_cmd=0;tick;ck(verified_data===rom[i],"exact overlay readback");end
  load_cmd=8;tick;load_cmd=0;store_hold=0;tick;ck(image_ready&&written_words==90112&&verified_words==90112&&published_pages==8&&selected==0,"exact publish");
  // Only fixture seed: start at the ordinary scheduler, NOT cold entry.
  force dut.reg_pc=15'(READ_PC-1);tick;release dut.reg_pc;tick;ck(pc==READ_PC-1&&ready,"ordinary scheduler entry fixture");
  if(case_id!=0)begin if(case_id==2)offer_ctx[64]=1;offer_valid=1;tick;offer_valid=0;ck(case_id==1?accepted&&!fault:!accepted&&fault&&revoke,"separate qualified offer decision");end
  run_cpu=1;steps=0;while(!entry&&!keyboard&&steps<40)begin tick;steps++;end
  run_cpu=0;ck(steps<40&&reads==1,"exact single scheduler status read");
  if(case_id==1)ck(entry&&active&&permits==1&&keyboard==0&&retires==5&&pc==ENTRY_PC+1,"actual ordinary branch enters cold gate, no PC force");
  else ck(!entry&&!active&&permits==0&&keyboard==1&&retires==6&&pc==READ_PC+5,"ordinary no-offer/refusal key path");
  ck(fault==(case_id==2),"expected refusal only");
  $display("PASS exact actual CPU scheduler case %0d checks %0d retires %0d",case_id,checks,retires);$finish;
 end
endmodule
