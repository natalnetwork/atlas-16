// Classic RAM/Screen/KBD decoder and CPU read-modify-write integration test.
// MLAB wrapper uses the explicit behavioral branch, not Intel's vendor model.
`timescale 1ns/1ps
module tb_hack_memory;
    logic clk, rst, cpu_mode;
    logic [15:0] instruction, keys;
    logic [15:0] direct_addr, direct_out, address, data_in;
    logic direct_write, write_en;
    logic [15:0] stage_in, extended_in, cpu_out, cpu_addr;
    logic cpu_write;
    logic [14:0] pc;
    logic [12:0] display_addr, ext_fb_addr;
    logic [15:0] display_data, ext_fb_data;
    logic ext_fb_write, stage_per_write, ext_per_write;
    logic [15:0] stage_per_addr, stage_per_data, ext_per_addr, ext_per_data;
    logic [15:0] per_read;
    integer i, checks, errors;
    reg [15:0] expected;

    assign address = cpu_mode ? cpu_addr : direct_addr;
    assign data_in = cpu_mode ? cpu_out : direct_out;
    assign write_en = cpu_mode ? cpu_write : direct_write;

    hack_cpu cpu (.clk(clk), .rst(rst), .hold(1'b0), .instruction(instruction),
                  .mem_in(stage_in), .mem_out(cpu_out), .mem_addr(cpu_addr),
                  .mem_write(cpu_write), .pc(pc));
    hack_ram_a stage (.clk(clk), .rst(rst), .address(address),
                      .data_in(data_in), .write_en(write_en), .data_out(stage_in),
                      .keyboard_in(keys), .fb_rd_addr(display_addr),
                      .fb_rd_data(display_data), .per_addr(stage_per_addr),
                      .per_data(stage_per_data), .per_write(stage_per_write),
                      .per_read(per_read));
    hack_ram extended (.clk(clk), .rst(rst), .hack_plus(1'b1), .address(address),
                       .data_in(data_in), .write_en(write_en), .data_out(extended_in),
                       .keyboard_in(keys), .fb_addr(ext_fb_addr), .fb_data(ext_fb_data),
                       .fb_write(ext_fb_write), .per_addr(ext_per_addr),
                       .per_data(ext_per_data), .per_write(ext_per_write),
                       .per_read(per_read));

    function [15:0] pattern(input [15:0] a);
        pattern = a ^ 16'ha55a;
    endfunction

    task check(input [15:0] actual, input [15:0] want, input [511:0] label);
        begin
            checks = checks + 1;
            if (actual !== want) begin
                if (errors < 12)
                    $display("FAIL %0s addr=%h got=%h expected=%h", label, address, actual, want);
                errors = errors + 1;
            end
        end
    endtask

    task tick;
        begin
            #1 clk = 1;
            #1 clk = 0;
            #1;
        end
    endtask

    task bus_write(input [15:0] a, input [15:0] value);
        begin
            direct_addr = a; direct_out = value; direct_write = 1;
            #1; tick;
            direct_write = 0; #1;
        end
    endtask

    task expect_read(input [15:0] a, input [15:0] want);
        begin
            direct_addr = a; #1;
            check(stage_in, want, "stage A read");
            check(extended_in, want, "extended read");
        end
    endtask

    task cpu_step(input [15:0] word);
        begin
            instruction = word;
            #1; tick;
        end
    endtask

    initial begin
        clk=0; rst=1; cpu_mode=0; instruction=0;
        keys=0; direct_addr=0; direct_out=0; direct_write=0;
        display_addr=0; per_read=16'hbabe; checks=0; errors=0;
        tick; rst=0; #1;

        // Initialize every physical word through the bus; assume no power-up data.
        for (i=0; i<24576; i=i+1)
            bus_write(i[15:0], pattern(i[15:0]));
        // Different addresses on the CPU and display read ports simultaneously.
        for (i=0; i<24576; i=i+1) begin
            display_addr = (13'h1fff - i[12:0]);
            expect_read(i[15:0], pattern(i[15:0]));
            check(display_data, pattern({3'b010, display_addr}), "independent display read");
        end

        // KBD is supplied externally; writes must not affect input or RAM.
        keys=16'h0041;
        expect_read(16'h6000,16'h0041);
        bus_write(16'h6000,16'hffff);
        expect_read(16'h6000,16'h0041);
        keys=0; expect_read(16'h6000,0);
        expect_read(16'h5fff, pattern(16'h5fff));
        // Verify periphery forwarding but no claim of peripheral semantics.
        direct_addr=16'h6001; direct_out=16'h1234; direct_write=1; #1;
        check({15'b0,stage_per_write},1,"stage periphery write");
        check({15'b0,ext_per_write},1,"extended periphery write");
        check(stage_per_addr,16'h6001,"stage peripheral address");
        check(ext_per_addr,16'h6001,"extended peripheral address");
        check(stage_per_data,16'h1234,"stage peripheral write data");
        check(ext_per_data,16'h1234,"extended peripheral write data");
        check(stage_in,16'hbabe,"stage peripheral read");
        check(extended_in,16'hbabe,"extended peripheral read");
        direct_addr=16'h6000; #1;
        check({15'b0,stage_per_write},0,"stage KBD no per write");
        check({15'b0,ext_per_write},0,"extended KBD no per write");
        direct_addr=16'h4000; #1;
        check({15'b0,ext_fb_write},1,"extended screen write notice");
        check({3'b0,ext_fb_addr},0,"extended screen address");
        check(ext_fb_data,16'h1234,"extended screen write data");
        check({15'b0,stage_per_write},0,"screen no per write");
        check({15'b0,ext_per_write},0,"screen no ext per write");
        direct_addr=16'h8000; #1;
        check({15'b0,ext_fb_write},0,"out-of-range no screen write");
        check({15'b0,stage_per_write},0,"out-of-range no stage per write");
        check({15'b0,ext_per_write},0,"out-of-range no ext per write");
        check(stage_in,16'hdead,"stage invalid physical address");
        check(extended_in,16'hdead,"extended invalid physical address");
        direct_write=0;

        // Reset does not erase memory, and no write can retire while asserted.
        rst=1; bus_write(16'h0000,16'hf00d);
        bus_write(16'h4000,16'hf00d);
        direct_addr=16'h6001; direct_write=1; #1;
        check({15'b0,stage_per_write},0,"stage reset no per write");
        check({15'b0,ext_per_write},0,"extended reset no per write");
        direct_write=0; rst=0; #1;
        expect_read(0,pattern(0));
        expect_read(16'h4000,pattern(16'h4000));

        // Now use genuine CPU instructions with the Stage A memory data port.
        // A=!A after @16383 produces C000, physically address 4000.
        cpu_mode=1;
        cpu_step(16'h3fff); cpu_step(16'hec60); // A=!A
        check(cpu_addr,16'h4000,"classic high-A screen alias");
        cpu_step(16'hfdd8); // MD=M+1
        expected=pattern(16'h4000)+16'h0001;
        check(cpu.reg_d,expected,"CPU screen read-modify-write result");
        check(stage_in,expected,"stage screen RMW readback");
        check(extended_in,expected,"extended screen RMW readback");
        display_addr=0; #1;
        check(display_data,expected,"screen RMW visible to display");
        cpu_step(16'h5fff);
        cpu_step(16'hfc10); // D=M
        check(cpu.reg_d,pattern(16'h5fff),"last screen CPU read");
        cpu_step(16'h6000);
        keys=16'h0042; #1; cpu_step(16'hfc10);
        check(cpu.reg_d,16'h0042,"CPU keyboard input");

        if (errors) $fatal(1,"%0d/%0d memory checks failed",errors,checks);
        $display("PASS: %0d RAM/Screen/KBD/decoder/CPU-RMW checks",checks);
        $finish;
    end
    initial begin
        #1000000;
        $fatal(1,"memory test timeout");
    end
endmodule
