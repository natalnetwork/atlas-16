`timescale 1ns/1ps
// Production C loader -> actual Avalon agent -> actual Atlas CPU/ROM.
// Pipe commands 0/1 use Avalon transactions; command 2 is bench-only
// observation of CPU PC/hold/RAM (not part of hardware ABI).
module tb_hps_loader_cosim;
    reg clk=0,rst=1,rd=0,wr=0;always #10 clk=~clk;
    reg [4:0] addr=0;
    reg [31:0] wd=0;
    wire waitrequest,rv,wv,mr,mwr,fault;
    wire [31:0] rddata,mw,md;
    wire [1:0] resp;
    wire [4:0] ma;
    atlas_hps_avalon_agent agent(.clk(clk),.rst(rst),.avs_address(addr),.avs_writedata(wd),.avs_byteenable(4'hf),
        .avs_read(rd),.avs_write(wr),.avs_waitrequest(waitrequest),.avs_readdata(rddata),.avs_readdatavalid(rv),
        .avs_writeresponsevalid(wv),.avs_response(resp),.mailbox_addr(ma),.mailbox_wdata(mw),
        .mailbox_read(mr),.mailbox_write(mwr),.mailbox_rdata(md),.protocol_fault(fault));
    atlas16_top dut(.CLOCK_50(clk),.KEY({1'b1,!rst}),.SW(4'b1),
        .HDMI_TX_CLK(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_DE(),.HDMI_TX_D(),
        .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),
        .SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
        .HPS_LW_ADDR(ma),.HPS_LW_WDATA(mw),.HPS_LW_WRITE(mwr),.HPS_LW_READ(mr),.HPS_LW_RDATA(md));
    task tick;begin @(posedge clk);#1;end endtask
    task cycle(input logic w,input[4:0] a,input[31:0] data,output logic[31:0] result);
        begin
            while(waitrequest)@(negedge clk);
            addr=a;wd=data;rd=!w;wr=w;tick;
            @(negedge clk);rd=0;wr=0;
            wait(rv||wv);#1;
            if(resp!=0||rv==w||wv!=w)$fatal(1,"Avalon error");
            result=rddata;tick;
        end
    endtask
    integer rc;
    reg [31:0] op,a,d,result;
    initial begin
        repeat(5)tick;@(negedge clk);rst=0;repeat(10)tick;
        rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
        while(rc==3)begin
            @(negedge clk);result=0;
            case(op)
                0:cycle(0,a[4:0],d,result);
                1:cycle(1,a[4:0],d,result);
                2:begin
                    repeat(100)tick;
                    case(a)
                        0:result={17'b0,dut.cpu_pc};
                        1:result={16'b0,dut.ram_inst.ram[123]};
                        2:result={31'b0,dut.hps_cpu_halt};
                        default:$fatal(1,"invalid observation");
                    endcase
                end
                default:$fatal(1,"command");
            endcase
            $display("R %08h",result);$fflush();
            rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
        end
        $finish;
    end
endmodule
