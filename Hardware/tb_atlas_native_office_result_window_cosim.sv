`timescale 1ns/1ps
// Source-only HPS window independent context fixture.
module tb_atlas_native_office_result_window_cosim #(parameter integer H=7,C=5);
 logic h_clk=0,c_clk=0,reset=1,h_access=1,h_live=1,c_live=1;
 always #H h_clk=~h_clk;
 always #C c_clk=~c_clk;
 logic [225:0] h_context=0,c_context=0,c_result_context=0;
 logic c_notice_pending=0,c_result_pending=0,c_native_clean=0,c_gate_free=0,c_canceled=0;
 logic [8:0] c_index=0;
 logic [3:0] avs_address=0,avs_byteenable=15;
 logic avs_read=0,avs_write=0;logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,c_drained,h_nonce_fresh,c_nonce_fresh,h_closed_drained,h_fenced;
 atlas_native_office_result_window dut(.*);
 integer rc;reg [63:0] op,a,b,c,d;reg [31:0] val;
 initial begin
  repeat(4)@(posedge h_clk);@(negedge h_clk);reset=0;
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
   @(negedge h_clk);#0.1;val=0;
   case(op)
    0:begin avs_address=a;avs_read=1;#0.1;val=avs_readdata;end
    1:begin avs_address=a;avs_writedata=b;avs_write=1;end
    2:h_context={a,b,c[15:0],c[23:16],c[31:24],c[32],c[33],d};
    3:c_context={a,b,c[15:0],c[23:16],c[31:24],c[32],c[33],d};
    4:c_result_context={a,b,c[15:0],c[23:16],c[31:24],c[32],c[33],d};
    5:begin {h_access,h_live,c_live,c_notice_pending,c_result_pending,c_native_clean,c_gate_free}=a[6:0];c_canceled=b[9];c_index=b[8:0];end
    6:begin reset=1;repeat(4)@(posedge h_clk);@(negedge h_clk);reset=0;end
    7:repeat(a)@(posedge h_clk);
    8:begin avs_address=a;avs_writedata=b;avs_write=1;avs_byteenable=c;end
    9:val={26'd0,h_fenced,h_closed_drained,c_nonce_fresh,h_nonce_fresh,c_drained,h_drained};
    10:begin avs_address=a;avs_read=1;avs_byteenable=b;#0.1;val=avs_readdata;end
    default:$fatal(1,"unknown fixture command");
   endcase
   @(posedge h_clk);#0.1;
   $display("R %h %h %h",val,h_drained,c_drained);$fflush();
   avs_read=0;avs_write=0;avs_byteenable=15;
   rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $finish;
 end
endmodule
