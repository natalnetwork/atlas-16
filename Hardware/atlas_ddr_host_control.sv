// HPS-only capability handoff for a previously verified exclusive DDR range.
// This does not discover/verify Linux memory ownership; the privileged host
// MUST establish actual reservation, initialized DDR and bridge availability
// before issuing the exact ARM command. No Hack/Hack+ guest writes reach
// these raw HPS mailbox words. The full command is intercepted before the
// legacy mailbox so its low byte does not become a legacy opcode.
// Ordinary legacy mailbox data staging/commands retain their meanings.
module atlas_ddr_host_control(
    input logic clk,port_rst,clock_ready,
    input logic [4:0] host_addr,
    input logic [31:0] host_wdata,
    input logic host_write,host_read,
    input logic [31:0] core_rdata,
    output logic [31:0] host_rdata,
    output logic core_write,core_read,
    input logic guard_enabled,guard_quiescent,guard_config_rejected,client_drained,
    output logic hps_ready,cfg_verified,enable_request,quiesce_request,client_hold,
    output logic [26:0] cfg_base_line
);
    localparam [31:0] ARM=32'ha716dd11,REVOKE=32'ha716dd12,START=32'ha716dd13;
    typedef enum logic [1:0] {DISABLED,ARMING,ACTIVE,DRAIN} state_t;
    state_t state;
    logic [31:0] staged_byte_base;
    logic stage_valid,rejected,run_allowed;
    wire arm_cmd=host_write&&host_addr==0&&host_wdata==ARM;
    wire revoke_cmd=host_write&&host_addr==0&&host_wdata==REVOKE;
    wire start_cmd=host_write&&host_addr==0&&host_wdata==START;
    wire range_valid=stage_valid&&staged_byte_base[4:0]==0&&
        ({1'b0,staged_byte_base}+33'h08000000<=33'h40000000);
    assign core_write=!port_rst&&host_write&&!arm_cmd&&!revoke_cmd&&!start_cmd;
    assign core_read=!port_rst&&host_read;
    // Status word high half reserved for DDR profile, legacy low half
    // unchanged. Bit 23:16: stage_valid, transitioning, hold, rejected,
    // verified, client-drained, guard-quiescent, active-enabled.
    wire [7:0] flags={stage_valid,state==ARMING||state==DRAIN,client_hold,rejected,
                     cfg_verified,client_drained,guard_quiescent,state==ACTIVE&&guard_enabled};
    assign host_rdata=host_addr==1?{8'hd3,flags,core_rdata[15:0]}:core_rdata;
    assign hps_ready=!port_rst&&state!=DISABLED;
    assign cfg_verified=hps_ready;
    assign quiesce_request=port_rst||state==DISABLED||state==DRAIN||revoke_cmd||!clock_ready;
    assign client_hold=port_rst||state!=ACTIVE||!guard_enabled||!run_allowed||revoke_cmd||!clock_ready;
    always_ff @(posedge clk)begin
        if(port_rst)begin state<=DISABLED;staged_byte_base<=0;stage_valid<=0;cfg_base_line<=0;rejected<=0;run_allowed<=0;enable_request<=0;end
        else begin
            enable_request<=0;
            if(clock_ready&&state==DISABLED&&host_write&&host_addr==3&&guard_quiescent&&client_drained)begin
                staged_byte_base<=host_wdata;stage_valid<=1;
            end
            if(arm_cmd)begin
                if(clock_ready&&state==DISABLED&&guard_quiescent&&client_drained&&range_valid)begin
                    cfg_base_line<=staged_byte_base[31:5];stage_valid<=0;
                    rejected<=0;run_allowed<=0;enable_request<=1;state<=ARMING;
                end else begin rejected<=1;if(state==DISABLED)stage_valid<=0;end
            end
            if(start_cmd)begin
                if(clock_ready&&state==ACTIVE&&guard_enabled&&client_drained&&!run_allowed)run_allowed<=1;
                else rejected<=1;
            end
            if(revoke_cmd||!clock_ready)begin
                stage_valid<=0;run_allowed<=0;
                if(!clock_ready&&state!=DISABLED)rejected<=1;
                // Do not keep DRAIN stuck if the clock remains lost.
                if(state==DRAIN&&guard_quiescent&&client_drained)begin
                    state<=DISABLED;cfg_base_line<=0;
                end else if(state!=DISABLED)state<=DRAIN;
            end else case(state)
                ARMING:if(guard_config_rejected)begin rejected<=1;state<=DRAIN;end
                       else if(guard_enabled)state<=ACTIVE;
                ACTIVE:if(!guard_enabled)begin rejected<=1;run_allowed<=0;state<=DRAIN;end
                DRAIN:if(guard_quiescent&&client_drained)begin
                    state<=DISABLED;cfg_base_line<=0;stage_valid<=0;
                end
                default: ;
            endcase
        end
    end
endmodule
