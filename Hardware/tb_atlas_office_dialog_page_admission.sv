`timescale 1ns/1ps
module tb_atlas_office_dialog_page_admission #(parameter bit LIFECYCLE=0);
 localparam integer ENTRY=25000,CHOICE=25010,CANCEL=25012,DENIED=25014,SCRUB_WRITE=25018,SCRUB_READ=25019,TRAP=25030,CLOSE_OWNER_READ=25024,CLOSE_BANK_READ=25026;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1,notice_live=1,gate_owned=1,irq_context=0;
 logic [63:0] boot=77,generation=88;logic [15:0] owner=8,keyseq=9;logic [7:0] profile=1,mode=2;logic bank=1,save=0;
 logic [31:0] serial=1,ticket=1;logic [8:0] first=4;logic [2:0] rows=4;
 wire [253:0] context_value={boot,generation,owner,profile,mode,bank,save,serial,ticket,first,rows,keyseq};
 logic lifecycle_rearm=0;logic capture_verified=1,stage_release_accepted=0,cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0;
 logic [14:0] cpu_pc=0;logic [2:0] selected_page=0;logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;
 logic choice_pending=0,choice_canceled=0;logic [31:0] choice_serial=1,choice_ticket=1;logic [8:0] choice_index=5;
 logic result_ack=0;logic [31:0] ack_serial=1,ack_ticket=1;
 wire page_verified,release_allowed,choice_ack_allowed,cleaned,fault;
 atlas_office_dialog_page_admission #(.ENTRY(ENTRY),.CHOICE(CHOICE),.CANCEL(CANCEL),.DENIED(DENIED),
 .TRAP(TRAP),.SCRUB_WRITE(SCRUB_WRITE),.SCRUB_READ(SCRUB_READ),.CLOSE_OWNER_READ(CLOSE_OWNER_READ),.CLOSE_BANK_READ(CLOSE_BANK_READ),.REARM_ENABLED(LIFECYCLE)) dut(.*);
 integer checks=0;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit valid,input string msg);begin if(valid!==1'b1)$fatal(1,"%s state=%d pos=%d",msg,dut.state,dut.pos);checks++;end endtask
 task event_retire(input integer pc,input bit rd,wr,input integer addr,input [15:0] data);
 begin cpu_pc=pc;cpu_read_intent=rd;cpu_mem_write=wr;cpu_addr=addr;cpu_rdata=data;cpu_wdata=data;cpu_retire=1;#0.1;tick;
   cpu_retire=0;cpu_read_intent=0;cpu_mem_write=0;#0.1;end endtask
 task restart;begin reset=1;tick;reset=0;cpu_rst=0;rom_trusted=1;hack_plus=1;code_protected=1;notice_live=1;gate_owned=1;
  irq_context=0;boot=77;generation=88;owner=8;serial=1;ticket=1;selected_page=0;capture_verified=1;stage_release_accepted=0;choice_pending=0;choice_canceled=0;
  choice_serial=1;choice_ticket=1;choice_index=5;result_ack=0;ack_serial=1;ack_ticket=1;tick;ck(!page_verified&&!release_allowed&&!fault,"reset");
 end endtask
 task enter;begin
  cpu_pc=ENTRY;cpu_retire=1;#0.1;ck(page_verified&&!release_allowed,"entry offers exact provenance only");tick;cpu_retire=0;#0.1;
  ck(page_verified&&release_allowed&&!fault,"admitted stage release allowed");
 end endtask
 task release_stage;begin stage_release_accepted=1;tick;stage_release_accepted=0;capture_verified=0;#0.1;
  ck(page_verified&&!release_allowed,"latched provenance survives real stage scrub");
 end endtask
 task decide(input bit cancel);begin
  event_retire(cancel?CANCEL:CHOICE,0,0,0,0);choice_pending=1;choice_canceled=cancel;choice_index=cancel?511:5;
  tick;ck(page_verified&&!cleaned,"matching independent result");
 end endtask
 task scrub;begin
  for(integer i=0;i<115;i++)begin
   event_retire(SCRUB_WRITE,0,1,3616+i,0);
   event_retire(SCRUB_READ,1,0,3616+i,0);
   ck(cleaned==(i==114)&&!fault,"exact sequential scrub and readback");
  end
 end endtask
 task fail;begin ck(!page_verified&&!release_allowed&&!choice_ack_allowed&&fault,"sticky denial");end endtask
 task complete_and_rearm;begin
  enter;release_stage;decide(0);
  event_retire(CLOSE_OWNER_READ,1,0,3620,owner);event_retire(CLOSE_BANK_READ,1,0,3623,{15'd0,bank});
  ck(page_verified&&!fault,"exact native post-choice context reads");scrub;gate_owned=0;tick;
  result_ack=1;#0.1;ck(choice_ack_allowed,"trusted terminal ACK");tick;result_ack=0;choice_pending=0;notice_live=0;tick;
  lifecycle_rearm=1;tick;lifecycle_rearm=0;#0.1;ck(!page_verified&&!fault,"clean admission rearm");
 end endtask
 task newer(input integer s,t);begin serial=s;ticket=t;choice_serial=s;choice_ticket=t;ack_serial=s;ack_ticket=t;
  notice_live=1;gate_owned=1;capture_verified=1;
 end endtask
 initial begin
  if(LIFECYCLE)begin
   restart;complete_and_rearm;newer(2,2);complete_and_rearm;newer(2,3);event_retire(ENTRY,0,0,0,0);fail;
   restart;complete_and_rearm;newer(2,1);event_retire(ENTRY,0,0,0,0);fail;
   restart;complete_and_rearm;newer(2,2);generation=89;event_retire(ENTRY,0,0,0,0);fail;
   restart;enter;release_stage;decide(0);event_retire(CLOSE_OWNER_READ+1,1,0,3620,owner);fail;
   restart;enter;release_stage;decide(0);event_retire(CLOSE_OWNER_READ,1,0,3620,owner+1);fail;
   restart;enter;release_stage;decide(0);event_retire(CLOSE_BANK_READ,1,0,3623,0);fail;
   restart;enter;release_stage;decide(0);event_retire(SCRUB_WRITE,0,1,3616,0);event_retire(SCRUB_READ,1,0,3616,0);event_retire(CLOSE_OWNER_READ,1,0,3620,owner);fail;
   restart;enter;release_stage;lifecycle_rearm=1;tick;lifecycle_rearm=0;fail;
   restart;enter;release_stage;event_retire(DENIED,0,0,0,0);scrub;gate_owned=0;tick;notice_live=0;lifecycle_rearm=1;tick;lifecycle_rearm=0;fail;
   $display("PASS modal admission repeat/rearm: %0d checks",checks);$finish;
  end
  restart;capture_verified=0;event_retire(ENTRY,0,0,0,0);fail;
  restart;enter;capture_verified=0;#0.1;ck(!page_verified,"lost proof before release immediately masked");tick;fail;
  restart;enter;release_stage;event_retire(25004,0,1,3616,8);fail;
  restart;enter;release_stage;choice_pending=1;tick;fail;
  restart;enter;release_stage;event_retire(CHOICE,0,0,0,0);choice_pending=1;choice_index=8;tick;fail;
  restart;enter;release_stage;event_retire(CHOICE,0,0,0,0);choice_pending=1;choice_ticket=2;tick;fail;
  restart;enter;release_stage;decide(0);result_ack=1;tick;fail;
  restart;enter;release_stage;decide(0);event_retire(SCRUB_WRITE,0,1,3617,0);fail;
  restart;enter;release_stage;decide(0);event_retire(SCRUB_WRITE,0,1,3616,0);event_retire(SCRUB_READ,1,0,3616,1);fail;
  restart;enter;release_stage;decide(0);gate_owned=0;#0.1;ck(!page_verified,"premature gate release");tick;fail;
  restart;enter;release_stage;owner=9;#0.1;ck(!page_verified,"changed owner immediately masked");tick;fail;
  restart;enter;release_stage;irq_context=1;#0.1;ck(!page_verified,"IRQ immediately masked");tick;fail;
  restart;enter;release_stage;event_retire(TRAP,0,0,0,0);fail;
  for(integer c=0;c<2;c++)begin
   restart;enter;release_stage;decide(c);scrub;ck(page_verified&&cleaned,"provenance persists after scrub");
   gate_owned=0;tick;ck(page_verified&&cleaned&&!choice_ack_allowed,"closed page still holds exact decision");
   result_ack=1;#0.1;ck(choice_ack_allowed&&page_verified,"trusted matching ack after cleanup");tick;result_ack=0;choice_pending=0;#0.1;
   ck(!page_verified&&!choice_ack_allowed&&!fault,"consumed result");event_retire(ENTRY,0,0,0,0);ck(!page_verified,"no replay");
  end
  restart;enter;release_stage;event_retire(DENIED,0,0,0,0);ck(!page_verified&&!fault,"native parser denied no choice");
  scrub;gate_owned=0;tick;ck(!page_verified&&!choice_ack_allowed&&!fault,"denied page clean no result");
  $display("PASS native modal admission lifetime: %0d checks",checks);$finish;
 end
endmodule
