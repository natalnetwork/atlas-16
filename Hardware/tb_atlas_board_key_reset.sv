`timescale 1ns/1ps
// Board-only qualifier: compare actual emitted reset fanout input to
// independent edge-counting oracle. No raw device access in simulation.
module tb_atlas_board_key_reset;
  reg clk=0, run=1, key_n=1;
  wire qualified_key_n;
  atlas_board_key_reset dut(.clk(clk),.key_n(key_n),.qualified_key_n(qualified_key_n));
  always #10 if(run) clk=~clk;
  integer edges=0, checks=0, phase;
  always @(negedge key_n) edges=0;
  always @(posedge clk) if(!key_n) edges=0; else if(edges<3) edges=edges+1;
  task ck;
    #1; checks=checks+1;
    if(qualified_key_n !== (key_n && edges>=3))
      $fatal(1,"reset mismatch key=%b edges=%d output=%b",key_n,edges,qualified_key_n);
  endtask
  task tick;
    @(posedge clk); ck;
  endtask
  initial begin
    ck; repeat(3) tick; // power-on, then running
    for(phase=1;phase<19;phase=phase+1)begin
      @(negedge clk); #(phase); key_n=0; ck;
      #2;key_n=1;ck;
      repeat(2) tick;
      #2;key_n=0;ck; // bounce during release: restart all stages
      #2;key_n=1;ck;
      repeat(3) tick;
    end
    @(negedge clk);run=0; #3;key_n=0;ck;
    #13;key_n=1;ck; #90;ck; // stopped clock stays reset
    run=1; repeat(3) tick;
    $display("PASS board key qualified assertion/release: %0d checks",checks);$finish;
  end
  initial begin #20000;$fatal(1,"timeout");end
endmodule
