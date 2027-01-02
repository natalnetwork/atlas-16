`timescale 1ns/1ps
// TEST ONLY serial fixture for actual relative HPS window/CDC. Context
// inputs are explicit independent fixtures, not a physical board map.
module tb_atlas_native_office_open_witness_window_cosim;
 logic h_clk=0,c_clk=0,reset=1,h_access=1,h_grant_live=1;
 always #7 h_clk=~h_clk;
 always #5 c_clk=~c_clk;
 logic [63:0] h_boot=0,h_lease=0,c_boot=0,c_lease=0;
 logic [15:0] h_owner=0,c_owner=0;
 logic [31:0] h_request_id=0,c_request_id=0,c_witness_request_id=0,c_version=0,c_delivered_id=0,h_epoch=7,c_epoch=7;
 logic [2:0] c_state=0,c_scope=0;
 logic [7:0] c_profile=1,c_flags=1;
 logic [15:0] c_session=6,c_freeze=6,c_total=260,c_offset=0,c_count=60;
 logic [31:0] c_candidate_crc=0;
 logic c_receiving=0,c_verified=0,c_exclusive=0,c_scrubbed=0,c_grant_live=1,c_mailbox_armed=1,c_mailbox_fenced=0;
 logic [4:0] avs_address=0;logic avs_read=0,avs_write=0;
 logic [3:0] avs_byteenable=15;logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,c_drained,h_nonce_fresh,c_nonce_fresh;
 atlas_native_office_open_witness_window dut(.*);
 integer rc;
 reg [63:0] op,a,b,c,d;
 reg [31:0] val;
 initial begin
  repeat(4)@(posedge h_clk);@(negedge h_clk);reset=0;
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
   @(negedge h_clk);#0.1;val=0;
   case(op)
    0:begin avs_address=a;avs_read=1;#0.1;val=avs_readdata;end
    1:begin avs_address=a;avs_writedata=b;avs_write=1;end
    2:begin h_boot=a;h_lease=b;h_owner=c[15:0];h_request_id=d[31:0];end
    3:begin c_boot=a;c_lease=b;c_owner=c[15:0];c_request_id=d[31:0];end
    4:begin
      c_scope=a[2:0];c_state=a[5:3];c_receiving=a[6];c_verified=a[7];c_exclusive=a[8];c_scrubbed=a[9];
      c_flags=a[23:16];c_profile=a[31:24];c_session=a[47:32];c_freeze=a[63:48];
      c_version=b[31:0];c_delivered_id=b[63:32];c_witness_request_id=d[31:0];c_candidate_crc=d[63:32];
      c_total=c[15:0];c_offset=c[31:16];c_count=c[47:32];
    end
    5:begin h_access=a[0];h_grant_live=a[1];c_grant_live=a[2];c_mailbox_armed=a[3];c_mailbox_fenced=a[4];end
    6:begin reset=1;repeat(4)@(posedge h_clk);@(negedge h_clk);reset=0;end
    7:repeat(a)@(posedge h_clk);
    8:begin h_epoch=a;c_epoch=b;end
    9:val={27'd0,(h_nonce_fresh&&c_nonce_fresh),(!h_grant_live&&!c_grant_live&&!c_mailbox_armed),c_drained,h_drained,1'b1};
    default:$fatal(1,"bad fixture operation");
   endcase
   @(posedge h_clk);#0.1;
   $display("R %h %h %h",val,h_drained,c_drained);$fflush();
   avs_read=0;avs_write=0;avs_byteenable=15;
   rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $finish;
 end
endmodule
