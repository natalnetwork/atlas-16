`timescale 1ns/1ps
// Independent complete raster, one-clock tagged word fixture, integer
// reference mapping (deliberately uses multiply/divide only in the bench).
module tb_atlas_854_scanout;
    reg pixel_clk=0,pixel_rst=1;
    always #6.734 pixel_clk=~pixel_clk;
    localparam [26:0] MAX_BASE=27'h3fcdf60;
    reg [26:0] fb_base=MAX_BASE;
    wire [10:0] hcount;
    wire [9:0] vcount,source_x,look_x;
    wire [8:0] source_y,source_floor,look_y,look_index;
    wire frame_start,config_error,source_release,word_needed,look_needed;
    wire [15:0] frame_id,look_frame;
    wire [25:0] active_base,source_row_base,word_addr,look_addr;
    reg word_valid=0;
    reg [25:0] word_tag=0;
    reg [15:0] word_frame=0,word_data=0;
    wire hsync,vsync,de,underflow,pixel_miss,background_opaque;
    wire [7:0] r,g,b;
    reg sprite_valid;
    reg [15:0] sprite_frame;
    reg [9:0] sprite_x;
    reg [8:0] sprite_y;
    reg [7:0] sprite_pixel;
    integer fault_mode=0;
    atlas_854_scanout dut(.*);
    integer checks=0,outputs=0,misses=0,sprites=0,unique_sources=0;
    integer fixture_reads=0,held_frames=0;
    reg seen[0:409919];
    task check(input logic ok,input string text);
        if(ok!==1'b1)$fatal(1,"%s h=%0d v=%0d frame=%0d",text,hcount,vcount,frame_id);
        else checks=checks+1;
    endtask
    function automatic integer sx(input integer x);
        sx=(x*427)/640;
    endfunction
    function automatic integer sy(input integer y);
        sy=(y*2)/3;
    endfunction
    function automatic integer addr(input integer base,input integer x,input integer y);
        addr=base+sy(y)*427+sx(x)/2;
    endfunction
    function automatic [15:0] data_at(input integer a);
        data_at=16'((a*97)^(a>>8)^16'h5a93);
    endfunction
    function automatic [23:0] rgb(input [7:0] colour);
        rgb={colour[7:5],colour[7:5],colour[7:6],colour[4:2],colour[4:2],colour[4:3],{4{colour[1:0]}}};
    endfunction
    function automatic integer bad_kind(input integer x,input integer y);
        if(fault_mode==0)bad_kind=0;
        else if((x==0&&y==0)||(x==22&&y==10))bad_kind=1;
        else if(x==20&&y==10)bad_kind=2;
        else if(x==21&&y==10)bad_kind=3;
        else bad_kind=0;
    endfunction
    function automatic bit chosen_sprite(input integer x,input integer y);
        chosen_sprite=(sx(x)==0&&sy(y)==0)||(sx(x)==853&&sy(y)==479);
    endfunction
    // Independent synchronous one-word return. No combinational bypass
    // from word_addr: the only data comes from the previous look-ahead.
    integer nx,ny,kind;
    always @(posedge pixel_clk)begin
        if(pixel_rst)begin word_valid<=0;word_tag<=0;word_frame<=0;word_data<=0;end
        else begin
            nx=hcount==1649?0:hcount+1;ny=hcount==1649?(vcount==749?0:vcount+1):vcount;
            kind=bad_kind(nx,ny);
            word_valid<=look_needed&&kind!=1;word_tag<=look_addr+(kind==3?26'd1:26'd0);
            word_frame<=look_frame+(kind==2?16'd1:16'd0);
            word_data<=data_at(look_addr);
            if(look_needed)fixture_reads<=fixture_reads+1;
        end
    end
    // Source-coordinate sprites persist on every repeated output pixel.
    // The middle marker deliberately has a wrong epoch and must be ignored.
    always_comb begin
        sprite_x=10'(sx(hcount));sprite_y=9'(sy(vcount));sprite_frame=frame_id;
        sprite_valid=(hcount<1280&&vcount<720)&&(chosen_sprite(hcount,vcount)||(sx(hcount)==400&&sy(vcount)==200));
        if(sx(hcount)==400&&sy(vcount)==200)sprite_frame=frame_id+1'b1;
        sprite_pixel=8'he3;
    end
    task frame_check(input integer f,input integer base,input bit valid_config,input integer faults,input integer next_base);
        integer x,y,fl,xn,yn,expected_a,k,row_releases,hits,faults_seen,visible_count,offset,seen_index;
        reg on_screen,look_on,hit,should_sprite,release_expected;
        reg [15:0] datum;reg [7:0] colour,bg;
        begin
            row_releases=0;hits=0;faults_seen=0;visible_count=0;fault_mode=faults;
            // Each frame begins at the vertical blank before source row 0.
            for(fl=0;fl<750;fl=fl+1)begin
                y=(fl+720)%750;
                for(x=0;x<1650;x=x+1)begin
                    @(posedge pixel_clk);
                    check(hcount==x&&vcount==y,"exact output raster");
                    check(frame_start==((x==0)&&(y==720)),"configuration commit at vertical blank");
                    if(!(x==0&&y==720))begin
                        check(frame_id==f&&config_error==!valid_config&&active_base==26'(base),"latched config/epoch");
                        if(y==100&&x==100)begin
                            // Mid-visible write must not affect this frame.
                            // The next frame snapshots it at vertical blank.
                            #0;fb_base=27'(next_base);
                        end
                    end
                    on_screen=x<1280&&y<720;
                    release_expected=(x==1279&&y<720&&((y==719)||sy(y+1)!=sy(y)));
                    check(source_release==release_expected,"release only on final repeated row pixel");
                    if(release_expected)begin
                        check(source_y==row_releases,"source rows released exactly once in order");
                        row_releases=row_releases+1;
                    end
                    offset=y>=720?0:sy(y)+(x>=1280&&((y==719)||sy(y+1)!=sy(y))?1:0);
                    check(source_floor==offset,"source watermark retains repeated row");
                    xn=x==1649?0:x+1;yn=x==1649?(y==749?0:y+1):y;
                    look_on=xn<1280&&yn<720&&valid_config;
                    // During the commit cell both old and new configs are
                    // in blanking, so neither should request a word.
                    check(look_needed==look_on,"exact one-edge lookahead enable");
                    if(look_on)begin
                        check(look_x==sx(xn)&&look_y==sy(yn)&&look_index==sx(xn)/2&&look_addr==addr(base,xn,yn)&&look_frame==f,"lookahead address/row/index/epoch");
                    end else check(look_addr==0&&look_x==0,"no address outside configured image");
                    check(word_needed==(on_screen&&valid_config),"current word request gate");
                    bg=0;hit=0;should_sprite=0;k=bad_kind(x,y);
                    if(on_screen)begin
                        visible_count=visible_count+1;outputs=outputs+1;
                        check(source_x==sx(x)&&source_y==sy(y),"nearest-neighbor source coordinate");
                        if(valid_config)begin
                            expected_a=addr(base,x,y);
                            check(source_row_base==base+427*sy(y)&&word_addr==expected_a,"427-word stride and exact byte address");
                            check(word_valid==(k!=1),"synchronous word fixture validity");
                            datum=data_at(expected_a);
                            hit=k==0;
                            if(hit)begin
                                check(word_tag==expected_a&&word_frame==f&&word_data==datum,"matching buffered data");
                                bg=(sx(x)%2)?datum[7:0]:datum[15:8];hits=hits+1;
                            end else begin faults_seen=faults_seen+1;misses=misses+1;end
                            should_sprite=chosen_sprite(x,y);
                            if(should_sprite)sprites=sprites+1;
                            if(f==1)begin
                                seen_index=sy(y)*854+sx(x);
                                if(!seen[seen_index])begin seen[seen_index]=1;unique_sources=unique_sources+1;end
                            end
                        end else check(word_addr==0,"invalid frame must not access memory");
                    end else check(word_addr==0,"blanking must not access memory");
                    check(background_opaque==(hit&&bg!=0),"opacity independent of sprite");
                    colour=should_sprite?8'he3:bg;
                    #1;
                    check(hsync==(x>=1390&&x<1430)&&vsync==(y>=725&&y<730)&&de==on_screen,"positive CEA sync and DE");
                    check({r,g,b}==rgb(colour),"exact RGB332 mapped output");
                    check(pixel_miss==(on_screen&&valid_config&&!hit),"miss tagged to current pixel without raster stall");
                    if(x==0&&y==720)check(frame_id==f&&config_error==!valid_config&&active_base==26'(base)&&!underflow,"commit clears underflow");
                end
            end
            check(visible_count==921600&&row_releases==480,"complete raster and every source row released");
            check(hits==(valid_config?921600-(faults?4:0):0)&&faults_seen==(faults?4:0),"complete image accounting");
            check(underflow==(faults!=0),"sticky underflow exactly for faulty frame");
            held_frames=held_frames+1;
        end
    endtask
    initial begin
        for(integer i=0;i<409920;i=i+1)seen[i]=0;
        repeat(4)@(negedge pixel_clk);pixel_rst=0;
        frame_check(1,MAX_BASE,1,0,MAX_BASE+1);
        check(unique_sources==409920,"every one of 409920 source pixels appears");
        frame_check(2,MAX_BASE+1,0,0,27'h10000);
        frame_check(3,27'h10000,1,1,27'h10000);
        // Assert shared pixel reset while active, with a staged lookup.
        wait(vcount==0&&hcount==10);@(negedge pixel_clk);pixel_rst=1;
        #1;check(!word_needed&&!look_needed&&!frame_start&&!source_release,"reset masks requests/release");
        @(posedge pixel_clk);#1;
        check(hcount==0&&vcount==720&&frame_id==0&&!de&&{r,g,b}==0&&!underflow,"reset clears raster, epoch, colour and error");
        check(outputs==2764800&&misses==4&&held_frames==3,"three complete frame checks");
        $display("PASS 854 scanout checks=%0d outputs=%0d unique=%0d misses=%0d sprites=%0d frames=%0d fixture_reads=%0d",checks,outputs,unique_sources,misses,sprites,held_frames,fixture_reads);
        $finish;
    end
    initial begin #60000000;$fatal(1,"raster watchdog");end
endmodule
