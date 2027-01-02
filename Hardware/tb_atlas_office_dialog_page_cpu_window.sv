`timescale 1ns/1ps
module tb_atlas_office_dialog_page_cpu_window #(parameter bit LIFECYCLE=0);
 localparam integer BASE=26336,ENTRY=25000,ZERO_PC=25002,INDEX_PC=25004,DATA_PC=25006,
 STORE_PC=25008,READBACK_PC=25009,ACK_PC=25011,EXIT_PC=25012,STOP_PC=25014;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1,notice_live=1,gate_owned=1,irq_context=0;
 logic [253:0] context_value=254'h123;logic lifecycle_release=0,lifecycle_rearm=0;
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0;logic [14:0] cpu_pc=0;logic [2:0] selected_page=5;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;wire [15:0] window_rdata;
 wire stream_scope_live,stream_req_valid,stream_rsp_ready,capture_verified,fault;
 wire [6:0] stream_index;
 logic stream_req_ready=1,stream_rsp_valid=0,stream_complete=0;logic [15:0] stream_rsp_data=0;
 atlas_office_dialog_page_cpu_window #(.BASE(BASE),.ENTRY(ENTRY),.ZERO_PC(ZERO_PC),.INDEX_PC(INDEX_PC),
 .DATA_PC(DATA_PC),.STORE_PC(STORE_PC),.READBACK_PC(READBACK_PC),.ACK_PC(ACK_PC),.EXIT_PC(EXIT_PC),.STOP_PC(STOP_PC),.REARM_ENABLED(LIFECYCLE)) dut(.*);
 integer checks=0,acks=0,reqs=0;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit valid,input string msg);begin if(valid!==1'b1)$fatal(1,"%s state=%d pos=%d",msg,dut.state,dut.pos);checks++;end endtask
 task retire_event(input integer pc,input bit rd,wr,input integer addr,input [15:0] data);
 begin
  cpu_pc=pc;cpu_read_intent=rd;cpu_mem_write=wr;cpu_addr=addr;cpu_rdata=data;cpu_wdata=data;cpu_retire=1;#0.1;
  if(stream_req_valid)reqs++;
  if(stream_rsp_ready)acks++;
  tick;cpu_retire=0;cpu_read_intent=0;cpu_mem_write=0;#0.1;
 end endtask
 task restart;begin reset=1;tick;reset=0;cpu_rst=0;rom_trusted=1;hack_plus=1;code_protected=1;notice_live=1;gate_owned=1;irq_context=0;
  context_value=254'h123;selected_page=5;stream_req_ready=1;stream_rsp_valid=0;stream_rsp_data=0;stream_complete=0;
  reqs=0;acks=0;tick;ck(!capture_verified&&!stream_scope_live&&!fault,"reset unarmed");
 end endtask
 task enter;begin retire_event(ENTRY,0,0,0,0);ck(stream_scope_live&&!capture_verified&&!fault,"exact live entry");end endtask
 task start(input integer i);begin
  retire_event(ZERO_PC,1,0,3616+i,0);cpu_addr=BASE;#0.1;ck(window_rdata==1,"zero read permits index");
  retire_event(INDEX_PC,0,1,BASE+1,i);ck(reqs==i+1&&stream_index==i,"ordered request");
  stream_rsp_valid=1;stream_rsp_data=16'h8000+i;cpu_addr=BASE+2;#0.1;ck(window_rdata==stream_rsp_data,"actual data exposed only after request");
 end endtask
 task read_data;begin retire_event(DATA_PC,1,0,BASE+2,stream_rsp_data);cpu_addr=BASE+2;#0.1;ck(window_rdata==0,"data may only be read once");end endtask
 task full_word(input integer i);begin
  start(i);read_data;retire_event(STORE_PC,0,1,3616+i,stream_rsp_data);
  retire_event(READBACK_PC,1,0,3616+i,stream_rsp_data);retire_event(ACK_PC,0,1,BASE+3,i);
  ck(acks==i+1&&!fault&&!capture_verified,"ordered proof before final completion");stream_rsp_valid=0;
 end endtask
 task failed;begin ck(fault&&!capture_verified&&!stream_scope_live&&!stream_req_valid&&!stream_rsp_ready,"fault masks scope");
  cpu_addr=BASE+2;#0.1;ck(window_rdata==0,"data masked");retire_event(ENTRY,0,0,0,0);ck(fault&&!stream_scope_live,"no retry on fault");end endtask
 task complete_capture(input integer serial,ticket);begin
  context_value={64'd77,64'd88,16'd8,8'd1,8'd2,1'b1,1'b0,32'(serial),32'(ticket),9'd0,3'd4,16'd9};
  notice_live=1;gate_owned=1;selected_page=5;reqs=0;acks=0;stream_complete=0;
  enter;for(integer i=0;i<104;i++)full_word(i);stream_complete=1;selected_page=0;#0.1;
  ck(capture_verified,"actual completed proof");
 end endtask
 task release_and_rearm;begin
  lifecycle_release=1;tick;lifecycle_release=0;stream_complete=0;#0.1;
  ck(!capture_verified&&!stream_scope_live&&!fault,"trusted release retires capture ownership");
  retire_event(26000,0,1,3616,0);ck(!fault&&!capture_verified,"authorized downstream native scrub no capture fault");
  notice_live=0;gate_owned=0;tick;lifecycle_rearm=1;tick;lifecycle_rearm=0;#0.1;
  ck(!fault&&!capture_verified&&!stream_scope_live,"trusted clean rearm");
 end endtask
 initial begin
  if(LIFECYCLE)begin
   restart;complete_capture(1,1);release_and_rearm;complete_capture(2,2);release_and_rearm;
   notice_live=1;gate_owned=1;selected_page=5;retire_event(ENTRY,0,0,0,0);failed;
   restart;complete_capture(2,2);release_and_rearm;
   context_value[91:60]=3;notice_live=1;gate_owned=1;selected_page=5;retire_event(ENTRY,0,0,0,0);failed;
   restart;complete_capture(1,1);release_and_rearm;
   context_value[91:60]=2;context_value[59:28]=2;context_value[253:190]=78;notice_live=1;gate_owned=1;selected_page=5;retire_event(ENTRY,0,0,0,0);failed;
   restart;complete_capture(1,1);lifecycle_rearm=1;tick;lifecycle_rearm=0;failed;
   restart;context_value={64'd77,64'd88,16'd8,8'd1,8'd2,1'b1,1'b0,32'd1,32'd1,9'd0,3'd4,16'd9};
   enter;lifecycle_release=1;tick;lifecycle_release=0;failed;
   $display("PASS capture release/rearm: %0d checks",checks);$finish;
  end
  restart;code_protected=0;retire_event(ENTRY,0,0,0,0);ck(!stream_scope_live&&!capture_verified,"untrusted entry denied");
  restart;enter;retire_event(ZERO_PC,1,0,3616,1);failed;
  restart;enter;retire_event(ZERO_PC,1,0,3616,0);retire_event(INDEX_PC+1,0,1,BASE+1,0);failed;
  restart;enter;start(0);retire_event(DATA_PC,1,0,BASE+2,16'h9999);failed;
  restart;enter;start(0);read_data;retire_event(STORE_PC,0,1,3617,stream_rsp_data);failed;
  restart;enter;start(0);read_data;retire_event(STORE_PC,0,1,3616,stream_rsp_data^1);failed;
  restart;enter;start(0);read_data;retire_event(STORE_PC,0,1,3616,stream_rsp_data);retire_event(READBACK_PC,1,0,3616,0);failed;
  restart;enter;start(0);read_data;retire_event(STORE_PC,0,1,3616,stream_rsp_data);retire_event(READBACK_PC,1,0,3616,stream_rsp_data);retire_event(ACK_PC,0,1,BASE+3,1);failed;
  restart;enter;start(0);context_value^=1;#0.1;ck(!stream_scope_live&&window_rdata==0,"context loss immediately masked");tick;failed;
  restart;enter;start(0);irq_context=1;#0.1;ck(!stream_scope_live&&window_rdata==0,"IRQ immediately masked");tick;failed;
  restart;enter;start(0);selected_page=4;#0.1;ck(!stream_scope_live&&window_rdata==0,"foreign page immediately masked");tick;failed;
  restart;enter;start(0);stream_complete=1;ck(!capture_verified,"stage completion alone never proves native RAM");
  restart;enter;for(integer i=0;i<104;i++)full_word(i);
  ck(reqs==104&&acks==104&&!capture_verified,"complete native sequence still needs stage completion");
  stream_complete=1;#0.1;ck(capture_verified,"joint completed capture");
  // Actual page0 validator may read but never change the captured table.
  selected_page=0;retire_event(26000,1,0,3616,16'h8000);ck(capture_verified,"read-only parser allowed");
  cpu_retire=1;cpu_mem_write=1;cpu_addr=3616;cpu_pc=26001;#0.1;ck(!capture_verified,"unexpected page write masks immediately");tick;
  cpu_retire=0;cpu_mem_write=0;failed;
  $display("PASS independent native capture scope: %0d checks",checks);$finish;
 end
endmodule
