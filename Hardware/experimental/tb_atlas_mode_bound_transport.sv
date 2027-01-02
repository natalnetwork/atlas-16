`timescale 1ns/1ps
module tb_atlas_mode_bound_transport;
    logic clk=0;always #10 clk=~clk;
    logic rst=1,classic_mode=0,native_lease=1,classic_lease=0;
    localparam logic [255:0] NATIVE_PIN=256'hceea12ac28008d5f76e9d0eca2e82b25020157955ad1663c99d50285c70fa931;
    localparam logic [255:0] CLASSIC_PIN=256'h2108df296e8a8d3b35fe91f951d5eec08c21a1fe1fca197cc5a9f53a31105931;
    logic [255:0] classic_trusted_digest=CLASSIC_PIN;
    logic native_req_valid=0,native_rsp_ready=0,classic_req_valid=1,classic_rsp_ready=1;
    logic [3:0] native_req_opcode=0,classic_req_opcode=1;
    logic [31:0] native_req_epoch=0,native_req_sequence=0,classic_req_epoch=0,classic_req_sequence=0;
    logic [3:0] native_req_pages=0,classic_req_pages=0;
    logic [16:0] native_req_address=0,classic_req_address=0;
    logic [15:0] native_req_word=0,classic_req_word=0;
    logic [255:0] native_req_digest=0,classic_req_digest=0;
    wire native_req_ready,native_rsp_valid,classic_req_ready,classic_rsp_valid,native_verified_pin_match,classic_verified_pin_match;
    wire [31:0] native_rsp_epoch,native_rsp_sequence,classic_rsp_epoch,classic_rsp_sequence,
        native_capability,native_current_epoch,native_next_sequence,classic_capability,classic_current_epoch,classic_next_sequence;
    wire [3:0] native_rsp_code,classic_rsp_code,native_phase,classic_phase;
    wire [15:0] native_rsp_word,classic_rsp_word;
    wire [255:0] native_verified_digest,classic_verified_digest;
    wire native_session_active,classic_session_active;
    wire host_hold,image_ready,cpu_blocked,load_active,verify_pending,loader_fault;
    wire [4:0] load_cmd;
    wire [3:0] load_pages,published_pages;
    wire [16:0] load_addr,written_words,verified_words;
    wire [15:0] load_data,verified_read_data;
    logic [14:0] pc=0;
    logic selector_write=0;logic [15:0] selector_wdata=0;
    wire [15:0] instruction;wire [2:0] selected_page;wire selector_fault;
    atlas_mode_bound_overlay_transport #(.NATIVE_SHA(NATIVE_PIN)) transport(.*);
    atlas_instruction_overlay #(.MAX_PAGES(8),.ALLOW_CLASSIC_FLAT(1)) store(
      .clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(!classic_mode),
      .host_hold(host_hold),.load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
      .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
      .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),.published_pages(published_pages),
      .pc(pc),.instruction(instruction),.selector_write(selector_write),.selector_wdata(selector_wdata),.selected_page(selected_page),
      .selector_fault(selector_fault),.selector_rdata(),.irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'b0),.irq_forward(),.irq_fault());
    localparam HALT=4'd1,BEGIN=4'd2,WRITE_WORD=4'd3,CHECK_WORD=4'd4,COMMIT=4'd5,RUN=4'd6;
    localparam OK=4'd0,BAD_ARGUMENT=4'd2;
    integer checks=0,commands=0;
    task tick;@(posedge clk);#1;endtask
    task ck(input logic yes,input string msg);if(yes!==1'b1)$fatal(1,"%s native=%d classic=%d counts=%d/%d",msg,native_phase,classic_phase,written_words,verified_words);else checks++;endtask
    function automatic logic [15:0] pattern(input integer i);
      pattern=16'((i*73)^(8*32'h1245)^(i>>3));
    endfunction
    task inactive_classic;
      ck(!classic_req_ready&&!classic_rsp_valid&&!classic_verified_pin_match&&classic_current_epoch==0&&classic_next_sequence==0&&classic_verified_digest==0,"inactive Classic output fenced");
    endtask
    task inactive_native;
      ck(!native_req_ready&&!native_rsp_valid&&!native_verified_pin_match&&native_current_epoch==0&&native_next_sequence==0&&native_verified_digest==0,"inactive Native output fenced");
    endtask
    task native_cmd(input logic[3:0] op,pages,input logic[16:0] addr,input logic[15:0] w,
                    input logic[255:0] digest,input logic[3:0] code,input logic[15:0] reply);
       logic[31:0] e,s;integer n;
       begin
        @(negedge clk);ck(native_req_ready&&!native_rsp_valid,"native request ready");inactive_classic();
        e=native_current_epoch;s=native_next_sequence;
        native_req_opcode=op;native_req_epoch=e;native_req_sequence=s;native_req_pages=pages;
        native_req_address=addr;native_req_word=w;native_req_digest=digest;native_req_valid=1;
        tick;@(negedge clk);native_req_valid=0;n=0;
        while(!native_rsp_valid&&n<256)begin tick;n++;end
        ck(native_rsp_valid&&native_rsp_code==code&&native_rsp_sequence==s&&
          native_rsp_epoch==((op==HALT&&code==OK)?e+1:e)&&native_rsp_word==reply,"native exact reply");
        if(op==RUN)ck(host_hold&&cpu_blocked,"native pending RUN holds");
        inactive_classic();@(negedge clk);native_rsp_ready=1;tick;@(negedge clk);native_rsp_ready=0;
        ck(!native_rsp_valid,"native consumed");commands++;
       end
    endtask
    task classic_cmd(input logic[3:0] op,pages,input logic[16:0] addr,input logic[15:0] w,
                    input logic[255:0] digest,input logic[3:0] code);
       logic[31:0] e,s;integer n;
       begin
        @(negedge clk);ck(classic_req_ready&&!classic_rsp_valid,"classic request ready");inactive_native();
        e=classic_current_epoch;s=classic_next_sequence;
        classic_req_opcode=op;classic_req_epoch=e;classic_req_sequence=s;classic_req_pages=pages;
        classic_req_address=addr;classic_req_word=w;classic_req_digest=digest;classic_req_valid=1;
        tick;@(negedge clk);classic_req_valid=0;n=0;
        while(!classic_rsp_valid&&n<256)begin tick;n++;end
        ck(classic_rsp_valid&&classic_rsp_code==code&&classic_rsp_sequence==s&&
          classic_rsp_epoch==((op==HALT&&code==OK)?e+1:e)&&classic_rsp_word==0,"classic exact reply");
        inactive_native();@(negedge clk);classic_rsp_ready=1;tick;@(negedge clk);classic_rsp_ready=0;
        ck(!classic_rsp_valid,"classic consumed");commands++;
       end
    endtask
    initial begin
      repeat(3)tick;@(negedge clk);rst=0;repeat(3)tick;
      ck(host_hold&&!native_req_ready&&!classic_req_ready,"cold high cannot bind");
      @(negedge clk);native_lease=0;classic_lease=0;tick;
      @(negedge clk);native_lease=1;classic_lease=1;tick;tick;
      ck(!native_req_ready&&!classic_req_ready&&host_hold,"simultaneous leases refused");
      @(negedge clk);classic_lease=0;repeat(3)tick;
      ck(!native_req_ready&&host_hold,"removing conflict cannot reuse stale lease");
      @(negedge clk);native_lease=0;tick;@(negedge clk);native_lease=1;tick;tick;
      ck(native_req_ready&&native_capability==32'h41544f32&&classic_capability==32'h41544331,"native fresh lease");
      native_cmd(HALT,0,0,0,0,OK,0);
      native_cmd(BEGIN,1,0,0,NATIVE_PIN,BAD_ARGUMENT,0);
      native_cmd(HALT,0,0,0,0,OK,0);
      native_cmd(BEGIN,8,0,0,CLASSIC_PIN,BAD_ARGUMENT,0);
      native_cmd(HALT,0,0,0,0,OK,0);
      native_cmd(BEGIN,8,0,0,NATIVE_PIN,OK,0);
      for(integer i=0;i<90112;i++)begin native_cmd(WRITE_WORD,0,17'(i),pattern(i),0,OK,0);ck(written_words==17'(i+1)&&cpu_blocked&&!image_ready,"native eight-page write held");end
      for(integer i=0;i<90112;i++)begin native_cmd(CHECK_WORD,0,17'(i),pattern(i),0,OK,pattern(i));ck(verified_words==17'(i+1)&&cpu_blocked&&!image_ready,"native exact readback held");end
      ck(native_phase==3&&native_verified_digest==NATIVE_PIN&&native_verified_pin_match,"native readback proof");
      native_cmd(COMMIT,0,0,0,0,OK,0);ck(image_ready&&published_pages==8&&cpu_blocked,"native eight pages committed held");
      native_cmd(RUN,0,0,0,0,OK,0);ck(native_phase==5&&!host_hold&&!cpu_blocked,"native acknowledged run");
      @(negedge clk);pc=15'd0;tick;ck(instruction==pattern(0),"native common word");
      for(integer i=0;i<8;i++)begin
       @(negedge clk);pc=15'd0;selector_write=1;selector_wdata=16'(i);tick;@(negedge clk);selector_write=0;pc=15'd24576;tick;tick;
       ck(selected_page==3'(i)&&instruction==pattern(24576+8192*i),"native bank select");
      end
      @(negedge clk);classic_mode=1;#1;ck(host_hold&&!native_req_ready&&!classic_req_ready&&!native_verified_pin_match,"mode change blocks live Native");tick;
      ck(!image_ready&&!load_active&&cpu_blocked,"mode change revokes native image");
      @(negedge clk);classic_mode=0;repeat(3)tick;ck(!native_req_ready&&host_hold,"mode return cannot revive old Native lease");
      @(negedge clk);native_lease=0;classic_req_valid=0;classic_rsp_ready=0;tick;
      @(negedge clk);classic_mode=1;classic_lease=1;native_req_valid=1;native_rsp_ready=1;tick;tick;
      ck(classic_req_ready&&cpu_blocked,"fresh distinct Classic");inactive_native();
      classic_cmd(HALT,0,0,0,0,OK);
      classic_cmd(BEGIN,1,0,0,NATIVE_PIN,BAD_ARGUMENT);
      classic_cmd(HALT,0,0,0,0,OK);
      classic_cmd(BEGIN,1,0,0,CLASSIC_PIN,OK);
      classic_cmd(WRITE_WORD,0,0,16'h8000,0,BAD_ARGUMENT);
      classic_cmd(HALT,0,0,0,0,OK);
      classic_cmd(BEGIN,1,0,0,CLASSIC_PIN,OK);
      classic_cmd(WRITE_WORD,0,0,16'h1234,0,OK);
      @(negedge clk);native_lease=1;#1;ck(host_hold&&!native_req_ready&&!classic_req_ready,"conflicting lease blocks Classic");tick;
      ck(!load_active&&!image_ready&&cpu_blocked,"conflict invalidates Classic attempt");
      @(negedge clk);native_lease=0;repeat(3)tick;ck(!classic_req_ready,"stale Classic not reactivated");
      $display("PASS shared ATC mode-bound transport %0d checks, %0d commands, one engine",checks,commands);$finish;
    end
    initial begin #80000000;$fatal(1,"timeout");end
endmodule
