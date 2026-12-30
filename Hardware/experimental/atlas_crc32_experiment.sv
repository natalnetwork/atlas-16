// Research-only CRC datapath comparison. Not in production top or MMIO map.
// Normal CRC-32, 0x04c11db7, init all ones, MSB first, no final xor.
// Accept start/push only while idle. The testbench supplies a ready/hold
// adapter; this is not a bus protocol, ownership or error/status design.
module atlas_crc32_experiment #(parameter integer PARALLEL=0)(
 input wire clk,rst,start,push,
 input wire [15:0] word_in,
 output wire busy,
 output reg [31:0] crc);
 function automatic [31:0] bit_step(input [31:0] state,input value);
    bit_step={state[30:0],1'b0}^((state[31]^value)?32'h04c11db7:32'h0);
 endfunction
 function automatic [31:0] word_step(input [31:0] state,input [15:0] word_value);
    integer i;reg [31:0] s;
    begin
       s=state;
       for(i=15;i>=0;i=i-1)s=bit_step(s,word_value[i]);
       word_step=s;
    end
 endfunction
 generate if(PARALLEL!=0)begin : parallel_word
    assign busy=1'b0;
    always @(posedge clk)begin
       if(rst||start)crc<=32'hffffffff;
       else if(push)crc<=word_step(crc,word_in);
    end
 end else begin : serial_bits
    reg [4:0] remaining;
    reg [15:0] data;
    assign busy=remaining!=0;
    always @(posedge clk)begin
       if(rst)begin crc<=32'hffffffff;remaining<=0;data<=0;end
       else if(busy)begin
          crc<=bit_step(crc,data[15]);data<={data[14:0],1'b0};remaining<=remaining-1'b1;
       end else if(start)crc<=32'hffffffff;
       else if(push)begin data<=word_in;remaining<=5'd16;end
    end
 end endgenerate
endmodule
