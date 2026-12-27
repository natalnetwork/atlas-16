// MIT — trusted local host-link session fence (no MMIO or physical PHY).
// All inputs are synchronous to clk. rst is coordinated hardware reset;
// quiesce is the trusted revoke/link-loss request, NOT a guest command.
// local_drained and peer_reset_confirmed are trusted opening evidence;
// later loss of peer service must explicitly assert quiesce. This module
// neither drains the actual NIC nor proves a fresh ID across power loss.
// The supervisor must ensure those conditions before opening a session.
module atlas_ne2000_session_guard(
    input logic clk,rst,quiesce,
    input logic local_drained,peer_reset_confirmed,
    input logic open_valid,
    input logic [63:0] open_session,
    output logic open_ready,open_accepted,open_rejected,
    output logic active,
    output logic [63:0] active_session,
    input logic [63:0] rx_session,tx_session,completion_session,
    output logic rx_match,tx_match,completion_match
);
    logic active_q,armed;
    logic [63:0] high_water;
    // Opening and matching are different accepted edges. Mask current
    // session before revocation/reset edge; no new action can use it
    // if the downstream ready/valid guard consumes these predicates.
    assign active=active_q&&!rst&&!quiesce;
    assign active_session=active?high_water:64'b0;
    assign rx_match=active&&rx_session==high_water;
    assign tx_match=active&&tx_session==high_water;
    assign completion_match=active&&completion_session==high_water;

    // Administrative offer is one-shot: a low valid edge arms the
    // next offer. Reset/quiesce clears arm, so a held old offer cannot
    // resurrect a session. Missing drain/reset evidence backpressures
    // without consuming or changing high-water. On a ready edge an
    // invalid/old ID is consumed with reject and must be withdrawn.
    assign open_ready=!rst&&!quiesce&&!active_q&&armed&&local_drained&&peer_reset_confirmed;
    wire fresh=open_session>high_water; // unsigned full 64 bits, zero inherently excluded
    assign open_accepted=open_valid&&open_ready&&fresh;
    assign open_rejected=open_valid&&open_ready&&!fresh;
    always_ff @(posedge clk)begin
        if(rst)begin
            active_q<=0;armed<=0;high_water<=0;
        end else if(quiesce)begin
            active_q<=0;armed<=0; // high-water persists in this reset lifetime
        end else if(!active_q)begin
            if(open_valid&&open_ready)begin
                armed<=0;
                if(open_accepted)begin
                    high_water<=open_session;active_q<=1;
                end
            end else if(!open_valid)armed<=1;
        end
    end
endmodule
