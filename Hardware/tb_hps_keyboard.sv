// Stage-A Avalon loader keyboard register to classic CPU KBD port.
// MLAB behavioral model; no generated Qsys bridge or physical keyboard.
`timescale 1ns/1ps
module tb_hps_keyboard;
    logic clk, board_rst, resetN, avs_write, rom_wen;
    logic [1:0] avs_address;
    logic [31:0] avs_writedata, avs_readdata;
    logic [14:0] rom_waddr, pc;
    logic [15:0] rom_wdata, key, instruction, mem_addr, mem_in, mem_out;
    logic mem_write;
    logic rst;
    integer checks, errors;
    assign rst = board_rst | !resetN | rom_wen;
    hps_rom_loader loader (.clk(clk), .rst(board_rst), .avs_address(avs_address),
        .avs_write(avs_write), .avs_writedata(avs_writedata), .avs_readdata(avs_readdata),
        .rom_wr_addr(rom_waddr), .rom_wr_data(rom_wdata), .rom_wr_en(rom_wen), .cpu_resetN(resetN), .kbd_key(key));
    hack_cpu cpu (.clk(clk), .rst(rst), .hold(1'b0), .instruction(instruction),
        .mem_in(mem_in), .mem_out(mem_out), .mem_addr(mem_addr), .mem_write(mem_write), .pc(pc));
    hack_ram_a mem (.clk(clk), .rst(rst), .address(mem_addr), .data_in(mem_out),
        .write_en(mem_write), .data_out(mem_in), .keyboard_in(key),
        .fb_rd_addr(13'h0), .fb_rd_data(), .per_addr(), .per_data(), .per_write(), .per_read(16'h0));

    task tick;
        begin #1 clk=1; #1 clk=0; #1; end
    endtask
    task check(input [15:0] actual, input [15:0] want, input [511:0] label);
        begin
            checks=checks+1;
            if (actual !== want) begin
                $display("FAIL %0s got=%h want=%h",label,actual,want);
                errors=errors+1;
            end
        end
    endtask
    task bus_write(input [1:0] addr, input [31:0] value);
        begin
            avs_address=addr; avs_writedata=value; avs_write=1; #1;
            tick; avs_write=0; #1;
        end
    endtask
    task input_key(input [31:0] value);
        begin
            bus_write(3,value);
            check(key,value[15:0],"KBD conduit");
            check(avs_readdata[15:0],value[15:0],"KBD Avalon readback");
            check(avs_readdata[31:16],0,"KBD reserved bits zero");
            check({15'b0,rom_wen},0,"input must not write ROM");
            check({15'b0,resetN},1,"input must not hold CPU");
            check(mem_in,value[15:0],"classic KBD CPU read port");
            avs_address=1; #1;
            check(avs_readdata[15:0],16'h0042,"ROM address counter unchanged");
        end
    endtask
    initial begin
        clk=0; board_rst=1; avs_write=0; avs_address=0; avs_writedata=0;
        instruction=0; checks=0; errors=0;
        tick; board_rst=0; #1;
        check(key,0,"board reset clears key");
        bus_write(1,16'h0042);
        bus_write(0,1);
        instruction=16'h6000; tick; // @KBD (keep A at KBD during Avalon writes)
        input_key(32'hCAFE0041);
        instruction=16'hfc10; tick; // D=M
        check(cpu.reg_d,16'h0041,"CPU reads pressed A");
        instruction=16'hea88; tick; // M=0; KBD is read-only
        check(mem_in,16'h0041,"CPU write cannot change KBD");
        instruction=16'h6000; tick;
        input_key(32'h00000082);
        instruction=16'hfc10; tick;
        check(cpu.reg_d,16'h0082,"CPU reads special key");
        instruction=16'h6000; tick;
        input_key(32'h00000000);
        instruction=16'hfc10; tick;
        check(cpu.reg_d,0,"CPU reads release");
        instruction=16'h6000; tick;
        input_key(32'h00000061);
        board_rst=1; tick;
        check(key,0,"reset clears held key");
        if(errors) $fatal(1,"%0d/%0d keyboard checks failed",errors,checks);
        $display("PASS: %0d Stage-A Avalon keyboard checks",checks);
        $finish;
    end
    initial begin #10000; $fatal(1,"keyboard test timeout"); end
endmodule
