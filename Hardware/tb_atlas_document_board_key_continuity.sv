`timescale 1ns/1ps
// Board-level reset qualifier + actual sticky configuration lifetime monitor.
// A sub-cycle KEY0 event must be retained even with the guardian clock stopped.
module tb_atlas_document_board_key_continuity;
 localparam N=19;
 reg clk=0;
 reg [N-1:0] key_n={N{1'b1}},host_reset={N{1'b1}},cpu_reset={N{1'b1}},request=0;
 wire [N-1:0] qualified,release_seen,sticky_loss,valid;
 genvar i;
 generate for(i=0;i<N;i=i+1)begin:units
  atlas_board_key_reset q(.clk(clk),.key_n(key_n[i]),.qualified_key_n(qualified[i]));
  atlas_fpga_continuity_guard guard(.clock(clk),.host_reset_async(host_reset[i]),.cpu_reset_async(cpu_reset[i]),
     .external_loss_async(!qualified[i]),.arm_request(request[i]),.release_seen(release_seen[i]),.sticky_loss(sticky_loss[i]),.valid(valid[i]));
 end endgenerate
 integer checks=0;
 task automatic ck(input logic yes,input string why);begin checks++;if(yes!==1'b1)$fatal(1,"%s t=%0t",why,$time);end endtask
 task automatic ticks(input integer n);repeat(n)begin #8 clk=1;#8 clk=0;#1;end endtask
 initial begin
  #1;ck(qualified==0&&valid==0,"configuration forces key reset and no authority");
  ticks(5);ck(qualified=={N{1'b1}},"qualified key released after clock edges");
  host_reset=0;cpu_reset=0;ticks(8);ck(release_seen=={N{1'b1}},"joint reset release witnessed");
  request={N{1'b1}};ticks(2);ck(valid=={N{1'b1}},"fresh arm after real release");
  // No active clock edge during these varying-duration pulses; each
  // qualifier has to hold through the complete release chain.
  for(integer k=0;k<N;k++)begin
   #1;key_n[k]=0;#1;ck(!qualified[k]&&!valid[k]&&sticky_loss[k],"async board loss immediately denies and latches");
   #(k%7+1);key_n[k]=1;#1;ck(!qualified[k]&&!valid[k]&&sticky_loss[k],"pulse stretched without clock");
   ticks(2);ck(!qualified[k]&&!valid[k],"no premature release");
   ticks(1);ck(qualified[k]&&!valid[k]&&sticky_loss[k],"qualified release cannot restore authority");
   if(k<N-1)ck(valid[k+1],"unrelated monitor remains valid");
  end
  request=0;ticks(2);request={N{1'b1}};ticks(4);ck(valid==0&&sticky_loss=={N{1'b1}},"all sticky losses resist rearm");
  $display("PASS %0d reset/continuity composition checks",checks);$finish;
 end
 initial begin #20000;$fatal(1,"timeout");end
endmodule
