// DOS2d candidate: one-clock captured AFW1/AFR1 word mailbox.
// NO assigned MMIO, CDC, physical authority or media operation.
// trusted_* inputs belong to the independently authenticated adapter.
// The guest may not supply these values. Fresh boot/recovery is external.
module atlas_file_transport (
    input logic clk,rst,
    input logic trusted_arm_valid,trusted_recovered,
    input logic [63:0] trusted_boot,trusted_lease,
    input logic [15:0] trusted_owner,
    output logic trusted_arm_ready,
    input logic trusted_revoke,
    output logic armed,
    output logic [2:0] state_code,
    output logic fenced,req_valid,
    output logic [63:0] req_boot,req_lease,
    output logic [15:0] req_owner,
    output logic [31:0] req_id,
    input logic cpu_cmd_valid,
    input logic [2:0] cpu_cmd, // 1 BEGIN, 2 SUBMIT, 3 ACK, 4 CANCEL
    input logic cpu_io_valid,cpu_io_write,
    input logic [15:0] cpu_wdata,
    output logic cpu_io_ready,cpu_rvalid,
    output logic [15:0] cpu_rdata,
    output logic cpu_rejected,
    output logic [8:0] cpu_words,
    input logic host_cmd_valid,
    input logic [2:0] host_cmd, // 1 CLAIM, 2 RESPONSE_BEGIN, 3 PUBLISH, 4 FAIL
    input logic [63:0] host_boot,host_lease,
    input logic [31:0] host_id,
    output logic host_cmd_ready,
    input logic host_io_valid,host_io_write,
    input logic [15:0] host_wdata,
    output logic host_io_ready,host_rvalid,
    output logic [15:0] host_rdata,
    output logic host_rejected,
    output logic [8:0] host_words
);
    localparam logic [8:0] REQUEST_WORDS=9'd282, RESPONSE_WORDS=9'd62;
    typedef enum logic [2:0] {IDLE,FILL,QUEUED,CLAIMED,RESPONSE,READY,FENCED} state_t;
    state_t state;
    logic [31:0] next_id;
    logic cpu_rvalid_q,host_rvalid_q;
    logic [15:0] ram_q;
    (* ramstyle = "M10K, no_rw_check" *) logic [15:0] ram[0:281];

    wire cancel_active=cpu_cmd_valid&&cpu_cmd==3'd4&&
        (state==FILL||state==QUEUED||state==CLAIMED||state==RESPONSE||state==READY);
    wire tag_match=host_boot==req_boot&&host_lease==req_lease&&host_id==req_id;
    wire fresh=(trusted_boot!=req_boot||trusted_lease!=req_lease);
    assign state_code=state;
    assign fenced=state==FENCED;
    assign req_valid=!rst&&!trusted_revoke&&!cancel_active&&armed&&state==QUEUED;
    assign trusted_arm_ready=!rst&&!trusted_revoke&&!cpu_cmd_valid&&!armed&&
        (state==IDLE||state==FENCED)&&trusted_recovered&&fresh&&
        trusted_boot!=0&&trusted_lease!=0&&trusted_owner!=0&&next_id!=0;

    // Mutually exclusive states, sequential bounded transfers.
    assign cpu_io_ready=!rst&&!trusted_revoke&&!cpu_cmd_valid&&armed&&
        ((state==FILL&&cpu_io_write&&cpu_words<REQUEST_WORDS)||
         (state==READY&&!cpu_io_write&&cpu_words<RESPONSE_WORDS));
    assign host_io_ready=!rst&&!trusted_revoke&&!cancel_active&&!host_cmd_valid&&armed&&tag_match&&
        ((state==CLAIMED&&!host_io_write&&host_words<REQUEST_WORDS)||
         (state==RESPONSE&&host_io_write&&host_words<RESPONSE_WORDS));
    assign host_cmd_ready=!rst&&!trusted_revoke&&!cancel_active&&armed&&tag_match&&
        ((state==QUEUED&&host_cmd==3'd1)||
         (state==CLAIMED&&host_cmd==3'd2&&host_words==REQUEST_WORDS)||
         (state==RESPONSE&&host_cmd==3'd3&&host_words==RESPONSE_WORDS)||
         ((state==CLAIMED||state==RESPONSE)&&host_cmd==3'd4));
    wire cpu_fire=cpu_io_valid&&cpu_io_ready;
    wire host_fire=host_io_valid&&host_io_ready;
    // One muxed synchronous RAM port; inaccessible addresses never
    // selected for read or write. Reuse after independently captured
    // full request; response shorter than request.
    wire ram_access=cpu_fire||host_fire;
    wire [8:0] ram_addr=cpu_fire?cpu_words:host_words;
    wire ram_write=ram_access&&(cpu_fire?cpu_io_write:host_io_write);
    wire [15:0] ram_wdata=cpu_fire?cpu_wdata:host_wdata;
    always @(posedge clk)begin
        if(ram_write)ram[ram_addr]<=ram_wdata;
        if(ram_access&&!ram_write)ram_q<=ram[ram_addr];
    end
    assign cpu_rvalid=!rst&&!trusted_revoke&&!cancel_active&&state==READY&&cpu_rvalid_q;
    assign host_rvalid=!rst&&!trusted_revoke&&!cancel_active&&state==CLAIMED&&host_rvalid_q;
    assign cpu_rdata=cpu_rvalid?ram_q:16'b0;
    assign host_rdata=host_rvalid?ram_q:16'b0;

    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;armed<=0;next_id<=32'd1;
            req_boot<=0;req_lease<=0;req_owner<=0;req_id<=0;
            cpu_words<=0;host_words<=0;cpu_rvalid_q<=0;host_rvalid_q<=0;
            cpu_rejected<=0;host_rejected<=0;
        end else begin
            cpu_rvalid_q<=cpu_fire&&!cpu_io_write;
            host_rvalid_q<=host_fire&&!host_io_write;
            cpu_rejected<=cpu_io_valid&&!cpu_io_ready;
            host_rejected<=(host_cmd_valid&&!host_cmd_ready)||(host_io_valid&&!host_io_ready);
            if(cpu_fire)cpu_words<=cpu_words+9'd1;
            if(host_fire)host_words<=host_words+9'd1;
            if(trusted_revoke)begin
                // Before CLAIM no file callback has seen this request.
                // After CLAIM result may be durable, so fence even if
                // a full receipt had already been staged or published.
                if(state==CLAIMED||state==RESPONSE||state==READY||state==FENCED)state<=FENCED;
                else state<=IDLE;
                armed<=0;cpu_words<=0;host_words<=0;
                if(cpu_cmd_valid)cpu_rejected<=1;
            end else if(cancel_active)begin
                if(state==CLAIMED||state==RESPONSE||state==READY)begin
                    state<=FENCED;armed<=0;
                end else state<=IDLE;
                cpu_words<=0;host_words<=0;
            end else if(trusted_arm_valid&&trusted_arm_ready)begin
                armed<=1;state<=IDLE;
                req_boot<=trusted_boot;req_lease<=trusted_lease;req_owner<=trusted_owner;
                req_id<=0;cpu_words<=0;host_words<=0;
            end else begin
                if(cpu_cmd_valid)case(cpu_cmd)
                    3'd1:if(armed&&state==IDLE&&next_id!=0)begin
                        state<=FILL;cpu_words<=0;host_words<=0;
                    end else begin
                        cpu_rejected<=1;
                        if(armed&&state==IDLE&&next_id==0)begin state<=FENCED;armed<=0;end
                    end
                    3'd2:if(armed&&state==FILL&&cpu_words==REQUEST_WORDS&&next_id!=0)begin
                        state<=QUEUED;req_id<=next_id;next_id<=next_id+1'b1;host_words<=0;
                    end else cpu_rejected<=1;
                    3'd3:if(armed&&state==READY&&cpu_words==RESPONSE_WORDS)begin
                        state<=IDLE;cpu_words<=0;host_words<=0;
                    end else cpu_rejected<=1;
                    default:cpu_rejected<=1;
                endcase
                // Claim/progress/publish ownership never relies on
                // simultaneous guest commands. Actual cancel is above.
                if(host_cmd_valid&&host_cmd_ready)case(host_cmd)
                    3'd1:begin state<=CLAIMED;host_words<=0;end
                    3'd2:begin state<=RESPONSE;host_words<=0;end
                    3'd3:begin state<=READY;cpu_words<=0;end
                    3'd4:begin state<=FENCED;armed<=0;cpu_words<=0;host_words<=0;end
                    default: ;
                endcase
            end
        end
    end
endmodule
