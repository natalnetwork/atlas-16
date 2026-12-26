`timescale 1ns/1ps
module tb_atlas_sprite_tile_loader;
    reg clk=0,rst=1,frame_valid=0,frame_color=1,frame_error=0,stage_ready=1,publish_ready=0;
    always #10 clk=~clk;
    reg[15:0] frame_id=1;
    reg[16*27-1:0] bases=0;
    reg[16*9-1:0] xs=0;
    reg[16*8-1:0] ys=0,keys=0;
    reg[16*4-1:0] flags=0;
    wire frame_ready,busy,fault,stage_start,stage_abort,stage_commit,stage_we,publish_valid;
    wire[3:0] stage_sprite;
    wire[6:0] stage_index;
    wire[15:0] stage_data,publish_frame,present,tile_errors;
    wire[16*9-1:0] pub_x;
    wire[16*8-1:0] pub_y,pub_key;
    wire[16*4-1:0] pub_flags;
    wire req_valid,rsp_ready;
    wire[25:0] req_addr;
    wire[5:0] req_len;
    reg block_req=0,inject_error=0,pending=0,malformed_early=0;
    reg[25:0] next_addr=0,err_base=0;
    reg[5:0] left=0;
    integer cycles=0,checks=0,reqs=0,writes=0,aborts=0,commits=0,starts=0;
    wire req_ready=!pending&&!block_req&&(cycles%5!=0);
    wire rsp_valid=pending&&(cycles%7!=0);
    wire rsp_error=inject_error&&next_addr==err_base;
    wire rsp_last=rsp_error||malformed_early||left==1;
    function automatic [15:0] pattern(input[25:0] a);
        pattern=a[15:0]^{a[25:16],6'h35};
    endfunction
    wire[15:0] rsp_data=pattern(next_addr);
    atlas_sprite_tile_loader dut(.clk(clk),.rst(rst),.frame_valid(frame_valid),.frame_ready(frame_ready),
        .frame_id(frame_id),.frame_color(frame_color),.frame_error(frame_error),.tile_bases(bases),
        .sprite_xs(xs),.sprite_ys(ys),.sprite_flags(flags),.sprite_keys(keys),.stage_ready(stage_ready),
        .stage_start(stage_start),.stage_abort(stage_abort),.stage_commit(stage_commit),.stage_we(stage_we),
        .stage_sprite(stage_sprite),.stage_index(stage_index),.stage_data(stage_data),.publish_valid(publish_valid),
        .publish_ready(publish_ready),.publish_frame(publish_frame),.publish_present(present),.publish_errors(tile_errors),
        .publish_xs(pub_x),.publish_ys(pub_y),.publish_flags(pub_flags),.publish_keys(pub_key),
        .busy(busy),.protocol_fault(fault),.mem_req_valid(req_valid),.mem_req_ready(req_ready),
        .mem_req_addr(req_addr),.mem_req_len(req_len),.mem_rsp_valid(rsp_valid),.mem_rsp_ready(rsp_ready),
        .mem_rsp_data(rsp_data),.mem_rsp_error(rsp_error),.mem_rsp_last(rsp_last));
    task ck(input logic ok,input string msg);begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s req=%0d writes=%0d frame=%0d",msg,reqs,writes,publish_frame);end endtask
    reg [16*27-1:0] owned_bases;
    reg held_req=0;
    reg[25:0] held_addr;
    always@(posedge clk)begin
        if(rst)begin cycles=0;pending<=0;left<=0;held_req=0;end
        else begin
            cycles=cycles+1;
            if(held_req)ck(req_valid&&req_addr==held_addr&&req_len==16,"offered burst stable");
            held_req=req_valid&&!req_ready;held_addr=req_addr;
            if(stage_start)begin starts=starts+1;owned_bases=bases;end
            if(stage_abort)aborts=aborts+1;
            if(stage_commit)commits=commits+1;
            if(stage_we)begin
                ck(rsp_valid&&rsp_ready&&!rsp_error&&stage_data===rsp_data,"writes only actual successful response");
                ck(next_addr==owned_bases[stage_sprite*27+:27]+stage_index,"exact stage sprite/word address");
                writes=writes+1;
            end
            if(req_valid&&req_ready)begin
                ck(req_len==16,"bounded tile burst");
                pending<=1;next_addr<=req_addr;left<=req_len;reqs=reqs+1;
            end
            if(rsp_valid&&rsp_ready)begin
                if(rsp_last)begin pending<=0;left<=0;end
                else begin next_addr<=next_addr+26'd1;left<=left-6'd1;end
            end
        end
    end
    task offer;
        begin @(negedge clk);frame_valid=1;while(!frame_ready)@(negedge clk);@(posedge clk);@(negedge clk);frame_valid=0;end
    endtask
    task publish;
        begin wait(publish_valid);@(negedge clk);publish_ready=1;@(posedge clk);@(negedge clk);publish_ready=0;end
    endtask
    integer i,base_w,base_q;
    reg[16*9-1:0] first_xs;
    initial begin
        repeat(3)@(negedge clk);rst=0;
        for(i=0;i<16;i=i+1)begin bases[i*27+:27]=27'(i*128);flags[i*4+:4]=1;xs[i*9+:9]=9'(i*7);end
        first_xs=xs;offer;xs=0;flags=0; // snapshot is immutable
        wait(publish_valid);@(negedge clk);
        ck(writes==2048&&reqs==128&&present==16'hffff&&tile_errors==0&&pub_x==first_xs&&publish_frame==1,"all tiles complete");
        repeat(10)begin @(negedge clk);ck(publish_valid&&present==16'hffff&&pub_x==first_xs,"publication held");end
        publish;ck(commits==1,"one commit");
        // Invalid ranges and explicit terminal error never publish partial tile;
        // only sprite4 valid, sprite3 fails after an initial burst.
        frame_id=2;flags=0;bases=0;
        flags[3:0]=1;bases[26:0]=27'h4000000;
        flags[7:4]=1;bases[53:27]=27'h3fffff0;
        flags[15:12]=1;bases[107:81]=27'h1000;
        flags[19:16]=1;bases[134:108]=27'h2000;
        inject_error=1;err_base=26'h1010;offer;wait(publish_valid);@(negedge clk);
        ck(present==16'h0010&&tile_errors==16'h000b,"invalid/error tiles transparent only fully loaded tile valid");
        publish;inject_error=0;
        // New frame cancels a stalled request, held offer then drained.
        frame_id=3;flags=0;flags[3:0]=1;bases[26:0]=27'h3000;block_req=1;offer;wait(req_valid);
        @(negedge clk);base_w=writes;base_q=reqs;frame_id=4;frame_color=0;frame_valid=1;
        repeat(5)@(negedge clk);ck(req_valid&&req_addr==26'h3000,"cancelled offer still stable");
        block_req=0;wait(frame_ready);@(posedge clk);@(negedge clk);frame_valid=0;
        wait(publish_valid);@(negedge clk);
        ck(aborts==1&&writes==base_w&&reqs==base_q+1&&publish_frame==4&&present==0,"cancel drains no stale words, mono empty");
        publish;ck(commits==3&&starts==4&&!fault,"ownership counts and no protocol fault");
        // Cancellation after data has already begun: old staging
        // bank must be explicitly aborted, no more writes after newer frame.
        frame_id=5;frame_color=1;flags=1;bases[26:0]=27'h4000;offer;
        wait(stage_we);@(posedge clk);@(negedge clk);base_w=writes;frame_id=6;frame_color=0;frame_valid=1;
        wait(frame_ready);@(posedge clk);@(negedge clk);frame_valid=0;
        wait(publish_valid);@(negedge clk);
        ck(aborts==2&&writes==base_w&&publish_frame==6&&present==0,"mid-response cancellation drains and discards partial tile");
        publish;
        // Malformed early last fail-stop; no publication; shared reset recovers.
        frame_id=7;frame_color=1;flags=1;bases[26:0]=27'h5000;malformed_early=1;offer;
        wait(fault);repeat(6)@(negedge clk);
        ck(fault&&!frame_ready&&!publish_valid&&aborts==3,"malformed transport fails closed");
        @(negedge clk);rst=1;repeat(3)@(negedge clk);rst=0;malformed_early=0;
        frame_id=8;frame_color=0;offer;wait(publish_valid);@(negedge clk);
        ck(!fault&&publish_frame==8&&present==0,"shared reset restores operation");
        publish;
        $display("PASS sprite tile loader %0d checks req=%0d words=%0d starts=%0d aborts=%0d commits=%0d",checks,reqs,writes,starts,aborts,commits);$finish;
    end
    initial begin #500000;$fatal(1,"tile-loader timeout");end
endmodule
