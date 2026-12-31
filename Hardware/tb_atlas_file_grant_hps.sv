`timescale 1ns/1ps
// Source-only grant crossing test: HPS-relative register transactions,
// independently witnessed CPU transport identity, actual read-only echo.
module tb_atlas_file_grant_hps;
 parameter integer H_HALF=3,C_HALF=5;
 logic h_clk=0,cpu_clk=0,cpu_run=1,reset=0,h_access=1,cpu_rst=0;
 always #H_HALF h_clk=~h_clk;
 always #C_HALF if(cpu_run)cpu_clk=~cpu_clk;else cpu_clk=0;
 logic transport_live=0,armed=0,fenced=0;
 logic [63:0] transport_boot=64'h0123456789abcdef,transport_lease=64'hfedcba9876543210;
 logic [15:0] transport_owner=16'h1234;
 logic [4:0] avs_address=0;
 logic avs_read=0,avs_write=0;
 logic [3:0] avs_byteenable=15;
 logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;
 wire avs_waitrequest;
 logic hack_plus=1,native_scope=1,irq_context=0,cpu_select=1,cpu_read_intent=1,cpu_write_intent=0;
 logic [2:0] cpu_offset=0;
 wire [15:0] cpu_rdata;
 wire grant_active,host_quiescent,host_grant_active;
 integer checks=0,grants=0;
 logic prev_active=0;
 always @(posedge cpu_clk)begin
  if(reset)prev_active<=0;
  else begin if(grant_active&&!prev_active)grants<=grants+1;prev_active<=grant_active;end
 end
 atlas_file_grant_hps dut(.*);
 task ck(input logic ok,input string what);
  begin checks++;if(ok!==1'b1)$fatal(1,"%s checks=%0d at %0t",what,checks,$time);end
 endtask
 task hw(input [4:0] addr,input [31:0] value,input [3:0] bytes=15);
  begin @(negedge h_clk);avs_address=addr;avs_writedata=value;avs_byteenable=bytes;avs_write=1;avs_read=0;
   @(posedge h_clk);#1;ck(!avs_waitrequest,"register writes are accepted");avs_write=0;
  end
 endtask
 task hr(input [4:0] addr,output [31:0] value,input [3:0] bytes=15);
  begin @(negedge h_clk);avs_address=addr;avs_byteenable=bytes;avs_read=1;avs_write=0;#1;
   ck(!avs_waitrequest,"register reads do not stall");value=avs_readdata;if(addr==1&&bytes==15&&value[6]!==host_quiescent)$fatal(1,"AFGE quiet witness differs from status");@(posedge h_clk);#1;avs_read=0;
  end
 endtask
 task wait_status(input [31:0] mask,want);
  reg[31:0] st;integer tries;
  begin tries=0;hr(1,st);while((st&mask)!==want&&tries<100)begin hr(1,st);tries++;end
   ck((st&mask)===want,$sformatf("status mask=%h expected=%h got=%h",mask,want,st));
  end
 endtask
 task stop;
  begin hw(18,1);wait_status(32'h270,32'h070);ck(!grant_active&&!host_grant_active,"stopped and drained");end
 endtask
 task resume;
  begin hw(19,32'h434c5221);hw(18,0);wait_status(32'h3a,32'h2);end
 endtask
 task stage(input [63:0] boot,lease,input [15:0] owner,input [31:0] epoch,output [31:0] seq);
  begin hr(2,seq);hw(8,seq);hw(9,boot[31:0]);hw(10,boot[63:32]);hw(11,lease[31:0]);hw(12,lease[63:32]);hw(13,{16'b0,owner});hw(14,epoch);end
 endtask
 task reply(input [31:0] seq,input bit accepted,input [31:0] epoch);
  reg[31:0] data;
  begin wait_status(4,4);ck(!host_grant_active,"no HPS active association before exact reply ACK");hr(20,data);ck(data==seq,"exact sequence ack");hr(21,data);ck(data=={31'b0,accepted},"accepted-edge result");
   hr(22,data);ck(data==(accepted?transport_boot[31:0]:32'd0),"accepted boot low");
   hr(23,data);ck(data==(accepted?transport_boot[63:32]:32'd0),"accepted boot high");
   hr(24,data);ck(data==(accepted?transport_lease[31:0]:32'd0),"accepted lease low");
   hr(25,data);ck(data==(accepted?transport_lease[63:32]:32'd0),"accepted lease high");
   hr(26,data);ck(data==(accepted?{16'b0,transport_owner}:32'd0),"accepted owner");
   hr(27,data);ck(data==(accepted?epoch:32'd0),"accepted epoch");
   hw(17,seq);wait_status(32'h186,2);
   if(accepted)begin wait_status(32'h200,32'h200);ck(host_grant_active,"HPS association only after actual accepted grant ACK");end
  end
 endtask
 task offer(input [63:0] boot,lease,input [15:0] owner,input [31:0] epoch,input bit accepted);
  reg[31:0] seq;
  begin stage(boot,lease,owner,epoch,seq);hw(16,32'h474f2121);reply(seq,accepted,epoch);end
 endtask
 task er(input [2:0] offset,input [15:0] wanted);
  begin @(negedge cpu_clk);cpu_offset=offset;#1;ck(cpu_rdata===wanted,$sformatf("echo[%0d]=%h expected %h",offset,cpu_rdata,wanted));end
 endtask
 task hidden;begin for(integer i=0;i<8;i++)er(i,0);end endtask
 task echoed(input [31:0] epoch);
  begin er(0,1);er(1,transport_owner);er(2,transport_boot[15:0]);er(3,transport_boot[31:16]);
   er(4,transport_boot[47:32]);er(5,transport_boot[63:48]);er(6,epoch[15:0]);er(7,epoch[31:16]);end
 endtask
 reg[31:0] data,seq;
 integer base_grants;
 initial begin
  #1;reset=1;repeat(4)@(posedge h_clk);@(negedge h_clk);reset=0;
  wait_status(32'h270,32'h070);hr(0,data);ck(data==32'h41464745,"AFGE capability");resume;
  offer(transport_boot,transport_lease,transport_owner,1,0);hidden;
  transport_live=1;offer(transport_boot,transport_lease,transport_owner,1,0);hidden;
  armed=1;fenced=1;offer(transport_boot,transport_lease,transport_owner,1,0);hidden;fenced=0;
  offer(transport_boot^1,transport_lease,transport_owner,1,0);hidden;
  offer(transport_boot,transport_lease^1,transport_owner,1,0);hidden;
  offer(transport_boot,transport_lease,transport_owner^1,1,0);hidden;
  offer(transport_boot,transport_lease,transport_owner,0,0);hidden;
  offer(transport_boot,transport_lease,transport_owner,32'h12345678,1);echoed(32'h12345678);
  offer(transport_boot,transport_lease,transport_owner,32'h12345679,0);echoed(32'h12345678);
  native_scope=0;hidden;native_scope=1;irq_context=1;hidden;irq_context=0;
  cpu_write_intent=1;hidden;cpu_write_intent=0;hack_plus=0;hidden;hack_plus=1;
  cpu_select=0;hidden;cpu_select=1;cpu_read_intent=0;hidden;cpu_read_intent=1;
  stop;hidden;resume;
  offer(transport_boot,transport_lease,transport_owner,32'h12345678,0);hidden;
  offer(transport_boot,transport_lease,transport_owner,32'h12345679,1);echoed(32'h12345679);
  @(negedge cpu_clk);cpu_rst=1;#1;ck(!grant_active,"cpu reset masks grant immediately");
  repeat(2)@(posedge cpu_clk);@(negedge cpu_clk);cpu_rst=0;
  wait_status(32'h400,32'h400);stop;resume;
  offer(transport_boot,transport_lease,transport_owner,32'h12345679,0);hidden;
  offer(transport_boot,transport_lease,transport_owner,32'h1234567a,1);echoed(32'h1234567a);
  @(negedge cpu_clk);transport_owner^=1;#1;ck(!grant_active,"independent owner loss masks grant");
  repeat(2)@(posedge cpu_clk);@(negedge cpu_clk);transport_owner^=1;
  offer(transport_boot,transport_lease,transport_owner,32'h1234567a,0);hidden;
  // Partial staged command, duplicate word and stale ACK all fail
  // closed. Recovery requires stopped and drained + explicit clear.
  hr(2,seq);hw(8,seq);hw(16,32'h474f2121);wait_status(32'h278,32'h078);hidden;resume;
  hr(2,seq);hw(8,seq);hw(8,seq);wait_status(32'h278,32'h078);resume;
  hr(2,seq);hw(8,seq+1);hw(9,transport_boot[31:0]);hw(10,transport_boot[63:32]);
  hw(11,transport_lease[31:0]);hw(12,transport_lease[63:32]);hw(13,{16'b0,transport_owner});hw(14,32'h1234567b);
  hw(16,32'h474f2121);wait_status(32'h278,32'h078);hidden;resume;
  hw(8,1,4'b0011);wait_status(32'h278,32'h078);resume;
  stage(transport_boot,transport_lease,transport_owner,32'h1234567b,seq);hw(16,32'h474f2121);
  wait_status(4,4);hw(17,seq+1);wait_status(32'h278,32'h078);hidden;resume;
  offer(transport_boot,transport_lease,transport_owner,32'h1234567b,0);hidden;
  // Stop while an offer is in flight: paused CPU sees stop before
  // consuming the queued offer. No briefly visible stale grant.
  base_grants=grants;@(negedge cpu_clk);cpu_run=0;
  stage(transport_boot,transport_lease,transport_owner,32'h1234567c,seq);hw(16,32'h474f2121);
  hw(18,1);repeat(5)@(posedge h_clk);cpu_run=1;
  wait_status(32'h270,32'h070);hidden;ck(grants==base_grants,"late stopped offer cannot install");resume;
  // CPU reset while offer queued: old HPS request must not install
  // after CPU restarts, even if external witness mistakenly stayed up.
  base_grants=grants;@(negedge cpu_clk);cpu_run=0;
  stage(transport_boot,transport_lease,transport_owner,32'h1234567c,seq);hw(16,32'h474f2121);
  cpu_rst=1;cpu_run=1;@(posedge cpu_clk);@(negedge cpu_clk);cpu_rst=0;
  wait_status(4,4);hr(21,data);ck(data==0,"queued offer across CPU reset denied");
  hw(17,seq);wait_status(32'h400,32'h400);hidden;
  ck(grants==base_grants,"CPU reset did not permit stale install");stop;resume;
  offer(transport_boot,transport_lease,transport_owner,32'h1234567c,1);echoed(32'h1234567c);
  @(negedge h_clk);h_access=0;repeat(6)@(posedge cpu_clk);#1;ck(!grant_active,"HPS access loss revokes");
  @(negedge h_clk);h_access=1;wait_status(32'h278,32'h078);hidden;resume;
  offer(transport_boot,transport_lease,transport_owner,32'h1234567c,0);hidden;
  offer(transport_boot,transport_lease,transport_owner,32'h1234567d,1);echoed(32'h1234567d);stop;
  // Global reset discards every stage/ack; durable fresh boot belongs
  // to the external trusted supervisor.
  reset=1;#1;ck(!grant_active,"global reset hides");repeat(5)@(posedge h_clk);@(negedge h_clk);reset=0;
  transport_boot=64'habcdef0123456789;transport_lease=64'h1111222233334444;
  wait_status(32'h270,32'h070);resume;
  offer(transport_boot,transport_lease,transport_owner,1,1);echoed(1);stop;
  $display("PASS DOS2ab grant HPS ratio %0d:%0d checks=%0d grants=%0d",H_HALF,C_HALF,checks,grants);$finish;
 end
endmodule
