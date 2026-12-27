`timescale 1ns/1ps
// Independent full native Classic boot and button-fed command test.
// The ROM is initialized by the REAL synthesis literal, not a host loader.
module tb_atlas_rom_diag_core;
    reg sys=0,pixel_clk=0,sys_rst=1,pixel_rst=1;
    always #10 sys=~sys;
    always #20 pixel_clk=~pixel_clk;
    reg demo_press=0,demo_select=0;
    wire boot_ready,shell_ready,boot_fail,demo_busy,demo_done,hs,vs,de;
    wire [23:0] rgb;
    wire [9:0] h,v;
    atlas_rom_diag_core dut(.sys_clk(sys),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .demo_press(demo_press),.demo_select(demo_select),.boot_ready(boot_ready),.shell_ready(shell_ready),
        .boot_fail(boot_fail),.demo_busy(demo_busy),.demo_done(demo_done),.hs(hs),.vs(vs),.de(de),.rgb(rgb),.hcount(h),.vcount(v));
    integer checks=0,retired=0,pixels=0,command_count=0,key_rises=0;
    reg [15:0] last_keyboard=0;
    reg [15:0] expected_banner[0:8191],font[0:767];
    string screen_path,font_path;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"%s, pc=%0d h=%0d v=%0d count=%0d",msg,dut.pc,h,v,command_count);
        else checks=checks+1;
    endtask
    task tick;@(posedge sys);#1;endtask
    task wait_shell;
        integer n;
        begin n=0;while(!shell_ready && n<1000000)begin tick;n=n+1;end
            ck(shell_ready&&boot_ready&&!boot_fail,"actual native cold ROM boot");
            ck(dut.ram_inst.ram[16]==16'h1602&&dut.ram_inst.ram[142]==2&&dut.ram_inst.ram[155]==1,"guest ABI and shell ready");
            ck(dut.ram_inst.ram[0]==256,"SP initialized");end
    endtask
    task check_text(input integer row,input integer col,input string text);
        integer i,j,a;
        begin
            for(i=0;i<text.len();i=i+1)for(j=0;j<8;j=j+1)begin
                a=(32+row*8+j)*32+col+i;
                ck(dut.ram_inst.framebuffer[a]===font[(text[i]-32)*8+j],"native console word, not host-rendered");
            end
        end
    endtask
    task command(input bit select_version,input integer expected_count,input integer expected_result);
        integer timeout,old_keys;
        begin
            ck(shell_ready&&!demo_busy,"input accepted only when ready");
            old_keys=key_rises;
            @(negedge sys);demo_select=select_version;demo_press=1;tick;@(negedge sys);demo_press=0;
            timeout=0;while(!demo_done&&timeout<200000)begin tick;timeout=timeout+1;end
            ck(demo_done&&!demo_busy&&shell_ready&&!boot_fail,"native command completion");
            ck(dut.ram_inst.ram[187]==expected_count&&dut.ram_inst.ram[188]==expected_result,"actual guest outcome");
            ck(key_rises-old_keys==(select_version?8:5),"each synthetic key press exactly once");
            command_count=expected_count;
        end
    endtask
    always @(posedge sys)if(!sys_rst)begin
        if(dut.retire)retired<=retired+1;
        if(dut.demo_key!=0&&last_keyboard==0)key_rises<=key_rises+1;
        last_keyboard<=dut.demo_key;
        // The small board core must never assert an external periphery write.
        ck(!dut.per_write,"Classic test is isolated from peripheral hardware");
    end
    task raster;
        integer px,py,word_index,bit_index;
        reg on_screen,in_image;reg [23:0] expected;
        begin
            wait(h==0&&v==0);
            for(integer y=0;y<525;y=y+1)for(integer x=0;x<800;x=x+1)begin
                @(posedge pixel_clk);
                ck(h==x&&v==y,"exact legacy 640x480 raster");
                on_screen=x<640&&y<480;in_image=x>=64&&x<576&&y>=112&&y<368;
                expected=0;
                if(in_image)begin
                    px=x-64;py=y-112;word_index=py*32+px/16;bit_index=px%16;
                    expected=dut.ram_inst.framebuffer[word_index][bit_index]?24'hffffff:24'h000000;
                    pixels=pixels+1;
                end
                #1;
                ck(de==on_screen&&hs==!(x>=656&&x<752)&&vs==!(y>=490&&y<492),"exact sync/DE");
                ck(rgb==expected,"exact visible output from native screen RAM");
            end
        end
    endtask
    initial begin
        if(!$value$plusargs("BANNER=%s",screen_path)||!$value$plusargs("FONT=%s",font_path))$fatal(1,"fixtures missing");
        $readmemh(screen_path,expected_banner);$readmemh(font_path,font);
        // Stage deliberately dirty memory so success cannot be a preload.
        for(integer i=0;i<8192;i=i+1)dut.ram_inst.framebuffer[i]=16'ha55a;
        for(integer i=0;i<256;i=i+1)dut.ram_inst.ram[i]=16'hf00d;
        repeat(5)tick;@(negedge sys);sys_rst=0;@(negedge pixel_clk);pixel_rst=0;
        wait_shell();
        for(integer i=0;i<1024;i=i+1)ck(dut.ram_inst.framebuffer[i]===expected_banner[i],"all banner/clear words from CPU writes");
        check_text(0,0,"ATLAS> ");
        command(0,1,1);check_text(0,7,"HELP");check_text(1,0,"HELP VERSION");check_text(2,0,"ATLAS> ");
        command(1,2,2);check_text(2,7,"VERSION");check_text(3,0,"ATLAS OS 0.1");check_text(4,0,"ATLAS> ");
        raster();
        ck(pixels==131072&&retired>100000&&key_rises==13&&!boot_fail,"genuine shell and raster");
        // A reset must re-execute the exact same initialized ROM, without HPS.
        @(negedge sys);sys_rst=1;pixel_rst=1;repeat(4)tick;
        ck(!boot_ready&&!shell_ready&&!demo_busy&&!demo_done,"reset clears diagnostic state");
        @(negedge sys);sys_rst=0;@(negedge pixel_clk);pixel_rst=0;
        wait_shell();ck(!demo_done&&dut.ram_inst.ram[187]==0,"cold shell command state reset");
        check_text(0,0,"ATLAS> ");
        $display("PASS AtlasOS ROM cold boot checks=%0d retired=%0d pixels=%0d key_presses=%0d commands=%0d",checks,retired,pixels,key_rises,command_count);
        $finish;
    end
    initial begin #80000000;$fatal(1,"ROM diagnostic watchdog");end
endmodule
