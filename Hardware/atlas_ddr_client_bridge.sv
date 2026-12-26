// Client-side reset isolation for guarded HPS DDR. Peer reset is the only
// reset of this transaction tracker, while local Atlas KEY/mode resets
// suppress the client interface and independently drain old replies.
// A request not accepted by the guard can be canceled on client reset;
// an accepted request remains owned until its backend terminal reply.
module atlas_ddr_client_bridge(
    input logic clk,port_rst,client_rst,
    input logic c_req_valid,c_req_write,
    input logic [25:0] c_req_addr,
    input logic [15:0] c_req_wdata,
    input logic [5:0] c_req_len,
    output logic c_req_ready,
    output logic c_rsp_valid,c_rsp_error,c_rsp_last,
    output logic [15:0] c_rsp_data,
    input logic c_rsp_ready,
    output logic drained,
    output logic m_req_valid,m_req_write,
    output logic [25:0] m_req_addr,
    output logic [15:0] m_req_wdata,
    output logic [5:0] m_req_len,
    input logic m_req_ready,
    input logic m_rsp_valid,m_rsp_error,m_rsp_last,
    input logic [15:0] m_rsp_data,
    output logic m_rsp_ready
);
    typedef enum logic [1:0] {IDLE,ACTIVE,DROP} state_t;
    state_t state;
    wire present=!port_rst&&!client_rst;
    assign drained=!port_rst&&state==IDLE;
    assign m_req_valid=present&&state==IDLE&&c_req_valid;
    assign c_req_ready=present&&state==IDLE&&m_req_ready;
    assign m_req_addr=c_req_addr;assign m_req_write=c_req_write;
    assign m_req_wdata=c_req_wdata;assign m_req_len=c_req_len;
    assign c_rsp_valid=present&&state==ACTIVE&&m_rsp_valid;
    assign c_rsp_data=c_rsp_valid?m_rsp_data:16'b0;
    assign c_rsp_error=c_rsp_valid&&m_rsp_error;
    assign c_rsp_last=c_rsp_valid&&m_rsp_last;
    assign m_rsp_ready=!port_rst&&((state==ACTIVE&&(client_rst||c_rsp_ready))||state==DROP);
    wire terminal=m_rsp_valid&&m_rsp_ready&&m_rsp_last;
    always_ff @(posedge clk)begin
        if(port_rst)state<=IDLE;
        else case(state)
            IDLE:if(m_req_valid&&m_req_ready)state<=ACTIVE;
            ACTIVE:if(terminal)state<=IDLE;else if(client_rst)state<=DROP;
            DROP:if(terminal)state<=IDLE;
            default:state<=DROP;
        endcase
    end
endmodule
