# M3h2c source-only component; generated metadata must be reviewed.
package require qsys
set_module_property NAME atlas_hps_ddr_guard
set_module_property VERSION 1.0
set_module_property DISPLAY_NAME "Atlas-16 Protected DDR3 Master"
set_module_property DESCRIPTION "128 MiB bounded Atlas window via dedicated 256-bit F2SDRAM"
set_module_property ANALYZE_HDL AUTO
add_fileset QUARTUS_SYNTH QUARTUS_SYNTH "" ""
set_fileset_property QUARTUS_SYNTH TOP_LEVEL atlas_hps_ddr_guard
add_fileset_file atlas_hps_ddr_guard.sv SYSTEM_VERILOG PATH atlas_hps_ddr_guard.sv TOP_LEVEL_FILE
add_fileset_file atlas_hps_ddr_backend.sv SYSTEM_VERILOG PATH atlas_hps_ddr_backend.sv
add_interface clock_sink clock end
set_interface_property clock_sink clockRate 0
set_interface_property clock_sink ENABLED true
add_interface_port clock_sink clk clk Input 1
add_interface reset_sink reset end
set_interface_property reset_sink associatedClock clock_sink
set_interface_property reset_sink synchronousEdges DEASSERT
set_interface_property reset_sink ENABLED true
add_interface_port reset_sink port_rst reset Input 1
add_interface ddr_master avalon start
set_interface_property ddr_master associatedClock clock_sink
set_interface_property ddr_master associatedReset reset_sink
set_interface_property ddr_master addressUnits WORDS
set_interface_property ddr_master burstcountUnits WORDS
set_interface_property ddr_master maximumPendingReadTransactions 1
set_interface_property ddr_master ENABLED true
add_interface_port ddr_master av_address address Output 27
add_interface_port ddr_master av_burstcount burstcount Output 8
add_interface_port ddr_master av_read read Output 1
add_interface_port ddr_master av_write write Output 1
add_interface_port ddr_master av_writedata writedata Output 256
add_interface_port ddr_master av_byteenable byteenable Output 32
add_interface_port ddr_master av_waitrequest waitrequest Input 1
add_interface_port ddr_master av_readdata readdata Input 256
add_interface_port ddr_master av_readdatavalid readdatavalid Input 1
# The conduit exports the bounded Atlas bus and trusted boot capability,
# never raw Avalon DDR pins. Physical provisioning must be verified.
add_interface ddr_ctrl conduit end
set_interface_property ddr_ctrl associatedClock clock_sink
set_interface_property ddr_ctrl associatedReset reset_sink
set_interface_property ddr_ctrl ENABLED true
add_interface_port ddr_ctrl hps_ready hps_ready Input 1
add_interface_port ddr_ctrl cfg_verified cfg_verified Input 1
add_interface_port ddr_ctrl enable_request enable_request Input 1
add_interface_port ddr_ctrl quiesce_request quiesce_request Input 1
add_interface_port ddr_ctrl cfg_base_line cfg_base_line Input 27
add_interface_port ddr_ctrl enabled enabled Output 1
add_interface_port ddr_ctrl quiescent quiescent Output 1
add_interface_port ddr_ctrl config_rejected config_rejected Output 1
add_interface_port ddr_ctrl port_reset_active port_reset_active Output 1
add_interface_port ddr_ctrl req_valid req_valid Input 1
add_interface_port ddr_ctrl req_write req_write Input 1
add_interface_port ddr_ctrl req_addr req_addr Input 26
add_interface_port ddr_ctrl req_wdata req_wdata Input 16
add_interface_port ddr_ctrl req_len req_len Input 6
add_interface_port ddr_ctrl req_ready req_ready Output 1
add_interface_port ddr_ctrl rsp_valid rsp_valid Output 1
add_interface_port ddr_ctrl rsp_error rsp_error Output 1
add_interface_port ddr_ctrl rsp_last rsp_last Output 1
add_interface_port ddr_ctrl rsp_data rsp_data Output 16
add_interface_port ddr_ctrl rsp_ready rsp_ready Input 1
