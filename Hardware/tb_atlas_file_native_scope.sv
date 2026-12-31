`timescale 1ns/1ps
module tb_atlas_file_native_scope;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,irq_context=0;
 logic cpu_retire=0,cpu_mem_write=0,bank_owned=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0,expected_owner=7;
 logic [14:0] cpu_pc=0;
 logic [2:0] selected_page=0;
 wire native_owner_valid,owner_live,service_active,echo_scope,pending_scope;
 wire [15:0] native_owner;
 integer checks=0;
 atlas_file_native_scope #(.ECHO_BEGIN_PC(25000),.ECHO_END_PC(25050),.Y_ECHO_BEGIN_PC(25100),.Y_ECHO_END_PC(25200),.PENDING_PC(20000)) dut(.*);
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input logic v,input string msg);checks++;if(v!==1'b1)$fatal(1,"%s",msg);endtask
 task put(input [15:0] addr,data,input bit retired=1,input bit bank=0);
  begin cpu_addr=addr;cpu_wdata=data;cpu_retire=retired;cpu_mem_write=1;bank_owned=bank;tick;cpu_retire=0;cpu_mem_write=0;bank_owned=0;end
 endtask
 task own;begin
  put(3521,2);put(3254,1);put(3527,7);put(3610,7);put(3611,7);put(3529,1);put(2805,1);
 end endtask
 initial begin
  tick;reset=0;own;ck(native_owner_valid&&owner_live&&native_owner==7,"committed native owner");
  expected_owner=8;#1;ck(native_owner_valid&&!owner_live,"independent expected owner");expected_owner=7;
  put(3610,9,0);put(3611,9,1,1);ck(owner_live,"no mirror on nonretired or bank writes");
  put(9926,1);ck(!owner_live,"overlap disables owner");put(9926,0);ck(owner_live,"restored native owner");
  put(2805,2);ck(!owner_live,"mode mismatch");put(3529,2);ck(owner_live,"authorized mode");
  put(3526,6);put(3525,12);selected_page=5;cpu_pc=25000;#1;ck(service_active&&!echo_scope,"file bank scope");
  irq_context=1;#1;ck(!service_active&&owner_live,"IRQ suppresses scope, not owner");irq_context=0;
  selected_page=4;#1;ck(!service_active,"wrong overlay page");selected_page=5;cpu_pc=24000;#1;ck(!service_active,"wrong ROM window");
  cpu_pc=20000;put(3616,1);put(3617,4);put(3524,5);ck(pending_scope,"fixed pending PC");
  cpu_pc=20001;#1;ck(!pending_scope,"wrong pending PC");
  put(3616,0);put(3617,0);put(3526,9);put(3525,17);put(3640,3);put(3653,2);put(3654,1);put(3659,0);
  selected_page=7;cpu_pc=25000;#1;ck(echo_scope,"initial BEGIN scope");
  put(3653,5);ck(echo_scope,"initial SAVE scope");
  put(3653,6);ck(!echo_scope,"stream cannot initial BEGIN");put(3653,2);
  cpu_pc=25050;#1;ck(!echo_scope,"exclusive upper bound");cpu_pc=25001;irq_context=1;#1;ck(!echo_scope,"IRQ no echo");irq_context=0;
  put(3659,1);put(3653,6);put(3525,21);cpu_pc=25110;#1;ck(echo_scope,"actual continuation role");
  put(3653,5);ck(!echo_scope,"wrong role");put(3525,18);ck(echo_scope,"verified reply followup");
  put(3653,2);ck(!echo_scope,"BEGIN-only cannot followup");put(3653,6);ck(echo_scope,"stream followup");
  put(3654,0);ck(!echo_scope,"unprepared job");put(3654,1);put(3640,2);ck(!echo_scope,"uncommitted stage");put(3640,3);
  hack_plus=0;#1;ck(!native_owner_valid&&!owner_live&&!echo_scope,"classic mode denied");hack_plus=1;
  cpu_rst=1;#1;ck(!native_owner_valid&&!owner_live&&!echo_scope,"reset immediately masks");tick;cpu_rst=0;ck(!owner_live,"reset invalidates retained mirror");
  own;ck(owner_live,"new committed proof");rom_trusted=0;#1;ck(!owner_live,"untrusted image");tick;own;rom_trusted=1;#1;ck(!owner_live&&!echo_scope,"untrusted writes cannot seed mirror");own;ck(owner_live,"new verified proof");
  $display("PASS DOS2ad native scope %0d checks",checks);$finish;
 end
endmodule
