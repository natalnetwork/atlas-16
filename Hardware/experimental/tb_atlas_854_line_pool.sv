`timescale 1ns/1ps
// Real scanout and three async-clock logical row slots; producer is a
// deterministic word source rather than DDR. Independent full raster oracle.
module tb_atlas_854_line_pool;
    reg sys=0,pixel_clk=0,sys_rst=1,pixel_rst=1;
    always #10 sys=~sys;
    always #6.734 pixel_clk=~pixel_clk;
    localparam [26:0] MAX_BASE=27'h3fcdf60;
    reg [26:0] fb_base=MAX_BASE;
    reg [2:0] start=0,put_valid=0,abort_fill=0;
    wire [2:0] start_ready,put_ready,fill_error,available;
    reg [77:0] line_base=0;
    reg [47:0] line_frame=0,put_data=0;
    reg [26:0] line_y=0;
    wire [10:0] hcount;
    wire [9:0] vcount,source_x;
    wire [8:0] source_y,source_floor,look_y,look_index;
    wire frame_start,config_error,source_release,word_needed,look_needed;
    wire [15:0] frame_id,look_frame;
    wire [25:0] active_base,source_row_base,word_addr,look_addr;
    wire word_valid;
    wire [25:0] word_tag;
    wire [15:0] word_frame,word_data;
    wire hsync,vsync,de,underflow,pixel_miss,background_opaque;
    wire [7:0] r,g,b;
    atlas_854_scanout scan(.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.fb_base(fb_base),
        .hcount(hcount),.vcount(vcount),.frame_start(frame_start),.frame_id(frame_id),.active_base(active_base),.config_error(config_error),
        .source_x(source_x),.source_y(source_y),.source_floor(source_floor),.source_row_base(source_row_base),.source_release(source_release),
        .word_needed(word_needed),.word_addr(word_addr),.look_needed(look_needed),.look_addr(look_addr),.look_y(look_y),.look_index(look_index),.look_frame(look_frame),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .sprite_valid(1'b0),.sprite_frame(16'd0),.sprite_x(10'd0),.sprite_y(9'd0),.sprite_pixel(8'd0),
        .hsync(hsync),.vsync(vsync),.de(de),.r(r),.g(g),.b(b),.underflow(underflow),.pixel_miss(pixel_miss),.background_opaque(background_opaque));
    atlas_854_line_pool pool(.sys_clk(sys),.sys_rst(sys_rst),.start(start),.start_ready(start_ready),.line_base(line_base),
        .line_frame(line_frame),.line_y(line_y),.fill_error(fill_error),.put_valid(put_valid),.put_ready(put_ready),.put_data(put_data),.abort_fill(abort_fill),
        .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.frame_id(frame_id),.frame_start(frame_start),.active_base(active_base),.config_error(config_error),
        .source_y(source_y),.source_floor(source_floor),.source_release(source_release),.look_needed(look_needed),.look_y(look_y),.look_index(look_index),
        .available(available),.word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data));
    integer checks=0,outputs=0,stores=0,published=0,frame_rows=0;
    integer used[0:2];reg triple_seen=0;
    function automatic [15:0] datum(input integer y,input integer word_index,input integer salt);
        datum=16'((y*113)^(word_index*43)^salt^16'h712b);
    endfunction
    function automatic [23:0] rgb(input [7:0] c);
        rgb={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
    endfunction
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"%s h=%0d v=%0d f=%0d ready=%b available=%b",msg,hcount,vcount,frame_id,start_ready,available);
        else checks=checks+1;
    endtask
    task st;@(posedge sys);#1;endtask
    task pt;@(posedge pixel_clk);#1;endtask
    task begin_line(input integer slot,input [25:0] a,input [15:0] epoch,input integer row);
        begin
            @(negedge sys);ck(start_ready[slot],"producer owns only free slot");
            line_base[26*slot+:26]=a;line_frame[16*slot+:16]=epoch;line_y[9*slot+:9]=9'(row);
            start[slot]=1;st;@(negedge sys);start[slot]=0;used[slot]=used[slot]+1;
        end
    endtask
    task fill_words(input integer slot,input integer row,input integer salt,input integer count);
        for(integer k=0;k<count;k=k+1)begin
            ck(put_ready[slot]&&!fill_error[slot],"accepted fill word");
            put_valid[slot]=1;put_data[16*slot+:16]=datum(row,k,salt);
            st;stores=stores+1;@(negedge sys);put_valid[slot]=0;
        end
    endtask
    task push_line(input integer slot,input [25:0] a,input [15:0] epoch,input integer row,input integer salt);
        begin begin_line(slot,a,epoch,row);fill_words(slot,row,salt,427);published=published+1;end
    endtask
    task line_check(input integer output_row,input integer salt,input bit good);
        integer x,sx,sy;reg [15:0] d;reg [7:0] expected;
        begin
            wait(vcount==output_row&&hcount==0);
            for(x=0;x<1280;x=x+1)begin
                @(posedge pixel_clk);
                ck(hcount==x&&vcount==output_row,"physical raster position");
                sx=x*427/640;sy=output_row*2/3;d=datum(sy,sx/2,salt);
                expected=good?(sx%2?d[7:0]:d[15:8]):8'd0;
                #1;ck(de&&{r,g,b}==rgb(expected)&&pixel_miss==!good,"exact repeated source pixel");
                outputs=outputs+1;
            end
        end
    endtask
    // A newly captured CDC descriptor must have a pixel-local arithmetic
    // stage before it can be matched, read or retired.
    reg [2:0] prior_available=0;
    always @(negedge pixel_clk)begin
        if(pixel_rst) prior_available=0;
        else begin
            if(((available & ~prior_available) &
                (pool.good_descriptor | pool.read_enable | pool.release_slot))!==3'b000)
                $fatal(1,"new descriptor waits for local arithmetic register, avail=%b prior=%b good=%b",available,prior_available,pool.good_descriptor);
            prior_available=available;
        end
    end
    always @(posedge pixel_clk)if(!pixel_rst)begin
        if(available==3'b111)triple_seen<=1;
        ck($onehot0(pool.read_enable),"one logical row reader");
        if(frame_id==1&&source_release)frame_rows<=frame_rows+1;
    end
    integer row,slot;
    initial begin
        for(integer i=0;i<3;i=i+1)used[i]=0;
        repeat(4)pt;@(negedge sys);sys_rst=0;@(negedge pixel_clk);pixel_rst=0;
        wait(frame_id==1);
        fork
            begin
                for(row=0;row<480;row=row+1)begin
                    wait(|start_ready);
                    slot=start_ready[0]?0:start_ready[1]?1:2;
                    push_line(slot,MAX_BASE+26'(row*427),1,row,16'h1234);
                end
            end
            begin for(integer y=0;y<720;y=y+1)line_check(y,16'h1234,1);end
        join
        ck(!underflow&&frame_rows==480&&triple_seen&&used[0]>0&&used[1]>0&&used[2]>0,"all three slots reused and every source row retires once");
        repeat(10)st;ck(start_ready==3'b111,"all source rows eventually released");
        // New frame: deliberately make row 0 occupy slot1 and row1 slot2,
        // then inject a duplicate row1 into lower-numbered slot1.
        @(negedge pixel_clk);fb_base=27'h10000;wait(frame_id==2);
        push_line(1,26'h10000,2,0,16'h0101);
        push_line(2,26'h101ab,2,1,16'h0202);
        // A lower-numbered duplicate finishes during the horizontal
        // blank between the two output copies of source row zero.
        fork
            begin
                wait(vcount==0&&hcount==1000);push_line(0,26'h10000,2,0,16'hffff);
                repeat(12)pt;ck(start_ready[0]&&!available[0],"duplicate during repeat blank must drain");
            end
            begin
                line_check(0,16'h0101,1);
                repeat(8)st;ck(available[1]&&!start_ready[1],"row retained across first repeated output line");
                line_check(1,16'h0101,1);
            end
        join
        repeat(8)st;ck(start_ready[1]&&!available[1],"row released after final repeated output line");
        fork
            begin
                wait(vcount==2&&hcount==100);push_line(1,26'h101ab,2,1,16'hffff);
                repeat(10)pt;ck(start_ready[1]&&!available[1],"lower-index duplicate must drain, not preempt");
            end
            line_check(2,16'h0202,1);
        join
        // Late source row from same frame and a wrong frame descriptor.
        push_line(1,26'h10000,2,0,16'haaaa);repeat(10)pt;ck(start_ready[1]&&!available[1],"late expired row drained");
        push_line(1,26'h10501,1,3,16'hf0f0);repeat(10)pt;ck(start_ready[1]&&!available[1],"stale epoch drained");
        // Valid descriptor with wrong row base must not publish a pixel.
        push_line(1,26'h10502,2,3,16'hffff);repeat(10)pt;ck(start_ready[1]&&!available[1],"wrong base drained");
        begin_line(1,26'h3ffff00,2,479);ck(fill_error[1]&&!available[1]&&start_ready[1],"aperture overrun rejected");
        begin_line(1,26'h10501,2,3);fill_words(1,3,16'h4444,100);
        @(negedge sys);abort_fill[1]=1;st;@(negedge sys);abort_fill[1]=0;
        repeat(8)pt;ck(start_ready[1]&&!available[1],"aborted partial row never offered to video");
        push_line(1,26'h1215c,2,20,16'h4444);
        repeat(5)pt;ck(available[1],"future row still owned before shared reset");
        // A shared reset invalidates offered and read data in every slot.
        @(negedge sys);sys_rst=1;pixel_rst=1;repeat(4)st;repeat(4)pt;
        ck(!word_valid&&available==0&&start_ready==0,"shared reset invalidates old row ownership");
        @(negedge sys);sys_rst=0;@(negedge pixel_clk);pixel_rst=0;repeat(8)st;
        ck(start_ready==3'b111&&available==0,"shared reset returns all producer slots");
        $display("PASS 854 line pool checks=%0d outputs=%0d stores=%0d published=%0d releases=%0d reused=%0d/%0d/%0d",
            checks,outputs,stores,published,frame_rows,used[0],used[1],used[2]);$finish;
    end
    initial begin #25000000;$fatal(1,"line pool watchdog");end
endmodule
