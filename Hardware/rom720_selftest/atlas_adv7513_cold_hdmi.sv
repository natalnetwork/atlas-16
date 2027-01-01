// Qualified initialization for the standalone 720p ROM. Two masters
// share the open-drain pin only under one explicit transaction policy.
module atlas_adv7513_cold_hdmi #(
 parameter integer HALF_PERIOD=250,WAIT_TICKS=4000,
 POWER_SETTLE_CYCLES=250000,POLL_CYCLES=5000000
)(
 input logic clk,rst,scl_in,sda_in,
 output logic scl_low,sda_low,ready,failed,
 output logic hpd_detected,sink_detected,powered,pll_locked
);
 wire access_start,access_read,access_busy,access_done,access_error;
 wire [7:0] access_address,access_write_data,access_read_data;
 wire configure_enable,configure_done,configure_error,access_scl,access_sda,config_scl,config_sda;
 atlas_adv7513_cold_policy #(.POWER_SETTLE_CYCLES(POWER_SETTLE_CYCLES),.POLL_CYCLES(POLL_CYCLES)) policy(.*);
 atlas_adv7513_reg_access #(.HALF_PERIOD(HALF_PERIOD),.WAIT_TICKS(WAIT_TICKS)) access(
   .clk(clk),.rst(rst),.scl_in(scl_in),.sda_in(sda_in),.start(access_start),.read_reg(access_read),
   .address(access_address),.write_data(access_write_data),.scl_low(access_scl),.sda_low(access_sda),
   .busy(access_busy),.done(access_done),.error(access_error),.read_data(access_read_data));
 atlas_diag_hdmi_init #(.HALF_PERIOD(HALF_PERIOD),.WAIT_TICKS(WAIT_TICKS),.HD_720P(1)) config_writer(
   .clk(clk),.rst(rst||!configure_enable),.scl_in(scl_in),.sda_in(sda_in),.scl_low(config_scl),.sda_low(config_sda),
   .ready(configure_done),.failed(configure_error));
 assign scl_low=configure_enable?config_scl:access_scl;
 assign sda_low=configure_enable?config_sda:access_sda;
endmodule
