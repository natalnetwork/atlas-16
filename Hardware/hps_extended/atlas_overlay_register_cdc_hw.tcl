# M10-ROMBANK8 source-only Platform Designer component.
# No host absolute address, trusted grant generation or board pin mapping.
# Completion is the nonpipelined Avalon edge with waitrequest low.
package require qsys
set_module_property NAME atlas_overlay_register_cdc
set_module_property VERSION 1.0
set_module_property DISPLAY_NAME "Atlas-16 ATB1 Relative Register CDC"
set_module_property DESCRIPTION "Single ordered Avalon-MM access to isolated device-clock ATB1 slave"
add_fileset QUARTUS_SYNTH QUARTUS_SYNTH "" ""
set_fileset_property QUARTUS_SYNTH TOP_LEVEL atlas_overlay_register_cdc
add_fileset_file atlas_overlay_register_cdc.sv SYSTEM_VERILOG PATH atlas_overlay_register_cdc.sv TOP_LEVEL_FILE
add_fileset_file atlas_ne2000_cdc_mailbox.sv SYSTEM_VERILOG PATH atlas_ne2000_cdc_mailbox.sv

add_interface clock_sink clock end
set_interface_property clock_sink clockRate 0
set_interface_property clock_sink ENABLED true
add_interface_port clock_sink h_clk clk Input 1

add_interface reset_sink reset end
set_interface_property reset_sink associatedClock clock_sink
set_interface_property reset_sink synchronousEdges DEASSERT
set_interface_property reset_sink ENABLED true
add_interface_port reset_sink reset reset Input 1

add_interface device_clock clock end
set_interface_property device_clock clockRate 0
set_interface_property device_clock ENABLED true
add_interface_port device_clock d_clk clk Input 1

add_interface slave avalon end
set_interface_property slave associatedClock clock_sink
set_interface_property slave associatedReset reset_sink
set_interface_property slave addressUnits WORDS
set_interface_property slave addressAlignment NATIVE
set_interface_property slave maximumPendingReadTransactions 0
set_interface_property slave maximumPendingWriteTransactions 0
set_interface_property slave readLatency 0
set_interface_property slave readWaitTime 0
set_interface_property slave writeWaitTime 0
set_interface_property slave ENABLED true
add_interface_port slave h_avs_address address Input 6
add_interface_port slave h_avs_read read Input 1
add_interface_port slave h_avs_write write Input 1
add_interface_port slave h_avs_byteenable byteenable Input 4
add_interface_port slave h_avs_writedata writedata Input 32
add_interface_port slave h_avs_readdata readdata Output 32
add_interface_port slave h_avs_waitrequest waitrequest Output 1

# Only the relative destination bus. The board must attach ATB1, not raw DDR.
add_interface device_link conduit end
set_interface_property device_link associatedClock device_clock
set_interface_property device_link ENABLED true
add_interface_port device_link d_avs_address address Output 6
add_interface_port device_link d_avs_read read Output 1
add_interface_port device_link d_avs_write write Output 1
add_interface_port device_link d_avs_byteenable byteenable Output 4
add_interface_port device_link d_avs_writedata writedata Output 32
add_interface_port device_link d_avs_readdata readdata Input 32
add_interface_port device_link d_avs_waitrequest waitrequest Input 1
add_interface_port device_link target_lease_valid lease_valid Output 1
add_interface_port device_link d_drained drained Output 1
add_interface_port device_link d_session_ready session_ready Output 1

# Separate trusted device-clock request; never connected to an Avalon write.
add_interface supervisor conduit end
set_interface_property supervisor associatedClock device_clock
set_interface_property supervisor ENABLED true
add_interface_port supervisor lease_request lease_request Input 1

add_interface host_status conduit end
set_interface_property host_status associatedClock clock_sink
set_interface_property host_status associatedReset reset_sink
set_interface_property host_status ENABLED true
add_interface_port host_status h_protocol_fault protocol_fault Output 1
add_interface_port host_status h_armed armed Output 1
add_interface_port host_status h_drained drained Output 1
