`timescale 1ns/1ps
module tb_vga_line_slot #(parameter integer SYS_HALF=5,PIX_HALF=13);
    reg sys=0,pix=0,sr=1,pr=1;
    always #(SYS_HALF) sys=~sys;
    always #(PIX_HALF) pix=~pix;
    reg start=0,abort_fill=0,put=0,color=0;
    reg [25:0] base=0;
    reg [15:0] frame_tag=0,data=0;
    reg [7:0] line_tag=0;
    wire ready,put_ready,fill_error,available,pixel_color;
    wire [25:0] pixel_base,read_tag;
    wire [15:0] pixel_frame,read_frame,read_data;
    wire [7:0] pixel_line;
    reg rd=0,release_slot=0;
    reg [7:0] index=0;
    wire read_valid;
    atlas_vga_line_slot dut(.sys_clk(sys),.sys_rst(sr),
        .start(start),.start_ready(ready),.line_base(base),.line_frame(frame_tag),
        .line_y(line_tag),.line_color(color),.fill_error(fill_error),
        .put_valid(put),.put_ready(put_ready),.put_data(data),.abort_fill(abort_fill),
        .pixel_clk(pix),.pixel_rst(pr),.available(available),.pixel_base(pixel_base),
        .pixel_frame(pixel_frame),.pixel_line(pixel_line),.pixel_color(pixel_color),
        .read_enable(rd),.read_index(index),.read_valid(read_valid),
        .read_tag(read_tag),.read_frame(read_frame),.read_data(read_data),.release_slot(release_slot));
    integer checks=0,i,j,ownership_checks=0;
    // Dual-clock read-during-write is unspecified in real BRAM. Stronger
    // contract: no filling state while this same slot is owned by pixel.
    always @(posedge sys or posedge pix) if(!sr&&!pr)begin
        ownership_checks++;
        if(dut.filling&&dut.pixel_owned)$fatal(1,"line slot ownership overlap");
        if(dut.write_word&&dut.read_word)$fatal(1,"line RAM read/write collision");
    end
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s check %0d",msg,checks); end
    endtask
    task st; begin @(posedge sys); #1; end endtask
    task pt; begin @(posedge pix); #1; end endtask
    task begin_line(input [25:0] b,input [15:0] f,input [7:0] y,input c);
        begin @(negedge sys); base=b; frame_tag=f; line_tag=y; color=c; start=1;
            st; @(negedge sys); start=0;
        end
    endtask
    function automatic [15:0] payload(input [15:0] f,input [7:0] k);
        payload=f^{k,~k};
    endfunction
    task fill(input integer n,input [15:0] f);
        integer k;
        begin
            for(k=0;k<n;k=k+1) begin
                @(negedge sys); ck(put_ready && !ready,"fill owns slot");
                put=1; data=payload(f,k[7:0]); st;
                @(negedge sys); put=0;
                if(k<n-1) ck(!available,"partial line not published");
                if(k%5==0) repeat(2) st;
            end
        end
    endtask
    task read_word(input [7:0] k,input [25:0] b,input [15:0] f,input expected_valid);
        begin @(negedge pix); rd=1; index=k; #1;
            // Data response is synchronous, not combinational.
            pt; ck(read_valid===expected_valid,"read qualification");
            if(expected_valid) ck(read_data===payload(f,k) && read_tag===b+{18'b0,k} && read_frame===f,
                                  "data/address/epoch exact");
            else ck(read_data===0 && read_tag===0 && read_frame===0,"invalid response zero");
            @(negedge pix); rd=0; pt; ck(!read_valid,"read pulse cleared");
        end
    endtask
    task release_line;
        begin @(negedge pix); release_slot=1; rd=1; index=0; pt;
            ck(!available&&!read_valid,"release wins over read");
            @(negedge pix); release_slot=0; rd=0;
            repeat(5) st; ck(ready&&!put_ready,"producer gets ownership back");
        end
    endtask
    task read_line(input [25:0] b,input [15:0] f,input [7:0] y,input c,input integer n);
        integer k;
        begin repeat(5) pt;
            ck(available && !ready && !put_ready,"published slot owned by pixel");
            ck(pixel_base===b && pixel_frame===f && pixel_line===y && pixel_color===c,"descriptor coherent");
            // Misbehaving producer cannot overwrite the held line.
            @(negedge sys); start=1; put=1; data=16'hbad0; base=0; frame_tag=0; line_tag=0; color=~c;
            repeat(6) st;
            @(negedge sys); start=0; put=0;
            ck(!ready && !put_ready,"blocked while consumer owns slot");
            for(k=n-1;k>=0;k=k-1) read_word(k[7:0],b,f,1);
            // Back-to-back registered reads (one word per pixel-clock edge).
            for(k=0;k<n;k=k+1) begin
                @(negedge pix); rd=1; index=k[7:0]; pt;
                ck(read_valid && read_data===payload(f,k[7:0]) &&
                    read_tag===b+{18'b0,k[7:0]} && read_frame===f,
                    "continuous read exact");
            end
            @(negedge pix); rd=0; pt; ck(!read_valid,"continuous stream ends");
            if(n==32) read_word(32,b,f,0);
            release_line;
            read_word(0,b,f,0);
        end
    endtask
    initial begin
        repeat(4) pt; ck(!available&&!ready&&!put_ready&&!read_valid,"reset invalidates");
        @(negedge sys); sr=0; st; ck(ready,"sys release permits fill");
        // Producer may finish entirely while pixel still reset.
        begin_line(26'h3ffffe0,16'hffff,8'hff,0);
        fill(32,16'hffff);
        ck(!available&&!ready&&!put_ready,"published while pixel reset");
        @(negedge pix); pr=0;
        read_line(26'h3ffffe0,16'hffff,8'hff,0,32);
        begin_line(26'h3ffff00,16'h0000,8'h00,1);
        fill(256,16'h0000); read_line(26'h3ffff00,16'h0000,8'h00,1,256);
        // Out-of-range descriptors rejected without publishing.
        begin_line(26'h3ffff01,16'h44,0,1); ck(fill_error && ready,"color overflow");
        begin_line(26'h3ffffe1,16'h55,0,0); ck(fill_error && ready,"mono overflow");
        // Abort partial line; old words cannot become valid.
        begin_line(26'h1234,16'h88,8'h76,1); ck(!fill_error,"valid start clears error");
        fill(255,16'h88); // abort wins even over would-be last write
        @(negedge sys); abort_fill=1; put=1; st; @(negedge sys); abort_fill=0; put=0;
        repeat(6) pt; ck(!available&&ready,"abort discards partial line");
        begin_line(26'h5000,16'h99,8'h78,0); fill(32,16'h99);
        read_line(26'h5000,16'h99,8'h78,0,32);
        // Shared reset also cancels a partly written slot.
        begin_line(26'h8888,16'hfefe,8'h33,1); fill(13,16'hfefe);
        @(negedge sys); sr=1; pr=1; repeat(4) pt;
        @(negedge sys); sr=0; @(negedge pix); pr=0;
        repeat(6) pt; ck(!available && ready,"partial slot reset");
        // Shared reset cancels a published, unconsumed line.
        begin_line(26'h6000,16'haa,8'h79,0); fill(32,16'haa); repeat(5) pt;
        ck(available,"published before reset");
        @(negedge sys); sr=1; pr=1; repeat(4) pt;
        ck(!available&&!read_valid,"reset drops outstanding ownership");
        @(negedge pix); pr=0; repeat(4) pt; ck(!available,"no old line after pix release");
        @(negedge sys); sr=0; repeat(5) st; read_word(0,26'h6000,16'haa,0);
        begin_line(26'h6000,16'haa,8'h79,0); fill(32,16'haa);
        read_line(26'h6000,16'haa,8'h79,0,32);
        $display("PASS line slot %0d checks ownership=%0d sys=%0d pix=%0d",checks,ownership_checks,SYS_HALF,PIX_HALF); $finish;
    end
    initial begin #1000000; $fatal(1,"line slot timeout"); end
endmodule
