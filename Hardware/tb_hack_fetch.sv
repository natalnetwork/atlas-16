// Actual synchronous ROM, CPU, Stage A memory contract and Avalon register
// loader. Does not instantiate the Platform Designer bridge or vendor RAM.
`timescale 1ns/1ps
module tb_hack_fetch;
    logic clk, board_rst, rst, hold;
    logic instruction_valid, mem_read_intent, mem_write_intent, retire;
    logic stall_mode;
    integer held_edges, j, retirement_count;
    always @(posedge clk) if(retire) retirement_count=retirement_count+1;
    logic [1:0] avs_address;
    logic avs_write;
    logic [31:0] avs_writedata, avs_readdata;
    logic [14:0] rom_waddr, pc;
    logic [15:0] rom_wdata, instruction, mem_addr, mem_out, mem_in;
    logic rom_wen, cpu_resetN, mem_write;
    logic [15:0] display_data;
    integer n, i, f, rc, checks, errors;
    reg [1023:0] path;
    reg [15:0] old_pc, old_a, old_d, word, want_write, want_out;
    reg [15:0] new_pc, new_a, new_d;
    reg [15:0] paddr, pword, saved_ram, next_addr;
    assign rst = board_rst | !cpu_resetN | rom_wen;

    hps_rom_loader loader (.clk(clk), .rst(board_rst),
        .avs_address(avs_address), .avs_write(avs_write),
        .avs_writedata(avs_writedata), .avs_readdata(avs_readdata),
        .rom_wr_addr(rom_waddr), .rom_wr_data(rom_wdata),
        .rom_wr_en(rom_wen), .cpu_resetN(cpu_resetN));
    hack_rom rom (.clk(clk), .pc(pc), .instruction(instruction),
        .wr_addr(rom_waddr), .wr_data(rom_wdata), .wr_en(rom_wen));
    hack_cpu #(.SYNC_ROM(1), .STALLABLE(1)) cpu (.clk(clk), .rst(rst), .hold(hold), .instruction(instruction),
        .instruction_valid(instruction_valid), .mem_read_intent(mem_read_intent),
        .mem_write_intent(mem_write_intent), .retire(retire),
        .mem_in(mem_in), .mem_out(mem_out), .mem_addr(mem_addr),
        .mem_write(mem_write), .pc(pc));
    hack_ram_a ram (.clk(clk), .rst(rst), .address(mem_addr),
        .data_in(mem_out), .write_en(mem_write), .data_out(mem_in),
        .keyboard_in(16'h0), .fb_rd_addr(13'h0), .fb_rd_data(display_data),
        .per_addr(), .per_data(), .per_write(), .per_read(16'h0));

    task tick;
        begin
            #1 clk=1; #1 clk=0; #1;
        end
    endtask

    task check(input [15:0] actual, input [15:0] want, input [511:0] label);
        begin
            checks=checks+1;
            if (actual !== want) begin
                if (errors < 10)
                    $display("FAIL %0s row=%0d pc=%h got=%h expected=%h",label,i,pc,actual,want);
                errors=errors+1;
            end
        end
    endtask

    task bus_write(input [1:0] addr, input [31:0] value);
        begin
            avs_address=addr; avs_writedata=value; avs_write=1;
            #1; tick; avs_write=0; #1;
        end
    endtask

    task phase;
        begin
            // Check state and write suppression before the FETCH edge.
            check({1'b0,pc},old_pc,"before fetch PC");
            check(cpu.reg_a,old_a,"before fetch A");
            check(cpu.reg_d,old_d,"before fetch D");
            check({15'b0,mem_write},0,"fetch write suppressed");
            if(stall_mode) begin
                hold=1; #1;
                for(j=0;j<1+(i%2);j=j+1) begin
                    tick; held_edges=held_edges+1;
                    check({1'b0,pc},old_pc,"held fetch PC");
                    check(cpu.reg_a,old_a,"held fetch A");
                    check(cpu.reg_d,old_d,"held fetch D");
                    check({12'h0,instruction_valid,retire,mem_read_intent,mem_write_intent},0,"no intents while fetch held");
                end
                hold=0; #1;
            end
            tick;
            check(instruction,word,"fetched ROM word");
            check({1'b0,pc},old_pc,"fetch holds PC");
            check(cpu.reg_a,old_a,"fetch holds A");
            check(cpu.reg_d,old_d,"fetch holds D");
            check(mem_addr,old_a & 16'h7fff,"execute address");
            check({15'b0,mem_write},want_write,"execute write");
            check({15'b0,instruction_valid},1,"execute valid");
            check({15'b0,mem_read_intent},{15'b0,(word[15]&&word[12])},"read intent");
            check({15'b0,mem_write_intent},want_write,"write intent");
            if (want_write) check(mem_out,want_out,"execute value");
            if(stall_mode) begin
                hold=1; #1;
                for(j=0;j<1+(i%4);j=j+1) begin
                    check({15'b0,mem_write},0,"held execute no write");
                    check({15'b0,retire},0,"held execute no retirement");
                    check({15'b0,instruction_valid},1,"held execute remains valid");
                    check({15'b0,mem_read_intent},{15'b0,(word[15]&&word[12])},"held read intent");
                    check({15'b0,mem_write_intent},want_write,"held write intent");
                    check(mem_addr,old_a & 16'h7fff,"held old A address");
                    if(want_write) check(mem_out,want_out,"held ALU write data");
                    tick; held_edges=held_edges+1;
                    check(instruction,word,"held ROM instruction");
                    check({1'b0,pc},old_pc,"held execute PC");
                    check(cpu.reg_a,old_a,"held execute A");
                    check(cpu.reg_d,old_d,"held execute D");
                end
                hold=0; #1;
            end
            check({15'b0,retire},1,"retire on release");
            tick;
            check({1'b0,pc},new_pc,"retired PC");
            check(cpu.reg_a,new_a,"retired A");
            check(cpu.reg_d,new_d,"retired D");
            check({15'b0,mem_write},0,"post-retire no duplicate write");
        end
    endtask

    initial begin
        clk=0; board_rst=1; hold=0; stall_mode=$test$plusargs("stall"); held_edges=0; retirement_count=0; avs_address=0; avs_write=0; avs_writedata=0;
        checks=0; errors=0; i=0;
        tick; board_rst=0; #1;
        check({15'b0,cpu_resetN},0,"loader starts CPU held");
        if (!$value$plusargs("fetch_vectors=%s",path)) $fatal(1,"Missing fetch vectors");
        f=$fopen(path,"r");
        if (!f) $fatal(1,"Cannot open fetch vectors");
        rc=$fscanf(f,"%d",n);
        if (rc!=1 || n<=0) $fatal(1,"Bad program count");
        next_addr=16'hffff;
        for (i=0;i<n;i=i+1) begin
            rc=$fscanf(f,"%h %h",paddr,pword);
            if (rc!=2 || paddr>16'h7fff) $fatal(1,"Bad ROM word");
            if (paddr != next_addr) bus_write(1,{16'h0,paddr});
            // Adjacent words are sent back-to-back; the ROM consumes the
            // previous registered strobe at the next true clock edge.
            bus_write(2,{16'h0,pword});
            next_addr=(paddr+1) & 16'h7fff;
            avs_address=1; #1;
            check(avs_readdata[15:0],next_addr,"loader auto-increment/wrap");
            check({1'b0,pc},0,"loader PC held");
            check({15'b0,mem_write},0,"loader suppresses memory write");
        end
        rc=$fscanf(f,"%d",n);
        if (rc!=1 || n<=0) $fatal(1,"Bad trace count");
        bus_write(0,1);
        for (i=0;i<n;i=i+1) begin
            rc=$fscanf(f,"%h %h %h %h %h %h %h %h %h",
                       old_pc,old_a,old_d,word,want_write,want_out,new_pc,new_a,new_d);
            if (rc!=9) $fatal(1,"Bad trace row");
            phase;
        end
        $fclose(f);
        if(retirement_count!=n) $fatal(1,"retire count %0d expected %0d",retirement_count,n);
        // Trace ends just before M=M+1 at PC 4 with A=0. Fetch it,
        // then reset pre-execution. A reset must not commit the pending write.
        check({1'b0,pc},4,"reset fixture PC");
        check(mem_addr,0,"reset fixture address");
        saved_ram=mem_in;
        tick;
        check(instruction,16'hfdc8,"pending M=M+1 before reset");
        check({15'b0,mem_write},1,"pending write before reset");
        hold=stall_mode; #1;
        if(stall_mode) begin
            repeat(3) tick; held_edges=held_edges+3;
            check(mem_in,saved_ram,"held pending RMW preserves memory");
        end
        board_rst=1; #1;
        check({15'b0,mem_write},0,"reset cancels pending write");
        tick;
        check({1'b0,pc},0,"reset PC zero");
        check(mem_in,saved_ram,"reset preserves RAM");
        board_rst=0; hold=0; #1;
        // Change ROM[0] under loader hold. First fetch must read new data.
        bus_write(1,0); bus_write(2,16'h0005); tick;
        bus_write(0,1);
        tick;
        check({1'b0,pc},0,"restart fetch holds PC");
        check(instruction,5,"restart fetch new word");
        tick;
        check({1'b0,pc},1,"restart retires first word once");
        check(cpu.reg_a,5,"restart new A");
        if (errors) $fatal(1,"%0d/%0d fetch/loader checks failed",errors,checks);
        if(stall_mode) $display("PASS: %0d synchronous ROM/CPU/loader/stall checks (%0d retired trace instructions, %0d held edges)",checks,n,held_edges);
        else $display("PASS: %0d synchronous ROM/CPU/loader/reset checks (%0d retired trace instructions)",checks,n);
        $finish;
    end
    initial begin
        #100000;
        $fatal(1,"fetch test timeout");
    end
endmodule
