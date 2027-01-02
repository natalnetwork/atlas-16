`timescale 1ns/1ps
module tb_atlas_atc1_host_cosim;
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

    // These are logical same-clock testbench observations, not HPS MMIO.
    // The fixed test lease is supplied by the harness independently of
    // the C client, exactly as the existing ATC1 fixture is scoped.
    wire [31:0] flags=(lease_valid?32'd1:0)|(classic_mode?32'd2:0)|
        (req_ready?32'd4:0)|(rsp_valid?32'd8:0)|(host_hold?32'd16:0)|
        (cpu_blocked?32'd32:0)|(image_ready?32'd64:0)|(load_active?32'd128:0)|
        (verify_pending?32'd256:0)|(loader_fault?32'd512:0)|(verified_pin_match?32'd1024:0);
    localparam logic [31:0] STDIN=32'h80000000,STDOUT=32'h80000001;
    reg [63:0] operation;
    reg [1023:0] fixture_path;
    reg [31:0] op,e,s,p,a,w,r_e,r_s,r_c,r_w;
    reg [255:0] digest_in;
    integer fault_kind=0;
    integer n,scanned,cycles=0,retirements=0,wraps=0,submits=0,acks=0,snapshots=0,heartbeats=0;
    task tick;@(posedge clk);#1;endtask
    task require(input logic ok,input string message);
        if(ok!==1'b1)$fatal(1,"%s phase=%d epoch=%d seq=%d",message,phase,current_epoch,next_sequence);
    endtask
    task reply;
        require(rsp_valid&&!req_ready,"pending reply");
        $fwrite(STDOUT,"R %08x %08x %08x %04x\n",rsp_epoch,rsp_sequence,{28'd0,rsp_code},rsp_word);
        $fflush(STDOUT);
    endtask
    always @(posedge clk)begin
        cycles++;
        if(mw&&ma<16'h4000)mem[ma[13:0]]<=mo;
        if(mw&&ma>=16'h4000&&ma<16'h6000)screen[ma[12:0]]<=mo;
        if(retire)begin
            retirements++;
            require(classic_mode&&!host_hold&&image_ready&&phase==5&&verified_pin_match,"retirement before exact proof");
            require(instruction===fixture[pc]&&!forwarded&&!accept&&!returned&&!context_valid&&selected_page==0&&!selector_fault&&!irq_fault&&selector==0,"original instruction and inert extensions");
            if(pc==15'h7fff)wraps++;
        end
    end
    initial begin
        if(!$value$plusargs("fixture=%s",fixture_path))$fatal;
        if(!$value$plusargs("fault=%d",fault_kind))fault_kind=0;
        $readmemh(fixture_path,fixture);
        for(integer i=0;i<16384;i++)mem[i]=0;
        for(integer i=0;i<8192;i++)screen[i]=0;
        repeat(3)tick;@(negedge clk);rst=0;lease_valid=0;tick;
        @(negedge clk);lease_valid=1;tick;tick;
        require(req_ready&&cpu_blocked&&capability==32'h41544331,"fresh Classic lease");
        forever begin
            scanned=$fscanf(STDIN,"%s",operation);
            if(scanned!=1)$fatal(1,"lost host stream");
            case(operation)
                "S":begin
                    snapshots++;
                    $fwrite(STDOUT,"S %08x %08x %08x %08x %08x %08x %08x %08x %016x %064x %064x\n",
                        capability,current_epoch,next_sequence,{28'd0,phase},{28'd0,published_pages},
                        {15'd0,written_words},{15'd0,verified_words},flags,64'h10,trusted_digest,verified_digest);
                    $fflush(STDOUT);
                end
                "T":begin
                    require($fscanf(STDIN,"%h %h %h %h %h %h %h",op,e,s,p,a,w,digest_in)==7,"typed host request parse");
                    require(op<=15&&p<=15&&a<=17'h1ffff&&w<=16'hffff,"no truncated host fields");
                    @(negedge clk);require(req_ready&&!rsp_valid,"request ready");
                    req_opcode=op[3:0];req_epoch=e;req_sequence=s;req_pages=p[3:0];
                    req_address=a[16:0];req_word=w[15:0];req_digest=digest_in;req_valid=1;tick;
                    @(negedge clk);req_valid=0;n=0;
                    while(!rsp_valid&&n<256)begin tick;n++;end
                    require(rsp_valid,"bounded actual response");submits++;reply();
                    if(fault_kind==3&&op==6)begin
                        @(negedge clk);lease_valid=0;tick;
                        require(host_hold&&cpu_blocked&&!rsp_valid&&!image_ready,"pending RUN lease loss");
                    end
                end
                "R":reply();
                "A":begin
                    require($fscanf(STDIN,"%h %h %h %h",r_e,r_s,r_c,r_w)==4,"typed ACK parse");
                    require(rsp_valid&&r_e==rsp_epoch&&r_s==rsp_sequence&&r_c==rsp_code&&r_w==rsp_word,"exact ACK");
                    @(negedge clk);rsp_ready=1;tick;@(negedge clk);rsp_ready=0;
                    require(!rsp_valid,"consumed exactly once");acks++;
                    if(acks==33&&(fault_kind==1||fault_kind==2))begin
                        if(fault_kind==1)classic_mode=0;else trusted_digest=TEST_PIN^256'd1;
                        tick;
                        require(host_hold&&cpu_blocked&&!req_ready&&!image_ready,"mid-load scope/pin loss");
                    end
                    $fwrite(STDOUT,"A 0\n");$fflush(STDOUT);
                end
                "P":begin heartbeats++;$fwrite(STDOUT,"P 0\n");$fflush(STDOUT);end
                "X":begin
                    @(negedge clk);lease_valid=0;tick;
                    require(host_hold&&cpu_blocked&&!image_ready&&!req_ready,"revoked test lease");
                    $fwrite(STDOUT,"X %0d %0d %0d\n",submits,acks,retirements);$fflush(STDOUT);$finish;
                end
                "Q":begin
                    require(phase==5&&!host_hold&&!cpu_blocked&&image_ready,"RUN complete");
                    n=0;while(wraps==0&&n<100)begin tick;n++;end
                    require(wraps==1&&mem[16]==12345&&screen[0]==16'h0041&&pc==0&&retirements>=10,"real Classic program result");
                    $fwrite(STDOUT,"Q %0d %0d %0d %0d %0d\n",submits,acks,snapshots,cycles,retirements);
                    $fflush(STDOUT);$finish;
                end
                default:$fatal(1,"unknown protocol command");
            endcase
        end
    end
    initial begin #30000000;$fatal(1,"simulation timeout");end
endmodule
