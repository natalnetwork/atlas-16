`timescale 1ns/1ps
module tb_vga_line_pool;
    reg sys=0,pix=0,sr=1,pr=1;
    always #5 sys=~sys;
    always #13 pix=~pix;
    reg [1:0] start=0,put=0,abort_fill=0,color=0;
    reg [51:0] bases=0;
    reg [31:0] frames=0,words=0;
    reg [15:0] lines=0;
    wire [1:0] ready,put_ready,fill_error,available;
    reg mode=1;
    reg [26:0] base=27'h12345;
    wire word_valid,needed,frame_start,active_mode,config_error,underflow,miss;
    wire [25:0] word_tag,word_addr,active_base;
    wire [15:0] word_frame,word_data,frame_id;
    wire [9:0] h,v;
    wire [7:0] r,g,b;
    wire hs,vs,de;
    atlas_vga_line_pool pool(.sys_clk(sys),.sys_rst(sr),.start(start),.start_ready(ready),
        .line_base(bases),.line_frame(frames),.line_y(lines),.line_color(color),
        .fill_error(fill_error),.put_valid(put),.put_ready(put_ready),.put_data(words),
        .abort_fill(abort_fill),.pixel_clk(pix),.pixel_rst(pr),.frame_id(frame_id),
        .frame_start(frame_start),.active_mode(active_mode),.active_base(active_base),
        .config_error(config_error),.hcount(h),.vcount(v),.available(available),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data));
    vga_controller scan(.clk_25mhz(pix),.rst(pr),.vga_mode(mode),.fb_base(base),
        .palette_0(8'h24),.palette_1(8'hf3),.word_needed(needed),.word_addr(word_addr),
        .frame_id(frame_id),.frame_start(frame_start),.active_mode(active_mode),
        .active_base(active_base),.config_error(config_error),.underflow(underflow),.pixel_miss(miss),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .hsync(hs),.vsync(vs),.de(de),.r(r),.g(g),.b(b),.hcount(h),.vcount(v),
        .sprite_valid(1'b0),.sprite_pixel(8'b0),.sprite_frame(16'b0),.sprite_x(10'b0),.sprite_y(10'b0));
    integer checks=0,i,pixels=0;
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s check=%0d h=%0d v=%0d frame=%0d",msg,checks,h,v,frame_id); end
    endtask
    task st; begin @(posedge sys); #1; end endtask
    task pt; begin @(posedge pix); #1; end endtask
    function automatic [15:0] data_for(input [7:0] y,input [7:0] x,input [7:0] salt);
        data_for={8'h41^y^x^salt,8'ha9^y^x^salt};
    endfunction
    function automatic [23:0] rgb(input [7:0] c);
        rgb={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
    endfunction
    task push_line(input integer slot,input [25:0] a,input [15:0] f,input [7:0] y,input logic c,input [7:0] salt);
        integer k,n;
        begin
            @(negedge sys); ck(ready[slot],"producer ready");
            bases[26*slot+:26]=a; frames[16*slot+:16]=f; lines[8*slot+:8]=y; color[slot]=c;
            start[slot]=1; st; @(negedge sys); start[slot]=0;
            n=c?256:32;
            for(k=0;k<n;k=k+1) begin
                ck(put_ready[slot]&&!fill_error[slot],"fill handshake");
                put[slot]=1; words[16*slot+:16]=data_for(y,k[7:0],salt); st;
                @(negedge sys); put[slot]=0;
            end
        end
    endtask
    task line_check(input integer line,input logic good,input logic c,input [7:0] salt);
        integer x,k;
        reg [15:0] d;
        reg [7:0] expected;
        begin
            wait(v==line+112 && h==63); #1;
            for(x=0;x<513;x=x+1) begin
                pt; // consumes h=63 first, then h=64..575
                if(x==0) ck({r,g,b}===0&&!miss,"left border");
                else begin
                    k=x-1;
                    d=data_for(line[7:0],c?k[8:1]:{3'b0,k[8:4]},salt);
                    expected=good?(c?(k[0]?d[7:0]:d[15:8]):(d[k[3:0]]?8'hf3:8'h24)):8'h00;
                    ck({r,g,b}===rgb(expected)&&miss===!good,"raster pixel and miss");
                    ck(de,"active raster"); pixels=pixels+1;
                end
            end
            pt; ck({r,g,b}===0&&!miss,"right border");
        end
    endtask
    initial begin
        repeat(4) pt; @(negedge sys); sr=0; @(negedge pix); pr=0;
        repeat(6) pt; ck(frame_id==1 && active_mode,"first frame");
        // Wrong frame and wrong mode, correctly bounded but discarded.
        push_line(0,26'h12345,0,0,1,0); repeat(10) pt; ck(ready[0]&&!available[0],"old frame drained");
        push_line(0,26'h12345,2,0,1,0); repeat(10) pt; ck(ready[0]&&!available[0],"future frame drained");
        push_line(1,26'h12345,1,0,0,0); repeat(10) pt; ck(ready[1]&&!available[1],"wrong mode drained");
        push_line(1,26'h12346,1,0,1,0); repeat(10) pt; ck(ready[1]&&!available[1],"wrong base drained");
        // Later line arrives first. Both slots concurrently hold different lines.
        push_line(1,26'h12445,1,1,1,8'h22);
        push_line(0,26'h12345,1,0,1,8'h11);
        repeat(5) pt; ck(available==2'b11,"both published");
        line_check(0,1,1,8'h11); ck(!underflow,"line zero no underflow");
        repeat(6) st; ck(ready[0]&&!ready[1],"line zero recycled, future line retained");
        // Fill line 2 during line 1 consumption; must not overwrite line 1.
        fork
            begin wait(v==113 && h==100); push_line(0,26'h12545,1,2,1,8'h33); end
            line_check(1,1,1,8'h22);
        join
        line_check(2,1,1,8'h33);
        line_check(3,0,1,0); ck(underflow,"missing line black");
        repeat(6) st;
        push_line(1,26'h12645,1,3,1,8'h44); repeat(10) pt;
        ck(ready[1]&&!available[1],"late completed line discarded");
        // A later duplicate in lower-numbered slot must not preempt the
        // already locked line source (different simulated memory contents).
        push_line(1,26'h12745,1,4,1,8'h51);
        fork
            begin wait(v==116 && h==100); push_line(0,26'h12745,1,4,1,8'hac);
                repeat(10) pt; ck(ready[0]&&!available[0],"mid-line duplicate drained"); end
            line_check(4,1,1,8'h51);
        join
        // A line that becomes available during display only serves future
        // pixels: use the prior-edge availability as independent expectation.
        fork
            begin wait(v==117 && h==100); push_line(0,26'h12845,1,5,1,8'h62); end
            begin: late_score
                integer x,k,miss_count,hit_count;
                reg prior_available,expected_valid;
                reg [15:0] d;
                reg [7:0] expected;
                miss_count=0; hit_count=0;
                wait(v==117 && h==63); #1;
                prior_available=available[0]; pt;
                for(x=0;x<512;x=x+1) begin
                    k=x; d=data_for(8'd5,k[8:1],8'h62);
                    expected_valid=prior_available;
                    expected=prior_available?(k[0]?d[7:0]:d[15:8]):8'h00;
                    prior_available=available[0];
                    pt;
                    // The expected result corresponds to previous lookup.
                    ck({r,g,b}===rgb(expected) && miss===!expected_valid,"late pixel exact");
                    pixels=pixels+1;
                    if(miss) miss_count=miss_count+1; else hit_count=hit_count+1;
                end
                ck(miss_count>0&&hit_count>0,"late line has both misses and hits");
            end
        join
        // Jump to actual next frame boundary using renderer counters. Check
        // that the previous frame line is released and mono restarts cleanly.
        repeat(6) st; push_line(0,26'h12a45,1,7,1,8'h55); repeat(5) pt; ck(available[0],"future line retained");
        @(negedge pix); mode=0; base=27'h20000;
        force scan.h_cnt=10'd0; force scan.v_cnt=10'd0;
        pt; release scan.h_cnt; release scan.v_cnt;
        repeat(10) pt; ck(!active_mode && ready[0]&&!available[0],"frame transition drains old line");
        // A forced counter can produce two frame-start edges; use observed epoch.
        push_line(0,26'h20000,frame_id,0,0,8'h71);
        push_line(1,26'h20020,frame_id,1,0,8'h72);
        line_check(0,1,0,8'h71); ck(!underflow,"mono no underflow");
        line_check(1,1,0,8'h72);
        line_check(2,0,0,0); ck(underflow,"mono missing line black");
        // Invalid frame configuration rejects even otherwise matching lines.
        @(negedge pix); mode=1; base=27'h3ff0001;
        force scan.h_cnt=10'd0; force scan.v_cnt=10'd0;
        pt; release scan.h_cnt; release scan.v_cnt;
        repeat(10) pt; ck(config_error,"invalid frame config");
        push_line(0,26'h3ff0001,frame_id,0,1,8'h66);
        repeat(10) pt; ck(ready[0]&&!available[0]&&!word_valid,"invalid frame slot discarded");
        $display("PASS VGA line pool %0d checks %0d pixels",checks,pixels); $finish;
    end
    initial begin #18000000; $fatal(1,"timeout"); end
endmodule
