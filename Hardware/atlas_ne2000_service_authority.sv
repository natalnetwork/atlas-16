// MIT — retained trusted h_clk lease allocator. No physical HPS binding.
// All source fields are coherent synchronous trusted inputs, not NIC data.
// Only coordinated reset is allowed to reset this owner's high-water.
module atlas_ne2000_service_authority #(
    parameter logic [63:0] LEASE_LIMIT=64'hffffffffffffffff
)(
    input logic clk,rst,external_fence,
    input logic [63:0] provisioned_lifetime,current_session,
    input logic current_session_valid,
    input logic grant_valid,
    input logic [63:0] grant_lifetime,grant_expected_lease,grant_session,
    output logic grant_ready,authority_fault,lease_exhausted,
    output logic [63:0] boot_lifetime,lease_token,authorized_session,last_lease,
    output logic ingress_fence,service_authorized
);
    logic active_q,settle_q,armed_q,fault_q;
    logic [63:0] session_high,sampled_session;
    logic sampled_valid;
    wire bad_lifetime=provisioned_lifetime==0||provisioned_lifetime!=boot_lifetime;
    wire bad_session=current_session_valid&&(current_session==0||current_session<session_high);
    assign authority_fault=fault_q||bad_lifetime||bad_session;
    assign lease_exhausted=last_lease==LEASE_LIMIT;
    wire source_ok=!rst&&!external_fence&&!authority_fault&&current_session_valid;
    wire session_stable=sampled_valid&&sampled_session==current_session;
    wire live=source_ok&&current_session==authorized_session;
    assign service_authorized=active_q&&!settle_q&&live;
    assign ingress_fence=!service_authorized;
    wire grant_exact=grant_lifetime==boot_lifetime&&grant_expected_lease==last_lease&&
                     grant_session==current_session;
    assign grant_ready=source_ok&&session_stable&&!active_q&&armed_q&&!lease_exhausted&&grant_exact;
    wire allocate=grant_valid&&grant_ready;

    always_ff @(posedge clk)begin
        if(rst)begin
            boot_lifetime<=provisioned_lifetime;lease_token<=0;authorized_session<=0;
            last_lease<=0;session_high<=0;sampled_session<=0;sampled_valid<=0;
            active_q<=0;settle_q<=0;armed_q<=0;fault_q<=provisioned_lifetime==0;
        end else begin
            sampled_session<=current_session;sampled_valid<=current_session_valid;
            if(bad_lifetime||bad_session)fault_q<=1;
            if(current_session_valid&&current_session>session_high)session_high<=current_session;
            // Each attempted valid edge consumes the arm even if refused.
            // Session/fence transitions require an independently sampled low-valid.
            if(!source_ok||!session_stable||active_q||grant_valid)armed_q<=0;
            else armed_q<=1;
            if(allocate)begin
                last_lease<=last_lease+64'd1;
                lease_token<=last_lease+64'd1;
                authorized_session<=current_session;active_q<=1;settle_q<=1;
            end else if(!live)begin
                active_q<=0;settle_q<=0;
            end else if(settle_q)settle_q<=0;
        end
    end
endmodule
