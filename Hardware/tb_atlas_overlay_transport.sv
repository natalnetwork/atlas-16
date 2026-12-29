`timescale 1ns/1ps
// Same-clock typed transport on real instruction storage. No HPS mapping.
module tb_atlas_overlay_transport;
    logic clk=0;always #10 clk=~clk;
    logic rst=1,lease_valid=0,req_valid=0,rsp_ready=0;
    wire req_ready,rsp_valid;
    logic [3:0] req_opcode=0;
    logic [31:0] req_epoch=0,req_sequence=0;
    logic [2:0] req_pages=0;
    logic [15:0] req_address=0,req_word=0;
    logic [255:0] req_digest=0;
    wire [31:0] capability,current_epoch,next_sequence,rsp_epoch,rsp_sequence;
    wire [3:0] phase,rsp_code;
    wire [15:0] rsp_word;
    wire [255:0] verified_digest;
    wire host_hold;
    wire [4:0] load_cmd;
    wire [2:0] load_pages;
    wire [15:0] load_addr,load_data;
    wire image_ready,cpu_blocked,load_active,verify_pending,loader_fault;
    wire [15:0] written_words,verified_words,verified_read_data;
    wire [2:0] published_pages;
    atlas_overlay_transport transport(.*);
    logic [14:0] pc=0;
    wire [15:0] instruction;
    atlas_instruction_overlay store(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),
        .host_hold(host_hold),.load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
        .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
        .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),
        .published_pages(published_pages),.pc(pc),.instruction(instruction),.selector_write(1'b0),.selector_wdata(16'b0),
        .irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'b0));
    localparam logic [3:0] HALT=1,BEGIN_LOAD=2,WRITE_WORD=3,CHECK_WORD=4,COMMIT=5,RUN=6,ABORT_LOAD=7;
    localparam logic [3:0] OK=0,STALE=1,BAD_ARGUMENT=2,BAD_PHASE=3,STORE_ERROR=4,HASH_ERROR=5;
    localparam logic [3:0] EMPTY=0,WRITING=1,VERIFYING=2,HASHED=3,COMMITTED=4,RUNNING=5,FAILED=6;
    logic [255:0] digests[1:4];
    integer checks=0,transactions=0,held_cycles=0,run_cycles=0,word_checks=0,lost,old_epoch;
    string fixture;
    function automatic logic [15:0] pattern(input integer page_count,input integer i);
        pattern=16'((i*73)^(page_count*32'h1245)^(i>>3));
    endfunction
    task tick;@(posedge clk);#1;endtask
    task ck(input logic yes,input string msg);
        if(yes!==1'b1)$fatal(1,"%s phase=%d epoch=%d seq=%d written=%d verified=%d code=%d",msg,phase,current_epoch,next_sequence,written_words,verified_words,rsp_code);else checks++;
    endtask
    task issue(input logic[3:0] op,input logic[31:0] epoch,seq,input logic[2:0] pages,
        input logic[15:0] address,word_value,input logic[255:0] digest);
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
    task command(input logic[3:0] op,input logic[2:0] pages,input logic[15:0] address,word_value,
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
        begin command(BEGIN_LOAD,3'(count),0,0,digests[count],OK,0,0);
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
                command(WRITE_WORD,0,16'(j),value,0,OK,0,j==32?2:0);
                ck(written_words==j+1&&cpu_blocked&&!image_ready,"exact ordered writes, held");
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
                    command(CHECK_WORD,0,16'(j),value,0,HASH_ERROR,0,3);
                    ck(phase==FAILED&&cpu_blocked&&!image_ready&&!load_active,"SHA catches consistent corruption of both passes");
                end else begin
                    command(CHECK_WORD,0,16'(j),value,0,OK,value,j==31?4:0);
                    ck(verified_words==j+1&&cpu_blocked&&!image_ready,"actual readback word, held");word_checks++;
                end
            end
            if(!corrupt)ck(phase==HASHED&&verified_digest==digests[count],"exact independent SHA after complete readback");
        end
    endtask
    task commit_image(input integer count);
        begin command(COMMIT,0,0,0,0,OK,0,3);ck(phase==COMMITTED&&cpu_blocked&&host_hold&&image_ready&&published_pages==count,"commit still held");end
    endtask
    task run_image(input integer count);
        logic [31:0] e,s;
        begin
            e=current_epoch;s=next_sequence;issue(RUN,e,s,0,0,0,0);await_reply();
            ck(cpu_blocked&&host_hold&&phase==COMMITTED,"RUN response not acknowledged, still held");
            take_reply(OK,e,s,0,4);ck(phase==RUNNING&&!host_hold&&!cpu_blocked&&image_ready,"only acknowledged run releases");
            @(negedge clk);pc=0;tick;ck(instruction==pattern(count,0),"real ROM at PC0");
            @(negedge clk);pc=15'h7fff;tick;ck(instruction==pattern(count,32767),"real ROM at base-window boundary");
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
        ck(capability==32'h41544f31&&phase==EMPTY&&cpu_blocked&&current_epoch==0&&next_sequence==0,"initial capability and hold");
        halt();
        issue(WRITE_WORD,0,0,0,0,16'hffff,0);take_reply(STALE,1,0,0,2);
        ck(next_sequence==0&&phase==EMPTY&&written_words==0,"stale request is side-effect-free");
        command(COMMIT,0,0,0,0,BAD_PHASE,0,0);ck(phase==FAILED&&!image_ready&&cpu_blocked,"early commit fails closed");
        halt();
        command(BEGIN_LOAD,0,0,0,0,BAD_ARGUMENT,0,0);ck(phase==FAILED&&cpu_blocked,"invalid page count");
        halt();begin_image(1);
        command(WRITE_WORD,0,1,16'h1234,0,BAD_ARGUMENT,0,0);ck(phase==FAILED&&!image_ready,"skipped address aborts");
        halt();begin_image(1);
        command(WRITE_WORD,0,0,pattern(1,0),0,OK,0,0);
        issue(WRITE_WORD,current_epoch,0,0,1,16'hffff,0);take_reply(STALE,current_epoch,0,0,0);
        ck(written_words==1&&next_sequence==2&&phase==WRITING,"duplicate seq rejected without store write");
        command(RUN,0,0,0,0,BAD_PHASE,0,0);ck(phase==FAILED&&cpu_blocked&&!image_ready,"early RUN aborts");
        for(integer count=1;count<=4;count++)begin
            halt();stage(count,0);verify(count,0);commit_image(count);run_image(count);
            command(WRITE_WORD,0,0,16'hffff,0,BAD_PHASE,0,1);
            ck(phase==RUNNING&&!cpu_blocked&&image_ready&&verified_digest==digests[count],"live write cannot mutate running image");
            @(negedge clk);pc=0;tick;ck(instruction==pattern(count,0),"live image unchanged");
        end
        // Both passes agree on a bad final word: only hashing the actual
        // data against the externally pinned SHA catches this.
        halt();stage(1,1);verify(1,1);
        halt();stage(1,0);
        command(CHECK_WORD,0,0,16'hffff,0,STORE_ERROR,0,0);
        ck(phase==FAILED&&cpu_blocked&&!image_ready&&!load_active,"bad actual echo revokes");
        halt();stage(1,0);
        for(integer j=0;j<31;j++)command(CHECK_WORD,0,16'(j),pattern(1,j),0,OK,pattern(1,j),0);
        issue(CHECK_WORD,current_epoch,next_sequence,0,31,pattern(1,31),0);
        repeat(9)tick;ck(!rsp_valid&&cpu_blocked,"compression still busy");
        old_epoch=current_epoch;
        @(negedge clk);lease_valid=0;repeat(4)tick;
        ck(cpu_blocked&&!image_ready&&!load_active&&!rsp_valid&&!req_ready&&phase==FAILED&&current_epoch==old_epoch+1,"lease loss during hash invalidates pending response");
        @(negedge clk);lease_valid=1;repeat(70)tick;
        ck(!rsp_valid&&cpu_blocked,"no stale hash result");
        issue(HALT,old_epoch,0,0,0,0,0);take_reply(STALE,current_epoch,0,0,0);
        halt();stage(1,0);verify(1,0);commit_image(1);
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
