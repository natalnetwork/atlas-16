`timescale 1ns/1ps
module tb_atlas_classic_transport;
    localparam integer ADDR_WIDTH=17;
    localparam integer PAGE_COUNT_WIDTH=4;
    localparam integer BANK_WIDTH=PAGE_COUNT_WIDTH-1;
    logic clk=0;always #10 clk=~clk;
    logic rst=1,lease_valid=1,req_valid=0,rsp_ready=0;
    wire req_ready,rsp_valid;
    logic [3:0] req_opcode=0;
    logic [31:0] req_epoch=0,req_sequence=0;
    logic [PAGE_COUNT_WIDTH-1:0] req_pages=0;
    logic [ADDR_WIDTH-1:0] req_address=0;
    logic [15:0] req_word=0;
    logic [255:0] req_digest=0;
    wire [31:0] capability,current_epoch,next_sequence,rsp_epoch,rsp_sequence;
    wire [3:0] phase,rsp_code;
    wire [15:0] rsp_word;
    wire [255:0] verified_digest;
    wire host_hold;
    wire [4:0] load_cmd;
    wire [PAGE_COUNT_WIDTH-1:0] load_pages;
    wire [ADDR_WIDTH-1:0] load_addr;
    wire [15:0] load_data;
    wire image_ready,cpu_blocked,load_active,verify_pending,loader_fault;
    wire [ADDR_WIDTH-1:0] written_words,verified_words;
    wire [15:0] verified_read_data;
    wire [PAGE_COUNT_WIDTH-1:0] published_pages;

    localparam logic [255:0] TEST_PIN=256'h2108df296e8a8d3b35fe91f951d5eec08c21a1fe1fca197cc5a9f53a31105931;
    logic classic_mode=1;
    logic [255:0] trusted_digest=TEST_PIN;
    wire verified_pin_match;
    atlas_classic_transport transport(.*);
    wire [14:0] pc;
    wire [15:0] instruction,ma,mo,selector;
    wire mw,valid,retire,accept,returned,context_valid,forwarded,selector_fault,irq_fault;
    wire [2:0] selected_page;
    reg [15:0] fixture[0:32767],mem[0:16383],screen[0:8191];
    wire [15 : 0] mi=ma<16'h4000 ? mem[ma[13:0]] : ma<16'h6000 ? screen[ma[12:0]] : ma==16'h6000 ? 16'h0041 : 0;
    atlas_instruction_overlay #(.MAX_PAGES(8),.ALLOW_CLASSIC_FLAT(1)) store(
        .clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(!classic_mode),
        .host_hold(host_hold),.load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
        .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
        .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),
        .published_pages(published_pages),.pc(pc),.instruction(instruction),.selector_write(1'b1),.selector_wdata(16'h7),
        .selected_page(selected_page),.selector_fault(selector_fault),.selector_rdata(selector),
        .irq_context_valid(context_valid),.irq_request(1'b1),.irq_vector(15'h100),.irq_forward(forwarded),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(
       .clk(clk),.rst(rst||cpu_blocked),.hold(1'b0),.instruction(instruction),.mem_in(mi),
       .mem_out(mo),.mem_addr(ma),.mem_write(mw),.instruction_valid(valid),
       .mem_read_intent(),.mem_write_intent(),.retire(retire),.pc(pc),.irq_mode(!classic_mode),
       .irq_valid(forwarded),.irq_vector(15'h100),.irq_accept(accept),
       .irq_return_request(1'b0),.irq_return_commit(returned),.irq_context_valid(context_valid));
    localparam logic [3:0] HALT=1,BEGIN_LOAD=2,WRITE_WORD=3,CHECK_WORD=4,COMMIT=5,RUN=6,ABORT_LOAD=7;
    localparam logic [3:0] OK=0,STALE=1,BAD_ARGUMENT=2,BAD_PHASE=3,STORE_ERROR=4,HASH_ERROR=5;
    localparam logic [3:0] EMPTY=0,WRITING=1,VERIFYING=2,HASHED=3,COMMITTED=4,RUNNING=5,FAILED=6;

    integer checks=0,transactions=0,held_cycles=0,run_cycles=0,word_checks=0,lost,old_epoch;
    reg [1023:0] fixture_path;
    task tick;@(posedge clk);#1;endtask
    task ck(input logic yes,input string msg);
        if(yes!==1'b1)$fatal(1,"%s phase=%d epoch=%d seq=%d written=%d verified=%d code=%d",msg,phase,current_epoch,next_sequence,written_words,verified_words,rsp_code);else checks++;
    endtask
    task issue(input logic[3:0] op,input logic[31:0] epoch,seq,input logic[PAGE_COUNT_WIDTH-1:0] pages,
        input logic[ADDR_WIDTH-1:0] address,input logic[15:0] word_value,input logic[255:0] digest);
        begin
            @(negedge clk);ck(req_ready&&!rsp_valid,"one command at a time");
            req_opcode=op;req_epoch=epoch;req_sequence=seq;req_pages=pages;req_address=address;req_word=word_value;req_digest=digest;req_valid=1;tick;
            @(negedge clk);req_valid=0;
        end
    endtask
    task await_reply;
        integer n;
        begin n=0;while(!rsp_valid&&n<256)begin tick;n++;end
            ck(rsp_valid&&!req_ready,"bounded response, no second acceptance");end
    endtask
    task take_reply(input logic[3:0] code,input logic[31:0] epoch,seq,input logic[15:0] word_value,input integer stall);
        begin
            await_reply();ck(rsp_code==code&&rsp_epoch==epoch&&rsp_sequence==seq&&rsp_word==word_value,"typed response");
            repeat(stall)begin
                @(negedge clk);req_valid=1;req_opcode=HALT;req_epoch=epoch;req_sequence=next_sequence;tick;
                ck(rsp_valid&&!req_ready&&rsp_code==code&&rsp_epoch==epoch&&rsp_sequence==seq&&rsp_word==word_value,"stable response under stall");
            end
            @(negedge clk);req_valid=0;rsp_ready=1;tick;
            @(negedge clk);rsp_ready=0;ck(!rsp_valid,"reply consumed exactly once");
            transactions++;
        end
    endtask
    task command(input logic[3:0] op,input logic[PAGE_COUNT_WIDTH-1:0] pages,input logic[ADDR_WIDTH-1:0] address,input logic[15:0] word_value,
        input logic[255:0] digest,input logic[3:0] code,input logic[15:0] expected,input integer stall);
        logic[31:0] e,s;
        begin e=current_epoch;s=next_sequence;issue(op,e,s,pages,address,word_value,digest);
            take_reply(code,op==HALT&&code==OK?e+1:e,s,expected,stall);
            ck(next_sequence==(op==HALT&&code==OK?0:s+1),"monotonic sequence");end
    endtask
    task halt;
        begin command(HALT,0,0,0,0,OK,0,3);ck(host_hold&&cpu_blocked&&!image_ready&&!load_active&&phase==EMPTY,"new epoch revokes any old image");end
    endtask

    integer retires=0,wraps=0;
    always @(posedge clk)begin
        if(mw&&ma<16'h4000)mem[ma[13:0]]<=mo;
        if(mw&&ma>=16'h4000&&ma<16'h6000)screen[ma[12:0]]<=mo;
        if(retire)begin
            retires++;
            ck(classic_mode&&!host_hold&&image_ready&&phase==RUNNING&&verified_pin_match,"actual retirement requires bound session identity");
            ck(instruction===fixture[pc]&&!forwarded&&!accept&&!returned&&!context_valid&&selected_page==0&&!selector_fault&&!irq_fault&&selector==0,"exact original instruction, extensions inert");
            if(pc==15'h7fff)wraps++;
        end
    end
    task assert_revoked;
        #1;ck(host_hold&&cpu_blocked&&!req_ready&&!rsp_valid&&!verified_pin_match,"authority loss blocks immediately");
        tick;ck(!image_ready&&!load_active&&cpu_blocked,"authority loss invalidates store");
    endtask
    task fresh;
        @(negedge clk);lease_valid=0;tick;
        @(negedge clk);lease_valid=1;tick;tick;
        ck(req_ready&&cpu_blocked&&capability==32'h41544331,"fresh ATC1 lease is distinct");
        halt;
    endtask
    initial begin
        if(!$value$plusargs("fixture=%s",fixture_path))$fatal;
        $readmemh(fixture_path,fixture);
        for(integer i=0;i<16384;i++)mem[i]=0;
        for(integer i=0;i<8192;i++)screen[i]=0;
        repeat(3)tick;@(negedge clk);rst=0;repeat(3)tick;
        ck(!req_ready&&host_hold,"cold reset cannot reuse asserted lease");
        fresh;
        command(BEGIN_LOAD,2,0,0,TEST_PIN,BAD_ARGUMENT,0,0);
        ck(phase==FAILED&&!load_active,"Classic two-page rejected");
        halt;
        command(BEGIN_LOAD,1,0,0,TEST_PIN^256'd1,BAD_ARGUMENT,0,0);
        ck(phase==FAILED&&!load_active,"host requested digest must equal trusted authority");
        halt;
        command(BEGIN_LOAD,1,0,0,TEST_PIN,OK,0,0);
        command(WRITE_WORD,0,0,16'h8000,0,BAD_ARGUMENT,0,0);
        ck(phase==FAILED&&!load_active&&written_words==0,"reject Hack+ prefix before store write");
        halt;
        command(BEGIN_LOAD,1,0,0,TEST_PIN,OK,0,0);
        command(WRITE_WORD,0,0,fixture[0],0,OK,0,0);
        @(negedge clk);trusted_digest=TEST_PIN^256'd1;assert_revoked;
        @(negedge clk);trusted_digest=TEST_PIN;repeat(3)tick;
        ck(!req_ready&&host_hold&&!image_ready,"restoring pin with stale raw lease cannot reactivate");
        fresh;
        // Valid Classic encodings but an unapproved image: both passes
        // agree on the wrong word. Only the independent digest catches it.
        command(BEGIN_LOAD,1,0,0,TEST_PIN,OK,0,0);
        for(integer j=0;j<32768;j++)
            command(WRITE_WORD,0,j,fixture[j]^(j==0?16'd1:16'd0),0,OK,0,0);
        for(integer j=0;j<32767;j++)
            command(CHECK_WORD,0,j,fixture[j]^(j==0?16'd1:16'd0),0,OK,fixture[j]^(j==0?16'd1:16'd0),0);
        command(CHECK_WORD,0,32767,fixture[32767],0,HASH_ERROR,0,0);
        ck(phase==FAILED&&!image_ready&&!load_active&&!verified_pin_match&&host_hold,"actual hash rejects consistent wrong readback");
        halt;
        command(BEGIN_LOAD,1,0,0,TEST_PIN,OK,0,0);
        for(integer j=0;j<32768;j++)begin
            command(WRITE_WORD,0,j,fixture[j],0,OK,0,j==32?2:0);
            ck(written_words==j+1&&cpu_blocked&&!image_ready,"ordered complete writes while held");
        end
        for(integer j=0;j<32768;j++)begin
            command(CHECK_WORD,0,j,fixture[j],0,OK,fixture[j],j==31?4:0);
            ck(verified_words==j+1&&cpu_blocked&&!image_ready,"observed readback while held");
        end
        ck(phase==HASHED&&verified_digest==TEST_PIN&&verified_pin_match,"actual readback SHA equals independent pin");
        command(COMMIT,0,0,0,0,OK,0,3);
        ck(image_ready&&cpu_blocked&&phase==COMMITTED,"commit still held");
        issue(RUN,current_epoch,next_sequence,0,0,0,0);await_reply;
        ck(cpu_blocked&&host_hold,"RUN reply pending cannot release");
        take_reply(OK,req_epoch,req_sequence,0,4);
        wait(wraps==1);#1;
        ck(mem[16]==12345&&screen[0]==16'h0041&&pc==0&&retires>=10,"real Classic CPU keyboard screen RAM and wrap");
        @(negedge clk);classic_mode=0;assert_revoked;
        @(negedge clk);classic_mode=1;repeat(3)tick;
        ck(!req_ready&&host_hold&&!image_ready,"return to Classic cannot reactivate stale lease");
        @(negedge clk);lease_valid=0;tick;trusted_digest=0;
        @(negedge clk);lease_valid=1;repeat(2)tick;
        ck(!req_ready&&host_hold,"zero trusted digest refused");
        $display("PASS ATC1 real CPU transport %0d checks %0d transactions %0d retires",checks,transactions,retires);$finish;
    end
    initial begin #30000000;$fatal(1,"timeout");end
endmodule
