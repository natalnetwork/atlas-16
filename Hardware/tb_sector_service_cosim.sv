`timescale 1ns/1ps
// Text pipe to the host C service. All operations use DUT ports and
// clocked MMIO strobes. No hierarchical mutation or fake register map.
module tb_sector_service_cosim;
    reg clk=0,rst=1,cwr=0,hwr=0;always #10 clk=~clk;
    reg [3:0] ca=0,ha=0;
    reg [15:0] cwd=0;
    reg [31:0] hwd=0;
    wire [15:0] crd;
    wire [31:0] hrd;
    atlas_sector_mmio dut(.clk(clk),.rst(rst),.cpu_write(cwr),.cpu_offset(ca),.cpu_wdata(cwd),.cpu_rdata(crd),
        .hps_write(hwr),.hps_offset(ha),.hps_wdata(hwd),.hps_rdata(hrd));
    integer rc;
    reg [31:0] op,a,d,result;
    task tick;begin @(posedge clk);#1;end endtask
    initial begin
        repeat(4)tick;@(negedge clk);rst=0;
        rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
        while(rc==3)begin
            @(negedge clk);result=0;
            case(op)
                0:begin ha=a[3:0];tick;result=hrd;end // HPS read
                1:begin ha=a[3:0];hwd=d;hwr=1;tick;@(negedge clk);hwr=0;repeat(2)tick;end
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
