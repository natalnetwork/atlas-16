`timescale 1ns/1ps
module tb_atlas_native_office_intent_scope;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1,app_live=1,irq_context=0;
 logic [15:0] expected_owner=16'h1234;
 logic [7:0] expected_profile=1,expected_mode=2;
 logic expected_bank=0;
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0,bank_owned=0;
 logic [14:0] cpu_pc=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;
 logic notice_ack=0;logic [31:0] notice_serial=0;
 wire pending,bank,save,exhausted;
 wire [31:0] serial;wire [15:0] owner,key_sequence;wire [7:0] profile,mode;
 atlas_native_office_intent_scope #(.KEY_READ_PC(10),.KEY_STORE_PC(11),.KEY_SEQ_PC(12),.APP_KEY_PC(13),
   .APP_EVENT_PC(15),.APP_TOGGLE_PC(16),.APP_EXIT_PC(17),
   .OPEN1(20),.SAVE1(21),.OPEN2(22),.SAVE2(23),.OPEN3(24),.SAVE3(25)) dut(.*);
 int checks=0;logic [15:0] ks=0;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit okay,input string msg);begin if(okay!==1'b1)$fatal(1,"%s pending=%b serial=%d high=%d",msg,pending,serial,dut.serial_high);checks++;end endtask
 task event_step(input [14:0] pc,input bit rd,input bit wr,input [15:0] a,input [15:0] val);
  begin cpu_pc=pc;cpu_retire=1;cpu_read_intent=rd;cpu_mem_write=wr;cpu_addr=a;cpu_wdata=val;cpu_rdata=val;tick;
   cpu_retire=0;cpu_read_intent=0;cpu_mem_write=0;tick;end
 endtask
 task sample(input [15:0] key);begin event_step(10,1,0,24576,key);end endtask
 task store_key(input [15:0] key);begin event_step(11,0,1,25,key);end endtask
 task seq_step;begin ks++;event_step(12,0,1,24,ks);end endtask
 task enter_key;begin event_step(13,0,0,0,0);end endtask
 task consumed;begin event_step(14,0,1,156,ks);end endtask
 task marker(input integer pc);begin event_step(pc,0,0,0,0);end endtask
 task complete(input [15:0] key,input integer pc);begin sample(key);store_key(key);seq_step;enter_key;consumed;marker(pc);end endtask
 task deny(input string msg);begin ck(!pending&&serial==0&&owner==0&&profile==0&&mode==0&&key_sequence==0&&!bank&&!save,msg);end endtask
 task accept(input [31:0] id,input bit is_save);begin ck(pending&&serial==id&&owner==expected_owner&&profile==expected_profile&&mode==expected_mode&&bank==expected_bank&&save==is_save&&key_sequence==ks,"exact admitted notice");end endtask
 task ack(input [31:0] n);begin notice_serial=n;notice_ack=1;tick;notice_ack=0;tick;end endtask
 initial begin
  tick;reset=0;tick;
  marker(20);deny("direct marker");
  sample(145);store_key(146);seq_step;enter_key;consumed;marker(20);deny("mismatched keyboard");
  sample(146);event_step(9,0,1,25,146);seq_step;enter_key;consumed;marker(20);deny("wrong storage PC");
  sample(146);store_key(146);ks++;event_step(9,0,1,24,ks);enter_key;consumed;marker(20);deny("wrong sequence PC");
  sample(146);store_key(146);seq_step;consumed;marker(20);deny("no handler entry");
  sample(146);store_key(146);seq_step;enter_key;event_step(14,0,1,156,ks+1);marker(20);deny("wrong consumed sequence");
  complete(146,21);deny("mismatched action");
  complete(146,22);deny("mismatched profile");
  sample(146);expected_owner++;tick;expected_owner--;store_key(146);seq_step;enter_key;consumed;marker(20);deny("owner drift and rebound");
  sample(146);store_key(146);seq_step;expected_bank=1;tick;enter_key;consumed;marker(20);deny("bank drift mid event");expected_bank=0;
  sample(146);store_key(146);seq_step;enter_key;irq_context=1;tick;irq_context=0;consumed;marker(20);deny("IRQ interrupts sequence");
  sample(146);store_key(146);seq_step;enter_key;consumed;marker(15);marker(20);deny("other app event");
  bank_owned=1;complete(146,20);bank_owned=0;deny("unqualified bank transactions");
  complete(146,20);accept(1,0);marker(20);accept(1,0);
  ack(2);accept(1,0);ack(1);deny("exact ack");
  expected_profile=2;expected_mode=1;expected_bank=1;expected_owner=9;complete(147,23);accept(2,1);
  code_protected=0;#0.1;deny("code loss immediate");tick;code_protected=1;tick;deny("code rebound");
  complete(146,22);accept(3,0);rom_trusted=0;tick;rom_trusted=1;tick;deny("trust loss");
  complete(147,23);accept(4,1);ack(3);accept(4,1);ack(4);deny("old ack never rebinds");
  complete(146,22);accept(5,0);cpu_rst=1;tick;cpu_rst=0;tick;deny("CPU reset withdraws");
  complete(146,22);accept(6,0);ack(6);deny("serial survives CPU reset");
  expected_profile=3;expected_mode=2;ks=16'hffff;complete(147,25);accept(7,1);ck(key_sequence==0,"key sequence wrap");
  marker(16);deny("mode toggle clears");
  force dut.serial_high=32'hffffffff;tick;release dut.serial_high;
  complete(146,24);deny("exhausted serial refuses");ck(exhausted,"exhaustion sticky");
  code_protected=0;tick;code_protected=1;complete(146,24);deny("no revival after exhaustion");
  reset=1;tick;reset=0;tick;ck(!exhausted,"coordinated reset restarts generation");
  complete(146,24);accept(1,0);marker(17);deny("app exit clears");
  $display("PASS Office user-intent retired-source scope: %0d positive/negative checks",checks);$finish;
 end
endmodule
