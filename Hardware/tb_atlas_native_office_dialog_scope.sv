`timescale 1ns/1ps
module tb_atlas_native_office_dialog_scope;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1,modal_live=1,notice_pending=1,page_verified=1,gate_owned=1,present_proven=1,irq_context=0;
 logic [31:0] expected_serial=1,expected_ticket=32'h12345678;
 logic [15:0] expected_owner=77;
 logic [7:0] expected_profile=1,expected_mode=2;logic expected_bank=0,expected_save=0;
 logic [8:0] expected_first=12;logic [2:0] expected_rows=4;
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0;
 logic [14:0] cpu_pc=0;logic [2:0] selected_page=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;
 logic result_ack=0;logic [31:0] ack_serial=0,ack_ticket=0;
 wire pending,canceled,save,active,visible,bank;
 wire [31:0] serial,ticket;wire [15:0] owner;wire [7:0] profile,mode;wire [8:0] index;
 atlas_native_office_dialog_scope #(.ENTRY(25001),.VALID_START(25002),.VALID_OK(25003),.INIT_SELECTED(25004),.PRESENTED(25005),
  .KEY_SAMPLE(25006),.UP_WRITE(25007),.DOWN_WRITE(25008),.CHOICE(25009),.CANCEL(25010),.DENIED(25011),.TRAP(25012)) dut(.*);
 int checks=0;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s active=%b visible=%b pending=%b index=%d",msg,active,visible,pending,index);checks++;end endtask
 task ev(input [14:0] pc,input bit rd,input bit wr,input [15:0] a,input [15:0] value);
  begin cpu_retire=1;cpu_read_intent=rd;cpu_mem_write=wr;cpu_pc=pc;cpu_addr=a;cpu_wdata=value;cpu_rdata=value;tick;
   cpu_retire=0;cpu_read_intent=0;cpu_mem_write=0;tick;end
 endtask
 task mark(input [14:0] p);ev(p,0,0,0,0);endtask
 task key(input [15:0] k);ev(25006,1,0,24576,k);endtask
 task enter;begin mark(25001);ev(25002,0,1,3724,0);ev(25003,0,1,3724,1);ev(25004,0,1,3726,0);mark(25005);end endtask
 task next_job;begin expected_serial++;expected_ticket++;tick;gate_owned=1;end endtask
 task ack(input [31:0] s,input [31:0] t);begin result_ack=1;ack_serial=s;ack_ticket=t;tick;result_ack=0;tick;end endtask
 task deny(input string msg);ck(!pending&&serial==0&&ticket==0&&owner==0&&profile==0&&mode==0&&index==0&&!bank&&!save&&!canceled,msg);endtask
 task accept(input bit cancel,input [8:0] selected);ck(pending&&serial==expected_serial&&ticket==expected_ticket&&owner==expected_owner&&profile==expected_profile&&mode==expected_mode&&bank==expected_bank&&save==expected_save&&canceled==cancel&&index==selected,"exact proposal");endtask
 initial begin
  tick;reset=0;tick;
  mark(25009);deny("direct decision");
  enter;ck(active&&visible,"validated visible");key(128);mark(25009);deny("held opening key cannot select");
  next_job;enter;key(0);key(133);ev(25008,0,1,3726,1);ck(!visible,"selection redraw pending");mark(25005);key(133);ev(25008,0,1,3726,2);deny("held key cannot move twice");
  next_job;enter;key(0);key(133);ev(25008,0,1,3726,1);mark(25005);key(0);key(128);mark(25009);accept(0,13);
  ack(1,expected_ticket);accept(0,13);ack(expected_serial,1);accept(0,13);gate_owned=0;tick;accept(0,13);ack(expected_serial,expected_ticket);deny("ack consumes proposal only");
  gate_owned=1;enter;key(0);key(128);mark(25009);deny("spent serial cannot reopen");
  next_job;enter;key(0);key(131);ev(25007,0,1,3726,65535);deny("underflow");
  next_job;enter;key(0);key(133);ev(25007,0,1,3726,1);deny("wrong retired write PC");
  next_job;enter;key(0);key(128);irq_context=1;tick;irq_context=0;mark(25009);deny("IRQ breaks partial proof");
  next_job;enter;key(0);key(128);expected_owner++;tick;expected_owner--;mark(25009);deny("owner rebound invalid");
  next_job;enter;key(0);key(128);ev(24999,0,1,3660,99);mark(25009);deny("page mutation invalid");
  next_job;mark(25001);ev(25004,0,1,3726,0);mark(25005);key(0);key(128);mark(25009);deny("missing validation");
  next_job;present_proven=0;enter;key(0);key(128);mark(25009);deny("no presentation proof");present_proven=1;
  next_job;enter;key(0);ev(25006,1,0,123,128);mark(25009);deny("wrong keyboard address");
  next_job;enter;key(0);ev(24999,1,0,24576,128);mark(25009);deny("wrong keyboard PC");
  next_job;enter;key(0);key(128);expected_ticket++;tick;expected_ticket--;mark(25009);deny("ticket drift");
  next_job;enter;key(0);key(128);gate_owned=0;mark(25009);deny("gate lost before choice");
  next_job;enter;key(0);key(128);selected_page=1;tick;selected_page=0;mark(25009);deny("page drift");
  next_job;enter;key(0);key(128);rom_trusted=0;tick;rom_trusted=1;mark(25009);deny("ROM trust dip");
  enter;key(0);key(128);mark(25009);deny("trust dip cannot replay spent serial");
  next_job;expected_rows=1;enter;key(0);key(133);ev(25008,0,1,3726,1);deny("row upper bound");
  next_job;expected_rows=0;expected_first=0;enter;key(0);key(128);mark(25009);deny("empty page no choice");
  next_job;expected_save=1;enter;key(0);key(140);mark(25010);accept(1,9'h1ff);
  page_verified=0;tick;page_verified=1;deny("catalog loss masks held result");
  next_job;expected_rows=4;expected_first=252;enter;key(0);key(128);mark(25009);accept(0,252);
  cpu_rst=1;tick;cpu_rst=0;tick;deny("CPU reset revokes");
  enter;key(0);key(128);mark(25009);deny("CPU reset does not reuse serial");
  next_job;enter;key(0);key(140);mark(25010);accept(1,9'h1ff);
  mark(25010);deny("duplicate decision cannot be replayed");
  reset=1;tick;reset=0;tick;expected_serial=1;enter;key(0);key(128);mark(25009);accept(0,252);
  $display("PASS Office modal retired choice scope: %0d checks",checks);$finish;
 end
endmodule
