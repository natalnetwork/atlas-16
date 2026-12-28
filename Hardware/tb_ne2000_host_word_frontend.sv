`timescale 1ns/1ps
// Actual word assembly to shared real NIC and guest packet SRAM.
module tb_ne2000_host_word_frontend #(parameter integer WITH_VIEWS=0);
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;
    logic quiesce=0,peer_reset_confirmed=1,open_valid=0;
    logic external_drained=0; // legacy profile must ignore the added optional port
    logic [63:0] open_session=0;
    wire active,open_ready,open_accepted,open_rejected,drained;
    wire [63:0] active_session;
    logic [1:0] word_req_valid=0,word_rsp_ready=0;
    logic [127:0] word_req_session=0,word_req_token=0;
    logic [5:0] word_req_op=0;
    logic [31:0] word_req_index=0;
    logic [63:0] word_req_data=0;
    wire [1:0] word_req_ready,word_rsp_valid,word_rsp_accepted;
    wire [127:0] word_rsp_session,word_rsp_token;
    wire [5:0] word_rsp_op;
    wire [1:0] word_result_valid,word_fault,word_drained;
    wire [127:0] word_result_session,word_result_token;
    wire [3:0] word_result_code;
    wire descriptor_valid,byte_valid,fault;
    wire [63:0] descriptor_session,descriptor_ticket,byte_session,byte_ticket;
    wire [15:0] descriptor_length,byte_index;
    wire [7:0] byte_data;
    logic byte_ready=0;
    logic host_abort_valid=0;
    logic [63:0] host_abort_ticket=0;
    wire host_pending,host_abort_ready,host_abort_accepted;
    wire [63:0] host_ticket;
    wire rx_result_valid;
    wire [63:0] rx_result_session,rx_result_sequence;
    wire [3:0] rx_result_code;
    wire [1:0] rx_result_transport;
    logic [2:0] view_req_valid=0,view_rsp_ready=0;
    logic [191:0] view_req_session=0,view_req_token=0;
    logic [8:0] view_req_op=0;
    logic [47:0] view_req_index=0;
    wire [2:0] view_req_ready,view_rsp_valid,view_rsp_accepted,view_current,view_stale,view_drained;
    wire [191:0] view_rsp_session,view_rsp_token;
    wire [8:0] view_rsp_op;
    wire [95:0] view_rsp_data;
    atlas_ne2000_host_word_frontend #(.SOURCE_IDLE_CYCLES(512),.ENABLE_VIEWS(WITH_VIEWS)) dut(.*);
    always #5 clk=~clk;
    integer checks=0,i,j,cycles,frames=0;
    logic [7:0] expected_ram [0:16383],payload[0:59],packet[0:67],expected_frame[0:1513];
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
        checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input bit word_mode,input [4:0] port,input [15:0] data,input bit err,input [15:0] want_data);
        @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
        #1;ck(req_ready,"CPU port readiness");tick();
        while(!rsp_valid)tick();
        ck(rsp_error==err&&rsp_rdata===want_data,$sformatf("CPU response frame=%0d port=%0d wr=%b data=%h err=%b expected=%h err=%b actual=%h",frames,port,wr,data,rsp_error,want_data,err,rsp_rdata));
        @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid,"response drained");
        @(negedge clk);rsp_ready=0;
    endtask
    task configure(input [7:0] tpsr,input [15:0] count);
        cpu(0,0,31,0,0,0);cpu(1,0,1,16'h46,0,0);cpu(1,0,2,16'h50,0,0);cpu(1,0,3,16'h4e,0,0);
        cpu(1,0,4,{8'b0,tpsr},0,0);cpu(1,0,5,{8'b0,count[7:0]},0,0);cpu(1,0,6,{8'b0,count[15:8]},0,0);
        cpu(1,0,12,16'h04,0,0);
        cpu(1,0,0,16'h61,0,0);
        cpu(1,0,1,2,0,0);cpu(1,0,2,8'h41,0,0);cpu(1,0,3,8'h54,0,0);
        cpu(1,0,4,8'h16,0,0);cpu(1,0,5,0,0,0);cpu(1,0,6,1,0,0);
        cpu(1,0,7,16'h46,0,0);cpu(1,0,0,16'h22,0,0);
    endtask
    task descriptor(input [15:0] address,count,input bit write_op);
        cpu(1,0,14,1,0,0);cpu(1,0,8,{8'b0,address[7:0]},0,0);cpu(1,0,9,{8'b0,address[15:8]},0,0);
        cpu(1,0,10,{8'b0,count[7:0]},0,0);cpu(1,0,11,{8'b0,count[15:8]},0,0);
        cpu(1,0,0,write_op?16'h12:16'h0a,0,0);
    endtask
    function automatic [7:0] pattern(input integer k);pattern=(k*73)^(k>>4)^8'hb5;endfunction

    task expected_rx(input integer offset,input [7:0] nxt);
        for(j=0;j<68;j=j+1)expected_ram[offset+j]=j==1?nxt:packet[j];
    endtask
    task verify_ram;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{expected_ram[2*i+1],expected_ram[2*i]});
    endtask

    logic [63:0] sid,token[0:1];
    logic [63:0] vtoken[0:2];
    integer operations=0,rx_offers=0,tx_offers=0,ram_scans=0,view_ops=0,view_bytes=0;
    localparam [63:0] SEQ=64'h100000001;
    always @(posedge clk)begin
        if(dut.rx_offer_valid&&dut.rx_peer_ready)rx_offers=rx_offers+1;
        if(dut.tx_offer_valid&&dut.tx_peer_ready)tx_offers=tx_offers+1;
    end
    task establish(input [63:0] key);
        @(negedge clk);open_valid=0;tick();
        @(negedge clk);open_session=key;open_valid=1;#1;
        ck(open_ready&&open_accepted&&!open_rejected,"fresh session accepted only after drain");
        tick();ck(active&&active_session==key&&word_drained==2'b11&&view_drained==3'b111,"actual session and all transport lanes active");
        @(negedge clk);open_valid=0;sid=key;token[0]=64'h100000000;token[1]=64'h100000000;
        vtoken[0]=64'h200000000;vtoken[1]=64'h300000000;vtoken[2]=64'h400000000;
    endtask
    task automatic word_hold(input integer lane,input [63:0] s,t,input [2:0] op,input [15:0] index,input [31:0] data,input bit accept);
        @(negedge clk);
        word_req_valid[lane]=1;word_req_session[64*lane+:64]=s;word_req_token[64*lane+:64]=t;
        word_req_op[3*lane+:3]=op;word_req_index[16*lane+:16]=index;word_req_data[32*lane+:32]=data;
        #1;ck(word_req_ready[lane],"word request ready");tick();
        ck(word_rsp_valid[lane]&&word_rsp_accepted[lane]==accept&&word_rsp_session[64*lane+:64]==s&&
           word_rsp_token[64*lane+:64]==t&&word_rsp_op[3*lane+:3]==op&&!word_req_ready[lane],
           $sformatf("word response lane=%d op=%d idx=%d expected=%b",lane,op,index,accept));
        @(negedge clk);word_req_valid[lane]=0;operations=operations+1;
    endtask
    task automatic word_response(input integer lane);
        @(negedge clk);word_rsp_ready[lane]=1;tick();ck(!word_rsp_valid[lane],"word response consumed");
        @(negedge clk);word_rsp_ready[lane]=0;
    endtask
    task automatic word_cmd(input integer lane,input [63:0] s,t,input [2:0] op,input [15:0] index,input [31:0] data,input bit accept);
        word_hold(lane,s,t,op,index,data,accept);word_response(lane);
    endtask
    function automatic [127:0] rx_envelope(input [2:0] op,input [63:0] seq,input [15:0] len,idx,input [7:0] data,input bit last);
        rx_envelope={20'b0,op,last,data,idx,len,seq};
    endfunction
    function automatic [127:0] tx_envelope(input [1:0] op,input [63:0] ticket,input [15:0] idx,input bit ok);
        tx_envelope={45'b0,op,ok,idx,ticket};
    endfunction
    task automatic stage(input integer lane,input [127:0] packed_message);
        integer w;
        token[lane]=token[lane]+1;
        word_cmd(lane,sid,token[lane],0,0,0,1);
        for(w=(lane==0?3:2);w>=0;w=w-1)
            word_cmd(lane,sid,token[lane],1,w,packed_message[32*w+:32],1);
    endtask
    task automatic result_check(input integer lane,input [1:0] verdict);
        integer wait_cycles;
        wait_cycles=0;
        while(!word_result_valid[lane])begin
            tick();wait_cycles=wait_cycles+1;if(wait_cycles>9000)$fatal(1,"word verdict timeout lane %d",lane);
        end
        ck(word_result_code[2*lane+:2]==verdict&&word_result_session[64*lane+:64]==sid&&
           word_result_token[64*lane+:64]==token[lane]&&!word_fault[lane],
           $sformatf("actual message verdict lane %d expected %d got %d",lane,verdict,word_result_code[2*lane+:2]));
    endtask
    task automatic transport_ack(input integer lane);
        word_cmd(lane,sid,token[lane],3,0,0,1);ck(!word_result_valid[lane]&&word_drained[lane],"only transport result ACK retired");
    endtask
    task automatic send(input integer lane,input [127:0] packed_message,input [1:0] verdict);
        stage(lane,packed_message);word_cmd(lane,sid,token[lane],2,0,0,1);
        result_check(lane,verdict);transport_ack(lane);
    endtask
    task automatic receive_offer(input [2:0] op,input [63:0] seq,input [15:0] idx,input [7:0] data,input bit last,input [1:0] verdict);
        send(0,rx_envelope(op,seq,60,idx,data,last),verdict);
    endtask
    task automatic bytes_frame(input [63:0] seq,input integer count);
        integer q;
        for(q=0;q<count;q=q+1)receive_offer(1,seq,q,payload[q],q==59,1);
    endtask
    task automatic view_hold(input integer lane,input [63:0] session_id,key,input [2:0] op,input [15:0] index,input bit accept,input [31:0] data);
        @(negedge clk);view_req_valid[lane]=1;view_req_session[64*lane+:64]=session_id;
        view_req_token[64*lane+:64]=key;view_req_op[3*lane+:3]=op;view_req_index[16*lane+:16]=index;
        #1;ck(view_req_ready[lane],"view request ready");tick();
        ck(view_rsp_valid[lane]&&view_rsp_accepted[lane]==accept&&view_rsp_session[64*lane+:64]==session_id&&
            view_rsp_token[64*lane+:64]==key&&view_rsp_op[3*lane+:3]==op&&view_rsp_data[32*lane+:32]===data&&!view_req_ready[lane],
            $sformatf("view response lane=%0d op=%d idx=%d expected=%b data=%h actual=%h",lane,op,index,accept,data,view_rsp_data[32*lane+:32]));
        @(negedge clk);view_req_valid[lane]=0;view_ops=view_ops+1;
    endtask
    task automatic view_response(input integer lane);
        @(negedge clk);view_rsp_ready[lane]=1;tick();ck(!view_rsp_valid[lane],"view response acknowledged");
        @(negedge clk);view_rsp_ready[lane]=0;
    endtask
    task automatic view_cmd(input integer lane,input [63:0] session_id,key,input [2:0] op,input [15:0] index,input bit accept,input [31:0] data);
        view_hold(lane,session_id,key,op,index,accept,data);view_response(lane);
    endtask
    task automatic view_begin(input integer lane);
        vtoken[lane]=vtoken[lane]+1;
        view_cmd(lane,sid,vtoken[lane],0,0,1,0);ck(view_current[lane]&&!view_drained[lane]&&!drained,"actual view captured, owner not drained");
    endtask
    task automatic view_payload(input integer lane,input [95:0] data);
        view_begin(lane);
        view_cmd(lane,sid,vtoken[lane],2,0,0,0); // incomplete release
        view_cmd(lane,sid,vtoken[lane],1,16'h8000,0,0);
        view_cmd(lane,sid,vtoken[lane]^64'h100000000,1,0,0,0);
        view_cmd(lane,sid,vtoken[lane],1,2,1,data[95:64]);
        view_cmd(lane,sid,vtoken[lane],1,0,1,data[31:0]);
        view_cmd(lane,sid,vtoken[lane],1,1,1,data[63:32]);
        view_cmd(lane,sid,vtoken[lane],2,0,1,0);
        ck(view_drained[lane],"exact view release drained response and snapshot");
    endtask
    task automatic receive_result(input [63:0] seq,input [3:0] code,input [1:0] reason);
        integer q;
        q=0;while(!rx_result_valid)begin tick();q=q+1;if(q>9000)$fatal(1,"RX terminal timeout");end
        ck(rx_result_session==sid&&rx_result_sequence==seq&&rx_result_code==code&&rx_result_transport==reason,"actual RX result separate from transport");
        if(WITH_VIEWS)begin
            view_payload(0,{26'b0,reason,code,seq});ck(rx_result_valid,"passive result view leaves actual terminal owned");
            // Hold historical READ across actual packet ACK; no stale consume.
            view_begin(0);view_hold(0,sid,vtoken[0],1,0,1,seq[31:0]);
        end
        receive_offer(4,seq^64'h100000000,0,0,0,2);ck(rx_result_valid,"wrong high sequence cannot release actual result");
        receive_offer(4,seq,0,0,0,1);ck(!rx_result_valid,"exact packet ACK releases actual result");
        if(WITH_VIEWS)begin
            ck(view_rsp_valid[0]&&view_rsp_data[31:0]==seq[31:0]&&view_stale[0]&&!view_current[0]&&!drained,"held historical RX word survives ACK, stale owner blocks drain");
            view_response(0);view_cmd(0,sid,vtoken[0],2,0,0,0);
            view_cmd(0,sid,vtoken[0],3,0,1,0);ck(view_drained[0],"exact stale discard");
        end
    endtask
    task submit_tx(input bit drain_response);
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h26;#1;
        ck(req_ready,"TXP admitted by actual guest port");tick();
        ck(rsp_valid&&!rsp_error&&!req_ready&&!descriptor_valid,"accepted TXP reserves SRAM");
        @(negedge clk);req_valid=0;
        if(drain_response)begin rsp_ready=1;tick();@(negedge clk);rsp_ready=0;end
    endtask
    task wait_frame(input [63:0] ticket,input integer length);
        cycles=0;
        while(!descriptor_valid)begin tick();ck(host_pending&&host_ticket==ticket&&!drained,"actual pending copy");cycles=cycles+1;if(cycles>3*length+32)$fatal(1,"descriptor timeout");end
        ck(descriptor_session==sid&&descriptor_ticket==ticket&&descriptor_length==length&&!fault,"actual keyed descriptor");
        if(WITH_VIEWS)begin
            view_payload(1,{16'b0,16'(length),ticket});
            ck(descriptor_valid&&host_pending,"descriptor view release not actual TX release");
        end
    endtask
    task automatic consume_byte(input [63:0] ticket,input integer index);
        integer q;
        q=0;while(!byte_valid)begin tick();q=q+1;if(q>5)$fatal(1,"byte timeout");end
        ck(byte_session==sid&&byte_ticket==ticket&&byte_index==index&&byte_data==expected_frame[index],"actual immutable TX byte");
        if(WITH_VIEWS)begin
            // The legacy direct ready input is not a bypass in view mode.
            @(negedge clk);byte_ready=1;tick();ck(byte_valid,"direct byte_ready cannot consume view-mode byte");
            @(negedge clk);byte_ready=0;
            view_payload(2,{8'b0,expected_frame[index],16'(index),ticket});
            ck(!byte_valid,"exact consuming release consumed one byte");view_bytes=view_bytes+1;
        end else begin
            @(negedge clk);byte_ready=1;tick();ck(!byte_valid,"one byte consumed");
            @(negedge clk);byte_ready=0;
        end
    endtask
    task capture(input [63:0] ticket,input integer start_index,length);
        for(j=start_index;j<length;j=j+1)begin
            send(1,tx_envelope(0,ticket,j,0),1);consume_byte(ticket,j);
        end
    endtask
    task revoke;
        @(negedge clk);quiesce=1;#1;
        ck(!active&&word_req_ready==0&&word_rsp_valid==0&&word_result_valid==0&&!descriptor_valid&&!byte_valid&&!rx_result_valid,
           "same-edge revoke masks all host word and actual NIC outputs");
        ck(!dut.rx_offer_valid&&!dut.tx_offer_valid,"no old envelope crosses quiesce edge");
        if(WITH_VIEWS)ck(view_req_ready==0&&view_rsp_valid==0&&view_current==0,"revoke masks all three views before edge");
        tick();@(negedge clk);quiesce=0;open_valid=0;
        ck(word_drained==2'b11&&view_drained==3'b111,"all local transport lanes drained after revoke");
    endtask
    task wait_drain;
        cycles=0;
        while(!drained)begin tick();ck(!descriptor_valid&&!byte_valid&&!rx_result_valid&&word_rsp_valid==0&&word_result_valid==0,"revoked outputs hidden");cycles=cycles+1;if(cycles>9000)$fatal(1,"combined drain timeout");end
    endtask
    initial begin
        $readmemh("packet.hex",packet);
        for(i=0;i<60;i=i+1)payload[i]=packet[i+4];
        tick();@(negedge clk);rst=0;
        configure(8'h40,1514);cpu(1,0,15,16'h0b,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[i*2+1],expected_ram[i*2]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h26,1,0);ck(drained&&!irq,"closed session rejects TXP");
        establish(64'h100000001);
        // Actual idle NIC cannot stand in for either word lane's drain.
        word_cmd(0,sid^64'h100000000,token[0]+1,0,0,0,0);
        token[0]=token[0]+1;word_hold(0,sid,token[0],0,0,0,1);
        ck(!word_drained[0]&&word_drained[1]&&!drained,"RX word stage alone prevents aggregate drain");
        word_response(0);word_cmd(0,sid,token[0],4,0,0,1);ck(drained,"RX staging canceled");
        token[1]=token[1]+1;word_hold(1,sid,token[1],0,0,0,1);
        ck(word_drained[0]&&!word_drained[1]&&!drained,"TX word stage alone prevents aggregate drain");
        word_response(1);word_cmd(1,sid,token[1],4,0,0,1);ck(drained,"TX staging canceled");
        // Actual RX guard sees full length/index and LAST bits, not aliases.
        send(0,rx_envelope(0,SEQ-1,16'h803c,0,0,0),2);
        receive_offer(0,SEQ-1,0,0,0,1);
        receive_offer(1,SEQ-1,16'h8000,payload[0],0,2);
        receive_result(SEQ-1,0,2);cpu(0,0,7,0,0,0);
        // Whole RX envelope can arrive under actual maximum TX copy.
        receive_offer(0,SEQ,0,0,0,1);submit_tx(1);bytes_frame(SEQ,60);receive_offer(2,SEQ,0,0,0,1);
        ck(host_pending&&!drained,"both actual directions owned");
        receive_result(SEQ,7,0);expected_rx(16'h0600,8'h47);
        wait_frame(1,1514);for(j=0;j<1514;j=j+1)expected_frame[j]=pattern(j);
        // Original source overwritten after copy. Later host bytes must remain immutable.
        descriptor(16'h4000,1514,1);
        for(j=0;j<757;j=j+1)begin
            cpu(1,1,16,16'h5aa5,0,0);expected_ram[2*j]=8'ha5;expected_ram[2*j+1]=8'h5a;
        end
        cpu(1,0,7,16'h40,0,0);
        send(1,tx_envelope(0,64'h100000001,0,0),2);
        send(1,tx_envelope(0,1,16'h8000,0),2);
        stage(1,tx_envelope(0,1,0,0));word_hold(1,sid,token[1],2,0,0,1);
        result_check(1,1);cycles=0;while(!byte_valid)begin tick();cycles=cycles+1;if(cycles>5)$fatal(1,"TX byte timeout");end
        ck(word_rsp_valid[1]&&byte_valid,"actual byte and transport decision alongside frozen TX bus response");
        // Independent RX word channel progresses despite held TX bus and byte.
        receive_offer(0,SEQ+1,0,0,0,1);bytes_frame(SEQ+1,60);receive_offer(2,SEQ+1,0,0,0,1);
        receive_result(SEQ+1,7,0);expected_rx(16'h0700,8'h48);
        ck(word_rsp_valid[1]&&byte_valid&&byte_index==0&&byte_data==expected_frame[0],"RX ownership did not overwrite held TX byte or response");
        word_response(1);transport_ack(1);consume_byte(1,0);capture(1,1,1514);
        if(WITH_VIEWS)begin
            view_begin(1);view_hold(1,sid,vtoken[1],1,2,1,1514);
        end
        send(1,tx_envelope(1,1,0,0),1);ck(host_pending&&!descriptor_valid&&!drained,"release is not TX completion");
        // Local SUBMIT finishes before actual completion can win SRAM status.
        stage(1,tx_envelope(2,1,0,1));
        receive_offer(0,SEQ+2,0,0,0,1);bytes_frame(SEQ+2,60);receive_offer(2,SEQ+2,0,0,0,1);
        cycles=0;while(!dut.full.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>20)$fatal(1,"RX lease");end
        word_hold(1,sid,token[1],2,0,0,1);
        ck(dut.tx_offer_valid&&!word_result_valid[1]&&host_pending,"word SUBMIT accepted but actual TX terminal backpressured by RX lease");
        repeat(5)begin tick();ck(word_rsp_valid[1]&&!word_result_valid[1]&&dut.tx_offer_valid,"frozen offer under shared owner");end
        result_check(1,1);ck(word_rsp_valid[1]&&!host_pending,"actual completion distinct from frozen transport response");
        word_response(1);transport_ack(1);receive_result(SEQ+2,7,0);expected_rx(16'h0800,8'h49);
        cpu(0,0,7,0,0,3);ck(irq,"actual PRX + PTX");cpu(1,0,7,1,0,0);ck(irq,"PTX persists");cpu(1,0,7,2,0,0);
        if(WITH_VIEWS)begin
            ck(!host_pending&&!irq&&!rx_result_valid&&word_drained==3&&view_drained==3'b101&&!drained,"stale descriptor alone blocks aggregate drain");
            ck(view_rsp_valid[1]&&view_rsp_data[63:32]==1514&&view_stale[1],"historical descriptor length stable across actual release/completion");
            view_response(1);view_cmd(1,sid,vtoken[1],2,0,0,0);view_cmd(1,sid,vtoken[1],3,0,1,0);
        end
        ck(!irq&&drained,"both directions retired");
        verify_ram();ram_scans=ram_scans+1;cpu(1,0,7,16'h7f,0,0);
        // Revoke while an incomplete RX COMMIT offer and separate TX stage exist.
        receive_offer(0,SEQ+3,0,0,0,1);bytes_frame(SEQ+3,2);
        stage(0,rx_envelope(2,SEQ+3,60,0,0,0));word_hold(0,sid,token[0],2,0,0,1);
        ck(dut.rx_offer_valid&&!word_result_valid[0],"early commit held, no actual terminal");
        token[1]=token[1]+1;word_hold(1,sid,token[1],0,0,0,1);
        ck(word_rsp_valid==2'b11&&word_drained==0&&!drained,"both word slots and responses held");
        revoke();wait_drain();cpu(0,0,7,0,0,0);
        establish(64'h200000001);
        word_cmd(0,64'h100000001,64'h100000001,2,0,0,0);
        // Revoke after actual acceptance and while original word response is held.
        cpu(1,0,5,60,0,0);cpu(1,0,6,0,0,0);submit_tx(1);wait_frame(2,60);
        for(j=0;j<60;j=j+1)expected_frame[j]=expected_ram[j];capture(2,0,60);
        stage(1,tx_envelope(1,2,0,0));word_hold(1,sid,token[1],2,0,0,1);result_check(1,1);
        ck(word_rsp_valid[1]&&host_pending&&!descriptor_valid,"released actual TX remains pending");
        receive_offer(0,SEQ,0,0,0,1);bytes_frame(SEQ,60);
        stage(0,rx_envelope(2,SEQ,60,0,0,0));word_hold(0,sid,token[0],2,0,0,1);result_check(0,1);
        cycles=0;while(!dut.full.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>20)$fatal(1,"RX lease");end
        ck(word_rsp_valid==2'b11&&word_result_valid==2'b11,"two accepted transport verdicts held");
        revoke();ck(host_pending&&!drained&&!host_abort_ready,"old actual NIC ownership survives discarded transport responses");
        @(negedge clk);open_valid=1;open_session=64'h300000001;
        repeat(5)begin #1;ck(!open_ready&&!active,"actual writer blocks fresh session");tick();end
        cycles=0;while(!host_abort_ready)begin tick();ck(!open_ready&&!active,"old writer drains");cycles=cycles+1;if(cycles>1000)$fatal(1,"writer drain");end
        ck(!drained&&host_pending&&!open_ready,"released TX still blocks reopen independently");
        @(negedge clk);peer_reset_confirmed=0;host_abort_valid=1;host_abort_ticket=2;#1;
        ck(host_abort_ready&&host_abort_accepted,"exact trusted local abort");tick();
        @(negedge clk);host_abort_valid=0;wait_drain();ck(!open_ready,"peer proof independently required");
        @(negedge clk);peer_reset_confirmed=1;#1;ck(open_ready&&open_accepted,"fresh open only after actual drain and proof");
        tick();@(negedge clk);open_valid=0;sid=64'h300000001;token[0]=64'h100000000;token[1]=64'h100000000;
        vtoken[0]=64'h200000000;vtoken[1]=64'h300000000;vtoken[2]=64'h400000000;
        expected_rx(16'h0900,8'h4a);cpu(0,0,7,0,0,9);ck(irq,"committed PRX survives exact local ABT");
        cpu(1,0,7,8,0,0);ck(irq,"PRX persists after TXE W1C");cpu(1,0,7,1,0,0);ck(!irq,"IRQ clear");
        verify_ram();ram_scans=ram_scans+1;cpu(1,0,7,16'h7f,0,0);
        // Coordinated reset of both word stages/response and actual NIC retains SRAM.
        fork
            stage(0,rx_envelope(0,SEQ,60,0,0,0));
            stage(1,tx_envelope(0,2,0,0));
        join
        ck(word_drained==0&&!drained,"independent concurrent word staging");
        @(negedge clk);rst=1;#1;ck(!active&&word_req_ready==0&&word_result_valid==0&&!drained,"coordinated reset masks old state");
        tick();@(negedge clk);rst=0;tick();ck(drained&&!active&&word_drained==2'b11&&!irq,"both word lanes and actual NIC reset");
        configure(8'h40,60);cpu(1,0,15,16'h0b,0,0);verify_ram();ram_scans=ram_scans+1;cpu(1,0,7,16'h7f,0,0);
        establish(64'h400000001);submit_tx(1);wait_frame(1,60);capture(1,0,60);
        send(1,tx_envelope(1,1,0,0),1);send(1,tx_envelope(2,1,0,0),1);
        cpu(0,0,7,0,0,8);ck(drained&&irq,"fresh session TX ticket1 with definitive TXE");
        if(WITH_VIEWS)begin
            // Same-edge guest STOP must beat otherwise valid consuming release.
            cpu(1,0,7,16'h7f,0,0);submit_tx(1);wait_frame(2,60);
            send(1,tx_envelope(0,2,0,0),1);
            cycles=0;while(!byte_valid)begin tick();cycles=cycles+1;if(cycles>5)$fatal(1,"STOP byte timeout");end
            view_begin(2);
            view_cmd(2,sid,vtoken[2],1,0,1,2);
            view_cmd(2,sid,vtoken[2],1,1,1,0);
            view_cmd(2,sid,vtoken[2],1,2,1,{8'b0,expected_ram[0],16'b0});
            @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h21;
            view_req_valid[2]=1;view_req_session[191:128]=sid;view_req_token[191:128]=vtoken[2];
            view_req_op[8:6]=2;view_req_index[47:32]=0;
            #1;ck(req_ready&&view_req_ready[2]&&!byte_valid,"same edge STOP precludes held byte consume");
            tick();ck(view_rsp_valid[2]&&!view_rsp_accepted[2]&&view_stale[2],"STOP rejects otherwise complete RELEASE");
            @(negedge clk);req_valid=0;rsp_ready=1;view_req_valid[2]=0;
            tick();@(negedge clk);rsp_ready=0;view_response(2);
            cycles=0;while(!dut.full.tx_drained)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"STOP drain timeout");end
            ck(!host_pending&&word_drained==3&&view_drained==3'b011&&!drained,"stale byte view alone blocks aggregate drain");
            view_cmd(2,sid,vtoken[2],3,0,1,0);ck(drained,"stale byte discard restores drain");
            revoke();wait_drain();establish(64'h500000001);
            view_cmd(2,64'h400000001,vtoken[2]+1,0,0,0,0);
            ck(view_drained==3'b111&&drained,"reopen prevents stale view request");
            // All three independent snapshots and their responses can coexist;
            // coordinated reset must mask them and restore all local drains.
            configure(8'h40,60);receive_offer(0,SEQ,0,0,0,1);bytes_frame(SEQ,60);
            receive_offer(2,SEQ,0,0,0,1);
            cycles=0;while(!rx_result_valid)begin tick();cycles=cycles+1;if(cycles>9000)$fatal(1,"RX timeout");end
            submit_tx(1);cycles=0;while(!descriptor_valid)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"TX desc timeout");end
            send(1,tx_envelope(0,descriptor_ticket,0,0),1);
            cycles=0;while(!byte_valid)begin tick();cycles=cycles+1;if(cycles>5)$fatal(1,"TX byte timeout");end
            view_begin(0);view_begin(1);view_begin(2);
            view_hold(0,sid,vtoken[0],1,0,1,SEQ[31:0]);
            view_hold(1,sid,vtoken[1],1,2,1,60);
            view_hold(2,sid,vtoken[2],1,2,1,{8'b0,expected_ram[0],16'b0});
            ck(view_rsp_valid==7&&view_current==7&&view_drained==0&&!drained,"all three held simultaneously");
            @(negedge clk);rst=1;#1;
            ck(view_req_ready==0&&view_rsp_valid==0&&view_current==0&&!byte_valid&&!active,"reset masks all three held views");
            tick();@(negedge clk);rst=0;tick();
            ck(drained&&view_drained==7&&word_drained==3&&!active,"coordinated reset drains full composition");
            configure(8'h40,60);establish(64'h600000001);
            receive_offer(0,SEQ,0,0,0,1);bytes_frame(SEQ,60);receive_offer(2,SEQ,0,0,0,1);
            cycles=0;while(!rx_result_valid)begin tick();cycles=cycles+1;if(cycles>9000)$fatal(1,"RX timeout");end
            view_begin(0);view_hold(0,sid,vtoken[0],1,0,1,SEQ[31:0]);
            receive_offer(4,SEQ,0,0,0,1);ck(view_rsp_valid[0]&&view_stale[0]&&!drained,"stale result before revoke");
            stage(1,tx_envelope(0,1,0,0));ck(!word_drained[1],"independent staged TX with held view");
            revoke();wait_drain();establish(64'h700000001);
            view_cmd(0,64'h600000001,64'h200000001,1,0,0,0);
            ck(drained&&view_drained==7,"old historical response cannot reappear after revoke/reopen");
        end
        $display("PASS real word frontend %0d checks, %0d bus ops, %0d RX/%0d TX peer handshakes, %0d SRAM scans, %0d view ops, %0d consumed bytes",checks,operations,rx_offers,tx_offers,ram_scans,view_ops,view_bytes);$finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
