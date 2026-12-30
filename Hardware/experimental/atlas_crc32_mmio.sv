// Opt-in isolated candidate; no production address/decode/CPU binding yet.
// One fixed 19-word session; no DMA, authorization, write to guest RAM,
// interrupt or stall request. Input words accepted only while READY.
// ABORT or reset clears partial work, status and result. Any illegal
// selected write fails the entire session until explicit ABORT.
module atlas_crc32_mmio(
 input wire clk,rst,enable,select,write,
 input wire [2:0] offset,input wire [15:0] wdata,
 output reg [15:0] rdata);
 reg active,fault;
 reg [4:0] accepted;
 wire [31:0] crc;
 wire busy;
 wire idle=!active&&!fault&&!busy;
 wire done=active&&!fault&&!busy&&accepted==19;
 wire ready=active&&!fault&&!busy&&accepted<19;
 wire selected=enable&&!rst&&select;
 wire selected_write=selected&&write;
 wire abort=selected_write&&offset==1&&wdata==0;
 wire start=selected_write&&offset==1&&wdata==1&&idle;
 wire push=selected_write&&offset==3&&ready;
 wire illegal=selected_write&&!(abort||start||push);
 // Even a fault on a cycle with a pending bit discards the whole result.
 atlas_crc32_experiment #(.PARALLEL(0)) engine(
    .clk(clk),.rst(rst||!enable||abort||illegal),.start(start),.push(push),
    .word_in(wdata),.busy(busy),.crc(crc));
 always @(posedge clk)begin
    if(rst||!enable||abort)begin active<=0;fault<=0;accepted<=0;end
    else if(illegal)begin active<=0;fault<=1;accepted<=0;end
    else if(start)begin active<=1;accepted<=0;end
    else if(push)accepted<=accepted+1'b1;
 end
 always @* begin
    rdata=0;
    if(selected&&!write)begin
       case(offset)
          0:rdata=16'hc319;
          2:rdata={3'b0,accepted,4'b0,fault,done,busy,ready};
          4:if(done)rdata=crc[31:16];
          5:if(done)rdata=crc[15:0];
          default:rdata=0;
       endcase
    end
 end
endmodule
