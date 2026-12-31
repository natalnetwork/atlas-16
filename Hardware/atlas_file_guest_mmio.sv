// DOS2e candidate: a private retired CPU-MMIO endpoint for DOS2d.
// It does not assert owner authority. The trust adapter must independently
// qualify the live owner/session (including revocation and durable boot).
// No production aperture, host bridge or public SYS allocation.
module atlas_file_guest_mmio (
    input logic clk,rst,cpu_rst,hack_plus,service_active,irq_context,
    input logic cpu_select,cpu_retire,cpu_read_intent,cpu_write_intent,
    input logic [2:0] cpu_offset,
    input logic [15:0] cpu_wdata,
    output logic [15:0] cpu_rdata,
    input logic trusted_live,trusted_arm_valid,trusted_recovered,
    input logic [63:0] trusted_boot,trusted_lease,
    input logic [15:0] trusted_owner,
    input logic trusted_revoke,
    output logic trusted_arm_ready,
    output logic armed,
    output logic [2:0] state_code,
    output logic fenced,req_valid,
    output logic [63:0] req_boot,req_lease,
    output logic [15:0] req_owner,
    output logic [31:0] req_id,
    output logic [8:0] cpu_words,
    input logic host_cmd_valid,
    input logic [2:0] host_cmd,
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
    wire match_live=trusted_live&&trusted_boot==req_boot&&
        trusted_lease==req_lease&&trusted_owner==req_owner;
    wire revoke_now=cpu_rst||trusted_revoke||(armed&&!match_live);
    wire arm_ready;
    assign trusted_arm_ready=arm_ready&&trusted_live&&!cpu_rst;
    wire allowed_cmd,put_word,fetch_word;
    wire port_ready,port_rvalid,port_rejected;
    wire [15:0] port_rdata;
    atlas_file_guest_frontend frontend(.clk(clk),.rst(rst),.hack_plus(hack_plus),.service_active(service_active),.irq_context(irq_context),
        .cpu_select(cpu_select),.cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_write_intent(cpu_write_intent),
        .cpu_offset(cpu_offset),.cpu_wdata(cpu_wdata),.cpu_rdata(cpu_rdata),
        .match_live(match_live),.revoke_now(revoke_now),.armed(armed),.state_code(state_code),.cpu_words(cpu_words),
        .allowed_cmd(allowed_cmd),.put_word(put_word),.fetch_word(fetch_word),.port_ready(port_ready),.port_rvalid(port_rvalid),
        .port_rejected(port_rejected),.port_rdata(port_rdata));
    atlas_file_transport transport(.clk(clk),.rst(rst),
        .trusted_arm_valid(trusted_arm_valid&&trusted_arm_ready),
        .trusted_recovered(trusted_recovered),.trusted_boot(trusted_boot),
        .trusted_lease(trusted_lease),.trusted_owner(trusted_owner),
        .trusted_arm_ready(arm_ready),.trusted_revoke(revoke_now),
        .armed(armed),.state_code(state_code),.fenced(fenced),.req_valid(req_valid),
        .req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),
        .cpu_cmd_valid(allowed_cmd),.cpu_cmd(cpu_wdata[2:0]),
        .cpu_io_valid(put_word||fetch_word),.cpu_io_write(put_word),.cpu_wdata(cpu_wdata),
        .cpu_io_ready(port_ready),.cpu_rvalid(port_rvalid),.cpu_rdata(port_rdata),.cpu_rejected(port_rejected),.cpu_words(cpu_words),
        .host_cmd_valid(host_cmd_valid),.host_cmd(host_cmd),.host_boot(host_boot),
        .host_lease(host_lease),.host_id(host_id),.host_cmd_ready(host_cmd_ready),
        .host_io_valid(host_io_valid),.host_io_write(host_io_write),.host_wdata(host_wdata),
        .host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_rdata),
        .host_rejected(host_rejected),.host_words(host_words));
endmodule

// Shared retired frontend: no transport, owner admission or CDC of its own.
module atlas_file_guest_frontend(
    input logic clk,rst,hack_plus,service_active,irq_context,
    input logic cpu_select,cpu_retire,cpu_read_intent,cpu_write_intent,
    input logic [2:0] cpu_offset,
    input logic [15:0] cpu_wdata,
    output logic [15:0] cpu_rdata,
    input logic match_live,revoke_now,armed,
    input logic [2:0] state_code,
    input logic [8:0] cpu_words,
    output wire allowed_cmd,put_word,fetch_word,
    input logic port_ready,port_rvalid,port_rejected,
    input logic [15:0] port_rdata
);
    localparam logic [2:0] IDLE=0,READY=5;
    wire access_ok=!rst&&!revoke_now&&armed&&match_live&&
        hack_plus&&service_active&&!irq_context&&cpu_select;
    wire simple_write=access_ok&&cpu_retire&&cpu_write_intent&&!cpu_read_intent;
    wire simple_read=access_ok&&cpu_retire&&cpu_read_intent&&!cpu_write_intent;
    wire dual_intent=access_ok&&cpu_retire&&cpu_read_intent&&cpu_write_intent;
    logic reject_sticky,latch_valid,fetch_pending;
    logic [15:0] held_word;
    wire command= simple_write&&cpu_offset==0;
    wire clear_reject=command&&cpu_wdata==5&&state_code==IDLE;
    assign allowed_cmd=command&&cpu_wdata>=1&&cpu_wdata<=4&&
        (cpu_wdata!=3||(!latch_valid&&!fetch_pending));
    assign put_word=simple_write&&cpu_offset==2;
    assign fetch_word=simple_write&&cpu_offset==3&&cpu_wdata==0&&
        !latch_valid&&!fetch_pending;
    wire take_word=simple_read&&cpu_offset==4&&latch_valid;
    // Reading the STATUS or count is side-effect-free. A DATA read has
    // an effect only at a pure read retirement, never on a fetch/hold
    // or the input side of an RMW instruction.
    always_comb begin
        cpu_rdata=0;
        if(access_ok&&cpu_read_intent&&!cpu_write_intent)case(cpu_offset)
            1:cpu_rdata={9'b0,fetch_pending,reject_sticky||port_rejected,latch_valid,armed,state_code};
            4:cpu_rdata=latch_valid&&state_code==READY?held_word:16'd0;
            5:cpu_rdata={7'b0,cpu_words};
            default: ;
        endcase
    end
    always_ff @(posedge clk)begin
        if(rst||revoke_now||!armed)begin
            reject_sticky<=0;latch_valid<=0;fetch_pending<=0;held_word<=0;
        end else begin
            if(clear_reject)reject_sticky<=0;
            else if(port_rejected||dual_intent||
                    (command&&!allowed_cmd)||(put_word&&!port_ready)||
                    (simple_write&&cpu_offset==3&&(!fetch_word||!port_ready))||
                    (simple_write&&cpu_offset!=0&&cpu_offset!=2&&cpu_offset!=3)||
                    (simple_read&&cpu_offset!=1&&cpu_offset!=5&&!take_word))
                reject_sticky<=1;
            if(allowed_cmd&&cpu_wdata==4)begin
                latch_valid<=0;fetch_pending<=0;held_word<=0;
            end else if(state_code!=READY)begin
                latch_valid<=0;fetch_pending<=0;held_word<=0;
            end else begin
                if(fetch_word&&port_ready)fetch_pending<=1;
                if(port_rvalid&&fetch_pending)begin
                    held_word<=port_rdata;latch_valid<=1;fetch_pending<=0;
                end
                if(take_word)begin latch_valid<=0;held_word<=0;end
            end
        end
    end
endmodule
