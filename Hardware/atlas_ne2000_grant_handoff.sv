// MIT — optional trusted authority handoff, separate from ordinary NIC
// commands. Coherent prepare/commit/withdraw over two independent clocks.
// Transport reset masks both domains but never resets retained high-water.
// No physical HPS binding or proof of actual NIC owner drain here.
module atlas_ne2000_grant_handoff(
    input logic h_clk,d_clk,rst,transport_reset,
    input logic h_source_authorized,h_source_fence,
    input logic [63:0] h_source_lifetime,h_source_lease,h_source_session,
    input logic d_local_fence,d_quiescent,d_peer_confirmed,
    input logic [63:0] d_provisioned_lifetime,
    output logic h_request_authorized,h_reader_authorized,h_drained,d_drained,h_rejected,d_authorized,
    output logic [63:0] h_lifetime,h_lease,h_session,d_lifetime,d_lease,d_session,h_last_attempt,d_last_seen
);
    wire link_reset=rst||transport_reset;
    (* async_reg = "true" *) logic [1:0] h_release,d_release;
    (* async_reg = "true" *) logic [1:0] h_up_sync,d_up_sync;
    (* async_reg = "true" *) logic [1:0] offer_sync,commit_sync,ack_sync,live_sync,reject_sync;
    wire h_up=h_release[1],d_up=d_release[1];
    wire h_live=!link_reset&&h_up&&d_up_sync[1],d_live=!link_reset&&d_up&&h_up_sync[1];
    always_ff @(posedge h_clk or posedge link_reset)begin
        if(link_reset)h_release<=0;
        else h_release<={h_release[0],1'b1};
    end
    always_ff @(posedge d_clk or posedge link_reset)begin
        if(link_reset)d_release<=0;
        else d_release<={d_release[0],1'b1};
    end
    localparam [2:0] H_IDLE=0,H_PREPARE=1,H_CHECK=2,H_COMMIT=3,H_DROP=4;
    localparam [1:0] D_IDLE=0,D_PREPARE=1,D_ACTIVE=2,D_REJECT=3;
    logic [2:0] h_state;
    logic [1:0] d_state;
    logic [191:0] h_launch,d_capture,h_echo;
    logic h_cancel,h_reader;
    logic [63:0] h_session_high,d_session_high,d_boot_lifetime;
    logic d_lifetime_fault,d_peer_armed,d_candidate_ok;

    // Registered state supplies scalar requests. The bundle stays
    // immutable through prepare, commit, withdrawal and falling ACK.
    logic h_offer,h_commit,d_ack,d_reject,d_live_mark;
    wire [63:0] h_saved_life,h_saved_lease,h_saved_session;
    wire [63:0] d_saved_life,d_saved_lease,d_saved_session;
    assign {h_saved_life,h_saved_lease,h_saved_session}=h_launch;
    assign {d_saved_life,d_saved_lease,d_saved_session}=d_capture;

    wire h_source_ok=h_source_authorized&&!h_source_fence&&h_source_lifetime!=0&&h_source_lease!=0&&h_source_session!=0;
    wire h_current=h_source_ok&&{h_source_lifetime,h_source_lease,h_source_session}==h_launch;
    wire h_new=h_source_ok&&h_source_lease>h_last_attempt&&h_source_session>=h_session_high;
    wire h_low=!ack_sync[1]&&!live_sync[1]&&!reject_sync[1];
    wire h_take=h_live&&h_state==H_IDLE&&h_low&&h_new;

    // Provisioned lifetime originates in the trusted local boot domain.
    // A changed lifetime is sticky fault, not a way to roll back lease
    // high-water. Capture validity also requires a monotonic session.
    wire d_bad_lifetime=d_provisioned_lifetime==0||d_provisioned_lifetime!=d_boot_lifetime;
    wire d_candidate_valid=d_saved_life==d_boot_lifetime&&d_saved_life!=0&&
        d_saved_lease>d_last_seen&&d_saved_session!=0&&d_saved_session>=d_session_high;
    wire d_take=d_live&&d_state==D_IDLE&&offer_sync[1];
    // Capture data only on prepare edge, then validate locally next edge.
    // No unsynchronized comparator consumes raw launch bits.
    wire d_validate=d_live&&d_state==D_PREPARE&&!d_candidate_ok&&offer_sync[1]&&
        d_candidate_valid&&!d_bad_lifetime&&!d_lifetime_fault;
    wire d_activate=d_live&&d_state==D_PREPARE&&d_candidate_ok&&offer_sync[1]&&commit_sync[1]&&
        d_quiescent&&d_peer_armed&&d_peer_confirmed&&!d_local_fence&&!d_bad_lifetime&&!d_lifetime_fault;
    assign d_authorized=d_live&&d_state==D_ACTIVE&&offer_sync[1]&&commit_sync[1]&&
        !d_local_fence&&!d_bad_lifetime&&!d_lifetime_fault;
    assign {d_lifetime,d_lease,d_session}=d_authorized?d_capture:192'b0;

    // The historical reader is intentionally separate from admission.
    // Source loss permanently clears the reader; delayed destination
    // withdrawal closes new requests but a still-current old reader may
    // observe the actual historical terminal. Never use reader as permit.
    assign h_reader_authorized=h_live&&h_reader&&h_current;
    assign h_request_authorized=h_reader_authorized&&h_state==H_COMMIT&&live_sync[1]&&!reject_sync[1];
    assign {h_lifetime,h_lease,h_session}=h_reader_authorized?h_launch:192'b0;
    assign h_drained=h_live&&h_state==H_IDLE&&h_low;
    assign d_drained=d_live&&d_state==D_IDLE&&!offer_sync[1]&&!commit_sync[1];

    // Synchronize only control scalars. The exact bundled data bank
    // uses the prepare handshake; physical routing remains a separate gate.
    always_ff @(posedge h_clk)begin
        if(!h_up)begin d_up_sync<=0;ack_sync<=0;live_sync<=0;reject_sync<=0;end
        else begin
            d_up_sync<={d_up_sync[0],d_up};ack_sync<={ack_sync[0],d_ack};
            live_sync<={live_sync[0],d_live_mark};reject_sync<={reject_sync[0],d_reject};
        end
    end
    always_ff @(posedge d_clk)begin
        if(!d_up)begin h_up_sync<=0;offer_sync<=0;commit_sync<=0;end
        else begin
            h_up_sync<={h_up_sync[0],h_up};offer_sync<={offer_sync[0],h_offer};commit_sync<={commit_sync[0],h_commit};
        end
    end

    // High-water belongs to coordinated boot reset, never link reset.
    always_ff @(posedge h_clk)begin
        if(rst)begin h_last_attempt<=0;h_session_high<=0;end
        else if(h_take)begin h_last_attempt<=h_source_lease;h_session_high<=h_source_session;end
    end
    always_ff @(posedge d_clk)begin
        if(rst)begin d_last_seen<=0;d_session_high<=0;d_boot_lifetime<=d_provisioned_lifetime;d_lifetime_fault<=d_provisioned_lifetime==0;end
        else begin
            if(d_bad_lifetime)d_lifetime_fault<=1;
            if(d_validate)begin d_last_seen<=d_saved_lease;d_session_high<=d_saved_session;end
        end
    end
    always_ff @(posedge h_clk)begin
        if(!h_up)begin h_state<=H_IDLE;h_launch<=0;h_echo<=0;h_cancel<=0;h_reader<=0;h_rejected<=0;h_offer<=0;h_commit<=0;end
        else begin
            if(!h_current)h_reader<=0;
            case(h_state)
                H_IDLE:if(h_take)begin h_launch<={h_source_lifetime,h_source_lease,h_source_session};
                    h_cancel<=0;h_reader<=0;h_rejected<=0;h_offer<=1;h_state<=H_PREPARE;end
                H_PREPARE:begin
                    if(!h_current)h_cancel<=1;
                    if(ack_sync[1])begin
                        h_echo<=d_capture;
                        h_state<=H_CHECK;
                    end
                end
                // Exact registered echo, not a raw remote comparison.
                // Even a plausible corrupted token must not commit.
                H_CHECK:begin
                    if(h_cancel||!h_current||reject_sync[1]||h_echo!=h_launch)begin
                        h_offer<=0;h_state<=H_DROP;
                        if(reject_sync[1]||h_echo!=h_launch)h_rejected<=1;
                    end else begin h_commit<=1;h_state<=H_COMMIT;end
                end
                H_COMMIT:begin
                    if(reject_sync[1])h_rejected<=1;
                    if(!h_current||reject_sync[1])begin h_offer<=0;h_commit<=0;h_state<=H_DROP;end
                    else if(live_sync[1])h_reader<=1;
                end
                H_DROP:if(h_low)h_state<=H_IDLE;
                default:begin h_offer<=0;h_commit<=0;h_state<=H_IDLE;end
            endcase
        end
    end

    // Peer confirmation must really go low after reset, local fence or
    // prior admitted grant. A high level during transport drain is not
    // fresh evidence; a prepared (not committed) grant does not consume it.
    always_ff @(posedge d_clk)begin
        if(!d_up)begin d_state<=D_IDLE;d_capture<=0;d_candidate_ok<=0;d_peer_armed<=0;d_ack<=0;d_reject<=0;d_live_mark<=0;end
        else begin
            if(!d_live||d_local_fence||d_bad_lifetime||d_lifetime_fault||d_state==D_ACTIVE||d_activate)d_peer_armed<=0;
            else if(!d_peer_confirmed)d_peer_armed<=1;
            case(d_state)
                D_IDLE:if(d_take)begin d_capture<=h_launch;d_candidate_ok<=0;d_ack<=1;d_state<=D_PREPARE;end
                D_PREPARE:if(!offer_sync[1])begin d_state<=D_IDLE;d_candidate_ok<=0;d_ack<=0;d_reject<=0;d_live_mark<=0;end
                    else if(!d_candidate_ok)begin
                        if(d_validate)d_candidate_ok<=1;
                        else begin d_reject<=1;d_state<=D_REJECT;end
                    end else if(d_local_fence||d_bad_lifetime||d_lifetime_fault)begin d_reject<=1;d_state<=D_REJECT;end
                    else if(d_activate)begin d_live_mark<=1;d_state<=D_ACTIVE;end
                D_ACTIVE:if(!offer_sync[1])begin d_state<=D_IDLE;d_candidate_ok<=0;d_ack<=0;d_reject<=0;d_live_mark<=0;end
                    else if(d_local_fence||d_bad_lifetime||d_lifetime_fault||!commit_sync[1])begin d_live_mark<=0;d_reject<=1;d_state<=D_REJECT;end
                D_REJECT:if(!offer_sync[1])begin d_state<=D_IDLE;d_candidate_ok<=0;d_ack<=0;d_reject<=0;d_live_mark<=0;end
                default:begin d_state<=D_IDLE;d_ack<=0;d_reject<=0;d_live_mark<=0;end
            endcase
        end
    end
endmodule
