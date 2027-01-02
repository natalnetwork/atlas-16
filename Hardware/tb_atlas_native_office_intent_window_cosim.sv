`timescale 1ns/1ps
// Explicit independent test contexts, not a deployed bus or physical map.
module tb_atlas_native_office_intent_window_cosim;
 logic h_clk=0,c_clk=0,reset=1,h_access=1,h_live=1,c_live=1;
 always #7 h_clk=~h_clk;
 always #5 c_clk=~c_clk;
 logic [63:0] h_boot=0,h_generation=0,c_boot=0,c_generation=0;
 logic [15:0] h_owner=0,c_owner=0,c_notice_owner=0,c_notice_sequence=0;
 logic [7:0] h_profile=0,h_mode=0,c_profile=0,c_mode=0,c_notice_profile=0,c_notice_mode=0;
 logic h_bank=0,c_bank=0,c_notice_bank=0,c_notice_save=0,c_notice_pending=0;
 logic [31:0] c_notice_serial=0;
 logic [3:0] avs_address=0,avs_byteenable=15;
 logic avs_read=0,avs_write=0;
 logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,c_drained,h_nonce_fresh,c_nonce_fresh;
 atlas_native_office_intent_window dut(.*);
 integer rc;reg [63:0] op,a,b,c,d;reg [31:0] val;
 initial begin
  repeat(4)@(posedge h_clk);@(negedge h_clk);reset=0;
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
    @(negedge h_clk);#0.1;val=0;
    case(op)
     0:begin avs_address=a;avs_read=1;#0.1;val=avs_readdata;end
     1:begin avs_address=a;avs_writedata=b;avs_write=1;end
     2:begin h_boot=a;h_generation=b;h_owner=c[15:0];h_profile=c[23:16];h_mode=c[31:24];h_bank=c[32];end
     3:begin c_boot=a;c_generation=b;c_owner=c[15:0];c_profile=c[23:16];c_mode=c[31:24];c_bank=c[32];end
     4:begin c_notice_owner=a[15:0];c_notice_profile=a[23:16];c_notice_mode=a[31:24];c_notice_bank=a[32];c_notice_pending=a[33];c_notice_save=a[34];c_notice_serial=b;c_notice_sequence=c;end
     5:begin h_access=a[0];h_live=a[1];c_live=a[2];end
     6:begin reset=1;repeat(4)@(posedge h_clk);@(negedge h_clk);reset=0;end
     7:repeat(a)@(posedge h_clk);
     8:begin avs_address=a;avs_writedata=b;avs_write=1;avs_byteenable=c;end
     9:val={28'd0,c_nonce_fresh,h_nonce_fresh,c_drained,h_drained};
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
