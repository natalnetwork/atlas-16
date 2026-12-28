// Actual synchronous-fetch Hack CPU executing a linked AtlasOS ROM.
// Only the test fixture's reset trampoline and keyboard input RAM are injected.
`timescale 1ns/1ps
module tb_atlas_monitor_buffer #(parameter integer ROM_WORDS=32768, SYMBOL_PROFILE=0);
    logic clk=0,rst=1;
    always #5 clk=~clk;
    logic [15:0] rom[0:32767],ram[0:16383],instruction;
    wire [15:0] mem_out,mem_addr;
    wire [14:0] pc;
    wire mem_write,retire,mem_read_intent;
    integer writes=0,checks=0,steps=0,store_count=0,store_addr,store_value;
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(
        .clk(clk),.rst(rst),.hold(1'b0),.instruction(instruction),
        .mem_in(ram[mem_addr[13:0]]),.mem_out(mem_out),.mem_addr(mem_addr),
        .mem_write(mem_write),.mem_read_intent(mem_read_intent),.retire(retire),.pc(pc),
        .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'b0),
        .irq_return_request(1'b0));
    always @(posedge clk) begin
        instruction <= rom[pc];
        if(!rst && retire) steps <= steps+1;
        if(!rst && mem_read_intent && mem_addr>=16384)
            $fatal(1,"unexpected non-RAM read %h",mem_addr);
        if(!rst && mem_write) begin
            if(!(mem_addr==155||mem_addr==156||mem_addr==157||mem_addr==158||
                 mem_addr==159||mem_addr==188||(mem_addr>=160&&mem_addr<=183)||
                 (mem_addr>=192&&mem_addr<=232)||(mem_addr>=14110&&mem_addr<=14145)||
                 (mem_addr>=14200&&mem_addr<=14327)||
                 (SYMBOL_PROFILE && ((mem_addr>=14146&&mem_addr<=14169)||
                     (mem_addr>=14464&&mem_addr<=14751)))))
                $fatal(1,"unexpected guest write %0d",mem_addr);
            ram[mem_addr] <= mem_out;
            writes <= writes+1;
            if(mem_addr>=14200 && mem_addr<=14327) begin
                store_count <= store_count+1;
                store_addr <= mem_addr;
                store_value <= mem_out;
            end
        end
    end
    task run(input integer target,input integer stop);
        integer timeout;
        begin
            // PC reset and two ordinary Hack instructions form the trampoline.
            rom[0]=target;rom[1]=16'hea87;rst=1;
            repeat(2) @(negedge clk);
            rst=0;timeout=0;
            while(pc!==stop[14:0] && timeout<20000) begin
                @(negedge clk);timeout=timeout+1;
            end
            if(timeout>=20000)$fatal(1,"timeout target=%0d PC=%0d",target,pc);
            rst=1;
        end
    endtask
    string romfile,vecfile;
    integer f,rv,init_pc,idle_pc,dispatch_pc,output_pc,ncases,n,idx,cmd_len,
            result,count_expected,addr_expected,value_expected,injected_count,temp,
            symbol_expected,writes_expected,inject_symbols,expected_tag;
    initial begin
        if(!$value$plusargs("ROM=%s",romfile)||!$value$plusargs("VEC=%s",vecfile))$fatal;
        for(idx=0;idx<32768;idx=idx+1)rom[idx]=0;
        for(idx=0;idx<16384;idx=idx+1)ram[idx]=0;
        $readmemh(romfile,rom,0,ROM_WORDS-1);
        f=$fopen(vecfile,"r");if(!f)$fatal;
        rv=$fscanf(f,"%d %d %d %d %d",init_pc,idle_pc,dispatch_pc,output_pc,ncases);
        if(rv!=5)$fatal;
        ram[14140]=16'hffff;ram[14143]=16'hffff;run(init_pc,idle_pc);
        if(ram[14140]!==0||(SYMBOL_PROFILE&&ram[14143]!==0))$fatal(1,"init failed");
        for(n=0;n<ncases;n=n+1) begin
            rv=$fscanf(f,"%d %d %d %d %d %d",cmd_len,result,count_expected,addr_expected,value_expected,injected_count);
            if(rv!=6)$fatal(1,"vector header %0d",n);
            if(injected_count>=0)ram[14140]=injected_count;
            if(SYMBOL_PROFILE)begin
                rv=$fscanf(f,"%d %d %d",symbol_expected,writes_expected,inject_symbols);
                if(rv!=3)$fatal(1,"symbol vector header");
                if(inject_symbols>=0)ram[14143]=inject_symbols;
            end
            ram[157]=cmd_len;ram[158]=0;ram[188]=0;
            for(idx=0;idx<24;idx=idx+1)begin
                rv=$fscanf(f,"%d",temp);if(rv!=1)$fatal;ram[160+idx]=temp;
            end
            for(idx=0;idx<41;idx=idx+1)ram[192+idx]=16'hdead;
            store_count=0;store_addr=-1;store_value=-1;
            run(dispatch_pc,output_pc);
            if(ram[188]!==result[15:0]||ram[14140]!==count_expected[15:0])
                $fatal(1,"case %0d status=%0d count=%0d",n,ram[188],ram[14140]);
            checks=checks+2;
            for(idx=0;idx<41;idx=idx+1)begin
                rv=$fscanf(f,"%d",temp);if(rv!=1)$fatal;
                if(ram[192+idx]!==temp[15:0])$fatal(1,"case %0d output idx=%0d val=%h expected=%h",n,idx,ram[192+idx],temp);
                checks=checks+1;
            end
            if(SYMBOL_PROFILE)begin
                if(ram[14143]!==symbol_expected[15:0]||store_count!=writes_expected)
                    $fatal(1,"symbol count or fixup stores mismatch case %0d",n);
                checks=checks+2;
                for(idx=0;idx<count_expected;idx=idx+1)begin
                    rv=$fscanf(f,"%d %d",temp,expected_tag);if(rv!=2)$fatal;
                    if(ram[14200+idx]!==temp[15:0]||ram[14624+idx]!==expected_tag[15:0])
                        $fatal(1,"case %0d program %0d word %h tag %h expected %h/%h",
                            n,idx,ram[14200+idx],ram[14624+idx],temp,expected_tag);
                    checks=checks+2;
                end
            end else if(addr_expected<0)begin
                if(store_count!=0)$fatal(1,"unexpected program write at case %0d",n);
            end else if(store_count!=1||store_addr!=addr_expected||store_value!=value_expected||
                        ram[addr_expected]!==value_expected[15:0])
                $fatal(1,"program store mismatch case %0d",n);
            checks=checks+1;
        end
        $fclose(f);
         $display("PASS RTL native monitor (symbol profile %0d): %0d commands, %0d comparisons, %0d retirements, %0d guarded RAM writes",SYMBOL_PROFILE,ncases,checks,steps,writes);
        $finish;
    end
endmodule
