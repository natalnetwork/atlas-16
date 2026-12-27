`timescale 1ns/1ps
// Real session guard, controlled output source; no physical bus.
module tb_ne2000_host_view_lane #(parameter integer WIDTH=88,CONSUME=1);
    localparam integer WORDS=(WIDTH+31)/32;
    localparam integer PAD=WORDS*32-WIDTH;
    logic clk=0,rst=1,quiesce=0,peer_reset_confirmed=1,open_valid=0;
    logic [63:0] open_session=0;
    wire open_ready,open_accepted,open_rejected,active;
    wire [63:0] active_session;
    wire drained;
    atlas_ne2000_session_guard sg(.clk(clk),.rst(rst),.quiesce(quiesce),
        .local_drained(drained),.peer_reset_confirmed(peer_reset_confirmed),
        .open_valid(open_valid),.open_session(open_session),.open_ready(open_ready),
        .open_accepted(open_accepted),.open_rejected(open_rejected),
        .active(active),.active_session(active_session),
        .rx_session(64'b0),.rx_match(),.tx_session(64'b0),.tx_match(),.completion_session(64'b0),.completion_match());
    logic req_valid=0,rsp_ready=0;
    logic [63:0] req_session=0,req_token=0;
    logic [2:0] req_op=0;
    logic [15:0] req_index=0;
    wire req_ready,rsp_valid,rsp_accepted;
    wire [63:0] rsp_session,rsp_token;
    wire [2:0] rsp_op;
    wire [31:0] rsp_data;
    logic source_valid=0;
    logic [63:0] source_session=0;
    logic [WIDTH-1:0] source_payload=0;
    wire source_consume,view_current,view_stale;
    atlas_ne2000_host_view_lane #(.PAYLOAD_BITS(WIDTH),.CONSUME_ON_RELEASE(CONSUME)) dut(
        .session_active(active),.session_open(open_accepted),.next_session(open_session),.*);
    integer checks=0,operations=0,consumed=0,expected_consumes=0,i,j,n;
    logic [WORDS*32-1:0] payload;
    logic [31:0] rng=32'h5f73ce12;
    logic [63:0] sid,token;
    always #5 clk=~clk;
    always @(posedge clk)if(source_consume)begin
        if(!source_valid||source_session!=active_session)$fatal(1,"check %0d: consume without actual source",checks);
        consumed=consumed+1;
    end
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
        checks=checks+1;
    endtask
    task tick;@(posedge clk);#1;endtask
    task open_link(input [63:0] id);
        @(negedge clk);open_valid=0;tick();
        @(negedge clk);open_session=id;open_valid=1;#1;
        ck(open_ready&&open_accepted&&!open_rejected&&!active,"actual fresh open");
        tick();ck(active&&active_session==id&&drained,"actual session active");
        @(negedge clk);open_valid=0;sid=id;source_session=id;
    endtask
    task command_hold(input [63:0] s,t,input [2:0] op,input [15:0] idx,input bit ok,input [31:0] data);
        @(negedge clk);req_session=s;req_token=t;req_op=op;req_index=idx;req_valid=1;#1;
        ck(req_ready,"bus request ready");
        if(op==2&&ok&&CONSUME)begin ck(source_consume,"exact complete-view consume on accepted edge");expected_consumes=expected_consumes+1;end
        else ck(!source_consume,"no unapproved consume pulse");
        tick();ck(rsp_valid&&rsp_session==s&&rsp_token==t&&rsp_op==op&&rsp_accepted==ok&&rsp_data===data,
            $sformatf("view response op=%d idx=%d got=%b/%h want=%b/%h",op,idx,rsp_accepted,rsp_data,ok,data));
        ck(!req_ready,"response owns request slot");ck(consumed==expected_consumes,"exact consume count");
        @(negedge clk);req_valid=0;operations=operations+1;
    endtask
    task drain_response;
        @(negedge clk);rsp_ready=1;tick();ck(!rsp_valid,"one response consumed");
        @(negedge clk);rsp_ready=0;
    endtask
    task command(input [63:0] s,t,input [2:0] op,input [15:0] idx,input bit ok,input [31:0] data);
        command_hold(s,t,op,idx,ok,data);
        repeat(2)begin
            req_valid=1;req_session=~s;req_token=~t;req_op=2;req_index=16'hffff;
            tick();ck(!req_ready&&!source_consume&&rsp_valid&&rsp_session==s&&rsp_token==t&&rsp_op==op&&rsp_accepted==ok&&rsp_data===data,"frozen view response");
            @(negedge clk);
        end
        req_valid=0;drain_response();
    endtask
    task new_payload;
        for(i=0;i<WORDS;i=i+1)begin
            rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);
            payload[32*i+:32]=rng;
        end
        payload=(payload<<PAD)>>PAD;
        @(negedge clk);source_valid=1;source_session=sid;source_payload=payload[WIDTH-1:0];
    endtask
    task all_words(input [63:0] t);
        for(j=WORDS-1;j>=0;j=j-1)command(sid,t,1,j,1,payload[32*j+:32]);
    endtask
    task revoke;
        @(negedge clk);quiesce=1;#1;
        ck(!active&&!req_ready&&!rsp_valid&&!view_current&&!view_stale&&!source_consume,"same-edge revoke masks external ports");
        ck(rsp_session==0&&rsp_token==0&&rsp_data==0&&!rsp_accepted,"revoked historical response hidden");
        tick();@(negedge clk);quiesce=0;
        ck(drained,"local view and response drained after revoke edge");
    endtask
    initial begin
        tick();@(negedge clk);rst=0;
        req_valid=1;req_session=1;req_token=1;#1;ck(!req_ready&&!source_consume&&drained,"closed view not accessible");
        tick();@(negedge clk);req_valid=0;
        open_link(64'h1000000000000011);
        token=64'h7000000000000002;
        command(sid,token,0,0,0,0);
        new_payload();source_session=sid^64'h100000000;
        command(sid,token,0,0,0,0);
        @(negedge clk);source_session=sid;
        command(sid,0,0,0,0,0);
        command(sid^64'h100000000,token,0,0,0,0);
        command(sid,token,0,0,1,0);ck(view_current&&!drained,"source captured atomically");
        command(sid,token,0,0,0,0);
        command(sid,token,4,0,0,0);
        command(sid,token,2,0,0,0);command(sid,token,1,16'h8000,0,0);
        command(sid,token^64'h100000000,1,0,0,0);
        command(sid^64'h100000000,token,1,0,0,0);
        command(sid,token,1,0,1,payload[31:0]);command(sid,token,2,0,0,0);
        // The accepted READ response is historical, not permission to consume.
        command_hold(sid,token,1,1,1,payload[63:32]);
        source_payload=source_payload^WIDTH'(64'h100000000);#1;
        ck(!view_current&&view_stale&&rsp_valid&&rsp_data==payload[63:32]&&!source_consume,"same-edge source identity change invalidates view, keeps frozen historical result");
        tick();repeat(4)begin tick();ck(rsp_valid&&rsp_data==payload[63:32]&&view_stale,"historical response stable");end
        @(negedge clk);source_payload=payload[WIDTH-1:0];tick();
        ck(view_stale&&!view_current,"returning old bits cannot resurrect stale view");
        drain_response();command(sid,token,1,0,0,0);command(sid,token,2,0,0,0);
        command(sid,token^64'h100000000,3,0,0,0);command(sid,token,3,0,1,0);ck(drained,"exact discard releases stale view");
        command(sid,token,0,0,0,0);
        token=token+1;new_payload();command(sid,token,0,0,1,0);all_words(token);
        command(sid,token,1,WORDS-1,1,payload[32*(WORDS-1)+:32]); // duplicate read safe
        // Same-edge source withdrawal versus exact fully-read release.
        @(negedge clk);source_valid=0;req_valid=1;req_session=sid;req_token=token;req_op=2;req_index=0;#1;
        ck(req_ready&&!source_consume&&!view_current&&view_stale,"withdrawal beats release");
        tick();operations=operations+1;ck(rsp_valid&&!rsp_accepted&&!rsp_data&&view_stale&&consumed==expected_consumes,"withdrawn release rejected");
        @(negedge clk);req_valid=0;source_valid=1;drain_response();
        command(sid,token,2,0,0,0);command(sid,token,3,0,1,0);
        // Source session change alone invalidates even with same payload.
        token=token+1;command(sid,token,0,0,1,0);
        @(negedge clk);source_session=sid^64'h100000000;#1;ck(view_stale&&!view_current,"source session exact");
        tick();@(negedge clk);source_session=sid;
        command(sid,token,3,0,1,0);
        // Non-key upper field changes matter just as much as high ticket bits.
        token=token+1;command(sid,token,0,0,1,0);
        @(negedge clk);source_payload[WIDTH-1]=~source_payload[WIDTH-1];
        req_valid=1;req_session=sid;req_token=token;req_op=1;req_index=0;#1;
        ck(view_stale&&!view_current&&req_ready&&!source_consume,"entire frozen source payload exact, not only ticket");
        tick();operations=operations+1;ck(rsp_valid&&!rsp_accepted&&rsp_data==0,"same-edge source change rejects offered READ");
        @(negedge clk);req_valid=0;source_payload=payload[WIDTH-1:0];drain_response();
        command(sid,token,2,0,0,0);command(sid,token,3,0,1,0);
        for(n=0;n<97;n=n+1)begin
            token=token+1;new_payload();command(sid,token,0,0,1,0);
            for(j=0;j<WORDS;j=j+1)begin
                i=(j+n)%WORDS;command(sid,token,1,i,1,payload[32*i+:32]);
            end
            if(n%7==0)begin command(sid,token^64'h100000000,2,0,0,0);command(sid,token,1,0,1,payload[31:0]);end
            if(n%5==0)command(sid,token,3,0,1,0);
            else begin
                command_hold(sid,token,2,0,1,0);
                ck(!view_current&&!source_consume&&!drained,"view retired but actual response held");
                // Source may change after accepted release without modifying old response.
                new_payload();ck(rsp_valid&&rsp_accepted&&rsp_token==token&&!source_consume,"release response immutable");
                drain_response();
            end
            ck(drained&&!view_current&&!view_stale,"one view retired");
            command(sid,token,0,0,0,0);
        end
        // Only a valid release may consume; DISCARD of complete/incomplete views never does.
        ck(consumed==(CONSUME?77:0),"expected aggregate accepted releases");
        token=token+1;new_payload();command(sid,token,0,0,1,0);all_words(token);
        // Explicit revoke on would-be RELEASE edge, even with live exact source.
        @(negedge clk);quiesce=1;req_session=sid;req_token=token;req_op=2;req_valid=1;#1;
        ck(!source_consume&&!req_ready&&!view_current&&!rsp_valid,"revocation defeats exact release");
        tick();ck(consumed==expected_consumes,"no revoked consume");
        @(negedge clk);quiesce=0;req_valid=0;ck(drained,"revoked view drained");
        open_link(64'h2000000000000011);new_payload();
        command(64'h1000000000000011,1,0,0,0,0);
        command(sid,64'hffffffffffffffff,0,0,1,0);command(sid,64'hffffffffffffffff,3,0,1,0);
        command(sid,1,0,0,0,0);command(sid,64'hffffffffffffffff,0,0,0,0);
        revoke();open_link(64'h3000000000000011);new_payload();
        command(sid,1,0,0,1,0);command_hold(sid,1,1,0,1,payload[31:0]);
        @(negedge clk);rst=1;#1;ck(!req_ready&&!rsp_valid&&!source_consume&&!view_current&&!drained,"reset masks held response");
        tick();@(negedge clk);rst=0;tick();ck(drained&&!active,"shared reset closed");
        open_link(64'h4000000000000011);new_payload();command(sid,1,0,0,1,0);all_words(1);
        command_hold(sid,1,2,0,1,0);
        // Accepted consume then lost response: close, not blind retry.
        revoke();open_link(64'h5000000000000011);new_payload();
        command(64'h4000000000000011,1,2,0,0,0);
        command(sid,1,0,0,1,0);command(sid,1,3,0,1,0);
        ck(drained&&consumed==expected_consumes,"fresh session, no stale consume");
        $display("PASS host view lane %0d bits consume=%0d: %0d checks, %0d bus ops, %0d consume edges",WIDTH,CONSUME,checks,operations,consumed);$finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
