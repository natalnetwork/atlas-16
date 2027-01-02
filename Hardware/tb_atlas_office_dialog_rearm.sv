`timescale 1ns/1ps
module tb_atlas_office_dialog_rearm #(parameter bit RESULT_DRAIN=0);
 logic clk=0,reset=1,epoch_live=1,context_live=1,session_begin=0,notice_pending=1;
 logic [63:0] boot=77,generation=88;
 logic [31:0] serial=1,ticket=1;
 wire [253:0] context_value={boot,generation,16'd8,8'd1,8'd2,1'b1,1'b0,serial,ticket,9'd0,3'd4,16'd9};
 logic stage_page_verified=0,modal_release_allowed=0,choice_ack_accepted=0,modal_cleaned=0,native_clean=0,gate_free=0;
 logic aoi_h_drained=0,aoi_c_drained=0,adp_h_drained=0,adp_c_drained=0,participant_fault=0;
 logic aor_h_closed_drained=1,aor_c_drained=1;wire result_ack_ready;
 wire stage_release,notice_ack,rearm,fault,busy;wire [31:0] notice_ack_serial;
 atlas_office_dialog_rearm #(.RESULT_DRAIN_REQUIRED(RESULT_DRAIN)) dut(.*);
 int checks=0,releases=0,notices=0,rearms=0;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit okay,input string msg);begin if(okay!==1'b1)$fatal(1,"%s state=%d",msg,dut.state);checks++;end endtask
 always @(posedge clk)if(!reset)begin if(stage_release)releases++;if(notice_ack)notices++;if(rearm)rearms++;end
 task restart;begin reset=1;tick;reset=0;epoch_live=1;context_live=1;session_begin=0;notice_pending=1;boot=77;generation=88;serial=1;ticket=1;
  stage_page_verified=0;modal_release_allowed=0;choice_ack_accepted=0;modal_cleaned=0;native_clean=0;gate_free=0;
  aoi_h_drained=0;aoi_c_drained=0;adp_h_drained=0;adp_c_drained=0;aor_h_closed_drained=1;aor_c_drained=1;participant_fault=0;releases=0;notices=0;rearms=0;tick;ck(!busy&&!fault&&!rearm,"fresh");
 end endtask
 task begin_one;begin session_begin=1;tick;session_begin=0;#0.1;ck(busy&&!fault,"bound");end endtask
 task release_one;begin stage_page_verified=1;#0.1;ck(!stage_release,"stage proof alone not enough");modal_release_allowed=1;#0.1;ck(stage_release,"joint release");
 tick;stage_page_verified=0;modal_release_allowed=0;#0.1;ck(!stage_release,"one shot");end endtask
 task clean;begin modal_cleaned=1;native_clean=1;gate_free=1;choice_ack_accepted=1;tick;choice_ack_accepted=0;modal_cleaned=0;#0.1;ck(!notice_ack,"wait joint drain");end endtask
 task drain;begin aoi_h_drained=1;aoi_c_drained=1;adp_h_drained=1;adp_c_drained=0;#0.1;ck(!notice_ack,"partial drain denied");adp_c_drained=1;#0.1;
 ck(notice_ack&&notice_ack_serial==serial,"exact notice ACK after both drains");tick;#0.1;ck(!notice_ack&&!rearm,"wait actual clear");end endtask
 task finish_one;begin notice_pending=0;context_live=0;#0.1;ck(rearm,"rearm only actual clear");tick;#0.1;ck(!busy&&!fault&&!rearm,"one clean rearm");end endtask
 task fail;begin ck(fault&&!stage_release&&!notice_ack&&!rearm,"sticky denied");end endtask
 initial begin
  restart;begin_one;release_one;clean;drain;finish_one;
  // Second dialog in same epoch without resetting monotone state.
  serial=2;ticket=2;notice_pending=1;context_live=1;gate_free=0;native_clean=0;
  aoi_h_drained=0;aoi_c_drained=0;adp_h_drained=0;adp_c_drained=0;begin_one;release_one;clean;drain;finish_one;
  ck(releases==2&&notices==2&&rearms==2,"two distinct lifecycles");
  notice_pending=1;context_live=1;gate_free=0;session_begin=1;tick;session_begin=0;fail;
  restart;gate_free=1;session_begin=1;tick;fail;
  restart;begin_one;gate_free=1;stage_page_verified=1;modal_release_allowed=1;#0.1;ck(!stage_release,"premature free gate blocks release");tick;fail;
  restart;begin_one;choice_ack_accepted=1;tick;fail;
  restart;begin_one;release_one;gate_free=1;tick;fail;
  restart;begin_one;release_one;choice_ack_accepted=1;tick;fail;
  restart;begin_one;release_one;clean;notice_pending=0;tick;fail;
  restart;begin_one;release_one;clean;drain;generation++;tick;fail;
  restart;begin_one;stage_page_verified=1;modal_release_allowed=1;participant_fault=1;#0.1;ck(!stage_release,"fault masks release");tick;fail;
  restart;begin_one;release_one;serial=2;tick;fail;
  restart;begin_one;release_one;clean;drain;native_clean=0;notice_pending=0;context_live=0;#0.1;ck(!rearm,"scrub proof lost");tick;fail;
  for(integer j=0;j<2;j++)begin
   restart;begin_one;release_one;clean;drain;finish_one;
   notice_pending=1;context_live=1;gate_free=0;native_clean=0;serial=j==0?2:1;ticket=j==0?1:2;session_begin=1;tick;session_begin=0;fail;
  end
  if(RESULT_DRAIN)begin
   for(integer j=0;j<2;j++)begin
    restart;begin_one;release_one;modal_cleaned=1;native_clean=1;gate_free=1;
    aor_h_closed_drained=j==0;aor_c_drained=j==1;#0.1;ck(!result_ack_ready,"result transport open or undrained");
    choice_ack_accepted=1;tick;choice_ack_accepted=0;fail;
   end
   restart;begin_one;release_one;modal_cleaned=1;native_clean=1;gate_free=1;#0.1;ck(result_ack_ready,"closed and drained read-only result path");
   choice_ack_accepted=1;tick;choice_ack_accepted=0;drain;notice_pending=0;context_live=0;aor_h_closed_drained=0;#0.1;ck(!rearm,"result path reopened before rearm");tick;fail;
  end
  $display("PASS clean dialog lifecycle supervisor: %0d checks",checks);$finish;
 end
endmodule
