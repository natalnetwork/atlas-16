`timescale 1ns/1ps
module tb_ne2000_grant_handoff #(parameter H=5,D=7,FAULT_CASE=0);
    logic h_clk=0,d_clk=0,hen=1,den=1,rst=1,transport_reset=0;
    always #H if(hen)h_clk=~h_clk;
    always #D if(den)d_clk=~d_clk;
    logic external_fence=1,current_session_valid=0,grant_valid=0;
    logic [63:0] provisioned_lifetime=64'h100000004,current_session=0;
    logic [63:0] grant_lifetime=0,grant_expected_lease=0,grant_session=0;
    wire grant_ready,authority_fault,lease_exhausted,ingress_fence,service_authorized;
    wire [63:0] boot_lifetime,lease_token,authorized_session,last_lease;
    atlas_ne2000_service_authority allocator(.clk(h_clk),.*);
    logic [63:0] d_provisioned_lifetime=64'h100000004;
    logic d_local_fence=0,d_quiescent=0,d_peer_confirmed=1;
    logic [63:0] bad_h_life=0,bad_h_lease=0,bad_h_session=0;
    wire h_request_authorized,h_reader_authorized,h_drained,d_drained,h_rejected,d_authorized;
    wire [63:0] h_lifetime,h_lease,h_session,d_lifetime,d_lease,d_session,h_last_attempt,d_last_seen;
    atlas_ne2000_grant_handoff dut(
        .h_source_authorized(service_authorized),.h_source_fence(ingress_fence),
        .h_source_lifetime(boot_lifetime^bad_h_life),.h_source_lease(lease_token^bad_h_lease),
        .h_source_session(authorized_session^bad_h_session),.*);
    integer checks=0,cycles,actual_grants=0,h_admissions=0,attempts=0;
    logic prev_d=0,prev_h=0,prev_offer=0,prev_mark=0;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
        checks=checks+1;
    endtask
    task ht;@(posedge h_clk);#1;endtask
    task dt;@(posedge d_clk);#1;endtask
    always @(posedge d_clk)if(!rst)begin
        if(d_authorized&&!prev_d)actual_grants=actual_grants+1;
        prev_d<=d_authorized;
        if(dut.d_live_mark&&!prev_mark)ck(dut.commit_sync[1],"registered destination active mark only after received commit");
        prev_mark<=dut.d_live_mark;
        if(!d_authorized)ck({d_lifetime,d_lease,d_session}==0,"destination masked without local grant");
        if(d_authorized)ck(d_lease!=0&&d_session!=0&&d_lifetime==d_provisioned_lifetime,"destination exact nonzero retained grant");
    end
    always @(posedge h_clk)if(!rst)begin
        if(h_request_authorized&&!prev_h)h_admissions=h_admissions+1;
        prev_h<=h_request_authorized;
        if(dut.h_offer&&!prev_offer)attempts=attempts+1;
        prev_offer<=dut.h_offer;
        if(h_request_authorized)ck(h_reader_authorized&&service_authorized&&h_lifetime==boot_lifetime&&h_lease==lease_token&&h_session==authorized_session,"request exact locally admitted grant");
        if(!h_reader_authorized)ck({h_lifetime,h_lease,h_session}==0,"source fields masked without reader grant");
    end
    task allocate(input [63:0] key);
        @(negedge h_clk);current_session_valid=1;current_session=key;external_fence=0;grant_valid=0;
        grant_lifetime=provisioned_lifetime;grant_expected_lease=last_lease;grant_session=key;
        cycles=0;while(!grant_ready)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"real allocator ready");end
        @(negedge h_clk);grant_valid=1;#1;ck(grant_ready,"exact allocator request");ht();
        @(negedge h_clk);grant_valid=0;ht();ck(service_authorized&&authorized_session==key,"actual allocator active");
    endtask
    task fresh_peer;
        @(negedge d_clk);d_peer_confirmed=0;dt();@(negedge d_clk);d_peer_confirmed=1;dt();
    endtask
    task await_pair(input [63:0] lease,key);
        cycles=0;while(!h_request_authorized)begin ht();cycles=cycles+1;if(cycles>500)$fatal(1,"qualified grant did not arrive lease=%h",lease);end
        ck(d_authorized&&h_reader_authorized&&h_lifetime==boot_lifetime&&d_lifetime==boot_lifetime&&h_lease==lease&&d_lease==lease&&h_session==key&&d_session==key,"coherent real pair");ht();dt();ck(h_request_authorized&&d_authorized,"pair persists across host and destination acceptance edges");
    endtask
    task await_drains;
        cycles=0;while(!h_drained||!d_drained)begin ht();cycles=cycles+1;if(cycles>1000)$fatal(1,"four phase drain timeout");end
        ck(!h_request_authorized&&!d_authorized,"drain is transport only, gates closed");
    endtask
    task revoke_h;
        @(negedge h_clk);external_fence=1;#1;ck(!h_request_authorized&&!h_reader_authorized,"source authority loss immediate local fence");ht();
    endtask
    initial begin
        repeat(5)ht();repeat(5)dt();@(negedge d_clk);den=0;rst=0;
        repeat(10)ht();ck(!h_drained&&!h_request_authorized,"halted destination prevents startup release proof");
        den=1;repeat(10)dt();await_drains();
        @(negedge h_clk);hen=0;@(negedge d_clk);transport_reset=1;repeat(4)dt();
        @(negedge d_clk);transport_reset=0;repeat(10)dt();ck(!d_drained&&!d_authorized,"halted source prevents idle startup proof with no offer");
        hen=1;await_drains();
        if(FAULT_CASE)begin
            @(negedge d_clk);d_quiescent=1;fresh_peer();
            allocate(64'h300000001);
            cycles=0;while(!h_rejected)begin ht();ck(!h_request_authorized&&!h_reader_authorized&&!d_authorized,"corrupt grant echo may not commit");cycles=cycles+1;if(cycles>300)$fatal(1,"corrupt echo not rejected");end
            await_drains();ck(actual_grants==0&&h_admissions==0&&h_last_attempt==1,"corrupt prepared tuple never activated");
            revoke_h();await_drains();
            allocate(64'h300000002);
            cycles=0;while(h_last_attempt!=2)begin ht();cycles=cycles+1;if(cycles>300)$fatal(1,"new attempted grant");end
            if(FAULT_CASE==1||FAULT_CASE==2)begin
                cycles=0;while(!h_rejected)begin ht();ck(!h_request_authorized&&!d_authorized,"destination high-water independently refuses stale grant");cycles=cycles+1;if(cycles>300)$fatal(1,"destination high-water did not reject");end
                await_drains();ck(actual_grants==0&&h_admissions==0&&h_last_attempt==2,"no replay below destination retained high-water");
            end else begin
                await_pair(2,64'h300000002);ck(actual_grants==1&&h_admissions==1,"new exact grant works after corrupted echo");
            end
            $display("PASS corrupted prepared grant fixture %0d checks %0d",FAULT_CASE,checks);$finish;
        end
        // Source may prepare/commit, but no destination admission until
        // real peer low/high and independent actual-local quiescence.
        allocate(64'h300000001);
        repeat(20)dt();ck(!d_authorized&&!h_request_authorized&&h_last_attempt==1&&d_last_seen==1,"prepared grant is not admission");
        @(negedge d_clk);d_quiescent=1;
        repeat(12)dt();ck(!d_authorized&&!h_request_authorized,"prior high peer not genuine fresh");
        @(negedge d_clk);d_quiescent=0;fresh_peer();repeat(12)dt();ck(!d_authorized&&!h_request_authorized,"fresh peer without actual quiescence not enough");
        @(negedge d_clk);d_quiescent=1;await_pair(1,64'h300000001);
        ck(actual_grants==1,"one actual grant accepted");
        // Ongoing work naturally makes true local quiescence false.
        @(negedge d_clk);d_quiescent=0;repeat(10)dt();ck(d_authorized&&h_request_authorized,"admitted grant survives outstanding work");
        // Independent local loss closes destination immediately; historical
        // source observer may read prior result, never start new operation.
        @(negedge d_clk);d_local_fence=1;#1;ck(!d_authorized&&d_lease==0,"local destination fence immediate");dt();
        cycles=0;while(h_request_authorized)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"delivered local loss");end
        ck(h_reader_authorized&&h_lease==1,"historical reader independent of launch permission");
        await_drains();
        @(negedge d_clk);d_local_fence=0;d_quiescent=1;fresh_peer();
        repeat(20)ht();ck(!h_request_authorized&&!d_authorized&&h_last_attempt==1&&attempts==1,"same source grant never reissued after destination loss");
        revoke_h();await_drains();
        // Fresh lease cannot synthesize peer withdrawal: a locally seen
        // low after old loss is consumed on the next grant.
        allocate(64'h300000002);await_pair(2,64'h300000002);
        // Change just the source-side high session bits while real
        // allocator stays active, then restore them. A sampled loss
        // must never revive the historical reader or replay the grant.
        @(negedge h_clk);bad_h_session=64'h100000000;#1;ck(!h_reader_authorized&&!h_request_authorized,"full source session comparison");ht();
        @(negedge h_clk);bad_h_session=0;await_drains();repeat(10)ht();
        ck(!h_reader_authorized&&!h_request_authorized&&service_authorized,"sampled source identity loss sticky even after exact tuple returns");
        revoke_h();await_drains();ck(!h_reader_authorized,"source loss removes historical read permission");
        // Halt destination before offer; revoke source before prepare ACK.
        @(negedge d_clk);den=0;
        allocate(64'h300000003);repeat(10)ht();ck(!h_drained&&!h_request_authorized,"stopped destination cannot acknowledge new grant");
        @(negedge h_clk);bad_h_session=64'h100000000;ht();
        @(negedge h_clk);bad_h_session=0;repeat(8)ht();
        ck(!h_drained&&!h_reader_authorized,"source must await prepare ACK before withdrawal");
        den=1;await_drains();
        ck(actual_grants==2&&h_last_attempt==3&&d_last_seen==3&&service_authorized,"sampled canceled prepare cannot activate after exact source returns");
        revoke_h();await_drains();
        // Prepare while local quiescence false, then source loss before
        // local admission; a fresh peer afterward cannot resurrect it.
        @(negedge d_clk);d_quiescent=0;
        allocate(64'h300000004);repeat(20)dt();ck(!d_authorized&&d_last_seen==4,"commit waiting for actual local proof");
        revoke_h();await_drains();
        @(negedge d_clk);d_quiescent=1;fresh_peer();
        repeat(10)dt();ck(actual_grants==2&&!d_authorized,"no stale commit after withdrawal");
        // Coordinated transport reset while a grant is live retains both
        // floors; unchanged real allocator grant must not replay.
        allocate(64'h300000005);await_pair(5,64'h300000005);
        @(negedge h_clk);hen=0;@(negedge d_clk);transport_reset=1;#1;
        ck(!d_authorized&&!h_request_authorized&&!h_reader_authorized,"common transport reset masks both local gates");
        repeat(8)dt();ck(h_last_attempt==5&&d_last_seen==5&&last_lease==5,"high-water retained across transport reset");
        @(negedge d_clk);transport_reset=0;repeat(12)dt();ck(!d_authorized&&!d_drained,"stopped source prevents coordinated release proof");
        hen=1;await_drains();repeat(20)ht();ck(!h_request_authorized&&!d_authorized&&attempts==5,"actual allocator old grant cannot replay");
        revoke_h();await_drains();
        allocate(64'h300000006);
        repeat(20)dt();ck(!d_authorized,"reset cannot fabricate fresh peer low");
        fresh_peer();await_pair(6,64'h300000006);
        revoke_h();await_drains();
        @(negedge h_clk);transport_reset=1;repeat(5)ht();repeat(5)dt();
        ck(h_last_attempt==6&&d_last_seen==6&&last_lease==6,"both clocked floors survive coordinated transport reset");
        @(negedge h_clk);transport_reset=0;await_drains();
        // Revoke exactly after the returned prepared echo, before
        // local commit. Destination will never see commit.
        allocate(64'h300000007);
        cycles=0;while(dut.h_state!=dut.H_CHECK)begin ht();cycles=cycles+1;if(cycles>300)$fatal(1,"prepare echo edge");end
        revoke_h();await_drains();
        ck(!d_authorized&&actual_grants==4&&h_last_attempt==7&&d_last_seen==7,"source revoke on echo-check prevents commit");
        // Mismatched destination provisioned lifetime cannot install an
        // apparently plausible source tuple, even if proof is available.
        @(negedge d_clk);d_provisioned_lifetime=d_provisioned_lifetime^64'h100000000;fresh_peer();
        allocate(64'h300000008);
        cycles=0;while(!h_rejected)begin ht();cycles=cycles+1;if(cycles>300)$fatal(1,"destination malformed grant reject");end
        await_drains();ck(d_last_seen==7&&h_last_attempt==8&&!h_reader_authorized,"rejected grant did not alter destination retained high-water");revoke_h();
        // Restoring old provisioned lifetime cannot undo the sticky local
        // provisioning mismatch fault without coordinated boot reset.
        @(negedge d_clk);d_provisioned_lifetime=boot_lifetime;fresh_peer();
        allocate(64'h300000009);
        cycles=0;while(h_last_attempt!=9)begin ht();cycles=cycles+1;if(cycles>300)$fatal(1,"new attempted grant after restore");end
        cycles=0;while(!h_rejected)begin ht();cycles=cycles+1;if(cycles>300)$fatal(1,"sticky destination lifetime fault");end
        await_drains();ck(actual_grants==4&&h_admissions==4&&d_last_seen==7&&attempts==9,$sformatf("exact real grant counts d=%0d h=%0d last=%0d",actual_grants,h_admissions,d_last_seen));
        $display("PASS trusted grant handoff ratio %0d:%0d checks %0d actual grants %0d request admissions %0d",H,D,checks,actual_grants,h_admissions);$finish;
    end
    initial begin #20000000;$fatal(1,"timeout");end
endmodule
