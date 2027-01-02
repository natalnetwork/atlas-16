`timescale 1ns/1ps
// Actual relative source-only window and independent-clock page RAM.
// Authority/ROM identity and CPU capture are explicit test fixtures.
module tb_atlas_office_dialog_page_window_cosim;
 logic h_clk=0,c_clk=0,reset=1,h_access=1,h_live=1,c_live=1;
 always #7 h_clk=~h_clk;always #5 c_clk=~c_clk;
 logic [63:0] h_boot=77,c_boot=77,h_generation=88,c_generation=88;
 logic [15:0] h_owner=8,c_owner=8,h_keyseq=9,c_keyseq=9;
 logic [7:0] h_profile=1,c_profile=1,h_mode=2,c_mode=2;
 logic h_bank=1,c_bank=1,h_save=0,c_save=0;
 logic [31:0] h_serial=1,c_serial=1,h_ticket=1,c_ticket=1;
 logic [8:0] h_first=0,c_first=0;logic [2:0] h_rows=4,c_rows=4;
 wire [253:0] h_context={h_boot,h_generation,h_owner,h_profile,h_mode,h_bank,h_save,h_serial,h_ticket,h_first,h_rows,h_keyseq};
 wire [253:0] c_context={c_boot,c_generation,c_owner,c_profile,c_mode,c_bank,c_save,c_serial,c_ticket,c_first,c_rows,c_keyseq};
 logic [2:0] avs_address=0;logic [3:0] avs_byteenable=15;
 logic avs_read=0,avs_write=0;logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,c_drained,h_fresh,c_fresh,h_fenced,c_fault,c_revoked;
 logic cpu_scope_live=1,cpu_req_valid=0,cpu_rsp_ready=0,cpu_capture_verified=0,cpu_release=0;
 logic [6:0] cpu_index=0;
 wire cpu_req_ready,cpu_rsp_valid,cpu_complete,cpu_page_verified;wire [15:0] cpu_rsp_data;
 atlas_office_dialog_page_window dut(.*);
 integer rc,n;reg [63:0] op,a,b,c,d;reg [31:0] val;
 initial begin
  repeat(5)@(posedge h_clk);@(negedge h_clk);reset=0;
  repeat(130)@(posedge c_clk);
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
   @(negedge h_clk);#0.1;val=0;
   case(op)
    0:begin avs_address=a;avs_read=1;#0.1;val=avs_readdata;end
    1:begin avs_address=a;avs_write=1;avs_writedata=b;end
    2:begin h_serial=a;h_ticket=b;h_owner=c[15:0];h_profile=c[23:16];h_mode=c[31:24];h_bank=c[32];h_save=c[33];h_rows=c[36:34];h_first=c[45:37];h_keyseq=d;end
    3:begin c_serial=a;c_ticket=b;c_owner=c[15:0];c_profile=c[23:16];c_mode=c[31:24];c_bank=c[32];c_save=c[33];c_rows=c[36:34];c_first=c[45:37];c_keyseq=d;end
    5:begin h_access=a[0];h_live=a[1];c_live=a[2];cpu_scope_live=a[3];end
    6:begin reset=1;repeat(5)@(posedge h_clk);@(negedge h_clk);reset=0;repeat(130)@(posedge c_clk);end
    7:repeat(a)@(posedge h_clk);
    8:begin avs_address=a;avs_writedata=b;avs_write=1;avs_byteenable=c;end
    // Independent status fixture for C proof callback, exact modeled
    // RAM stage state, not a guess derived from the HPS window.
    9:val={24'd0,(dut.crossing.stage.state_code==3'd5||dut.crossing.stage.state_code==3'd6),cpu_complete,cpu_page_verified,c_fault||c_revoked,c_fresh,h_fresh,c_drained,h_drained};
    10:begin
     @(negedge c_clk);cpu_req_valid=1;cpu_index=a;#0.1;
     if(!cpu_req_ready)$fatal(1,"CPU request denied idx=%d",a);
     @(posedge c_clk);#0.1;cpu_req_valid=0;if(!cpu_rsp_valid)$fatal(1,"CPU response not valid");
     val=cpu_rsp_data;@(negedge c_clk);cpu_rsp_ready=1;@(posedge c_clk);#0.1;cpu_rsp_ready=0;
    end
    11:begin
     @(negedge c_clk);cpu_capture_verified=1;#0.1;if(!cpu_page_verified)$fatal;cpu_release=1;
     @(posedge c_clk);#0.1;cpu_release=0;cpu_capture_verified=0;repeat(130)@(posedge c_clk);repeat(10)@(posedge h_clk);
    end
    default:$fatal(1,"unknown fixture command");
   endcase
   @(posedge h_clk);#0.1;$display("R %h %h %h",val,h_drained,c_drained);$fflush();
   avs_read=0;avs_write=0;avs_byteenable=15;
   rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $finish;
 end
endmodule
