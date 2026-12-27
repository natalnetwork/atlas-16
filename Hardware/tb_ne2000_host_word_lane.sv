`timescale 1ns/1ps
// Real session guard, controlled local message fence, no bus or physical PHY.
module tb_ne2000_host_word_lane #(parameter integer WIDTH=108);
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
        .rx_session(64'b0),.rx_match(),.tx_session(64'b0),.tx_match(),
        .completion_session(64'b0),.completion_match());
    logic req_valid=0,rsp_ready=0;
    logic [63:0] req_session=0,req_token=0;
    logic [2:0] req_op=0;
    logic [15:0] req_index=0;
    logic [31:0] req_data=0;
    wire req_ready,rsp_valid,rsp_accepted;
    wire [63:0] rsp_session,rsp_token;
    wire [2:0] rsp_op;
    wire offer_valid;
    wire [WIDTH-1:0] offer_payload;
    wire [63:0] offer_session,offer_token;
    logic peer_ready=0,peer_accepted=0,peer_rejected=0;
    wire result_valid,fault;
    wire [63:0] result_session,result_token;
    wire [1:0] result_code;
    atlas_ne2000_host_word_lane #(.PAYLOAD_BITS(WIDTH)) dut(
        .session_active(active),.session_open(open_accepted),.next_session(open_session),.*);
    integer checks=0,peer_count=0,commands=0,i,j,k,n;
    logic [WORDS*32-1:0] assembled;
    logic [31:0] rng=32'h23e0cafe;
    logic [63:0] sid,token;
    always #5 clk=~clk;
    always @(posedge clk)if(offer_valid&&peer_ready)peer_count=peer_count+1;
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
        @(negedge clk);open_valid=0;sid=id;
    endtask
    task command_hold(input [63:0] s,t,input [2:0] op,input [15:0] idx,input [31:0] value,input bit ok);
        @(negedge clk);req_session=s;req_token=t;req_op=op;req_index=idx;req_data=value;req_valid=1;#1;
        ck(req_ready,"bus request ready");tick();
        ck(rsp_valid&&rsp_session==s&&rsp_token==t&&rsp_op==op&&rsp_accepted==ok,
           $sformatf("transport verdict op=%d idx=%d got=%b want=%b",op,idx,rsp_accepted,ok));
        ck(!req_ready,"response owns request slot");
        @(negedge clk);req_valid=0;commands=commands+1;
    endtask
    task drain_response;
        @(negedge clk);rsp_ready=1;tick();ck(!rsp_valid,"one response consumed");
        @(negedge clk);rsp_ready=0;
    endtask
    task command(input [63:0] s,t,input [2:0] op,input [15:0] idx,input [31:0] value,input bit ok);
        command_hold(s,t,op,idx,value,ok);
        // An arbitrary unrelated offered request cannot overwrite a held response.
        repeat(2)begin
            req_valid=1;req_session=~s;req_token=~t;req_op=7;req_index=16'hffff;req_data=~value;
            tick();ck(!req_ready&&rsp_valid&&rsp_session==s&&rsp_token==t&&rsp_op==op&&rsp_accepted==ok,"frozen bus response");
            @(negedge clk);
        end
        req_valid=0;drain_response();
    endtask
    task fill_words(input [63:0] t);
        for(j=WORDS-1;j>=0;j=j-1) begin
            command(sid,t,1,j,assembled[32*j+:32],1);
            if(j%2==0)repeat(3)tick();
        end
    endtask
    task check_offer(input [63:0] t);
        ck(offer_valid&&offer_session==sid&&offer_token==t&&offer_payload===assembled[WIDTH-1:0],"atomic complete stable envelope");
    endtask
    task check_result(input [63:0] t,input [1:0] code);
        ck(result_valid&&result_session==sid&&result_token==t&&result_code==code&&fault==(code==3),"exact independent terminal verdict");
    endtask
    task peer_terminal(input bit accept,reject);
        @(negedge clk);peer_ready=1;peer_accepted=accept;peer_rejected=reject;
        tick();ck(!offer_valid,"consumed offer cannot repeat");
        @(negedge clk);peer_ready=0;peer_accepted=0;peer_rejected=0;
    endtask
    task revoke;
        @(negedge clk);quiesce=1;#1;
        ck(!active&&!req_ready&&!rsp_valid&&!offer_valid&&!result_valid&&!fault,"same-edge revoke masks all outward handshakes");
        ck(offer_payload==0&&offer_session==0&&offer_token==0&&result_session==0&&result_token==0&&result_code==0&&rsp_session==0&&rsp_token==0,"revoked data zero");
        tick();@(negedge clk);quiesce=0;
        ck(drained,"revoked local lane truly drained after edge");
    endtask
    initial begin
        tick();@(negedge clk);rst=0;
        req_valid=1;req_session=1;req_token=1;#1;ck(!req_ready&&!offer_valid&&drained,"closed lane not writable");
        tick();@(negedge clk);req_valid=0;
        open_link(64'h1000000000000011);
        token=64'h7000000000000002;
        command(sid,0,0,0,0,0);
        command(sid^64'h100000000,token,0,0,0,0);
        command(sid,token,0,0,0,1);
        command(sid,token,7,0,32'hffffffff,0);
        command(sid,token,0,0,0,0);
        command(sid,token+1,0,0,0,0);
        command(sid,token,2,0,0,0);
        command(sid,token,1,16'h8000,32'h1234,0);
        command(sid,token^64'h100000000,1,0,32'h1234,0);
        command(sid^64'h100000000,token,1,0,32'h1234,0);
        command(sid,token,1,0,32'h12345678,1);
        command(sid,token,1,0,32'h87654321,0);
        command(sid,token,2,0,0,0);
        // All words present, but meaningful final bits must not be silently truncated.
        for(i=1;i<WORDS;i=i+1)command(sid,token,1,i,32'hffffffff,1);
        if(PAD!=0)command(sid,token,2,0,0,0);
        command(sid,token^64'h100000000,4,0,0,0);
        command(sid,token,4,0,0,1);
        command(sid,token,0,0,0,0);
        token=token+1;
        command(sid,token,0,0,0,1);
        assembled='0;
        for(i=0;i<WORDS;i=i+1)assembled[32*i+:32]=32'h93fab120^(i*32'h310d9813);
        assembled=(assembled<<PAD)>>PAD;
        fill_words(token);
        command_hold(sid,token,2,0,0,1);
        check_offer(token);ck(!result_valid&&!drained,"SUBMIT is not actual verdict");
        repeat(17)begin tick();check_offer(token);ck(rsp_valid&&!result_valid,"held bus response and independent offer");end
        // Peer acceptance while transport response is still held.
        peer_terminal(1,0);check_result(token,1);
        ck(rsp_valid&&rsp_accepted&&rsp_token==token,"actual verdict did not consume bus response");
        drain_response();
        command(sid,token,2,0,0,0);command(sid,token^64'h100000000,3,0,0,0);
        check_result(token,1);
        command(sid,token,3,0,0,1);ck(!result_valid&&drained,"matching ACK retires only command");
        command(sid,token,0,0,0,0);
        // Random payloads, permuted words, varied peer stall and verdict.
        for(n=0;n<97;n=n+1)begin
            token=token+1;command(sid,token,0,0,0,1);
            for(i=0;i<WORDS;i=i+1)begin
                rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);
                assembled[32*i+:32]=rng;
            end
            assembled=(assembled<<PAD)>>PAD;
            for(i=0;i<WORDS;i=i+1)begin
                k=(i+n)%WORDS;command(sid,token,1,k,assembled[32*k+:32],1);
            end
            command(sid,token,2,0,0,1);check_offer(token);
            command(sid,token,1,0,0,0);command(sid,token,3,0,0,0);command(sid,token,4,0,0,0);
            repeat(n%9)begin tick();check_offer(token);end
            // A verdict without readiness isn't an acceptance edge.
            @(negedge clk);peer_accepted=1;peer_ready=0;tick();check_offer(token);
            @(negedge clk);peer_accepted=0;
            peer_terminal(n%2,!(n%2));check_result(token,n%2?1:2);
            command(sid,token,3,0,0,1);ck(drained&&!result_valid,"single verdict retirement");
        end
        ck(peer_count==98,"exactly one peer handshake per submitted command");
        // Invalid peer verdict is quarantined, not inferred from ready alone.
        token=token+1;command(sid,token,0,0,0,1);fill_words(token);
        command(sid,token,2,0,0,1);peer_terminal(0,0);check_result(token,3);
        command(sid,token,3,0,0,0);command(sid,token+1,0,0,0,0);check_result(token,3);
        revoke();open_link(64'h2000000000000011);
        token=1;command(sid,token,0,0,0,1);fill_words(token);command(sid,token,2,0,0,1);
        peer_terminal(1,1);check_result(token,3);revoke();
        open_link(64'h3000000000000011);
        token=1;command(sid,token,0,0,0,1);fill_words(token);command_hold(sid,token,2,0,0,1);
        check_offer(token);n=peer_count;
        // Revoke on the exact would-be peer edge: no effect or stale response.
        @(negedge clk);quiesce=1;peer_ready=1;peer_accepted=1;#1;
        ck(!offer_valid&&!rsp_valid&&!req_ready,"revoke masks simultaneous peer ready");
        tick();ck(peer_count==n,"revoke defeated simultaneous peer ready");
        @(negedge clk);quiesce=0;peer_ready=0;peer_accepted=0;
        ck(drained,"revoked held response and offer drained");
        open_link(64'h4000000000000011);
        command(64'h3000000000000011,token,0,0,0,0);
        command(sid,64'hffffffffffffffff,0,0,0,1);command(sid,64'hffffffffffffffff,4,0,0,1);
        command(sid,1,0,0,0,0);command(sid,64'hffffffffffffffff,0,0,0,0);
        revoke();open_link(64'h5000000000000011);
        token=1;command_hold(sid,token,0,0,0,1);ck(!drained,"undrained staging/response");
        // Actual coordinated reset with staged command and held response.
        @(negedge clk);rst=1;#1;ck(!req_ready&&!rsp_valid&&!offer_valid&&!result_valid&&!drained,"reset masks old state");
        tick();@(negedge clk);rst=0;tick();ck(drained&&!active,"shared reset closed");
        open_link(64'h6000000000000011);
        command(sid,1,0,0,0,1);fill_words(1);command(sid,1,2,0,0,1);peer_terminal(0,1);check_result(1,2);
        // Lost held actual result is ambiguous; no replay after new session.
        revoke();open_link(64'h7000000000000011);
        command(64'h6000000000000011,1,2,0,0,0);
        command(sid,1,0,0,0,1);command(sid,1,4,0,0,1);ck(drained,"fresh token namespace");
        $display("PASS host word lane %0d bits: %0d checks, %0d bus operations, %0d peer handshakes",WIDTH,checks,commands,peer_count);
        $finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
