// MIT — source-only, same-clock conduit from dedicated HPS LW master.
// No authority signals or guest connection. Both bus directions and
// exported reset must be reviewed in the actual generated subsystem.
module atlas_file_admin_window(
 input wire h_clk,reset,
 input wire [4:0] h_address,output wire [4:0] d_address,
 input wire h_read,output wire d_read,
 input wire h_write,output wire d_write,
 input wire [3:0] h_byteenable,output wire [3:0] d_byteenable,
 input wire [31:0] h_writedata,output wire [31:0] d_writedata,
 output wire [31:0] h_readdata,input wire [31:0] d_readdata,
 output wire h_waitrequest,input wire d_waitrequest,
 output wire d_reset
);
 assign d_reset=reset;
 assign d_address=reset?5'b0:h_address;
 assign d_read=!reset&&h_read;
 assign d_write=!reset&&h_write;
 assign d_byteenable=reset?4'b0:h_byteenable;
 assign d_writedata=reset?32'b0:h_writedata;
 assign h_readdata=reset?32'b0:d_readdata;
 assign h_waitrequest=reset||d_waitrequest;
endmodule
