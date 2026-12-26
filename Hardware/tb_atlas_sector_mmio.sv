// Independent CPU and HPS indexed MMIO test, no CPU core/real media.
`timescale 1ns/1ps
module tb_atlas_sector_mmio;
    reg clk=0,rst=1,cwr=0,hwr=0;
    always #10 clk=~clk;
    reg [3:0] ca=0,ha=0;
    reg [15:0] cwd=0;
    reg [31:0] hwd=0;
    wire [15:0] crd;
    wire [31:0] hrd;
    atlas_sector_mmio dut(.clk(clk),.rst(rst),.cpu_write(cwr),.cpu_offset(ca),.cpu_wdata(cwd),.cpu_rdata(crd),
        .hps_write(hwr),.hps_offset(ha),.hps_wdata(hwd),.hps_rdata(hrd));
    integer checks=0,i;
    reg [31:0] old_id,new_id;
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s time=%t CPU=%h HPS=%h",msg,$time,crd,hrd);end endtask
    task tick;begin @(posedge clk);#1;end endtask
    task cw(input[3:0] a,input[15:0] v);begin @(negedge clk);ca=a;cwd=v;cwr=1;tick;@(negedge clk);cwr=0;repeat(2)tick;end endtask
    task hw(input[3:0] a,input[31:0] v);begin @(negedge clk);ha=a;hwd=v;hwr=1;tick;@(negedge clk);hwr=0;repeat(2)tick;end endtask
    task cr(input[3:0] a,input[15:0] v);begin ca=a;#1;ck(crd===v,"exact CPU register");end endtask
    task hr(input[3:0] a,input[31:0] v);begin ha=a;#1;ck(hrd===v,"exact HPS register");end endtask
    function automatic [15:0] wp(input [7:0] n);wp=16'ha000^{n,n^8'h55};endfunction
    function automatic [15:0] rp(input [7:0] n);rp=16'hf000^{n^8'h77,n};endfunction
    initial begin
        repeat(3)tick;@(negedge clk);rst=0;tick;cr(1,0);hr(0,0);
        hw(4,32'haabbccdd);hw(6,0);cr(1,1);
        // Prepare full write stage via explicit indices without increments.
        cw(0,1);for(i=0;i<256;i=i+1)begin cw(4,16'(i));cw(5,wp(8'(i)));end
        cr(1,16'h21);cw(2,16'hcdef);cw(3,16'h89ab);cw(0,3);
        cr(1,3);hr(0,32'h27);hr(1,32'haabbccdd);hr(3,32'h89abcdef);ha=2;#1;old_id=hrd;
        // Stale/wrong token rejected, no claim; request remains stable.
        hw(5,old_id+1);hw(6,1);hr(9,2);hr(0,32'h27);
        hw(6,4);hr(9,0);hw(5,old_id);hw(6,1);hr(0,32'h26);
        cw(2,16'h1111);cr(1,16'h43);hr(3,32'h89abcdef);cw(0,5);cr(1,3);
        for(i=0;i<256;i=i+1)begin hw(7,32'(i));hr(9,1);hr(8,{16'b0,wp(8'(i))});end
        hw(6,2);cr(1,5);hr(9,0);hr(8,0);cw(0,0);cr(1,1);
        // Read transport publishes sector only after full host write.
        cw(2,16'h5678);cw(3,16'h1234);cw(0,2);hr(0,32'h25);hr(3,32'h12345678);
        ha=2;#1;new_id=hrd;ck(new_id!=old_id,"new token");hw(5,new_id);hw(6,1);
        hw(5,old_id);hw(7,16);hw(8,32'hdead);hr(9,2);hw(6,4);hw(5,new_id);
        for(i=255;i>=0;i=i-1)begin hw(7,32'(i));hw(8,{16'b0,rp(8'(i))});end
        cr(5,0);hw(6,2);cr(1,16'h15);cr(5,0);
        for(i=0;i<256;i=i+1)begin cw(4,16'(i));cr(1,16'h95);cr(5,rp(8'(i)));cr(5,rp(8'(i)));end
        cw(4,16'h100);cr(1,16'hd5);cr(4,16'hff);cr(5,rp(8'hff));cw(0,5);cr(1,16'h95);
        cw(0,0);cr(1,1);cr(5,0);
        // Malformed command, unarmed/invalid stage and host error path.
        cw(0,16'h8002);cr(1,16'h41);cw(0,5);cw(0,2);ha=2;#1;hw(5,hrd);hw(6,1);hw(6,32'h5503);
        cr(1,16'h0d);cr(6,16'h5503);cr(5,0);cw(0,0);cr(1,1);
        @(negedge clk);rst=1;repeat(2)tick;@(negedge clk);rst=0;tick;cr(1,0);hr(9,0);cr(5,0);
        $display("PASS indexed sector CPU/HPS MMIO %0d checks",checks);$finish;
    end
    initial begin #500000;$fatal(1,"sector MMIO timeout");end
endmodule
