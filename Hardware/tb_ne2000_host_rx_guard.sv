`timescale 1ns/1ps
// Real session guard and RX bridge, controlled single-clock NIC peer.
// Actual NIC integration is a separate acceptance step.
module tb_ne2000_host_rx_guard;
    logic clk=0,rst=1,quiesce=0,peer_reset_confirmed=1,open_valid=0;
    logic [63:0] open_session=0;
    wire active,open_ready,open_accepted,open_rejected,rx_match;
    wire [63:0] active_session;
    wire drained;
    logic msg_valid=0;
    logic [2:0] msg_op=0;
    logic [63:0] msg_session=0,msg_sequence=0;
    logic [15:0] msg_length=0,msg_index=0;
    logic [7:0] msg_data=0;
    logic msg_last=0;
    wire msg_ready,msg_accepted,msg_rejected;
    wire result_valid;
    wire [63:0] result_session,result_sequence;
    wire [3:0] result_code;
    wire [1:0] result_transport;
    wire nic_start_valid,nic_byte_valid,nic_byte_last,nic_abort,nic_done_ready;
    wire [15:0] nic_start_len;
    wire [7:0] nic_byte_data;
    logic nic_start_ready=1,nic_byte_ready=1,nic_done_valid=0;
    logic [3:0] nic_done_result=0;
    atlas_ne2000_session_guard sg(.clk(clk),.rst(rst),.quiesce(quiesce),
        .local_drained(drained),.peer_reset_confirmed(peer_reset_confirmed),
        .open_valid(open_valid),.open_session(open_session),.open_ready(open_ready),
        .open_accepted(open_accepted),.open_rejected(open_rejected),.active(active),
        .active_session(active_session),.rx_session(msg_session),.rx_match(rx_match),
        .tx_session(64'b0),.completion_session(64'b0),.tx_match(),.completion_match());
    atlas_ne2000_host_rx_guard dut(.clk(clk),.rst(rst),.session_active(active),
        .active_session(active_session),.session_open(open_accepted),.session_match(rx_match),.*);
    always #5 clk=~clk;
    localparam BEGIN_OP=0,BYTE_OP=1,COMMIT_OP=2,ABORT_OP=3,ACK_OP=4;
    integer checks=0,i,j,frames=0,starts=0,bytes_seen=0,lasts=0,aborts=0,terminals=0;
    integer expected_start_len=0,peer_len=0,peer_pos=0,seed=0;
    bit owner=0;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d frame %0d: %s",checks,frames,msg);
        checks=checks+1;
    endtask
    task tick;@(posedge clk);#1;endtask
    function automatic [7:0] payload(input integer n);payload=(n*31)^(n>>3)^seed;endfunction
    always @(posedge clk)begin
        if(rst)begin owner=0;peer_pos=0;end
        else begin
            if(nic_start_valid&&nic_start_ready)begin
                ck(!owner&&nic_start_len==expected_start_len,"exact NIC descriptor once");
                owner=1;peer_pos=0;peer_len=nic_start_len;starts=starts+1;
            end
            if(nic_byte_valid&&nic_byte_ready)begin
                ck(owner&&!nic_abort&&!nic_done_valid,"byte only for owned source");
                ck(nic_byte_data===payload(peer_pos)&&nic_byte_last==(peer_pos==peer_len-1),"exact data and LAST");
                peer_pos=peer_pos+1;bytes_seen=bytes_seen+1;
                if(nic_byte_last)lasts=lasts+1;
            end
            if(nic_abort)begin
                ck(owner&&peer_pos<peer_len&&!nic_byte_valid,"abort only before final forwarding");
                aborts=aborts+1;
            end
            if(nic_done_valid&&nic_done_ready)begin
                ck(owner&&!nic_byte_valid&&!nic_abort,"terminal drain wins");
                owner=0;terminals=terminals+1;
            end
            if(!active)ck(!msg_ready&&!msg_accepted&&!msg_rejected&&!result_valid&&!nic_start_valid&&!nic_byte_valid,
                "no new external activity when closed");
        end
    end
    task put(input [2:0] op,input [63:0] sess,seq,
             input [15:0] len,idx,input [7:0] data,input bit last);
        msg_valid=1;msg_op=op;msg_session=sess;msg_sequence=seq;
        msg_length=len;msg_index=idx;msg_data=data;msg_last=last;
    endtask
    task send(input [2:0] op,input [63:0] sess,seq,
              input [15:0] len,idx,input [7:0] data,input bit last,
              input bit accept,input bit reject);
        @(negedge clk);put(op,sess,seq,len,idx,data,last);#1;
        ck(msg_ready==(accept||reject)&&msg_accepted==accept&&msg_rejected==reject,"host verdict");
        tick();@(negedge clk);msg_valid=0;
    endtask
    task open(input [63:0] s);
        @(negedge clk);open_valid=0;tick();
        @(negedge clk);open_valid=1;open_session=s;#1;
        ck(open_ready&&open_accepted&&!active,"trusted opening edge");tick();
        @(negedge clk);open_valid=0;#1;ck(active&&active_session==s,"session active");
    endtask
    task start_frame(input [63:0] s,q,input integer len);
        expected_start_len=len;frames=frames+1;seed=frames+17;
        send(BEGIN_OP,s,q,len,0,0,0,1,0);
        ck(owner&&!drained,"descriptor locks ownership");
    endtask
    task bytes_to_held(input [63:0] s,q,input integer len);
        for(j=0;j<len;j=j+1)send(BYTE_OP,s,q,0,j,payload(j),j==len-1,1,0);
        ck(peer_pos==len-1,"final byte withheld until explicit commit");
    endtask
    // Continuous-valid bursts with deterministic changing peer
    // readiness; accepted byte and LAST compared at the NIC boundary.
    logic [31:0] rng=32'h839062b2;
    task continuous_bytes(input [63:0] s,q,input integer len);
        integer index,stalls;
        @(negedge clk);
        for(index=0;index<len;index=index+1)begin
            put(BYTE_OP,s,q,0,index,payload(index),index==len-1);
            stalls=0;
            begin:wait_accept
                while(1)begin
                    rng={rng[30:0],rng[31]^rng[21]^rng[1]^rng[0]};
                    nic_byte_ready=rng[0]||rng[3];#1;
                    if(index==len-1)ck(!nic_byte_valid&&msg_accepted,"last captured while peer may stall");
                    else ck(nic_byte_valid&&!nic_byte_last&&nic_byte_data==payload(index),"held exact stream byte");
                    if(msg_accepted)begin
                        tick();@(negedge clk);disable wait_accept;
                    end
                    ck(!msg_ready&&!msg_rejected,"stalled byte not consumed");
                    tick();@(negedge clk);stalls=stalls+1;
                    if(stalls>30)$fatal(1,"stream stalled");
                end
            end
        end
        msg_valid=0;nic_byte_ready=1;#1;
        ck(peer_pos==len-1,"continuous stream withheld final byte");
    endtask
    task terminal(input [3:0] code,input bit show_result,input [1:0] why,input [63:0] s,q);
        @(negedge clk);nic_done_valid=1;nic_done_result=code;#1;
        ck(nic_done_ready&&!nic_byte_valid&&!nic_abort&&!msg_ready,"terminal priority");
        tick();@(negedge clk);nic_done_valid=0;#1;
        ck(result_valid==show_result,"result visibility");
        if(show_result)ck(result_code==code&&result_transport==why&&result_session==s&&result_sequence==q,"exact terminal identity and status");
        else ck(result_code==0&&result_transport==0&&!result_session&&!result_sequence,"closed result masked");
    endtask
    task ack(input [63:0] s,q);
        send(ACK_OP,s,q,0,0,0,0,1,0);
        ck(!result_valid&&drained,"exact result ack releases slot");
    endtask
    initial begin
        tick();@(negedge clk);rst=0;open(1);
        send(BEGIN_OP,1,0,60,0,0,0,0,1);
        send(BEGIN_OP,1,1,59,0,0,0,0,1);
        send(BEGIN_OP,1,1,1515,0,0,0,0,1);
        send(BEGIN_OP,64'h100000001,1,60,0,0,0,0,1);
        // Descriptor and byte backpressure leave ownership unchanged.
        @(negedge clk);nic_start_ready=0;expected_start_len=60;
        put(BEGIN_OP,1,1,60,0,0,0);#1;ck(nic_start_valid&&!msg_ready,"start held under peer stall");
        repeat(3)tick();
        @(negedge clk);nic_start_ready=1;#1;ck(msg_accepted,"start accepts after stall");tick();
        @(negedge clk);msg_valid=0;seed=17;
        send(BEGIN_OP,1,1,60,0,0,0,0,1);
        send(BEGIN_OP,1,2,60,0,0,0,0,0);
        send(COMMIT_OP,1,1,0,0,0,0,0,0);
        send(3'd7,1,1,0,0,0,0,0,1);
        send(BYTE_OP,2,1,0,0,payload(0),0,0,1);
        send(BYTE_OP,1,64'h100000001,0,0,payload(0),0,0,1);
        @(negedge clk);nic_byte_ready=0;put(BYTE_OP,1,1,0,0,payload(0),0);#1;
        ck(nic_byte_valid&&!msg_ready&&nic_byte_data==payload(0),"byte held under peer stall");
        repeat(4)tick();
        @(negedge clk);nic_byte_ready=1;#1;ck(msg_accepted,"byte accepts after stall");tick();
        @(negedge clk);msg_valid=0;
        for(j=1;j<60;j=j+1)send(BYTE_OP,1,1,0,j,payload(j),j==59,1,0);
        ck(peer_pos==59&&lasts==0,"LAST not sent at capture");
        send(3'd7,1,1,0,0,0,0,0,1);
        @(negedge clk);nic_byte_ready=0;put(COMMIT_OP,1,1,0,0,0,0);#1;
        ck(nic_byte_valid&&nic_byte_last&&nic_byte_data==payload(59)&&!msg_ready,"held final data at commit");
        repeat(5)tick();@(negedge clk);nic_byte_ready=1;#1;ck(msg_accepted,"final commit accepts");tick();
        @(negedge clk);msg_valid=0;
        ck(peer_pos==60&&lasts==1,"one final byte");
        send(COMMIT_OP,1,1,0,0,0,0,0,1);
        send(ABORT_OP,1,1,0,0,0,0,0,1);
        terminal(7,1,0,1,1);
        send(ACK_OP,1,2,0,0,0,0,0,1);
        send(ACK_OP,1,64'h8000000000000001,0,0,0,0,0,1);
        send(ACK_OP,64'h8000000000000001,1,0,0,0,0,0,1);
        send(BEGIN_OP,1,2,60,0,0,0,0,0);
        repeat(3)begin tick();ck(result_valid&&result_code==7&&result_sequence==1,"held result");end
        ack(1,1);
        send(BEGIN_OP,1,1,60,0,0,0,0,1);
        // Every matching malformed input before final forwarding aborts;
        // mismatched token must not abort even if the payload is malformed.
        start_frame(1,2,61);
        send(BYTE_OP,1,2,0,0,payload(0),0,1,0);
        send(BYTE_OP,1,3,0,0,0,1,0,1);
        send(BYTE_OP,1,2,0,0,payload(0),0,0,1);
        terminal(0,1,2,1,2);ack(1,2);
        start_frame(1,3,60);send(BYTE_OP,1,3,0,0,payload(0),1,0,1);
        terminal(0,1,2,1,3);ack(1,3);
        start_frame(1,4,60);bytes_to_held(1,4,60);
        send(BYTE_OP,1,4,0,59,payload(59),1,0,1);
        terminal(0,1,2,1,4);ack(1,4);
        start_frame(1,5,60);send(ABORT_OP,1,5,0,0,0,0,1,0);
        terminal(0,1,1,1,5);ack(1,5);
        // Actual peer rejection/timeout wins on coincident host offer.
        start_frame(1,6,60);
        @(negedge clk);nic_done_valid=1;nic_done_result=9;
        put(BYTE_OP,1,6,0,0,payload(0),0);#1;
        ck(nic_done_ready&&!msg_ready&&!nic_byte_valid&&!nic_abort,"NIC rejection beats offered byte");
        tick();@(negedge clk);nic_done_valid=0;msg_valid=0;#1;
        ck(result_valid&&result_code==9&&result_transport==0,"actual rejection not synthesized");ack(1,6);
        start_frame(1,7,60);bytes_to_held(1,7,60);
        @(negedge clk);nic_done_valid=1;nic_done_result=10;
        put(COMMIT_OP,1,7,0,0,0,0);#1;ck(nic_done_ready&&!msg_ready&&!nic_byte_valid,"timeout beats commit");
        tick();@(negedge clk);nic_done_valid=0;msg_valid=0;#1;
        ck(result_valid&&result_code==10&&result_transport==0,"actual source timeout");ack(1,7);
        // Quiesce before final forwarding aborts and drains internally.
        start_frame(1,8,60);bytes_to_held(1,8,60);
        @(negedge clk);quiesce=1;put(COMMIT_OP,1,8,0,0,0,0);#1;
        ck(nic_abort&&!nic_byte_valid&&!msg_ready&&!drained,"revoke beats commit");
        tick();@(negedge clk);quiesce=0;msg_valid=0;open_valid=0;tick();
        @(negedge clk);open_valid=1;open_session=2;#1;ck(!open_ready&&!drained,"cannot open until old owner drained");
        terminal(0,0,0,0,0);#1;ck(drained&&open_ready&&open_accepted,"drained enables fresh open");
        tick();@(negedge clk);open_valid=0;#1;ck(active&&active_session==2,"fresh session");
        send(BEGIN_OP,1,9,60,0,0,0,0,1);
        // Sequence can restart in fresh session and saturates.
        for(i=0;i<6;i=i+1)begin
            case(i)
              0:expected_start_len=60;
              1:expected_start_len=61;
              2:expected_start_len=255;
              3:expected_start_len=256;
              4:expected_start_len=1513;
              default:expected_start_len=1514;
            endcase
            start_frame(2,i+1,expected_start_len);
            bytes_to_held(2,i+1,expected_start_len);
            send(COMMIT_OP,2,i+1,0,0,0,0,1,0);
            terminal(7,1,0,2,i+1);ack(2,i+1);
        end
        start_frame(2,64'hffffffffffffffff,60);send(ABORT_OP,2,64'hffffffffffffffff,0,0,0,0,1,0);
        terminal(0,1,1,2,64'hffffffffffffffff);ack(2,64'hffffffffffffffff);
        send(BEGIN_OP,2,7,60,0,0,0,0,1);
        // Revoke while terminal result is held; no replay into next session.
        @(negedge clk);quiesce=1;tick();@(negedge clk);quiesce=0;open(3);
        start_frame(3,1,60);bytes_to_held(3,1,60);send(COMMIT_OP,3,1,0,0,0,0,1,0);
        @(negedge clk);quiesce=1;#1;ck(!nic_abort&&!drained,"no abort after final forwarded");tick();
        @(negedge clk);quiesce=0;terminal(7,0,0,0,0);
        ck(drained,"postcommit drain after revoke");
        open(4);start_frame(4,1,60);terminal(8,1,0,4,1);
        @(negedge clk);quiesce=1;put(ACK_OP,4,1,0,0,0,0);#1;ck(!result_valid&&!msg_ready,"revoke hides held result and ACK");
        tick();@(negedge clk);quiesce=0;msg_valid=0;#1;ck(drained,"held result discarded on revoke");
        open(5);
        // Revoke while an unaccepted descriptor is stalled: never
        // create a NIC owner or abort a source that did not start.
        @(negedge clk);nic_start_ready=0;expected_start_len=60;
        put(BEGIN_OP,5,1,60,0,0,0);#1;ck(nic_start_valid&&!msg_ready&&!owner,"unaccepted descriptor");
        tick();@(negedge clk);quiesce=1;#1;ck(!nic_start_valid&&!nic_abort&&!msg_ready,"revoke stalled descriptor");
        tick();@(negedge clk);quiesce=0;msg_valid=0;nic_start_ready=1;
        open(6);start_frame(6,1,60);
        send(BYTE_OP,6,1,0,16'h8000,payload(0),0,0,1);
        terminal(5,1,2,6,1);ack(6,1); // actual STOP/claim status retained alongside cause
        start_frame(6,2,60);
        for(j=0;j<59;j=j+1)send(BYTE_OP,6,2,0,j,payload(j),0,1,0);
        send(BYTE_OP,6,2,0,59,payload(59),0,0,1);
        terminal(0,1,2,6,2);ack(6,2);
        start_frame(6,3,60);
        @(negedge clk);nic_done_valid=1;nic_done_result=10;
        put(BYTE_OP,6,3,0,16'h8000,0,1);#1;ck(nic_done_ready&&!nic_abort&&!msg_ready,"terminal beats malformed byte");
        tick();@(negedge clk);nic_done_valid=0;msg_valid=0;#1;
        ck(result_valid&&result_code==10&&result_transport==0,"terminal cause precedence");ack(6,3);
        start_frame(6,4,60);
        @(negedge clk);nic_done_valid=1;nic_done_result=8;quiesce=1;#1;
        ck(nic_done_ready&&!nic_abort&&!result_valid&&!msg_ready,"revoke and terminal drain same edge");
        tick();@(negedge clk);quiesce=0;nic_done_valid=0;#1;ck(drained&&!result_valid,"terminal discarded on revoke");
        open(7);
        for(i=0;i<10;i=i+1)begin
            case(i)
                0:expected_start_len=63;
                1:expected_start_len=247;
                2:expected_start_len=248;
                3:expected_start_len=249;
                4:expected_start_len=503;
                5:expected_start_len=504;
                6:expected_start_len=505;
                7:expected_start_len=1024;
                8:expected_start_len=64;
                default:expected_start_len=1514;
            endcase
            start_frame(7,i+1,expected_start_len);
            continuous_bytes(7,i+1,expected_start_len);
            send(COMMIT_OP,7,i+1,0,0,0,0,1,0);
            terminal(i%2?4'd1:4'd7,1,0,7,i+1);ack(7,i+1);
        end
        // Preserve every remaining actual NIC result encoding; do not
        // infer a successful receive merely from transport commit.
        for(i=0;i<4;i=i+1)begin
            start_frame(7,11+i,60);bytes_to_held(7,11+i,60);
            send(COMMIT_OP,7,11+i,0,0,0,0,1,0);
            case(i)
                0:terminal(2,1,0,7,11+i);
                1:terminal(3,1,0,7,11+i);
                2:terminal(4,1,0,7,11+i);
                default:terminal(6,1,0,7,11+i);
            endcase
            ack(7,11+i);
        end
        start_frame(7,15,60);
        @(negedge clk);rst=1;#1;ck(!nic_abort&&!nic_done_ready&&!drained,"coordinated reset masks handshakes");
        tick();@(negedge clk);rst=0;#1;ck(drained&&!result_valid&&!active,"reset closed and both peers reset");
        ck(starts==terminals+1&&lasts==22,"peer transaction coverage");
        $display("PASS host RX guard %0d checks, %0d NIC descriptors, %0d forwarded bytes, %0d LAST, %0d abort edges, %0d drained terminal results",
                 checks,starts,bytes_seen,lasts,aborts,terminals);$finish;
    end
    initial begin #20000000;$fatal(1,"timeout");end
endmodule
