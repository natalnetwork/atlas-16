// Display-only bundled-data snapshot. Pixel domain requests at blanking;
// system captures one immutable payload, acknowledges through two flops;
// pixel samples after ACK synchronization. No feedback into test state.
module atlas_diag_snapshot #(parameter integer WIDTH=247) (
    input logic sys_clk,sys_rst,
    input logic [WIDTH-1:0] sys_data,
    input logic pix_clk,pix_rst,pix_request,
    output logic [WIDTH-1:0] pix_data
);
    logic req,ack,pending;
    logic [WIDTH-1:0] hold;
    (* async_reg = "true" *) logic [1:0] req_sync,ack_sync;
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin req_sync<=0;ack<=0;hold<=0;end
        else begin
            req_sync<={req_sync[0],req};
            if(req_sync[1]!=ack)begin hold<=sys_data;ack<=req_sync[1];end
        end
    end
    always_ff @(posedge pix_clk)begin
        if(pix_rst)begin ack_sync<=0;req<=0;pending<=0;pix_data<=0;end
        else begin
            ack_sync<={ack_sync[0],ack};
            if(pix_request&&!pending)begin req<=~req;pending<=1;end
            else if(pending&&ack_sync[1]==req)begin pix_data<=hold;pending<=0;end
        end
    end
endmodule
