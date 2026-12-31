// Source-only same-clock isolated relative HPS Avalon conduits.
// No CPU owner, ROM trust, boot/lease qualification, or admission bit is
// generated here. The board must provide the independently trusted
// supervisor. Native file RTL retains all protocol and access checks.
// Do not insert this between different clocks: the actual core bridges
// the host clock to the native CPU clock.
module atlas_file_hps_windows(
 input logic h_clk,reset,
 input wire [7:0] h_afsb_address,
 output wire [7:0] d_afsb_address,
 input wire h_afsb_read,
 output wire d_afsb_read,
 input wire h_afsb_write,
 output wire d_afsb_write,
 input wire [3:0] h_afsb_byteenable,
 output wire [3:0] d_afsb_byteenable,
 input wire [31:0] h_afsb_writedata,
 output wire [31:0] d_afsb_writedata,
 output wire [31:0] h_afsb_readdata,
 input wire [31:0] d_afsb_readdata,
 output wire h_afsb_waitrequest,
 input wire d_afsb_waitrequest,
 input wire [4:0] h_afge_address,
 output wire [4:0] d_afge_address,
 input wire h_afge_read,
 output wire d_afge_read,
 input wire h_afge_write,
 output wire d_afge_write,
 input wire [3:0] h_afge_byteenable,
 output wire [3:0] d_afge_byteenable,
 input wire [31:0] h_afge_writedata,
 output wire [31:0] d_afge_writedata,
 output wire [31:0] h_afge_readdata,
 input wire [31:0] d_afge_readdata,
 output wire h_afge_waitrequest,
 input wire d_afge_waitrequest);
 assign d_afsb_address=reset?'0:h_afsb_address;
 assign d_afsb_read=reset?'0:h_afsb_read;
 assign d_afsb_write=reset?'0:h_afsb_write;
 assign d_afsb_byteenable=reset?'0:h_afsb_byteenable;
 assign d_afsb_writedata=reset?'0:h_afsb_writedata;
 assign h_afsb_readdata=reset?'0:d_afsb_readdata;
 assign h_afsb_waitrequest=reset?'0:d_afsb_waitrequest;
 assign d_afge_address=reset?'0:h_afge_address;
 assign d_afge_read=reset?'0:h_afge_read;
 assign d_afge_write=reset?'0:h_afge_write;
 assign d_afge_byteenable=reset?'0:h_afge_byteenable;
 assign d_afge_writedata=reset?'0:h_afge_writedata;
 assign h_afge_readdata=reset?'0:d_afge_readdata;
 assign h_afge_waitrequest=reset?'0:d_afge_waitrequest;
endmodule
