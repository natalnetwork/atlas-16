// Audio transport checker using digital test marker words, not music.
`timescale 1ns/1ps
module tb_atlas_i2s_tx;
    reg mclk=0,rst=1,valid=1;
    always #41 mclk=~mclk; // illustrative 12.2 MHz; check ratios, not PLL
    reg [15:0] left=16'ha55a,right=16'h3cc3;
    wire ready,bclk,lrclk,data,underrun;
    atlas_i2s_tx dut(.mclk(mclk),.rst(rst),.sample_valid(valid),.sample_ready(ready),
        .sample_left(left),.sample_right(right),.bclk(bclk),.lrclk(lrclk),.sdata(data),
        .underrun_event(underrun));
    integer requests=0,underruns=0,checked_bits=0,checks=0,pos=0,frame=-1,mclk_cycle=0,last_bclk=-1;
    reg started=0,last_lr=1;
    reg[15:0] expected;
    task ck(input logic ok,input string msg);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s frame=%0d pos=%0d",msg,frame,pos);end
    endtask
    always @(posedge mclk) begin
        if(rst)begin mclk_cycle=0;last_bclk=-1;end
        else begin
            mclk_cycle=mclk_cycle+1;
            if(underrun)underruns=underruns+1;
            if(ready)begin
                requests=requests+1;
                // Change next frame inputs immediately after each request;
                // the accepted frame must remain an immutable snapshot.
                case(requests)
                    1: begin left<=16'h1234;right<=16'hfedc;end
                    2: begin valid<=0;left<=16'h7777;right<=16'h8888;end
                    3: begin valid<=1;left<=16'h8001;right<=16'h7ffe;end
                    default: ;
                endcase
            end
        end
    end
    always @(posedge bclk) if(!rst) begin
        if(last_bclk>=0)ck(mclk_cycle-last_bclk==4,"BCLK = MCLK / 4");
        last_bclk=mclk_cycle;
        if(!started) begin
            if(!lrclk)begin started=1;frame=0;last_lr=0;pos=0;end
        end else if(lrclk!=last_lr)begin
            ck(pos==32,"exact 32 BCLK bits per channel");
            if(!lrclk)frame=frame+1;
            last_lr=lrclk;pos=0;
        end
        if(started)begin
            case(frame)
                0: expected=lrclk?16'h3cc3:16'ha55a;
                1: expected=lrclk?16'hfedc:16'h1234;
                2: expected=16'h0;
                3: expected=lrclk?16'h7ffe:16'h8001;
                default: expected=lrclk?16'h7ffe:16'h8001;
            endcase
            if(pos==0||pos>16)ck(data==0,"I2S one-bit delay and zero padding");
            else ck(data===expected[16-pos],"MSB-first distinct left/right bits");
            checked_bits=checked_bits+1;pos=pos+1;
        end
    end
    initial begin
        repeat(3)@(negedge mclk);rst=0;
        wait(frame==3&&last_lr&&pos==32);
        @(negedge mclk);ck(requests==4&&underruns==1&&checked_bits==256,"four stereo frames and one silence fallback");
        $display("PASS I2S transmitter %0d checks %0d serialized bits",checks,checked_bits);
        $finish;
    end
    initial begin #200000;$fatal(1,"I2S timeout");end
endmodule
