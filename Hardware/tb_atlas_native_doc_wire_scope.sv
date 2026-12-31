`timescale 1ns/1ps
// Source-only directed adversarial witness test. The next test connects
// actual linked CPU retirement traces and real transport handshakes.
module tb_atlas_native_doc_wire_scope;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1;
 logic owner_live=1,grant_active=1,irq_context=0;
 logic [15:0] expected_owner=8;
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0,bank_owned=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;
 logic [14:0] cpu_pc=0;
 logic [2:0] selected_page=3;
 logic mailbox_armed=1,mailbox_fenced=0,mailbox_submit_accepted=0,mailbox_ack_accepted=0;
 logic [2:0] mailbox_state=0;
 logic [8:0] mailbox_words=0;
 logic [31:0] mailbox_request_id=0;
 wire echo_scope,service_active;
 wire [2:0] scope;
 wire [31:0] native_version,delivered_request_id,witness_request_id;
 wire [15:0] native_owner,active_mode,active_bank,snapshot_owner,snapshot_mode,snapshot_bank,snapshot_length;
 wire marker,frozen,exclusive,scrubbed;
 atlas_native_doc_wire_scope dut(.*);
 integer checks=0,i;
 always #5 clk=~clk;
 task tick;begin @(posedge clk);#1;@(negedge clk);#1;end endtask
 task chk(input bit yes,input string why);begin
 if(yes!==1'b1)begin $display("FAIL %s scope=%d pc=%d marker=%b frozen=%b id=%d bad=%b counts=%d/%d",why,scope,cpu_pc,marker,frozen,delivered_request_id,dut.bad,dut.zero_count,dut.read_count);$fatal(1);end checks=checks+1;end endtask
 task at(input integer page,pc);begin selected_page=page;cpu_pc=pc;#1;end endtask
 task wr(input integer addr,val);begin cpu_retire=1;cpu_mem_write=1;cpu_addr=addr;cpu_wdata=val;tick;cpu_retire=0;cpu_mem_write=0;#1;end endtask
 task rd(input integer addr,val);begin cpu_retire=1;cpu_read_intent=1;cpu_addr=addr;cpu_rdata=val;tick;cpu_retire=0;cpu_read_intent=0;#1;end endtask
 task retire_pc(input integer p,pc);begin at(p,pc);cpu_retire=1;tick;cpu_retire=0;#1;end endtask
 task clear_fields;begin
 wr(3732,0);wr(3733,0);wr(3734,0);wr(3738,0);wr(3739,0);wr(3740,0);wr(3741,0);wr(3742,0);wr(3743,0);wr(3744,0);
 end endtask
 task fresh;begin
 reset=1;cpu_rst=0;rom_trusted=1;hack_plus=1;code_protected=1;owner_live=1;grant_active=1;irq_context=0;expected_owner=8;bank_owned=0;
 mailbox_fenced=0;mailbox_armed=1;mailbox_state=0;mailbox_words=0;mailbox_request_id=0;
 tick;reset=0;at(3,100);wr(2805,1);wr(2806,1);
 end endtask
 task begin_gate(input integer id_pc,input integer id_value);begin
 at(3,23343);wr(3526,10);wr(3525,22);at(6,25269);wr(3761,8);wr(3762,1);wr(3763,1);
 at(6,id_pc);wr(3760,id_value);
 at(5,27425);wr(3766,8);wr(3764,1);wr(3765,0);
 wr(3733,1);wr(3734,0);wr(3732,1);
 at(5,28000);
 for(i=0;i<512;i=i+1)wr(5500+i,i==0?16'h4141:0);
 wr(3739,2);wr(3740,8);wr(3741,1);wr(3742,0);wr(3743,1);wr(3744,1);wr(3738,1);
 at(5,29055);
 end endtask
 task build_frame(input integer kind,off);begin
 at(5,29163);wr(3773,kind);wr(3774,off);wr(3775,5);wr(3776,2);wr(3777,1);wr(3778,0);at(5,29634);
 end endtask
 task submit(input integer id,accepted);begin
 mailbox_state=1;mailbox_words=282;mailbox_submit_accepted=accepted;wr(26304,2);mailbox_submit_accepted=0;
 mailbox_state=2;mailbox_request_id=id;mailbox_words=282;tick;
 end endtask
 task ack(input integer accepted);begin
 mailbox_state=5;mailbox_words=62;mailbox_ack_accepted=accepted;wr(26304,3);mailbox_ack_accepted=0;
 mailbox_state=0;mailbox_words=0;#1;
 end endtask
 task scrub(input integer defect);begin
 retire_pc(5,28614);at(5,28616);wr(3738,0);
 at(5,28622);
 for(i=0;i<512;i=i+1)begin
  if(defect==1&&i==384)wr(5500+i+1,0);
  else wr(5500+i,defect==2&&i==21?1:0);
 end
 at(5,28635);
 for(i=0;i<512;i=i+1)begin
  if(!(defect==3&&i==511))rd(5500+i,defect==4&&i==21?1:0);
 end
 at(5,28680);clear_fields();
 retire_pc(5,28698);
 end endtask
 task release_setup(input integer defect);begin
 fresh();begin_gate(31786,1);build_frame(1,0);submit(1,1);ack(1);
 build_frame(1,512);submit(2,1);ack(1);
 scrub(defect);build_frame(2,1024);submit(3,1);
 end endtask
 task return_gate;begin
 at(5,30445);wr(3773,0);wr(3774,0);wr(3775,0);wr(3776,0);wr(3777,0);wr(3778,0);
 at(3,23440);wr(3526,0);wr(3525,0);wr(3761,0);wr(3762,0);wr(3763,0);
 retire_pc(3,23455);at(3,200);
 end endtask
 initial begin
 fresh();begin_gate(31786,1);
 chk(echo_scope&&!service_active&&scope==0,"exact authorized echo only; no host result");
 at(4,29055);chk(!echo_scope,"wrong page denied");at(5,29139);chk(!echo_scope,"end excluded");
 build_frame(1,0);chk(service_active&&scope==0,"CPU service only before actual submit");
 submit(1,1);chk(scope==1&&marker&&frozen&&exclusive&&!scrubbed&&native_version==1&&snapshot_owner==8&&snapshot_mode==1&&snapshot_bank==1&&snapshot_length==2,"submitted native capture");
 irq_context=1;at(3,900);chk(scope==1&&!service_active&&!echo_scope,"in-flight capture retained across timer IRQ; no guest IRQ MMIO");at(5,29690);chk(scope==1&&!service_active,"IRQ cannot use otherwise exact transport PC");tick;irq_context=0;
 at(5,29690);ack(1);chk(scope==0,"block ACK is not delivery");
 build_frame(1,512);submit(2,1);chk(scope==1,"second block");ack(1);chk(scope==0,"second block ACK is not release");
 scrub(0);build_frame(2,1024);chk(service_active&&scope==0,"verified scrub permits only release frame");
 submit(3,1);chk(scope==2&&scrubbed&&exclusive&&!marker&&!frozen&&snapshot_owner==0&&snapshot_length==0,"release scope after full verified scrub");
 ack(1);chk(scope==4&&exclusive&&scrubbed&&delivered_request_id==0,"mailbox ACK before gate return is draining only");
 at(5,30445);wr(3773,0);wr(3774,0);wr(3775,0);wr(3776,0);wr(3777,0);wr(3778,0);
 chk(scope==4&&exclusive,"draining survives native cleanup");
 at(3,23440);wr(3526,0);wr(3525,0);chk(scope==4&&!exclusive,"draining with gate cleared still no delivery");
 wr(3761,0);wr(3762,0);wr(3763,0);retire_pc(3,23455);at(3,200);
 chk(scope==3&&scrubbed&&!exclusive&&native_version==1&&delivered_request_id==3,"retained exact native delivery");
 repeat(20)tick;chk(scope==3,"visible after asynchronous host sampling delay");
 at(3,23343);wr(3526,10);chk(scope==0,"new gate clears prior delivery");
 // Rejected or forged role cannot present capture.
 fresh();begin_gate(31785,1);chk(!echo_scope,"wrong identity PC denied");build_frame(1,0);submit(1,1);chk(scope==0,"wrong identity denied");
 fresh();begin_gate(31786,0);bank_owned=1;at(6,31786);wr(3760,1);bank_owned=0;at(5,29055);chk(!echo_scope,"bank alias cannot prove identity");
 fresh();begin_gate(31786,0);chk(!echo_scope,"failed exact identity denied");build_frame(1,0);submit(1,1);chk(scope==0,"failed identity denied");
 fresh();begin_gate(31786,1);build_frame(1,0);submit(1,0);chk(scope==0,"unaccepted submit denied");
 fresh();begin_gate(31786,1);build_frame(1,0);wr(3775,1);submit(1,1);chk(scope==0,"wrong mode/bank field denied");
 fresh();begin_gate(31786,1);build_frame(1,0);wr(3777,2);submit(1,1);chk(scope==0,"wrong native version denied");
 fresh();begin_gate(31786,1);build_frame(1,0);wr(5500,9);submit(1,1);chk(scope==0,"snapshot write after ready denied");
 fresh();begin_gate(31786,1);build_frame(1,0);wr(14752,9);submit(1,1);chk(scope==0,"code modification after proof denied");
 fresh();begin_gate(31786,1);build_frame(1,0);submit(1,1);mailbox_request_id=2;#1;chk(scope==0,"pending request identity mismatch immediate");tick;mailbox_request_id=1;#1;chk(scope==0,"changed pending ID cannot reanimate proof");
 fresh();begin_gate(31786,1);build_frame(1,0);submit(1,1);grant_active=0;#1;chk(scope==0&&!service_active,"grant loss immediate");tick;grant_active=1;#1;chk(scope==0,"grant loss cannot reanimate proof");
 fresh();begin_gate(31786,1);build_frame(1,0);submit(1,1);expected_owner=9;#1;chk(scope==0,"wrong owner immediate");tick;expected_owner=8;#1;chk(scope==0,"owner replacement retires proof");
 fresh();begin_gate(31786,1);build_frame(1,0);submit(1,1);code_protected=0;#1;chk(scope==0,"code protection withdraws");tick;code_protected=1;#1;chk(scope==0,"code protection loss cannot restore proof");
 for(integer j=1;j<=4;j=j+1)begin
  release_setup(j);chk(scope==0,"wrong/missing scrub write/read denied");
 end
 release_setup(0);chk(scope==2,"clean release");ack(0);return_gate();chk(scope==0,"idle without accepted release ACK cannot deliver");
 release_setup(0);ack(1);mailbox_request_id=4;#1;chk(scope==0,"wrong release request ID denied");return_gate();chk(scope==0,"changed ID cannot deliver");
 release_setup(0);ack(1);return_gate();chk(scope==3,"second clean delivery");
 rom_trusted=0;#1;chk(scope==0,"ROM trust withdrawal immediate");tick;rom_trusted=1;#1;chk(scope==0,"ROM requalification needs fresh proof");
 release_setup(0);at(5,30635);chk(service_active,"exact native failure cancel permitted");at(5,30639);chk(!service_active,"cancel end excluded");retire_pc(3,23457);chk(scope==0,"native trap denies host witness");
 $display("PASS %0d independent directed document scope checks",checks);$finish;
 end
endmodule
