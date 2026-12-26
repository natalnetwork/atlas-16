// Independent 8N1 line driver/receiver, genuine CPU read pulses only.
`timescale 1ns/1ps
module tb_atlas_uart #(parameter BIT_CYCLES=16);
    localparam BIT_NS=BIT_CYCLES*20;
    reg clk=0,rst=1,rx=1,addr=0,wr=0,rd=0;
    reg [7:0] wdata=0;
    always #10 clk=~clk;
    wire tx,irq;
    wire [7:0] rdata;
    uart #(.CLK_HZ(BIT_CYCLES*10),.BAUD(10)) dut(.clk(clk),.rst(rst),.rx(rx),.tx(tx),.reg_addr(addr),
        .reg_wdata(wdata),.reg_write(wr),.reg_read_strobe(rd),.reg_rdata(rdata),.irq_event(irq));
    integer checks=0,events=0,i;
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s time=%t data=%h",msg,$time,rdata);end endtask
    always @(posedge clk)if(!rst&&irq)events=events+1;
    task tick;begin @(posedge clk);#1;end endtask
    task write_data(input[7:0] value);begin @(negedge clk);addr=0;wr=1;wdata=value;tick;@(negedge clk);wr=0;end endtask
    task read_data(input logic status,input[7:0] expected);begin @(negedge clk);addr=status;rd=1;#1;ck(rdata===expected,"read exact value before retirement");tick;@(negedge clk);rd=0;end endtask
    task send_byte(input[7:0] value,input logic good_stop);integer b;
        begin #7;rx=0;#BIT_NS;for(b=0;b<8;b=b+1)begin rx=value[b];#BIT_NS;end rx=good_stop;#BIT_NS;rx=1;#BIT_NS;end
    endtask
    task check_status(input[7:0] value);begin addr=1;#1;ck(rdata===value,"status exact without read side effect");end endtask
    integer b;
    reg[7:0] expected_tx=8'ha5;
    initial begin
        repeat(4)tick;@(negedge clk);rst=0;tick;check_status(1);ck(tx,"idle line high");
        addr=0;
        // Glitch shorter than start validation interval is ignored.
        #7;rx=0;#60;rx=1;#(2*BIT_NS);check_status(1);ck(events==0,"false start ignored");
        // Hold DATA address without retirement throughout the first RX.
        addr=0;send_byte(8'h96,1);repeat(30)tick;
        ck(rdata==8'h96&&events==1,"received byte persists without retired read");
        check_status(3);repeat(20)tick;check_status(3);
        // Overrun retains first data, flags sticky error.
        send_byte(8'h3c,1);check_status(11);ck(events==2,"overrun interrupt");
        read_data(1,11);check_status(3);read_data(0,8'h96);check_status(1);
        // Valid new frame after retired read; bad stop does not publish.
        send_byte(8'h5a,0);check_status(5);ck(events==3,"framing error interrupt, no RX data");
        read_data(1,5);check_status(1);send_byte(8'h5a,1);check_status(3);read_data(0,8'h5a);check_status(1);
        // TX line independently sampled in centers of exact bit periods.
        fork
            begin
                @(negedge tx);#(BIT_NS/2);ck(!tx,"TX start bit");
                for(b=0;b<8;b=b+1)begin #BIT_NS;ck(tx===expected_tx[b],"TX LSB first");end
                #BIT_NS;ck(tx,"TX stop bit");
            end
            begin
                write_data(expected_tx);check_status(0);
                repeat(5)tick;write_data(8'hff);check_status(16);
            end
        join
        repeat(BIT_CYCLES+4)tick;check_status(17);
        // TX completion and busy drop generate individual events.
        ck(events==6,"RX, error and TX event count");read_data(1,17);check_status(1);
        // Board/reset invalidates mailbox and faults deterministically.
        send_byte(8'h31,1);check_status(3);@(negedge clk);rst=1;repeat(3)tick;ck(tx,"reset TX idle");
        @(negedge clk);rst=0;tick;check_status(1);addr=0;#1;ck(rdata==0,"reset RX data deterministic");
        $display("PASS UART 8N1 %0d checks clocks/bit=%0d events=%0d",checks,BIT_CYCLES,events);$finish;
    end
    initial begin #(BIT_NS*100);$fatal(1,"UART test timeout");end
endmodule
