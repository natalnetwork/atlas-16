# Platform Designer component for an ordered 32-bit HPS mailbox agent.
# Source contract only; actual generation and bridge address review required.
package require -exact qsys 25.1

set_module_property NAME atlas_hps_avalon_agent
set_module_property VERSION 1.0
set_module_property DISPLAY_NAME "Atlas-16 Extended HPS Mailbox"
set_module_property DESCRIPTION "Single ordered 32-bit Avalon-MM command and response to raw Atlas mailbox"
set_module_property ANALYZE_HDL AUTO

add_fileset QUARTUS_SYNTH QUARTUS_SYNTH "" ""
set_fileset_property QUARTUS_SYNTH TOP_LEVEL atlas_hps_avalon_agent
add_fileset_file atlas_hps_avalon_agent.sv SYSTEM_VERILOG PATH atlas_hps_avalon_agent.sv TOP_LEVEL_FILE

add_interface clock_sink clock end
set_interface_property clock_sink clockRate 0
set_interface_property clock_sink ENABLED true
add_interface_port clock_sink clk clk Input 1

add_interface reset_sink reset end
set_interface_property reset_sink associatedClock clock_sink
set_interface_property reset_sink synchronousEdges DEASSERT
set_interface_property reset_sink ENABLED true
add_interface_port reset_sink rst reset Input 1

add_interface slave avalon end
set_interface_property slave associatedClock clock_sink
set_interface_property slave associatedReset reset_sink
set_interface_property slave addressUnits WORDS
set_interface_property slave addressAlignment NATIVE
set_interface_property slave maximumPendingReadTransactions 1
set_interface_property slave maximumPendingWriteTransactions 1
set_interface_property slave minimumResponseLatency 1
set_interface_property slave waitrequestAllowance 0
set_interface_property slave ENABLED true
add_interface_port slave avs_address address Input 5
add_interface_port slave avs_writedata writedata Input 32
add_interface_port slave avs_byteenable byteenable Input 4
add_interface_port slave avs_read read Input 1
add_interface_port slave avs_write write Input 1
add_interface_port slave avs_waitrequest waitrequest Output 1
add_interface_port slave avs_readdata readdata Output 32
add_interface_port slave avs_readdatavalid readdatavalid Output 1
add_interface_port slave avs_writeresponsevalid writeresponsevalid Output 1
add_interface_port slave avs_response response Output 2

add_interface mailbox_ctrl conduit end
set_interface_property mailbox_ctrl ENABLED true
add_interface_port mailbox_ctrl mailbox_addr mailbox_addr Output 5
add_interface_port mailbox_ctrl mailbox_wdata mailbox_wdata Output 32
add_interface_port mailbox_ctrl mailbox_read mailbox_read Output 1
add_interface_port mailbox_ctrl mailbox_write mailbox_write Output 1
add_interface_port mailbox_ctrl mailbox_rdata mailbox_rdata Input 32
add_interface_port mailbox_ctrl protocol_fault protocol_fault Output 1
