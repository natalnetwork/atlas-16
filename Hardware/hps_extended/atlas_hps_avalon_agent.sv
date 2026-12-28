// Extended Atlas HPS lightweight Avalon-MM agent. Word-addressed 128-byte
// aperture, one command in flight, ordered 32-bit read/write responses.
// Same clk/reset domain as raw HPS_LW mailbox. No physical mapping here.
// Partial writes are rejected (zero byteenable is a successful no-op).
module atlas_hps_avalon_agent #(parameter NATIVE_POINTER=0) (
    input logic clk,rst,
    input logic [4:0] avs_address,
    input logic [31:0] avs_writedata,
    input logic [3:0] avs_byteenable,
    input logic avs_read,avs_write,
    output logic avs_waitrequest,
    output logic [31:0] avs_readdata,
    output logic avs_readdatavalid,avs_writeresponsevalid,
    output logic [1:0] avs_response,
    output logic [4:0] mailbox_addr,
    output logic [31:0] mailbox_wdata,
    output logic mailbox_read,mailbox_write,
    input logic [31:0] mailbox_rdata,
    output logic protocol_fault
);
    localparam [1:0] OKAY=2'b00, SLVERR=2'b10, DECERR=2'b11;
    localparam [4:0] ABI_ADDR=5'h1e, ID_ADDR=5'h1f;
    typedef enum logic [1:0] {IDLE,EXEC,RESP} state_t;
    state_t state;
    logic [4:0] saved_addr;
    logic [31:0] saved_data,result_data;
    logic [3:0] saved_be;
    logic saved_read,saved_write;
    logic [1:0] result_status,exec_status;
    wire mapped=(saved_addr<=5'h0d)||(NATIVE_POINTER&&saved_addr==5'h0e)||(saved_addr>=5'h10&&saved_addr<=5'h1a);
    wire identity=(saved_addr==ABI_ADDR)||(saved_addr==ID_ADDR);
    always_comb begin
        exec_status=OKAY;
        if(saved_read&&saved_write)exec_status=SLVERR;
        else if(!mapped&&!identity)exec_status=DECERR;
        else if(saved_write&&saved_be!=0&&(identity||saved_be!=4'hf))exec_status=SLVERR;
    end
    always_comb begin
        avs_waitrequest=rst||state!=IDLE;
        avs_readdata=result_data;
        avs_readdatavalid=!rst&&state==RESP&&saved_read;
        avs_writeresponsevalid=!rst&&state==RESP&&!saved_read&&saved_write;
        avs_response=!rst&&state==RESP ? result_status : OKAY;
        mailbox_addr=saved_addr; mailbox_wdata=saved_data;
        mailbox_read=!rst&&state==EXEC&&mapped&&saved_read&&exec_status==OKAY;
        mailbox_write=!rst&&state==EXEC&&mapped&&saved_write&&saved_be==4'hf&&exec_status==OKAY;
    end
    always_ff @(posedge clk or posedge rst) begin
        if(rst)begin
            state<=IDLE;saved_addr<=0;saved_data<=0;saved_be<=0;
            saved_read<=0;saved_write<=0;result_data<=0;result_status<=OKAY;
            protocol_fault<=0;
        end else begin
            case(state)
                IDLE:if(avs_read||avs_write)begin
                    saved_addr<=avs_address;saved_data<=avs_writedata;saved_be<=avs_byteenable;
                    saved_read<=avs_read;saved_write<=avs_write;state<=EXEC;
                end
                EXEC:begin
                    result_status<=exec_status;result_data<=0;
                    if(exec_status!=OKAY)protocol_fault<=1;
                    else if(saved_read)begin
                        if(saved_addr==ID_ADDR)result_data<=32'h41543136; // ASCII AT16
                        else if(saved_addr==ABI_ADDR)result_data<=NATIVE_POINTER ? 32'h00010001 : 32'h00010000;
                        else if(mapped)result_data<=mailbox_rdata;
                    end
                    state<=RESP;
                end
                RESP:state<=IDLE;
                default:begin state<=IDLE;protocol_fault<=1;end
            endcase
        end
    end
endmodule
