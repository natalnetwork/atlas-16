// Combined logical XSD v2.5 backend behind the Atlas read-burst bus.
// The board-specific PHY will register/phase these logical command and
// DQ signals. Do NOT bind to physical pads until PHY timing is verified.
module atlas_xsd_backend (
    input logic clk,rst,
    input logic req_valid,
    output logic req_ready,
    input logic [25:0] req_addr,
    input logic req_write,
    input logic [15:0] req_wdata,
    input logic [5:0] req_len,
    output logic rsp_valid,
    input logic rsp_ready,
    output logic [15:0] rsp_data,
    output logic rsp_error,rsp_last,
    output logic initialized,deadline_fault,traffic_busy,
    output logic [2:0] cmd,
    output logic chip,
    output logic [12:0] addr,
    output logic [1:0] bank,
    output logic dq_oe,
    output logic [15:0] dq_out,
    input logic [15:0] dq_sample
);
    wire allowed,maintenance_owner,maint_chip,work_chip,work_oe;
    wire [2:0] maint_cmd,work_cmd;
    wire [12:0] maint_addr,work_addr;
    wire [1:0] maint_bank,work_bank;
    wire [15:0] work_data;
    atlas_xsd_maintenance maint(.clk(clk),.rst(rst),.traffic_busy(traffic_busy),
        .traffic_allowed(allowed),.initialized(initialized),.deadline_fault(deadline_fault),
        .maintenance_owner(maintenance_owner),.cmd(maint_cmd),.chip(maint_chip),
        .addr(maint_addr),.bank(maint_bank));
    atlas_xsd_transfer worker(.clk(clk),.rst(rst),.traffic_allowed(allowed),.traffic_busy(traffic_busy),
        .req_valid(req_valid),.req_ready(req_ready),.req_addr(req_addr),.req_write(req_write),
        .req_wdata(req_wdata),.req_len(req_len),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),.cmd(work_cmd),.chip(work_chip),
        .addr(work_addr),.bank(work_bank),.dq_oe(work_oe),.dq_out(work_data),.dq_sample(dq_sample));
    // Fail-benign when idle or in reset: NOP and masked DQ. Worker keeps
    // ownership until the actual closed transaction ends, even if a
    // protocol fault is flagged. Response buffer never owns physical DQ.
    always_comb begin
        cmd=3'b111; chip=0; addr=13'h1800; bank=0; dq_oe=0; dq_out=0;
        if(!rst) begin
            if(traffic_busy) begin
                cmd=work_cmd; chip=work_chip; addr=work_addr; bank=work_bank;
                dq_oe=work_oe; dq_out=work_data;
            end else if(maintenance_owner) begin
                cmd=maint_cmd; chip=maint_chip; addr=maint_addr; bank=maint_bank;
            end
        end
    end
endmodule
