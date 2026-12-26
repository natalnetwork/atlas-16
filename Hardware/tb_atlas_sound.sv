// Four-channel PCM/PSG stereo-mix transport checks; synthetic marker bytes.
`timescale 1ns/1ps
module tb_atlas_sound;
    reg clk=0,rst=1,wr=0,rd=0,midi=1,pending=0;
    always #10 clk=~clk;
    reg[7:0] ra=0;
    reg[15:0] wd=0;
    wire[15:0] rr;
    wire[26:0] addr;
    wire req,rsp_ready;
    wire irq_refill,irq_fault,irq_midi,pwm_l,pwm_r;
    wire[15:0] mix_l,mix_r;
    reg[26:0] captured=0;
    integer delay_count=0,tick=0;
    wire ready=!pending&&(tick%5!=0);
    wire ack=pending&&delay_count==0;
    function automatic [15:0] pattern(input[26:0] a);
        pattern={8'(8'h90+a[7:0]),8'(8'h50+a[7:0])};
    endfunction
    wire[15:0] rsp=pattern(captured);
    sound_chip dut(.clk(clk),.rst(rst),.reg_addr(ra),.reg_data(wd),.reg_write(wr),.reg_read_strobe(rd),.reg_read(rr),
        .sdram_addr(addr),.sdram_data(rsp),.sdram_req(req),.sdram_ready(ready),.sdram_ack(ack),.sdram_rsp_ready(rsp_ready),.sdram_error(1'b0),
        .midi_rx(midi),.audio_l(pwm_l),.audio_r(pwm_r),.mix_left(mix_l),.mix_right(mix_r),
        .irq_refill(irq_refill),.irq_fault(irq_fault),.irq_midi(irq_midi));
    integer checks=0,reqs=0,refills=0,faults=0,midi_events=0,c,expected_mix,sq_changes=0,sq_last=0;
    integer samples[0:3];
    integer vol[0:3];
    reg [15:0] w;
    reg held_req=0;
    reg[26:0] held_addr;
    task ck(input logic yes,input string m);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s tick=%0d",m,tick);end endtask
    always@(posedge clk)begin
        if(rst)begin pending<=0;tick=0;held_req=0;for(c=0;c<4;c=c+1)samples[c]=0;end
        else begin
            tick=tick+1;
            if(held_req)ck(req&&addr==held_addr,"DMA address stable while offered");
            held_req=req&&!ready;held_addr=addr;
            if(req&&ready)begin captured<=addr;pending<=1;delay_count<=3;reqs=reqs+1;end
            else if(pending&&delay_count!=0)delay_count<=delay_count-1;
            if(ack&&rsp_ready)pending<=0;
            #1;
            if(irq_refill)refills=refills+1;if(irq_fault)faults=faults+1;if(irq_midi)midi_events=midi_events+1;
            expected_mix=0;
            for(c=0;c<4;c=c+1)begin
                if(dut.voice_strobe[c])begin
                    w=pattern(27'(c*16+samples[c]/2));
                    ck(dut.voice_sample[c]===((samples[c]%2==0) ? w[15:8] : w[7:0]),"response belongs to correct voice and byte");
                    samples[c]=samples[c]+1;
                end
                if(dut.voice_valid[c])expected_mix=expected_mix+(((int'(dut.voice_sample[c])-128)*vol[c])>>>3);
            end
            for(c=0;c<2;c=c+1)if(dut.regs[c*2]!=0)
                expected_mix=expected_mix+(dut.sq_phase[c]?1:-1)*256*int'(dut.regs[c*2+1][3:0]);
            ck($signed(mix_l)==expected_mix&&mix_l==mix_r,"full volume-weighted signed PCM+PSG mix, no wrap");
        end
    end
    task write_reg(input[7:0]a,input[15:0]d);begin @(negedge clk);ra=a;wd=d;wr=1;@(posedge clk);@(negedge clk);wr=0;end endtask
    task read_check(input[7:0]a,input[15:0]expected);begin @(negedge clk);ra=a;#1;ck(rr===expected,"readback/status");end endtask
    task midi_bit(input logic v);begin @(negedge clk);midi=v;repeat(1599)@(negedge clk);end endtask
    task midi_byte(input[7:0] b);integer k;begin midi_bit(0);for(k=0;k<8;k=k+1)midi_bit(b[k]);midi_bit(1);midi_bit(1);end endtask
    integer i,j;
    initial begin
        vol[0]=255;vol[1]=128;vol[2]=64;vol[3]=0;
        repeat(3)@(negedge clk);rst=0;
        for(i=0;i<4;i=i+1)begin
            write_reg(8'(16+6*i),16'(16*i));write_reg(8'(17+6*i),0);
            write_reg(8'(18+6*i),3);write_reg(8'(19+6*i),80);
            write_reg(8'(20+6*i),16'(vol[i]));
        end
        for(i=0;i<4;i=i+1)write_reg(8'(21+6*i),1);
        wait(dut.voice_busy==0);@(negedge clk);
        for(i=0;i<4;i=i+1)begin ck(samples[i]==3,"all four voices played three bytes");read_check(8'(40+i),16'h0004);end
        ck(reqs==8&&refills==4&&faults==0&&mix_l==0,"all voices complete with no underrun and silent idle");
        write_reg(44,15);for(i=0;i<4;i=i+1)read_check(8'(40+i),0);
        // Invalid address rejected, no bus transaction, IRQ fault/status.
        write_reg(17,16'h0400);write_reg(21,1);repeat(3)@(negedge clk);
        ck(faults==1&&reqs==8,"invalid PCM range produces fault only");
        read_check(40,8);write_reg(44,1);read_check(40,0);
        // MIDI receive-only register is not writable; independent receiver
        // test covers framing and data-ready; no fake byte on CPU write.
        write_reg(48,16'h00a5);write_reg(49,16'hffff);read_check(48,0);read_check(49,0);
        // PSG frequency and full 4-bit volume, plus real nominal MIDI rate.
        write_reg(0,3);write_reg(1,15);
        @(negedge clk);sq_last=$signed(mix_l);
        repeat(60)begin @(negedge clk);ck($signed(mix_l)==3840||$signed(mix_l)==-3840,"square full volume");
            if($signed(mix_l)!=sq_last)begin sq_changes=sq_changes+1;sq_last=$signed(mix_l);end
        end
        ck(sq_changes>=19&&sq_changes<=21,"square frequency divider");
        write_reg(0,0);repeat(2)@(negedge clk);ck(mix_l==0,"PSG mute at zero frequency");
        midi_byte(8'h91);read_check(48,16'h0091);read_check(49,16'h0001);
        ck(midi_events==1,"MIDI RX event at nominal rate");
        @(negedge clk);ra=48;rd=1;@(posedge clk);@(negedge clk);rd=0;read_check(49,0);
        $display("PASS sound core four-channel PCM %0d checks req=%0d refill=%0d faults=%0d",checks,reqs,refills,faults);$finish;
    end
    initial begin #1000000;$fatal(1,"sound timeout");end
endmodule
