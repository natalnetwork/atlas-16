`timescale 1ns/1ps
module tb_atlas_45mhz_consumers;
 localparam integer HZ=45_000_000;
 reg clk=0,rst=1;always #(500000000.0/HZ) clk=~clk;
 integer cycles=0,checks=0;always @(posedge clk) cycles<=cycles+1;
 task ck(input logic good,input string msg);if(good!==1'b1)$fatal(1,"%s cycle=%0d",msg,cycles);else checks++;endtask
 task tick;@(posedge clk);#1;endtask
 reg rx=1,midi=1,uart_addr=1,uart_wr=0;
 reg [7:0] uart_data=0,snd_addr=48;reg sound_rd=0;
 wire tx,uart_irq,midi_irq;wire [7:0] uart_rdata;wire [15:0] snd_rdata,rtc_rdata,tmr_rdata;
 uart #(.CLK_HZ(HZ)) serial(.clk(clk),.rst(rst),.rx(rx),.tx(tx),.reg_addr(uart_addr),.reg_wdata(uart_data),.reg_write(uart_wr),.reg_read_strobe(1'b0),.reg_rdata(uart_rdata),.irq_event(uart_irq));
 sound_chip #(.CLOCK_HZ(HZ)) sound(.clk(clk),.rst(rst),.reg_addr(snd_addr),.reg_data(16'd0),.reg_write(1'b0),.reg_read_strobe(sound_rd),.reg_read(snd_rdata),.sdram_addr(),.sdram_data(16'd0),.sdram_req(),.sdram_ready(1'b0),.sdram_ack(1'b0),.sdram_error(1'b0),.sdram_rsp_ready(),.midi_rx(midi),.audio_l(),.audio_r(),.mix_left(),.mix_right(),.irq_refill(),.irq_fault(),.irq_midi(midi_irq));
 rtc #(.TICKS_PER_SEC(HZ)) timekeeper(.clk(clk),.rst(rst),.reg_addr(3'd0),.reg_rdata(rtc_rdata),.upd_sec(8'd0),.upd_min(8'd0),.upd_hour(8'd0),.upd_en(1'b0),.upd_date(1'b0),.upd_day(8'd0),.upd_mon(8'd0),.upd_year(16'd0));
 reg [1:0] tmr_addr=0;reg [15:0] tmr_data=0;reg tmr_wr=0;wire tmr_irq;
 timer ticker(.clk(clk),.rst(rst),.reg_addr(tmr_addr),.reg_wdata(tmr_data),.reg_write(tmr_wr),.reg_rdata(tmr_rdata),.irq_event(tmr_irq));
 task write_timer(input[1:0] addr,input[15:0] val);@(negedge clk);tmr_addr=addr;tmr_data=val;tmr_wr=1;tick;@(negedge clk);tmr_wr=0;endtask
 task uart_rx_cell(input bit b);@(negedge clk);rx=b;repeat(389)@(negedge clk);endtask
 task midi_rx_cell(input bit b);@(negedge clk);midi=b;repeat(1439)@(negedge clk);endtask
 integer first_irq;
 initial begin
  repeat(4)tick;@(negedge clk);rst=0;
  ck(serial.CLKS_PER_BIT==390&&sound.midi.CLOCKS_PER_BIT==1440&&timekeeper.TICKS_PER_SEC==45000000,"exact consumer periods");
  @(negedge clk);timekeeper.tick_cnt=45_000_000-2;
  tick;ck(rtc_rdata==0,"no early RTC second");tick;ck(rtc_rdata==1,"RTC exact terminal count");
  write_timer(1,16'd44999);write_timer(2,16'd1);
  begin reg [7:0] pattern;pattern=8'ha5;
   uart_rx_cell(0);for(integer i=0;i<8;i++)uart_rx_cell(pattern[i]);uart_rx_cell(1);uart_rx_cell(1);
   ck(uart_rdata[1],"UART received 8N1 at nominal rate");uart_addr=0;#1;ck(uart_rdata==pattern,"UART byte data exact");
   midi_rx_cell(0);for(integer i=0;i<8;i++)midi_rx_cell(pattern[i]);midi_rx_cell(1);midi_rx_cell(1);
   ck(snd_rdata=={8'd0,pattern},"actual sound chip MIDI byte exact");snd_addr=49;#1;ck(snd_rdata[0],"MIDI mailbox ready");
  end
  wait(tmr_irq);@(posedge clk);first_irq=cycles;#1;wait(tmr_irq);@(posedge clk);ck(cycles-first_irq==45000,"actual timer periodic IRQ every 45000 clocks");
  $display("PASS 45MHz UART/MIDI/RTC boundary/timer %0d checks, exact 1ms interval",checks);$finish;
 end
 initial begin #4000000;$fatal(1,"clock consumer watchdog");end
endmodule
