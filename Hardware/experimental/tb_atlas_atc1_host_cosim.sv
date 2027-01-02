`timescale 1ns/1ps
module tb_atlas_atc1_host_cosim #(parameter integer SHARED=0);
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
    logic native_lease=0;
    wire native_req_ready,native_rsp_valid,native_verified_pin_match;
    wire [31:0] native_capability;
    wire board_proof;
    wire selector_fault,irq_fault;
    integer cycles=0;
    generate if(SHARED==2)begin:board_candidate
        wire [31:0] native_data;wire native_wait,native_active,classic_active,native_hold,native_trusted,
            management_access,owner_enabled,owner_recovered,document_policy;
        wire [63:0] owner_boot,owner_lease;wire [15:0] owner_id;
        atlas_mode_bound_board_services #(.NATIVE_SHA(256'h1),.DOCUMENT_PROFILE(1)) board(
            .clk(clk),.reset(rst),.board_ready(1'b1),.classic_mode(classic_mode),.native_lease(native_lease),.classic_lease(lease_valid),
            .classic_trusted_digest(trusted_digest),.overlay_address((!classic_mode||cycles[0])?6'd5:6'd16),
            .overlay_read(!classic_mode||cycles[0]),.overlay_write(classic_mode&&!cycles[0]),.overlay_byteenable(4'hf),.overlay_writedata(32'd1),
            .overlay_readdata(native_data),.overlay_waitrequest(native_wait),
            .classic_req_valid(req_valid),.classic_req_ready(req_ready),.classic_req_opcode(req_opcode),.classic_req_epoch(req_epoch),.classic_req_sequence(req_sequence),
            .classic_req_pages(req_pages),.classic_req_address(req_address),.classic_req_word(req_word),.classic_req_digest(req_digest),
            .classic_rsp_valid(rsp_valid),.classic_rsp_ready(rsp_ready),.classic_rsp_epoch(rsp_epoch),.classic_rsp_sequence(rsp_sequence),.classic_rsp_code(rsp_code),.classic_rsp_word(rsp_word),
            .classic_capability(capability),.classic_current_epoch(current_epoch),.classic_next_sequence(next_sequence),.classic_phase(phase),.classic_verified_digest(verified_digest),.classic_verified_pin_match(verified_pin_match),
            .native_session_active(native_active),.classic_session_active(classic_active),
            .trusted_manager_request(1'b1),.trusted_owner_request(1'b1),.trusted_owner_recovered(1'b1),
            .trusted_owner_boot(64'd1),.trusted_owner_lease(64'd1),.trusted_owner_id(16'd1),
            .afsb_quiescent(1'b1),.afge_quiescent(1'b1),.adw_h_quiescent(1'b1),.adw_c_quiescent_host(1'b1),.document_quiescent(1'b1),.document_code_fault(1'b0),
            .native_core_hold(native_hold),.native_rom_trusted(native_trusted),.classic_core_hold(host_hold),.classic_rom_trusted(board_proof),
            .management_access(management_access),.owner_enabled(owner_enabled),.owner_recovered(owner_recovered),
            .document_code_policy(document_policy),.owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id),
            .load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
            .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
            .selector_fault(selector_fault),.irq_fault(irq_fault),.overlay_trap(1'b0),.written_words(written_words),.verified_words(verified_words),
            .verified_read_data(verified_read_data),.published_pages(published_pages),.native_phase(),.native_verified_digest());
        assign native_req_ready=native_active;assign native_rsp_valid=0;assign native_verified_pin_match=native_trusted;assign native_capability=32'h41544f32;
        always @(negedge clk) if(!rst&&classic_mode) begin
            if((native_data==0&&!native_wait&&!native_active&&!native_trusted&&native_hold&&!management_access&&!owner_enabled&&!owner_recovered&&!document_policy&&owner_boot==0&&owner_lease==0&&owner_id==0)!==1'b1)
                $fatal(1,"Native board services leaked during Classic");
        end
        // Mid-Classic mode loss may expose the static native register
        // aperture again, but never the old shared-store write count.
        always @(negedge clk) begin
            #1;if(!rst&&!classic_mode&&!native_active&&native_data!==0)
                $fatal(1,"stale Classic store counter visible in Native");
        end
    end else if(SHARED==1) begin:combined
        assign board_proof=verified_pin_match;
        atlas_mode_bound_overlay_transport #(.NATIVE_SHA(256'h1)) transport(
            .clk(clk),.rst(rst),.classic_mode(classic_mode),.native_lease(native_lease),.classic_lease(lease_valid),.classic_trusted_digest(trusted_digest),
            .native_req_valid(1'b1),.native_req_ready(native_req_ready),.native_req_opcode(4'd1),.native_req_epoch(32'd0),.native_req_sequence(32'd0),
            .native_req_pages(4'd0),.native_req_address(17'd0),.native_req_word(16'd0),.native_req_digest(256'd0),
            .native_rsp_valid(native_rsp_valid),.native_rsp_ready(1'b1),.native_rsp_epoch(),.native_rsp_sequence(),.native_rsp_code(),.native_rsp_word(),
            .native_capability(native_capability),.native_current_epoch(),.native_next_sequence(),.native_phase(),.native_verified_digest(),.native_verified_pin_match(native_verified_pin_match),
            .classic_req_valid(req_valid),.classic_req_ready(req_ready),.classic_req_opcode(req_opcode),.classic_req_epoch(req_epoch),.classic_req_sequence(req_sequence),
            .classic_req_pages(req_pages),.classic_req_address(req_address),.classic_req_word(req_word),.classic_req_digest(req_digest),
            .classic_rsp_valid(rsp_valid),.classic_rsp_ready(rsp_ready),.classic_rsp_epoch(rsp_epoch),.classic_rsp_sequence(rsp_sequence),.classic_rsp_code(rsp_code),.classic_rsp_word(rsp_word),
            .classic_capability(capability),.classic_current_epoch(current_epoch),.classic_next_sequence(next_sequence),.classic_phase(phase),.classic_verified_digest(verified_digest),.classic_verified_pin_match(verified_pin_match),
            .host_hold(host_hold),.load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
            .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
            .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),.published_pages(published_pages));
        always @(negedge clk) if(!rst)begin
            if((!native_req_ready&&!native_rsp_valid&&!native_verified_pin_match&&native_capability==32'h41544f32)!==1'b1)
                $fatal(1,"inactive Native endpoint leaked");
        end
    end else begin:separate
        assign board_proof=verified_pin_match;
        atlas_classic_transport transport(.*);
        assign native_req_ready=0;assign native_rsp_valid=0;assign native_verified_pin_match=0;assign native_capability=32'h41544f32;
    end endgenerate
    wire [14:0] pc;
    wire [15:0] instruction,ma,mo,selector;
    wire mw,valid,retire,accept,returned,context_valid,forwarded;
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
    integer n,scanned,retirements=0,wraps=0,submits=0,acks=0,snapshots=0,heartbeats=0;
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
            require(classic_mode&&!host_hold&&image_ready&&phase==5&&verified_pin_match&&board_proof,"retirement before exact proof");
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
                    if(acks==33&&(fault_kind==1||fault_kind==2||fault_kind==4))begin
                        if(fault_kind==1)classic_mode=0;else if(fault_kind==2)trusted_digest=TEST_PIN^256'd1;else native_lease=1;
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
