`timescale 1ns/1ps
module tb_bank_window;
    logic clk=0;
    always #10 clk=~clk;
    logic rst=1, plus=0;
    logic c_valid=0, c_write=0, c_rsp_ready=0;
    logic [15:0] c_addr=0, c_wdata=0;
    wire c_ready, c_rsp_valid, c_error;
    wire [15:0] c_rdata;
    wire m_valid, m_write, m_rsp_ready;
    wire [25:0] m_addr;
    wire [15:0] m_wdata;
    logic m_ready=0, m_rsp_valid=0, m_error=0;
    logic [15:0] m_rdata=0;
    atlas_bank_window dut (
        .clk(clk), .rst(rst), .hack_plus(plus),
        .cpu_req_valid(c_valid), .cpu_req_ready(c_ready), .cpu_req_addr(c_addr),
        .cpu_req_write(c_write), .cpu_req_wdata(c_wdata),
        .cpu_rsp_valid(c_rsp_valid), .cpu_rsp_ready(c_rsp_ready),
        .cpu_rsp_rdata(c_rdata), .cpu_rsp_error(c_error),
        .mem_req_valid(m_valid), .mem_req_ready(m_ready), .mem_req_addr(m_addr),
        .mem_req_write(m_write), .mem_req_wdata(m_wdata),
        .mem_rsp_valid(m_rsp_valid), .mem_rsp_ready(m_rsp_ready),
        .mem_rsp_rdata(m_rdata), .mem_rsp_error(m_error)
    );
    integer checks=0, req_count=0, cpu_count=0, rsp_count=0, bank;
    task ck(input logic cond, input string msg);
        begin
            checks=checks+1;
            if(cond !== 1'b1) $fatal(1,"check %0d: %s (CPU=%h MEM=%h)",checks,msg,c_addr,m_addr);
        end
    endtask
    always @(posedge clk) if(!rst) begin
        if(m_valid && m_ready) req_count=req_count+1;
        if(c_valid && c_ready) cpu_count=cpu_count+1;
        if(c_rsp_valid && c_rsp_ready) rsp_count=rsp_count+1;
    end
    task tick;
        begin @(posedge clk); #1; end
    endtask
    task reset_mode(input logic mode);
        begin
            @(negedge clk); rst=1; plus=mode; c_valid=0; c_rsp_ready=0;
            m_ready=0; m_rsp_valid=0;
            repeat(2) tick;
            ck(!c_ready && !c_rsp_valid && !m_valid && !m_rsp_ready,"reset suppresses handshakes");
            @(negedge clk); rst=0;
            tick; ck(c_ready && !c_rsp_valid && !m_valid,"empty after reset");
        end
    endtask
    task send_cpu(input [15:0] addr, input logic wr, input [15:0] d);
        begin
            @(negedge clk); c_valid=1; c_addr=addr; c_write=wr; c_wdata=d;
            #1; ck(c_ready,"front accepts exactly one");
            tick;
            @(negedge clk); c_valid=0;
            // Frontend may replace inputs after handshake.
            c_addr=16'hffff; c_write=~wr; c_wdata=~d;
        end
    endtask
    task receive_cpu(input [15:0] expected, input logic err, input integer hold_cycles);
        integer j;
        begin
            #1;
            ck(c_rsp_valid && !c_ready,"response blocks new request");
            // Hold an unaccepted second request while response backpressured.
            c_valid=1;
            for(j=0;j<hold_cycles;j=j+1) begin
                ck(c_rsp_valid && c_rdata===expected && c_error===err && !c_ready,
                   "stable response under CPU backpressure");
                tick;
            end
            ck(c_rsp_valid && c_rdata===expected && c_error===err,"response data/error");
            @(negedge clk); c_valid=0; c_rsp_ready=1;
            tick;
            @(negedge clk); c_rsp_ready=0;
            #1; ck(c_ready && !c_rsp_valid && !m_valid,"returns idle");
        end
    endtask
    task local_op(input [15:0] addr, input logic wr, input [15:0] d,
                  input [15:0] expected, input logic err);
        integer before_count;
        begin
            before_count=req_count;
            send_cpu(addr,wr,d);
            ck(!m_valid && !m_rsp_ready,"local transaction no backend");
            receive_cpu(expected,err,1);
            ck(req_count==before_count,"local operation never accepted by backend");
        end
    endtask
    task external_op(input [13:0] bank_num, input [11:0] off,
                     input logic wr, input [15:0] d, input logic err,
                     input integer req_delay, input integer rsp_delay);
        integer j, old_count;
        reg [25:0] expected_addr;
        reg [15:0] expected_data;
        begin
            old_count=req_count;
            expected_addr={bank_num,off};
            expected_data=expected_addr[15:0] ^ {6'b0,expected_addr[25:16]} ^ 16'h5aa5;
            send_cpu({4'h7,off},wr,d);
            for(j=0;j<req_delay;j=j+1) begin
                ck(m_valid && m_addr===expected_addr && m_write===wr && m_wdata===d
                   && !c_ready && !c_rsp_valid,"request stable under backend stall");
                tick;
            end
            ck(m_valid && m_addr===expected_addr && m_write===wr && m_wdata===d,"backend translated request");
            @(negedge clk); m_ready=1;
            tick; ck(!m_valid && m_rsp_ready && !c_ready,"exactly one transfer, awaiting response");
            @(negedge clk); m_ready=0;
            for(j=0;j<rsp_delay;j=j+1) begin
                tick; ck(!m_valid && m_rsp_ready && !c_rsp_valid,"wait for backend completion");
            end
            @(negedge clk); m_rsp_valid=1; m_rdata=expected_data; m_error=err;
            tick;
            @(negedge clk); m_rsp_valid=0; m_rdata=~expected_data; m_error=~err;
            ck(!m_rsp_ready,"accept backend response once");
            receive_cpu(wr || err ? 16'h0 : expected_data,err,2);
            ck(req_count==old_count+1,"only one backend request");
        end
    endtask
    initial begin
        reset_mode(0);
        local_op(16'h6430,1,16'hffff,0,0);
        local_op(16'h6430,0,0,0,0);
        local_op(16'h7000,0,0,0,0);
        local_op(16'h7fff,1,16'hbeef,0,0);
        local_op(16'hf000,0,0,0,1);
        reset_mode(1);
        local_op(16'h6430,0,0,0,0);
        local_op(16'h6430,1,16'hffff,0,0);
        local_op(16'h6430,0,0,16'h7fff,0);
        local_op(16'h7fff,1,16'hd00d,0,0); // write-protected
        external_op(14'h3fff,12'hfff,0,0,0,3,2); // WP does not prevent read
        local_op(16'h6430,1,16'h8000,0,0);
        local_op(16'h6430,0,0,0,0);
        external_op(0,0,1,16'hcafe,0,2,3);
        external_op(0,0,0,0,1,0,0); // propagate backend read error
        external_op(0,1,1,16'h55aa,1,0,0); // propagate backend write error
        // Fast responder may assert valid when request is accepted, but must
        // hold response until ready on the following edge.
        send_cpu(16'h7002,0,0);
        @(negedge clk); m_ready=1; m_rsp_valid=1; m_rdata=16'h1234; m_error=0;
        #1; ck(m_valid && !m_rsp_ready,"response not consumed in request phase");
        tick; ck(m_rsp_ready && !m_valid && !c_rsp_valid,"early response waits for handshake");
        @(negedge clk); m_ready=0;
        tick;
        @(negedge clk); m_rsp_valid=0;
        receive_cpu(16'h1234,0,3);
        local_op(16'h6fff,0,0,0,1);
        local_op(16'h8000,1,16'h1,0,1);
        // Exercise all 16,384 bank numbers; distinct offsets chosen by bank.
        for(bank=0;bank<16384;bank=bank+1) begin
            local_op(16'h6430,1,bank[15:0],0,0);
            local_op(16'h6430,0,0,bank[15:0],0);
            external_op(bank[13:0],bank[11:0]^12'h5a5,bank[0],bank[15:0],0,bank%3,bank%2);
        end
        ck(cpu_count==rsp_count,"all accepted CPU operations completed");
        // Reset before backend acceptance; no request survives or completion leaks.
        send_cpu(16'h7001,1,16'hcafe);
        ck(m_valid && !m_ready,"pending request before reset");
        reset_mode(0);
        local_op(16'h7001,0,0,0,0);
        reset_mode(1);
        local_op(16'h6430,0,0,0,0);
        // Accepted transaction then shared reset: memory partner also cancels its response.
        send_cpu(16'h7fff,0,0);
        @(negedge clk); m_ready=1;
        tick; ck(m_rsp_ready,"accepted request before reset");
        reset_mode(1);
        local_op(16'h6430,0,0,0,0);
        external_op(0,12'hfff,0,0,0,1,1);
        // Reset while a local response is held by the CPU.
        send_cpu(16'h6430,1,16'h7fff);
        ck(c_rsp_valid && !c_rsp_ready,"held response before reset");
        reset_mode(1);
        local_op(16'h6430,0,0,0,0);
        $display("PASS bank window: %0d checks, %0d accepted backend requests",checks,req_count);
        $finish;
    end
    initial begin #30000000; $fatal(1,"bank window watchdog timeout"); end
endmodule
