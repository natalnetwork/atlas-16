// MIDI receiver framing test only; not a MIDI music performance.
`timescale 1ns/1ps
module tb_atlas_midi_rx;
    localparam N=16;
    reg clk=0,rst=1,rx=1,rd=0,clear=0;
    always #10 clk=~clk;
    wire[7:0] data;
    wire ready,framing,overrun,event_pulse;
    atlas_midi_rx #(.CLOCKS_PER_BIT(N)) dut(.clk(clk),.rst(rst),.rx(rx),.data_read(rd),.status_read(clear),
        .data(data),.ready(ready),.framing_error(framing),.overrun(overrun),.event_pulse(event_pulse));
    integer checks=0,events=0;
    always@(posedge clk)if(!rst&&event_pulse)events=events+1;
    task ck(input logic ok,input string m);begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s",m);end endtask
    task bitcell(input logic v);begin @(negedge clk);rx=v;repeat(N-1)@(negedge clk);end endtask
    task send_byte(input[7:0]b,input logic stop_ok);
        integer k;begin bitcell(0);for(k=0;k<8;k=k+1)bitcell(b[k]);bitcell(stop_ok);bitcell(1);end
    endtask
    initial begin
        repeat(4)@(negedge clk);rst=0;bitcell(1);
        send_byte(8'h96,1);ck(ready&&data==8'h96&&events==1,"first valid byte LSB-first");
        send_byte(8'h11,1);ck(ready&&data==8'h96&&overrun&&events==2,"overrun retains unread byte");
        @(negedge clk);rd=1;clear=1;@(negedge clk);rd=0;clear=0;ck(!ready&&!overrun,"read clears ready and status");
        send_byte(8'h5a,0);ck(!ready&&framing&&events==3,"invalid stop flagged no byte");
        @(negedge clk);clear=1;@(negedge clk);clear=0;ck(!framing,"status clear");
        send_byte(8'h7e,1);ck(ready&&data==8'h7e&&events==4,"recover after invalid stop");
        $display("PASS MIDI RX %0d checks %0d events",checks,events);$finish;
    end
    initial begin #100000;$fatal(1,"MIDI timeout");end
endmodule
