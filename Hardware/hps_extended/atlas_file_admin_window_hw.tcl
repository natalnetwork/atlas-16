# Source-only AFSM HPS LW conduit; no physical privilege or map claimed.
package require qsys
set_module_property NAME atlas_file_admin_window
set_module_property VERSION 1.0
set_module_property DISPLAY_NAME "Atlas16 AFSM dedicated supervisor window"
set_module_property DESCRIPTION "Single same-clock administrative Avalon-MM conduit"
add_fileset QUARTUS_SYNTH QUARTUS_SYNTH "" ""
set_fileset_property QUARTUS_SYNTH TOP_LEVEL atlas_file_admin_window
add_fileset_file atlas_file_admin_window.sv SYSTEM_VERILOG PATH atlas_file_admin_window.sv TOP_LEVEL_FILE
add_interface clock_sink clock end
set_interface_property clock_sink clockRate 0
set_interface_property clock_sink ENABLED true
add_interface_port clock_sink h_clk clk Input 1
add_interface reset_sink reset end
set_interface_property reset_sink associatedClock clock_sink
set_interface_property reset_sink synchronousEdges DEASSERT
set_interface_property reset_sink ENABLED true
add_interface_port reset_sink reset reset Input 1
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
add_interface_port slave h_address address Input 5
add_interface_port slave h_read read Input 1
add_interface_port slave h_write write Input 1
add_interface_port slave h_byteenable byteenable Input 4
add_interface_port slave h_writedata writedata Input 32
add_interface_port slave h_readdata readdata Output 32
add_interface_port slave h_waitrequest waitrequest Output 1
add_interface device conduit end
set_interface_property device associatedClock clock_sink
set_interface_property device associatedReset reset_sink
set_interface_property device ENABLED true
add_interface_port device d_address address Output 5
add_interface_port device d_read read Output 1
add_interface_port device d_write write Output 1
add_interface_port device d_byteenable byteenable Output 4
add_interface_port device d_writedata writedata Output 32
add_interface_port device d_readdata readdata Input 32
add_interface_port device d_waitrequest waitrequest Input 1
add_interface_port device d_reset reset Output 1
