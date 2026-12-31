`timescale 1ns/1ps
// Same-clock typed transport on real instruction storage. No HPS mapping.
module tb_atlas_overlay_transport #(parameter integer MAX_PAGES=4);
    localparam integer ADDR_WIDTH=MAX_PAGES==8?17:16;
    localparam integer PAGE_COUNT_WIDTH=MAX_PAGES==8?4:3;
    localparam integer BANK_WIDTH=PAGE_COUNT_WIDTH-1;
    logic clk=0;always #10 clk=~clk;
    logic rst=1,lease_valid=0,req_valid=0,rsp_ready=0;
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
    localparam logic [255:0] TEST_PIN=256'h0c8551042d61b95536c87653a09d6a078d97aa1675f95409fea26ab833d04500;
    wire verified_pin_match;
    atlas_overlay_transport #(.MAX_PAGES(MAX_PAGES),.AUTHORITY_SHA(TEST_PIN)) transport(.*);
    // Independent invariant on every clock through all success, failure,
    // abort, stale reply and lease-revocation cases. No timing changes.
    always @(negedge clk) if(!rst)
        if(verified_pin_match !== (verified_digest==TEST_PIN))
            $fatal(1,"registered digest proof mismatch");
    logic [14:0] pc=0;
    wire [15:0] instruction;
    logic selector_write=0;
    logic [15:0] selector_wdata=0;
    wire [BANK_WIDTH-1:0] selected_page;
    wire selector_fault;
    atlas_instruction_overlay #(.MAX_PAGES(MAX_PAGES)) store(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),
        .host_hold(host_hold),.load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
        .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
        .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),
        .published_pages(published_pages),.pc(pc),.instruction(instruction),.selector_write(selector_write),.selector_wdata(selector_wdata),
        .selected_page(selected_page),.selector_fault(selector_fault),.selector_rdata(),
        .irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'b0),.irq_forward(),.irq_fault());
    localparam logic [3:0] HALT=1,BEGIN_LOAD=2,WRITE_WORD=3,CHECK_WORD=4,COMMIT=5,RUN=6,ABORT_LOAD=7;
    localparam logic [3:0] OK=0,STALE=1,BAD_ARGUMENT=2,BAD_PHASE=3,STORE_ERROR=4,HASH_ERROR=5;
    localparam logic [3:0] EMPTY=0,WRITING=1,VERIFYING=2,HASHED=3,COMMITTED=4,RUNNING=5,FAILED=6;
    logic [255:0] digests[1:MAX_PAGES];
    integer checks=0,transactions=0,held_cycles=0,run_cycles=0,word_checks=0,lost,old_epoch;
    string fixture;
    function automatic logic [15:0] pattern(input integer page_count,input integer i);
        pattern=16'((i*73)^(page_count*32'h1245)^(i>>3));
    endfunction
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
    task begin_image(input integer count);
        begin command(BEGIN_LOAD,PAGE_COUNT_WIDTH'(count),0,0,digests[count],OK,0,0);
            ck(phase==WRITING&&load_active&&written_words==0&&verified_words==0&&!image_ready,"new attempt starts at zero");end
    endtask
    task stage(input integer count,input bit corrupt);
        integer words;
        logic[15:0] value;
        begin
            words=24576+8192*count;
            begin_image(count);
            for(integer j=0;j<words;j++)begin
                value=pattern(count,j)^(corrupt&&j==words-1?16'h0100:16'b0);
                command(WRITE_WORD,0,ADDR_WIDTH'(j),value,0,OK,0,j==32?2:0);
                ck(written_words==ADDR_WIDTH'(j+1)&&cpu_blocked&&!image_ready,"exact ordered writes, held");
            end
            ck(phase==VERIFYING&&verified_words==0,"write extent complete");
        end
    endtask
    task verify(input integer count,input bit corrupt);
        integer words;
        logic[15:0] value;
        begin
            words=24576+8192*count;
            for(integer j=0;j<words;j++)begin
                value=pattern(count,j)^(corrupt&&j==words-1?16'h0100:16'b0);
                if(corrupt&&j==words-1)begin
                    command(CHECK_WORD,0,ADDR_WIDTH'(j),value,0,HASH_ERROR,0,3);
                    ck(phase==FAILED&&cpu_blocked&&!image_ready&&!load_active,"SHA catches consistent corruption of both passes");
                end else begin
                    command(CHECK_WORD,0,ADDR_WIDTH'(j),value,0,OK,value,j==31?4:0);
                    ck(verified_words==ADDR_WIDTH'(j+1)&&cpu_blocked&&!image_ready,"actual readback word, held");word_checks++;
                end
            end
            if(!corrupt)ck(phase==HASHED&&verified_digest==digests[count],"exact independent SHA after complete readback");
        end
    endtask
    task commit_image(input integer count);
        begin command(COMMIT,0,0,0,0,OK,0,3);ck(phase==COMMITTED&&cpu_blocked&&host_hold&&image_ready&&published_pages==PAGE_COUNT_WIDTH'(count),"commit still held");end
    endtask
    task run_image(input integer count);
        logic [31:0] e,s;
        begin
            e=current_epoch;s=next_sequence;issue(RUN,e,s,0,0,0,0);await_reply();
            ck(cpu_blocked&&host_hold&&phase==COMMITTED,"RUN response not acknowledged, still held");
            take_reply(OK,e,s,0,4);ck(phase==RUNNING&&!host_hold&&!cpu_blocked&&image_ready,"only acknowledged run releases");
            @(negedge clk);pc=0;tick;ck(instruction==pattern(count,0),"real ROM at PC0");
            @(negedge clk);pc=15'h7fff;tick;ck(instruction==pattern(count,32767),"real ROM at base-window boundary");
            if(MAX_PAGES==8)begin
                @(negedge clk);pc=0;selector_wdata=16'(count-1);selector_write=1;tick;
                ck(selected_page==BANK_WIDTH'(count-1)&&!selector_fault,"full-width last bank selector");
                @(negedge clk);selector_write=0;pc=15'h7fff;tick;
                ck(instruction==pattern(count,24576+8192*count-1),"last physical address");
                @(negedge clk);pc=0;selector_wdata=0;selector_write=1;tick;
                @(negedge clk);selector_write=0;
            end
        end
    endtask
    always @(posedge clk)begin
        if(!rst)begin
            if(cpu_blocked)held_cycles++;
            else begin
                run_cycles++;if(!lease_valid||phase!=RUNNING||load_active||!image_ready)$fatal(1,"unsafe release");
            end
        end
    end
    initial begin
        if(!$value$plusargs("fixture=%s",fixture))$fatal;
        $readmemh(fixture,digests);
        repeat(3)tick;@(negedge clk);rst=0;lease_valid=1;repeat(2)tick;
        ck(capability==(MAX_PAGES==8?32'h41544f32:32'h41544f31)&&phase==EMPTY&&cpu_blocked&&current_epoch==0&&next_sequence==0,"initial capability and hold");
        ck($bits(transport.req_address)==ADDR_WIDTH&&$bits(transport.load_addr)==ADDR_WIDTH&&
           $bits(transport.written_words)==ADDR_WIDTH&&$bits(transport.verified_words)==ADDR_WIDTH&&
           $bits(transport.req_pages)==PAGE_COUNT_WIDTH&&$bits(transport.load_pages)==PAGE_COUNT_WIDTH&&
           $bits(transport.published_pages)==PAGE_COUNT_WIDTH&&$bits(transport.req_word)==16&&
           $bits(transport.rsp_word)==16,"exact logical transport port widths");
        halt();
        issue(WRITE_WORD,0,0,0,0,16'hffff,0);take_reply(STALE,1,0,0,2);
        ck(next_sequence==0&&phase==EMPTY&&written_words==0,"stale request is side-effect-free");
        command(COMMIT,0,0,0,0,BAD_PHASE,0,0);ck(phase==FAILED&&!image_ready&&cpu_blocked,"early commit fails closed");
        halt();
        command(BEGIN_LOAD,0,0,0,0,BAD_ARGUMENT,0,0);ck(phase==FAILED&&cpu_blocked,"invalid page count");
        halt();begin_image(1);
        command(WRITE_WORD,0,1,16'h1234,0,BAD_ARGUMENT,0,0);ck(phase==FAILED&&!image_ready,"skipped address aborts");
        if(MAX_PAGES==8)begin
            halt();command(BEGIN_LOAD,9,0,0,0,BAD_ARGUMENT,0,0);
            ck(phase==FAILED&&cpu_blocked,"nine-page request rejected");
            halt();begin_image(8);
            command(WRITE_WORD,0,17'h10000,pattern(8,0),0,BAD_ARGUMENT,0,0);
            ck(phase==FAILED&&!image_ready&&cpu_blocked,"high address may not alias zero");
            halt();begin_image(8);
            for(integer j=0;j<65536;j++)command(WRITE_WORD,0,ADDR_WIDTH'(j),pattern(8,j),0,OK,0,0);
            ck(written_words==17'h10000&&phase==WRITING,"exact high write frontier");
            command(WRITE_WORD,0,0,pattern(8,65536),0,BAD_ARGUMENT,0,0);
            ck(phase==FAILED&&cpu_blocked&&!image_ready,"wrapped next write address rejected");
            halt();stage(8,0);
            command(COMMIT,0,0,0,0,BAD_PHASE,0,0);
            ck(phase==FAILED&&cpu_blocked&&!image_ready,"wide write-only commit rejected");
            halt();stage(8,0);
            for(integer j=0;j<65536;j++)command(CHECK_WORD,0,ADDR_WIDTH'(j),pattern(8,j),0,OK,pattern(8,j),0);
            ck(verified_words==17'h10000&&phase==VERIFYING,"exact high readback frontier");
            command(CHECK_WORD,0,0,pattern(8,65536),0,BAD_ARGUMENT,0,0);
            ck(phase==FAILED&&cpu_blocked&&!image_ready,"wrapped next check address rejected");
        end
        halt();begin_image(1);
        command(WRITE_WORD,0,0,pattern(1,0),0,OK,0,0);
        issue(WRITE_WORD,current_epoch,0,0,1,16'hffff,0);take_reply(STALE,current_epoch,0,0,0);
        ck(written_words==1&&next_sequence==2&&phase==WRITING,"duplicate seq rejected without store write");
        command(RUN,0,0,0,0,BAD_PHASE,0,0);ck(phase==FAILED&&cpu_blocked&&!image_ready,"early RUN aborts");
        for(integer count=1;count<=MAX_PAGES;count++)begin
            halt();stage(count,0);verify(count,0);commit_image(count);run_image(count);
            command(WRITE_WORD,0,0,16'hffff,0,BAD_PHASE,0,1);
            ck(phase==RUNNING&&!cpu_blocked&&image_ready&&verified_digest==digests[count],"live write cannot mutate running image");
            @(negedge clk);pc=0;tick;ck(instruction==pattern(count,0),"live image unchanged");
        end
        // Both passes agree on a bad final word: only hashing the actual
        // data against the externally pinned SHA catches this.
        halt();stage(MAX_PAGES==8?8:1,1);verify(MAX_PAGES==8?8:1,1);
        halt();stage(1,0);
        command(CHECK_WORD,0,0,16'hffff,0,STORE_ERROR,0,0);
        ck(phase==FAILED&&cpu_blocked&&!image_ready&&!load_active,"bad actual echo revokes");
        halt();stage(MAX_PAGES==8?8:1,0);
        for(integer j=0;j<(MAX_PAGES==8?65567:31);j++)
            command(CHECK_WORD,0,ADDR_WIDTH'(j),pattern(MAX_PAGES==8?8:1,j),0,OK,pattern(MAX_PAGES==8?8:1,j),0);
        issue(CHECK_WORD,current_epoch,next_sequence,0,ADDR_WIDTH'(MAX_PAGES==8?65567:31),pattern(MAX_PAGES==8?8:1,MAX_PAGES==8?65567:31),0);
        repeat(9)tick;ck(!rsp_valid&&cpu_blocked,"compression still busy");
        old_epoch=current_epoch;
        @(negedge clk);lease_valid=0;repeat(4)tick;
        ck(cpu_blocked&&!image_ready&&!load_active&&!rsp_valid&&!req_ready&&phase==FAILED&&current_epoch==old_epoch+1,"lease loss during hash invalidates pending response");
        @(negedge clk);lease_valid=1;repeat(70)tick;
        ck(!rsp_valid&&cpu_blocked,"no stale hash result");
        issue(HALT,old_epoch,0,0,0,0,0);take_reply(STALE,current_epoch,0,0,0);
        halt();stage(MAX_PAGES==8?8:1,0);verify(MAX_PAGES==8?8:1,0);commit_image(MAX_PAGES==8?8:1);
        issue(RUN,current_epoch,next_sequence,0,0,0,0);await_reply();
        old_epoch=current_epoch;@(negedge clk);lease_valid=0;rsp_ready=1;tick;
        ck(cpu_blocked&&!rsp_valid&&phase==FAILED&&current_epoch==old_epoch+1,"lease wins over simultaneous RUN ack");
        @(negedge clk);rsp_ready=0;lease_valid=1;repeat(3)tick;
        ck(!image_ready&&cpu_blocked,"lost committed image never runs");
        halt();begin_image(2);
        command(ABORT_LOAD,0,0,0,0,OK,0,1);
        ck(phase==EMPTY&&cpu_blocked&&!load_active&&!image_ready,"explicit cancellation");
        halt();begin_image(1);
        @(negedge clk);rst=1;tick;ck(cpu_blocked&&!image_ready&&!rsp_valid&&!req_ready&&current_epoch==0,"board reset revokes volatile epoch");
        @(negedge clk);rst=0;repeat(3)tick;
        ck(phase==EMPTY&&!image_ready&&cpu_blocked,"new boot held");
        $display("PASS typed overlay transport: %0d checks, %0d completed responses, %0d verified words, %0d held/%0d run cycles",checks,transactions,word_checks,held_cycles,run_cycles);$finish;
    end
endmodule
