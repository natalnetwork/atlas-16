`timescale 1ns/1ps
// Text pipe to the host C service. All operations use DUT ports and
// clocked MMIO strobes. No hierarchical mutation or fake register map.
module tb_sector_service_cosim;
    reg clk=0,rst=1,cwr=0,hwr=0;always #10 clk=~clk;
    reg [3:0] ca=0;
    reg [4:0] ha=0;
    reg [15:0] cwd=0;
    reg [31:0] hwd=0;
    wire [15:0] crd;
    wire [31:0] hrd;
`ifdef ATLAS_TEST_AVALON_AGENT
    wire awt,arv,awv,mr,mwr,fault;
    wire [1:0] ast;
    wire [4:0] ma;
    wire [31:0] mw,md;
    reg hread=0;
    atlas_hps_avalon_agent agent(.clk(clk),.rst(rst),.avs_address(ha),.avs_writedata(hwd),.avs_byteenable(4'hf),
        .avs_read(hread),.avs_write(hwr),.avs_waitrequest(awt),.avs_readdata(hrd),.avs_readdatavalid(arv),
        .avs_writeresponsevalid(awv),.avs_response(ast),.mailbox_addr(ma),.mailbox_wdata(mw),
        .mailbox_read(mr),.mailbox_write(mwr),.mailbox_rdata(md),.protocol_fault(fault));
    atlas_sector_mmio dut(.clk(clk),.rst(rst),.cpu_write(cwr),.cpu_offset(ca),.cpu_wdata(cwd),
        .cpu_rdata(crd),.hps_write(mwr&&ma[4]),.hps_offset(ma[3:0]),.hps_wdata(mw),.hps_rdata(md));
    task hps_cycle(input logic direction,input[4:0] a,input[31:0] d,output logic[31:0] result);
        begin
            while(awt)@(negedge clk);
            ha=a;hwd=d;hread=!direction;hwr=direction;
            tick;@(negedge clk);hread=0;hwr=0;
            wait(arv||awv);#1;
            if(ast!=0||arv==direction||awv!=direction)$fatal(1,"Avalon response error");
            result=hrd;
            tick;
        end
    endtask
`else
    atlas_sector_mmio dut(.clk(clk),.rst(rst),.cpu_write(cwr),.cpu_offset(ca),.cpu_wdata(cwd),.cpu_rdata(crd),
        .hps_write(hwr),.hps_offset(ha[3:0]),.hps_wdata(hwd),.hps_rdata(hrd));
`endif
    integer rc;
    reg [31:0] op,a,d,result;
    task tick;begin @(posedge clk);#1;end endtask
    initial begin
        repeat(4)tick;@(negedge clk);rst=0;
        rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
        while(rc==3)begin
            @(negedge clk);result=0;
            case(op)
`ifdef ATLAS_TEST_AVALON_AGENT
                0:hps_cycle(0,a[4:0],d,result);
                1:hps_cycle(1,a[4:0],d,result);
`else
                0:begin ha=a[4:0];tick;result=hrd;end // HPS read
                1:begin ha=a[4:0];hwd=d;hwr=1;tick;@(negedge clk);hwr=0;repeat(2)tick;end
`endif
                2:begin ca=a[3:0];tick;result={16'b0,crd};end // CPU read
                3:begin ca=a[3:0];cwd=d[15:0];cwr=1;tick;@(negedge clk);cwr=0;repeat(2)tick;end
                4:begin rst=1;repeat(3)tick;@(negedge clk);rst=0;repeat(2)tick;end
                default:$fatal(1,"invalid command");
            endcase
            $display("R %08h",result);$fflush();
            rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
        end
        $finish;
    end
endmodule
