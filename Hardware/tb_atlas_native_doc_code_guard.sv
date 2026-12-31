`timescale 1ns/1ps
// Source-only directed gate/retired CPU store protection.
module tb_atlas_native_doc_code_guard;
 logic clk=0;always #5 clk=~clk;
 logic reset=1,cpu_rst=0,rom_trusted=1,policy_enable=1,hack_plus=1;
 logic owner_enabled=0,native_owner_live=0,grant_active=0,mailbox_armed=0;
 logic cpu_retire=0,cpu_mem_write=0,bank_owned=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0;
 wire protection_ready,code_locked,code_fault,allow_local_write;
 atlas_native_doc_code_guard dut(.*);
 integer checks=0;
 task tick;@(posedge clk);#1;endtask
 task ck(input logic ok,input string text);checks++;if(ok!==1'b1)$fatal(1,"%s",text);endtask
 task store(input [15:0] address,value,input bit bank=0,input bit retired=1);
  @(negedge clk);cpu_addr=address;cpu_wdata=value;cpu_mem_write=1;cpu_retire=retired;bank_owned=bank;tick;
  @(negedge clk);cpu_mem_write=0;cpu_retire=0;bank_owned=0;
 endtask
 initial begin
  repeat(3)tick;@(negedge clk);reset=0;tick;
  ck(protection_ready&&!code_locked&&!code_fault,"ready before owner, no lock");
  store(14752,16'h1234);ck(allow_local_write&&!code_fault,"ordinary loader allowed before lease");
  store(3526,10);ck(!code_locked,"unadmitted gate cannot lock");
  owner_enabled=1;native_owner_live=1;grant_active=1;mailbox_armed=1;
  store(3526,10,1);ck(!code_locked,"bank alias cannot lock");
  store(3526,10,0,0);ck(!code_locked,"nonretired store cannot lock");
  store(3526,9);ck(!code_locked,"other gate cannot lock");
  policy_enable=0;store(3526,10);ck(!code_locked&&!protection_ready,"policy denial");
  policy_enable=1;store(3526,10);ck(code_locked&&protection_ready,"exact admitted gate locks before compare");
  for(integer i=0;i<4;i++)begin
   @(negedge clk);case(i)
    0:cpu_addr=14751;1:cpu_addr=14752;2:cpu_addr=16231;3:cpu_addr=16232;
   endcase #1;ck(allow_local_write==(i==0||i==3),"exact code range protection");
  end
  store(14752,0,1);ck(!code_fault,"bank-owned alias is not local code write");
  store(14752,0,0,0);ck(!code_fault,"nonretired attempt does not latch fault");
  @(negedge clk);cpu_addr=14752;cpu_wdata=0;cpu_mem_write=1;cpu_retire=1;#1;
  ck(!allow_local_write,"offending local write blocked on same edge");tick;
  ck(code_fault&&!protection_ready&&code_locked,"write latches sticky revocation");
  @(negedge clk);cpu_mem_write=0;cpu_retire=0;
  store(3526,0);ck(code_fault&&code_locked,"guest clear cannot unlock");
  cpu_rst=1;tick;cpu_rst=0;ck(code_fault&&code_locked,"partial CPU reset cannot clear lifetime");
  native_owner_live=0;tick;ck(code_locked&&code_fault,"owner loss alone insufficient");
  grant_active=0;tick;ck(code_locked&&code_fault,"outstanding mailbox holds lock");
  mailbox_armed=0;tick;ck(code_locked&&code_fault,"owner permission still holds lock");owner_enabled=0;tick;ck(!code_locked&&!code_fault&&protection_ready,"joint inactive owner/grant/mailbox clears");
  store(16231,16'h1234);ck(allow_local_write,"next loader may update code");
  owner_enabled=1;native_owner_live=1;grant_active=1;mailbox_armed=1;store(3526,10);
  rom_trusted=0;tick;ck(!protection_ready&&code_locked,"ROM loss revokes ready, lock retained");
  reset=1;tick;ck(!code_locked&&!code_fault&&!protection_ready,"coordinated reset");
  $display("PASS native code guard %0d checks",checks);$finish;
 end
endmodule
