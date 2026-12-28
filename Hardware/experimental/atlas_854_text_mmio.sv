// Experimental 4-word CPU aperture; canonical production map unchanged.
// Connect only to a retired, selected Hack+ access. All addresses are
// relative word offsets. Control=0 (START=1 COMMIT=2 ABORT=3),
// status=1, data=2, count=3; invalid writes never cause plane strobes.
module atlas_854_text_mmio(
 input logic clk,rst,cpu_select,cpu_write,
 input logic [1:0] cpu_addr,
 input logic [15:0] cpu_wdata,
 output logic [15:0] cpu_rdata,
 output logic stage_start,stage_put,stage_commit,stage_abort,
 output logic [15:0] stage_data,
 input logic stage_ready,put_ready,pending,reject,
 input logic [11:0] stage_count
);
 logic invalid;
 wire wr=!rst&&cpu_select&&cpu_write;
 wire cmd=wr&&cpu_addr==0;
 assign stage_start=cmd&&cpu_wdata==16'd1;
 assign stage_commit=cmd&&cpu_wdata==16'd2;
 assign stage_abort=cmd&&cpu_wdata==16'd3;
 assign stage_put=wr&&cpu_addr==2;
 assign stage_data=cpu_wdata;
 always_ff @(posedge clk)begin
    if(rst)invalid<=0;
    else if(stage_start&&stage_ready)invalid<=0;
    else if(wr&&((cpu_addr==0&&!(stage_start||stage_commit||stage_abort))||cpu_addr==1||cpu_addr==3))invalid<=1;
 end
 always_comb begin
    cpu_rdata=0;
    if(cpu_select&&!rst)case(cpu_addr)
      1:cpu_rdata={12'b0,invalid|reject,pending,put_ready,stage_ready};
      3:cpu_rdata={4'b0,stage_count};
      default:cpu_rdata=0;
    endcase
 end
endmodule
