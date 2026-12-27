`timescale 1ns/1ps
module tb_vga_burst_prefetch #(parameter QUANTUM=32, WIDE=0, ALIGN=0);
    reg clk=0,pix=0,rst=1;
    always #5 clk=~clk;
    always #13 pix=~pix;
    reg frame_valid=0,overrun=0,progress_valid=0,bus_fault=0;
    reg [43:0] descriptor=0;
    reg [15:0] progress_frame=0;
    reg [8:0] progress_floor=0;
    wire frame_ready,busy,frame_error,fault;
    wire [1:0] start,start_ready,put,put_ready,real_put_ready,abort_fill,fill_error,available;
    wire [51:0] bases;
    wire [31:0] frames,data;
    localparam ROW_BITS=8+WIDE;
    localparam COLOR_WORDS=WIDE?360:256, COLOR_ROWS=WIDE?480:256;
    wire [2*ROW_BITS-1:0] lines;
    wire [1:0] color;
    wire mq,mr,rv,rr,rlast,re;
    wire [25:0] ma;
    wire [5:0] mlen;
    wire [15:0] rd;
    reg allow_req=1,allow_rsp=1,allow_put=1;
    reg inject_error=0;
    reg [1:0] malform=0;
    reg [25:0] error_addr=0;
    atlas_vga_burst_prefetch #(.BURST_WORDS(QUANTUM),.WIDE_720(WIDE),.NATIVE_LINE_ALIGN(ALIGN)) dut(.clk(clk),.rst(rst),
        .frame_valid(frame_valid),.frame_ready(frame_ready),.frame_descriptor(descriptor),.frame_overrun(overrun),
        .progress_valid(progress_valid),.progress_frame(progress_frame),.progress_floor(progress_floor),
        .bus_protocol_fault(bus_fault),.busy(busy),.frame_error(frame_error),.fault(fault),
        .slot_start(start),.slot_start_ready(start_ready),.slot_base(bases),.slot_frame(frames),
        .slot_y(lines),.slot_color(color),.slot_fill_error(fill_error),.slot_put_valid(put),
        .slot_put_ready(put_ready),.slot_put_data(data),.slot_abort(abort_fill),
        .mem_req_valid(mq),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_len(mlen),
        .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_data(rd),.mem_rsp_error(re),.mem_rsp_last(rlast));
    // Pattern backend: one command, one response beat at a time. Not SDRAM.
    reg pending=0;
    reg [25:0] addr=0;
    reg [5:0] left=0;
    integer commands=0,beats=0,puts=0,aborts=0,starts=0,checks=0;
    reg verify_commands=0,verify_mode=0;
    reg [25:0] next_expected=0;
    integer line_offset=0;
    integer expected_len;
    function automatic [15:0] data_for(input [25:0] a);
        data_for=a[15:0]^{6'b101011,a[25:16]};
    endfunction
    assign mr=allow_req&&!pending&&!rst;
    assign rv=allow_rsp&&pending&&!rst;
    assign rd=data_for(addr);
    assign re=inject_error&&addr==error_addr;
    assign rlast=malform==1?1'b1:malform==2?1'b0:(left==1 || re);
    assign put_ready=allow_put?real_put_ready:2'b00;
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1) $fatal(1,"%s check %0d cmd=%0d puts=%0d",msg,checks,commands,puts); end
    endtask
    always @(posedge clk) begin
        if(rst) begin pending<=0; left<=0; end
        else begin
            if(mq&&mr) begin
                ck(mlen>=1 && mlen<=QUANTUM,"bounded command count");
                ck({1'b0,ma}+{21'b0,mlen}-1<=27'h3ffffff,"command address range");
                if(verify_commands) begin
                    expected_len=(verify_mode?COLOR_WORDS:32)-line_offset;
                    if(expected_len>QUANTUM) expected_len=QUANTUM;
                    if(ALIGN && line_offset==0 && expected_len>32-(next_expected%16))
                        expected_len=32-(next_expected%16);
                    ck(ma===next_expected && mlen==expected_len,"exact command start/tail length");
                    next_expected<=next_expected+{20'b0,mlen};
                    line_offset<=(line_offset+expected_len)==(verify_mode?COLOR_WORDS:32)?0:line_offset+expected_len;
                end
                pending<=1; addr<=ma; left<=mlen; commands<=commands+1;
            end
            if(rv&&rr) begin
                beats<=beats+1;
                if(rlast) begin pending<=0; left<=0; end
                else begin addr<=addr+1'b1; left<=left-1'b1; end
            end
            if(|(start&start_ready)) starts<=starts+1;
            if(|(put&put_ready)) puts<=puts+1;
            if(|abort_fill) aborts<=aborts+1;
            ck(put!=2'b11&&start!=2'b11,"single owned fill");
        end
    end
    reg [1:0] rd_en=0,release_slot=0;
    reg [ROW_BITS-1:0] index=0;
    wire [1:0] read_valid,pixel_color;
    wire [51:0] pixel_base,read_tag;
    wire [31:0] pixel_frame,read_frame,read_data;
    wire [2*ROW_BITS-1:0] pixel_y;
    genvar g;
    generate for(g=0;g<2;g=g+1) begin: slots
        atlas_vga_line_slot #(.WIDE_720(WIDE)) slot(.sys_clk(clk),.sys_rst(rst),.start(start[g]),.start_ready(start_ready[g]),
            .line_base(bases[26*g+:26]),.line_frame(frames[16*g+:16]),.line_y(lines[ROW_BITS*g+:ROW_BITS]),.line_color(color[g]),
            .fill_error(fill_error[g]),.put_valid(put[g]&&allow_put),.put_ready(real_put_ready[g]),.put_data(data[16*g+:16]),
            .abort_fill(abort_fill[g]),.pixel_clk(pix),.pixel_rst(rst),.available(available[g]),
            .pixel_base(pixel_base[26*g+:26]),.pixel_frame(pixel_frame[16*g+:16]),.pixel_line(pixel_y[ROW_BITS*g+:ROW_BITS]),
            .pixel_color(pixel_color[g]),.read_enable(rd_en[g]),.read_index(index),.read_valid(read_valid[g]),
            .read_tag(read_tag[26*g+:26]),.read_frame(read_frame[16*g+:16]),.read_data(read_data[16*g+:16]),
            .release_slot(release_slot[g]));
    end endgenerate
    task st; begin @(posedge clk); #1; end endtask
    task pt; begin @(posedge pix); #1; end endtask
    task new_frame(input [15:0] id,input logic c,input [25:0] b,input logic invalid);
        begin @(negedge clk); ck(frame_ready,"accept newest descriptor while busy");
            descriptor={id,c,b,invalid}; frame_valid=1; st; @(negedge clk); frame_valid=0;
        end
    endtask
    task reset_all;
        begin @(negedge clk); rst=1; frame_valid=0; overrun=0; bus_fault=0; progress_valid=0;
            allow_req=1; allow_rsp=1; allow_put=1; inject_error=0; malform=0;
            rd_en=0; release_slot=0; repeat(4) pt;
            @(negedge clk); rst=0; repeat(4) st;
            ck(!busy&&!fault&&!frame_error&&!available&&!pending,"shared reset clean");
        end
    endtask
    task release_line(input integer slot);
        begin @(negedge pix); release_slot[slot]=1; pt; @(negedge pix); release_slot[slot]=0; end
    endtask
    task verify_line(input [15:0] id,input logic c,input [25:0] b,input [ROW_BITS-1:0] y);
        integer k,owner,n;
        begin wait((available[0] && pixel_frame[15:0]==id && pixel_y[ROW_BITS-1:0]==y) ||
                   (available[1] && pixel_frame[31:16]==id && pixel_y[2*ROW_BITS-1:ROW_BITS]==y)); #1;
            owner=available[0]&&pixel_frame[15:0]==id&&pixel_y[ROW_BITS-1:0]==y?0:1;
            ck(pixel_base[26*owner+:26]===b&&pixel_color[owner]===c,"line descriptor exact");
            n=c?COLOR_WORDS:32;
            for(k=0;k<n;k=k+1) begin
                @(negedge pix); rd_en[owner]=1; index=ROW_BITS'(k); pt;
                ck(read_valid[owner] && read_tag[26*owner+:26]===b+k[25:0] &&
                   read_frame[16*owner+:16]===id && read_data[16*owner+:16]===data_for(b+k[25:0]),"read data and tags exact");
            end
            @(negedge pix); rd_en[owner]=0; release_line(owner);
        end
    endtask
    integer i,j,c0,p0,b0,a0;
    initial begin
        repeat(4) pt; @(negedge clk); rst=0; repeat(4) st;
        c0=commands; p0=puts; b0=beats;
        @(negedge clk); verify_commands=1; verify_mode=0; next_expected=26'h3ffe000; line_offset=0;
        new_frame(1,0,26'h3ffe000,0);
        for(i=0;i<256;i=i+1) verify_line(1,0,26'h3ffe000+i*32,i[7:0]);
        repeat(12) st; ck(!busy&&!frame_error&&puts==p0+8192&&beats==b0+8192&&
            commands==c0+256*((32+QUANTUM-1)/QUANTUM),"all mono rows, no crossing row quantum");
        c0=commands; p0=puts; b0=beats;
        @(negedge clk); verify_mode=1; next_expected=26'(67108864-COLOR_WORDS*COLOR_ROWS); line_offset=0;
        new_frame(2,1,26'(67108864-COLOR_WORDS*COLOR_ROWS),0);
        wait(available==2'b11); repeat(5) st;
        ck(puts==p0+2*COLOR_WORDS&&commands==c0+2*((COLOR_WORDS+QUANTUM-1)/QUANTUM)&&!mq,"two slots full, no third command");
        for(i=0;i<COLOR_ROWS;i=i+1) verify_line(2,1,26'(67108864-COLOR_WORDS*COLOR_ROWS+i*COLOR_WORDS),ROW_BITS'(i));
        repeat(12) st; ck(!busy&&!frame_error&&puts==p0+COLOR_WORDS*COLOR_ROWS&&beats==b0+COLOR_WORDS*COLOR_ROWS&&
            commands==c0+COLOR_ROWS*((COLOR_WORDS+QUANTUM-1)/QUANTUM),"full color/quantum length exact");
        @(negedge clk); verify_commands=0;
        c0=commands; new_frame(3,1,26'(67108865-COLOR_WORDS*COLOR_ROWS),0); repeat(10) st;
        ck(frame_error&&!busy&&commands==c0,"invalid preflight no command");
        // Slot backpressure during a streaming beat and then cancellation of
        // an already accepted command; old response must drain to Last.
        reset_all; @(negedge clk); allow_put=0;
        new_frame(4,1,26'h4000,0); wait(rv); #1; b0=beats; p0=puts;
        repeat(5) st; ck(!rr&&beats==b0&&puts==p0&&addr==26'h4000,"slot backpressure holds beat");
        new_frame(5,0,26'h5000,0); a0=aborts;
        @(negedge clk); allow_put=1; allow_rsp=0;
        repeat(5) st; ck(busy&&!mq&&puts==p0,"old burst drains, no stale put");
        new_frame(6,0,26'h6000,0);
        @(negedge clk); allow_rsp=1;
        verify_line(6,0,26'h6000,0); ck(!frame_error&&!fault,"latest descriptor after drain");
        // Stale line at final beat (prior partial reads must never publish).
        reset_all; p0=puts; new_frame(7,0,26'h7000,0);
        wait(puts==p0+31 && rv); @(negedge clk);
        progress_valid=1; progress_frame=7; progress_floor=1;
        st; ck(puts==p0+31&&!available,"watermark wins over final beat");
        verify_line(7,0,26'h7000+26'd96,3);
        // New frame while command unaccepted. Keep address and length stable.
        reset_all; @(negedge clk); allow_req=0; allow_rsp=0;
        new_frame(8,1,26'h8007,0); wait(mq); #1; p0=puts;
        new_frame(9,0,26'h9000,0);
        repeat(5) begin st; ck(mq&&ma==26'h8007&&mlen==(ALIGN?25:QUANTUM)&&puts==p0,"offered command not retracted"); end
        @(negedge clk); allow_req=1; wait(pending); @(negedge clk); allow_rsp=1;
        verify_line(9,0,26'h9000,0);
        // Error mid-burst must terminate current frame, never publish partial.
        reset_all; @(negedge clk); inject_error=1; error_addr=26'ha002;
        new_frame(10,0,26'ha000,0); wait(frame_error); repeat(8) st;
        ck(!busy&&!available&&!fault,"ordinary error aborts frame");
        @(negedge clk); inject_error=0; new_frame(11,0,26'hb000,0); verify_line(11,0,26'hb000,0);
        // Malformed early Last and true arbiter protocol-fault are sticky.
        reset_all; @(negedge clk); malform=1; new_frame(12,0,26'hc000,0);
        wait(fault); repeat(8) st; ck(!busy&&!available,"malformed burst fault");
        c0=commands; new_frame(13,0,26'hd000,0); repeat(12) st;
        ck(commands==c0&&fault,"fault blocks later frame");
        // Missing Last at expected terminal beat: fail-stop, abort and
        // discard additional backend beats until explicit eventual Last.
        reset_all; @(negedge clk); malform=2; new_frame(16'h55,0,26'hd100,0);
        wait(fault); #1; p0=puts;
        ck(busy&&!available,"missing Last aborts but keeps draining");
        @(negedge clk); malform=1; wait(!busy); #1;
        ck(fault&&!available&&puts==p0,"extra terminal beat drained, no stale put");
        reset_all; @(negedge clk); allow_rsp=0; new_frame(14,0,26'he000,0); wait(pending);
        @(negedge clk); bus_fault=1; repeat(6) st; ck(fault&&busy,"arbiter fault drains active burst");
        @(negedge clk); allow_rsp=1; wait(!busy); #1; ck(fault&&!available,"fault no publication");
        reset_all; @(negedge clk); allow_rsp=0; new_frame(15,0,26'hf000,0); wait(pending);
        reset_all; new_frame(0,0,26'h10000,0); verify_line(0,0,26'h10000,0);
        if(ALIGN) begin
            // Every possible native-line residue, both logical modes and
            // consecutive rows, checked against an independent word scoreboard.
            for(j=0;j<2;j=j+1) for(i=0;i<16;i=i+1) begin
                reset_all;
                @(negedge clk); verify_commands=1; verify_mode=j!=0;
                next_expected=26'h10000+26'(i); line_offset=0;
                new_frame(16'(100+j*16+i),j!=0,26'h10000+26'(i),0);
                verify_line(16'(100+j*16+i),j!=0,26'h10000+26'(i),0);
                verify_line(16'(100+j*16+i),j!=0,26'h10000+26'(i+(j?COLOR_WORDS:32)),1);
                @(negedge clk); verify_commands=0;
            end
        end
        $display("PASS VGA burst prefetch Q=%0d checks=%0d commands=%0d beats=%0d stores=%0d starts=%0d aborts=%0d",QUANTUM,checks,commands,beats,puts,starts,aborts);
        $finish;
    end
    initial begin #30000000; $fatal(1,"burst prefetch timeout"); end
endmodule
