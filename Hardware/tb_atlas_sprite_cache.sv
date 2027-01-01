// Independent two-bank cache ownership/CDC test; no vendor memory timing.
`timescale 1ns/1ps
module tb_atlas_sprite_cache #(parameter integer SYS_HALF=10,PIX_HALF=26);
    reg sys=0,pix=0,pix_run=1,sr=1,pr=1;
    always #(SYS_HALF)sys=~sys;
    always #(PIX_HALF)if(pix_run)pix=~pix;
    reg start=0,abort_fill=0,commit=0,we=0,color_mode=1,frame_start=0,read_enable=0;
    reg[3:0] spr=0;
    reg[6:0] idx=0;
    reg[15:0] data=0,tag=1,present=0,frame_id=1,read_frame=1;
    reg[9:0] read_x=0,read_y=0;
    reg[16*9-1:0] xs=0;reg[16*8-1:0] ys=0,keys=0;
    reg[16*4-1:0] flags=0;
    reg[16*7-1:0] read_indices=0;
    wire ready,fault,active,read_valid;
    wire[15:0] active_tag,active_present,result_frame;
    wire[9:0] result_x,result_y;
    wire[16*9-1:0] active_x;
    wire[16*8-1:0] active_y,active_keys;
    wire[16*4-1:0] active_flags;
    wire[16*16-1:0] words;
    atlas_sprite_cache dut(.sys_clk(sys),.sys_rst(sr),.stage_ready(ready),.stage_start(start),
        .stage_abort(abort_fill),.stage_commit(commit),.stage_we(we),.stage_sprite(spr),.stage_index(idx),.stage_data(data),
        .publish_frame(tag),.publish_present(present),.publish_xs(xs),.publish_ys(ys),.publish_flags(flags),.publish_keys(keys),
        .cache_fault(fault),.pixel_clk(pix),.pixel_rst(pr),.frame_start(frame_start),.frame_id(frame_id),.color_mode(color_mode),
        .active_valid(active),.active_frame(active_tag),.active_present(active_present),.active_xs(active_x),
        .active_ys(active_y),.active_flags(active_flags),.active_keys(active_keys),
        .read_enable(read_enable),.read_frame(read_frame),.read_x(read_x),.read_y(read_y),.read_indices(read_indices),
        .read_valid(read_valid),.result_frame(result_frame),.result_x(result_x),.result_y(result_y),.read_words(words));
    integer checks=0,i,j,ownership_checks=0,concurrent_accesses=0;
    // Observe both real RAM ports before either clock edge. An entire
    // bank, not merely an address, must belong to at most one domain.
    // Shared reset assertion is part of the controller contract.
    always @(posedge sys or posedge pix) if(!sr&&!pr)begin
        ownership_checks++;
        if(dut.filling&&dut.active_valid&&dut.fill_bank==dut.active_bank)
            $fatal(1,"sprite bank ownership overlap");
        if(dut.write_allowed&&dut.read_allowed)begin
            if(dut.fill_bank==dut.active_bank)$fatal(1,"sprite RAM read/write collision");
            concurrent_accesses++;
        end
    end
    task ck(input logic yes,input string m);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s checks=%0d",m,checks);end endtask
    function automatic [15:0] pattern(input integer bank_marker,input integer s,input integer w);
        pattern=16'(bank_marker*4096+s*128+w);
    endfunction
    task reserve;
        begin @(negedge sys);while(!ready)@(negedge sys);start=1;@(posedge sys);@(negedge sys);start=0;end
    endtask
    task fill(input integer marker);
        integer a,b;begin
            reserve;
            for(a=0;a<16;a=a+1)for(b=0;b<128;b=b+1)begin
                spr=4'(a);idx=7'(b);data=pattern(marker,a,b);we=1;
                @(posedge sys);@(negedge sys);
            end
            we=0;
        end
    endtask
    task publish(input[15:0]t,input integer marker);
        begin @(negedge sys);tag=t;present=16'hffff;xs=16'(marker);ys=16'(marker+1);keys=16'(marker+2);flags={16{4'h1}};
            commit=1;@(posedge sys);@(negedge sys);commit=0;end
    endtask
    task read_check(input integer marker,input integer base_idx);
        integer k;begin @(negedge pix);read_enable=1;read_frame=frame_id;read_x=64;read_y=112;
            for(k=0;k<16;k=k+1)read_indices[k*7+:7]=7'(base_idx+k);
            @(posedge pix);#1;
            ck(read_valid&&result_frame==frame_id&&result_x==64&&result_y==112,"synchronous tagged read");
            for(k=0;k<16;k=k+1)ck(words[k*16+:16]===pattern(marker,k,(base_idx+k)%128),"all 16 cached sprite words");
            @(negedge pix);read_enable=0;end
    endtask
    initial begin
        repeat(4)@(negedge sys);sr=0;repeat(4)@(negedge pix);pr=0;repeat(3)@(negedge pix);pix_run=0;
        // Reserve and fill both banks while destination clock paused.
        fill(1);publish(1,1);fill(2);publish(1,2);
        ck(!ready&&!fault,"both published banks owned, no reuse");
        pix_run=1;
        // New explicit pixel-domain metadata capture must complete before
        // the frame comparator and large active-bank mux consume it.
        wait(dut.pending0&&dut.pending1);@(posedge pix);#1;
        ck(!active,"metadata capture has its own pixel edge");
        @(posedge pix);#1;ck(active,"captured metadata admitted next edge");
        @(negedge pix);
        ck(active_tag==1&&active_x==1&&active_y==2&&active_keys==3,"first matching bank metadata retained");
        read_check(1,0);read_check(1,110);
        wait(ready); // duplicate same-frame bank released
        // Fill a released bank while actively using the other bank.
        fork
            fill(3);
            begin
                repeat(64)read_check(1,21);
            end
        join
        ck(concurrent_accesses>0,"overlapped different-bank reads and writes exercised");
        publish(0,3);repeat(8)@(negedge pix);wait(ready);
        ck(active&&active_tag==1&&active_x==1,"stale publication discarded without clobber");
        read_check(1,121);
        @(negedge pix);frame_start=1;@(posedge pix);#1;frame_id=2;@(negedge pix);frame_start=0;
        ck(!active,"bank released on frame boundary");
        fill(4);publish(2,4);wait(active);@(negedge pix);ck(active_tag==2&&active_x==4,"next frame published");
        read_check(4,57);
        // Aborted fill never publishes. Wrong read frame never valid.
        reserve;we=1;spr=0;idx=0;data=999;@(posedge sys);@(negedge sys);we=0;abort_fill=1;@(posedge sys);@(negedge sys);abort_fill=0;
        ck(ready&&!fault,"aborted bank reusable");
        @(negedge pix);read_enable=1;read_frame=1;@(posedge pix);#1;ck(!read_valid,"wrong frame read invalid");@(negedge pix);read_enable=0;
        // Violate loader protocol deliberately; no new physical writes.
        @(negedge sys);we=1;@(posedge sys);#1;ck(fault&&!ready,"write without ownership fail-stops cache");@(negedge sys);we=0;
        // shared reset clears tokens and fault.
        sr=1;pr=1;repeat(5)@(negedge sys);sr=0;repeat(3)@(negedge pix);pr=0;
        ck(!fault&&ready&&!active&&!read_valid,"reset cancels ownership");
        $display("PASS sprite cache %0d checks sys=%0d pix=%0d ownership=%0d independent bank overlap=%0d",checks,SYS_HALF,PIX_HALF,ownership_checks,concurrent_accesses);$finish;
    end
    initial begin #5000000;$fatal(1,"sprite cache timeout");end
endmodule
