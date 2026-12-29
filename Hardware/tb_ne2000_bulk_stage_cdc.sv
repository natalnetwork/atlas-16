`timescale 1ns/1ps
module tb_ne2000_bulk_stage_cdc #(parameter H=5,D=7,FAULT_CASE=0);
    logic h_clk=0,d_clk=0,reset=1,h_stop=0,hen=1,den=1;
    always #H if(hen)h_clk=~h_clk;
    always #D if(den)d_clk=~d_clk;
    logic h_fence=0,h_authorized=1,d_fence=0,d_authorized=1;
    logic [63:0] h_lifetime=64'h100000004,h_lease=64'h200000005,h_session=64'h300000006;
    logic [63:0] d_lifetime=64'h100000004,d_lease=64'h200000005,d_session=64'h300000006;
    logic h_req_valid=0,h_rsp_ready=0;
    logic [2:0] h_req_op=0;
    logic [63:0] h_req_frame=0,h_req_lifetime=0,h_req_lease=0,h_req_session=0;
    logic [10:0] h_req_length=0;logic [8:0] h_req_index=0;logic [31:0] h_req_data=0;logic [3:0] h_req_be=15;
    logic [63:0] h_rsp_lifetime=0,h_rsp_lease=0,h_rsp_session=0;
    wire h_req_ready,h_req_denied,h_rsp_valid,h_drained,d_drained,h_quarantined,h_fault;
    wire [2:0] h_rsp_op;wire [63:0] h_rsp_frame;wire [8:0] h_rsp_index;wire [1:0] h_rsp_status;wire [31:0] h_rsp_data;
    wire stage_req_valid,stage_req_ready,stage_req_denied,stage_rsp_ready,stage_rsp_valid,stage_rsp_error;
    wire [2:0] stage_req_op;wire [63:0] stage_req_frame,stage_req_lifetime,stage_req_lease,stage_req_session;
    wire [10:0] stage_req_length;wire [8:0] stage_req_index;wire [31:0] stage_req_data;wire [3:0] stage_req_be;
    wire [63:0] stage_rsp_lifetime,stage_rsp_lease,stage_rsp_session;wire [31:0] stage_rsp_data;
    wire [1:0] stage_state;wire [63:0] last_frame_id;
    atlas_ne2000_bulk_stage_cdc dut(.*);
    atlas_ne2000_bulk_rx_stage stage(.clk(d_clk),.rst(reset),.ingress_fence(d_fence),
        .service_authorized(d_authorized),.boot_lifetime(d_lifetime),.lease_token(d_lease),.authorized_session(d_session),
        .req_valid(stage_req_valid),.req_op(stage_req_op),.req_frame_id(stage_req_frame),
        .req_lifetime(stage_req_lifetime),.req_lease(stage_req_lease),.req_session(stage_req_session),
        .req_length(stage_req_length),.req_index(stage_req_index),.req_wdata(stage_req_data),.req_be(stage_req_be),
        .req_ready(stage_req_ready),.req_denied(stage_req_denied),
        .rsp_ready(stage_rsp_ready),.rsp_lifetime(stage_rsp_lifetime),.rsp_lease(stage_rsp_lease),.rsp_session(stage_rsp_session),
        .rsp_valid(stage_rsp_valid),.rsp_error(stage_rsp_error),.rsp_rdata(stage_rsp_data),.stage_state(stage_state),.last_frame_id(last_frame_id));
    integer checks=0,host_accepts=0,stage_accepts=0,host_replies=0,stage_replies=0,cycles=0;
    task ck(input bit good,input string msg);
        if(!good)$fatal(1,"check %0d: %s",checks,msg);checks=checks+1;
    endtask
    task ht;@(posedge h_clk);#1;endtask
    task dt;@(posedge d_clk);#1;endtask
    always @(posedge h_clk)if(!reset)begin
        if(h_req_valid&&h_req_ready)host_accepts=host_accepts+1;
        if(h_rsp_valid&&h_rsp_ready)host_replies=host_replies+1;
    end
    always @(posedge d_clk)if(!reset)begin
        if(stage_req_valid)ck(d_authorized&&!d_fence&&stage_req_lifetime==d_lifetime&&stage_req_lease==d_lease&&stage_req_session==d_session,"no invalid destination offer");
        if(stage_req_valid&&stage_req_ready)begin
            stage_accepts=stage_accepts+1;
            ck(d_authorized&&!d_fence&&stage_req_lifetime==d_lifetime&&stage_req_lease==d_lease&&stage_req_session==d_session,"actual stage acceptance exact destination authority");
        end
        if(stage_rsp_valid&&stage_rsp_ready)stage_replies=stage_replies+1;
    end
    task tags;
        h_req_lifetime=h_lifetime;h_req_lease=h_lease;h_req_session=h_session;
        h_rsp_lifetime=h_lifetime;h_rsp_lease=h_lease;h_rsp_session=h_session;
    endtask
    task drain;
        cycles=0;while(!h_drained||!d_drained)begin ht();cycles=cycles+1;if(cycles>180)$fatal(1,"transport drain timeout");end
    endtask
    task offer(input [2:0] op,input [63:0] id,input [10:0] len,input [8:0] idx,input [31:0] data,input [3:0] be);
        @(negedge h_clk);h_req_valid=1;h_req_op=op;h_req_frame=id;h_req_length=len;h_req_index=idx;h_req_data=data;h_req_be=be;#1;
        cycles=0;while(!h_req_ready)begin ck(!h_req_denied,"valid offer not denied");ht();cycles=cycles+1;if(cycles>180)$fatal(1,"offer timeout");end
        ck(!h_req_denied,"exact source accepted");ht();@(negedge h_clk);h_req_valid=0;
        // Deliberately change every offered field after the source edge.
        h_req_op=7;h_req_frame=64'hdeadbeef;h_req_index=511;h_req_data=32'hdeadbeef;h_req_be=0;h_req_length=0;
    endtask
    task reply(input [2:0] op,input [63:0] id,input [8:0] idx,input [1:0] status,input [31:0] data,input bit stale_reader);
        cycles=0;while(!h_rsp_valid)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"reply timeout");end
        ck(h_rsp_op==op&&h_rsp_frame==id&&h_rsp_index==idx&&h_rsp_status==status&&h_rsp_data==data,"exact echoed result and payload");
        if(stale_reader)begin
            @(negedge h_clk);h_rsp_lifetime=h_lifetime^64'h100000000;h_rsp_ready=1;#1;
            ck(!h_rsp_valid&&h_rsp_data==0&&h_rsp_frame==0,"wrong lifetime reader hidden");ht();
            @(negedge h_clk);h_rsp_lifetime=h_lifetime;h_rsp_lease=h_lease^64'h100000000;#1;
            ck(!h_rsp_valid&&h_rsp_data==0,"wrong lease reader hidden");ht();
            @(negedge h_clk);h_rsp_lease=h_lease;h_rsp_session=h_session^64'h100000000;#1;
            ck(!h_rsp_valid&&h_rsp_data==0,"wrong session reader hidden");ht();
            @(negedge h_clk);h_rsp_ready=0;tags();#1;
            ck(h_rsp_valid&&h_rsp_data==data&&h_rsp_frame==id,"old readers could not consume");
        end
        @(negedge h_clk);h_rsp_ready=1;ht();@(negedge h_clk);h_rsp_ready=0;drain();
    endtask
    task op(input [2:0] command,input [63:0] id,input [10:0] len,input [8:0] idx,input [31:0] data,input [3:0] be,input [1:0] status,input [31:0] expected);
        offer(command,id,len,idx,data,be);reply(command,id,idx,status,expected,0);
    endtask
    function automatic [31:0] pattern(input integer idx);
        pattern=32'hfe0563a9^(idx*32'h01947bc3);
    endfunction
    task fresh(input [63:0] life,input [63:0] lease,input [63:0] sess);
        @(negedge h_clk);h_lifetime=life;h_lease=lease;h_session=sess;tags();
        @(negedge d_clk);d_lifetime=life;d_lease=lease;d_session=sess;
        repeat(3)dt();repeat(3)ht();drain();
        ck(!h_quarantined&&!h_fault,"fresh exact grant enables after drain");
    endtask
    integer k,before_stage,before_host;
    initial begin
        repeat(3)ht();repeat(3)dt();@(negedge h_clk);reset=0;tags();
        drain();repeat(3)dt();
        if(FAULT_CASE)begin
            before_host=host_replies;offer(0,1,60,0,0,15);
            cycles=0;while(!h_fault)begin ht();ck(!h_rsp_valid&&h_rsp_data==0,"mismatched reply cannot escape");cycles=cycles+1;if(cycles>180)$fatal(1,"echo fault not detected");end
            drain();ck(h_fault&&host_replies==before_host&&stage_accepts==1&&stage_state==1,"echo loss quarantined; no fabricated result");
            @(negedge h_clk);h_req_valid=1;#1;ck(h_req_denied&&!h_req_ready,"fault blocks later source");ht();@(negedge h_clk);h_req_valid=0;
            h_lease=h_lease+1;h_session=h_session+1;tags();repeat(3)ht();ck(h_fault,"new grant alone cannot clear protocol fault");
            $display("PASS malformed real RX stage reply binding ratio %0d:%0d checks %0d",H,D,checks);$finish;
        end
        // Full source fields independently qualified before mailbox acceptance.
        for(k=0;k<3;k=k+1)begin
            @(negedge h_clk);h_req_lifetime=h_lifetime^(k==0?64'h100000000:0);h_req_lease=h_lease^(k==1?64'h100000000:0);h_req_session=h_session^(k==2?64'h100000000:0);
            h_req_valid=1;#1;ck(!h_req_ready&&h_req_denied,"wrong source full tag denied");ht();@(negedge h_clk);h_req_valid=0;
        end
        tags();
        // Remote local authority can differ from host: zero stage acceptance, status 2.
        for(k=0;k<3;k=k+1)begin
            @(negedge d_clk);d_lifetime=h_lifetime^(k==0?64'h100000000:0);d_lease=h_lease^(k==1?64'h100000000:0);d_session=h_session^(k==2?64'h100000000:0);
            before_stage=stage_accepts;op(0,1,60,0,0,15,2,0);ck(stage_accepts==before_stage&&stage_state==0,"wrong destination full tag no effect");
        end
        fresh(h_lifetime,h_lease,h_session);
        op(0,1,1514,0,0,15,0,0);
        // Full word snapshot, exact final byte mask.
        for(k=0;k<379;k=k+1)op(1,1,0,k,pattern(k),k==378?3:15,0,0);
        op(2,1,0,0,0,15,0,0);ck(stage_state==2,"full stage sealed");
        for(k=0;k<379;k=k+1)begin
            offer(3,1,0,k,0,15);
            reply(3,1,k,0,k==378?(pattern(k)&32'hffff):pattern(k),k==0);
        end
        op(3,1,0,379,0,15,1,0);
        // Stop is admission only; accepted read still returns and drains.
        offer(3,1,0,0,0,15);@(negedge h_clk);h_stop=1;#1;
        ck(!h_req_ready,"normal stop closes new admission");reply(3,1,0,0,pattern(0),0);
        @(negedge h_clk);h_req_valid=1;#1;ck(!h_req_ready&&h_drained,"stopped and drained, no admission");ht();
        @(negedge h_clk);h_req_valid=0;h_stop=0;op(4,1,0,0,0,15,0,0);
        // Source clock stops during an accepted transaction; destination can
        // finish, but source must observe/discharge the result when resumed.
        offer(0,2,60,0,0,15);@(negedge h_clk);hen=0;
        repeat(20)dt();ck(stage_state==1&&!h_drained,"source stopped, local effect retained");
        hen=1;reply(0,2,0,0,0,0);
        // Source loss while actual reply held: same tuple revival does not
        // make old reply visible or authorize replay.
        offer(1,2,0,0,32'h11223344,15);cycles=0;while(!h_rsp_valid)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"held reply");end
        before_host=host_replies;@(negedge h_clk);h_fence=1;#1;ck(!h_rsp_valid&&h_rsp_data==0,"same-edge source fence");ht();
        @(negedge h_clk);h_fence=0;#1;ck(!h_rsp_valid&&h_quarantined,"old grant quarantined on revival");
        drain();ck(host_replies==before_host&&h_quarantined,"lost raw reply drained privately");
        @(negedge h_clk);h_req_valid=1;#1;ck(!h_req_ready&&h_req_denied,"quarantined grant cannot replay");ht();@(negedge h_clk);h_req_valid=0;
        fresh(h_lifetime,h_lease+1,h_session+1);
        // Host temporarily loses authority before the delayed receiver
        // can accept. Old grant may revive, but cannot see delayed result.
        @(negedge d_clk);den=0;before_host=host_replies;before_stage=stage_accepts;
        offer(0,1,60,0,0,15);@(negedge h_clk);h_fence=1;ht();@(negedge h_clk);h_fence=0;
        ck(h_quarantined&&!h_rsp_valid,"sticky loss before delayed result");
        den=1;cycles=0;while(!h_drained)begin ht();ck(!h_rsp_valid,"revived old identity cannot observe delayed result");cycles=cycles+1;if(cycles>200)$fatal(1,"delayed quarantine drain");end
        drain();ck(host_replies==before_host&&stage_accepts==before_stage+1&&h_quarantined,"delayed pre-effect may occur remotely but no local replay");
        fresh(h_lifetime,h_lease+1,h_session+1);
        // Destination clock stopped before a request arrives. Its local
        // fence is already active when resumed; no actual stage acceptance.
        @(negedge d_clk);den=0;before_stage=stage_accepts;offer(0,1,60,0,0,15);
        repeat(15)ht();ck(!h_rsp_valid&&!h_drained,"no response while receiver stopped");
        d_fence=1;den=1;reply(0,1,0,2,0,0);ck(stage_accepts==before_stage,"preaccept revoke none");
        @(negedge d_clk);d_fence=0;repeat(3)dt();
        // Destination loses authority after actual stage accepts, before
        // its private reply is taken by bridge. Exact status 3, no data.
        before_stage=stage_accepts;offer(0,2,60,0,0,15);
        cycles=0;while(stage_accepts==before_stage)begin dt();cycles=cycles+1;if(cycles>200)$fatal(1,"no actual stage acceptance");end
        @(negedge d_clk);d_fence=1;#1;ck(!stage_rsp_valid,"actual private reply masked by destination revoke");dt();
        @(negedge d_clk);d_fence=0;reply(0,2,0,3,0,0);
        ck(stage_state==0&&h_quarantined,"postaccept private stage discarded, ambiguous old grant blocked");
        fresh(h_lifetime,h_lease+1,h_session+1);
        // Remote loses authority at a later boundary, after actual stage
        // reply was consumed but before response bank launch.
        before_stage=stage_replies;offer(0,1,60,0,0,15);
        cycles=0;while(stage_replies==before_stage)begin dt();cycles=cycles+1;if(cycles>200)$fatal(1,"no actual stage reply");end
        @(negedge d_clk);d_fence=1;dt();@(negedge d_clk);d_fence=0;
        reply(0,1,0,3,0,0);ck(stage_state==0&&h_quarantined,"captured response revoked before launch");
        fresh(h_lifetime,h_lease+1,h_session+1);
        op(0,1,63,0,0,15,0,0);
        for(k=0;k<16;k=k+1)op(1,1,0,k,pattern(k),k==15?7:15,0,0);
        op(2,1,0,0,0,15,0,0);op(3,1,0,15,0,15,0,pattern(15)&32'hffffff);
        // Coordinated reset in outstanding pre-effect request: no replay
        // or retained stage; re-provision fresh local identities.
        @(negedge d_clk);den=0;offer(3,1,0,0,0,15);
        @(negedge h_clk);reset=1;#1;ck(!h_rsp_valid&&!h_req_ready,"reset immediately masks");
        repeat(3)ht();den=1;repeat(3)dt();@(negedge h_clk);reset=0;fresh(h_lifetime+1,h_lease+1,h_session+1);
        ck(stage_state==0&&last_frame_id==0,"stage reset no replay");
        op(0,1,60,0,0,15,0,0);op(4,1,0,0,0,15,0,0);
        ck(!h_fault&&stage_state==0,"fresh transport reusable");
        $display("PASS actual RX stage CDC ratio %0d:%0d checks %0d host accepts %0d host replies %0d stage accepts %0d stage replies %0d",H,D,checks,host_accepts,host_replies,stage_accepts,stage_replies);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule
