// Exhaustive instruction-word disassembly and exact mnemonic assembly on
// the real synchronous-fetch Hack CPU. Only fixture RAM and reset are injected.
`timescale 1ns/1ps
module tb_atlas_monitor_mnemonics #(parameter integer ROM_WORDS=32768);
    logic clk=0,rst=1;
    always #5 clk=~clk;
    logic [15:0] rom[0:32767],ram[0:16383],instruction;
    wire [15:0] mem_out,mem_addr;
    wire [14:0] pc;
    wire mem_write,retire,mem_read_intent;
    integer checks=0,steps=0,reads=0,writes=0;
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(
        .clk(clk),.rst(rst),.hold(1'b0),.instruction(instruction),
        .mem_in(ram[mem_addr[13:0]]),.mem_out(mem_out),.mem_addr(mem_addr),
        .mem_write(mem_write),.mem_read_intent(mem_read_intent),.retire(retire),.pc(pc),
        .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'b0),.irq_return_request(1'b0));
    always @(posedge clk) begin
        instruction <= rom[pc];
        if(!rst && retire) steps <= steps+1;
        if(!rst && mem_read_intent) begin
            if(!(mem_addr==157||(mem_addr>=160&&mem_addr<=183)||
                  (mem_addr>=14110&&mem_addr<=14139)))
                $fatal(1,"unexpected read %h at PC %h",mem_addr,pc);
            reads<=reads+1;
        end
        if(!rst && mem_write) begin
            if(!(mem_addr>=14110&&mem_addr<=14139) || mem_addr==14112)
                $fatal(1,"unexpected write %h at PC %h",mem_addr,pc);
            ram[mem_addr] <= mem_out;
            writes<=writes+1;
        end
    end
    task run(input integer target,input integer stop);
        integer timeout;
        begin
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
    integer f,rv,asm_pc,dis_pc,stop_pc,ncases,n,idx,kind,cmd_len,
            word_value,expected_ok,expected_word,expected_len,temp;
    integer source[0:23],expected[0:11];
    initial begin
        if(!$value$plusargs("ROM=%s",romfile)||!$value$plusargs("VEC=%s",vecfile))$fatal;
        for(idx=0;idx<32768;idx=idx+1)rom[idx]=0;
        for(idx=0;idx<16384;idx=idx+1)ram[idx]=0;
        $readmemh(romfile,rom,0,ROM_WORDS-1);
        f=$fopen(vecfile,"r");if(!f)$fatal;
        rv=$fscanf(f,"%d %d %d %d",asm_pc,dis_pc,stop_pc,ncases);
        if(rv!=4)$fatal;
        for(n=0;n<ncases;n=n+1) begin
            rv=$fscanf(f,"%d %d %d %d %d %d",kind,cmd_len,word_value,expected_ok,expected_word,expected_len);
            if(rv!=6)$fatal(1,"vector header %0d",n);
            ram[157]=cmd_len;
            for(idx=0;idx<24;idx=idx+1)begin
                rv=$fscanf(f,"%d",temp);if(rv!=1)$fatal;
                source[idx]=temp;ram[160+idx]=temp;
            end
            for(idx=0;idx<12;idx=idx+1)begin
                rv=$fscanf(f,"%d",temp);if(rv!=1)$fatal;expected[idx]=temp;
            end
            for(idx=14110;idx<=14139;idx=idx+1)ram[idx]=16'ha55a;
            ram[14110]=word_value;ram[14112]=stop_pc;
            run(kind==0?asm_pc:dis_pc,stop_pc);
            if(ram[14111]!==expected_ok[15:0])$fatal(1,"case %0d status %h expected %d",n,ram[14111],expected_ok);
            if(ram[157]!==cmd_len[15:0]||ram[14112]!==stop_pc[15:0])$fatal(1,"case %0d caller state",n);
            checks=checks+3;
            for(idx=0;idx<24;idx=idx+1)begin
                if(ram[160+idx]!==source[idx][15:0])$fatal(1,"case %0d source changed",n);
                checks=checks+1;
            end
            if(kind==0)begin
                if(ram[14110]!==expected_word[15:0])$fatal(1,"case %0d assembled word %h expected %h",n,ram[14110],expected_word);
                checks=checks+1;
            end else begin
                if(ram[14110]!==word_value[15:0])$fatal(1,"case %0d disassembly changed input",n);
                checks=checks+1;
                for(idx=0;idx<=expected_len;idx=idx+1)begin
                    if(ram[14120+idx]!==expected[idx][15:0])
                        $fatal(1,"case %0d word %h char %0d val %h expected %h",n,word_value,idx,ram[14120+idx],expected[idx]);
                    checks=checks+1;
                end
            end
        end
        $fclose(f);
        $display("PASS RTL mnemonic monitor %0d vectors, %0d checks, %0d retired instructions, %0d guarded reads, %0d guarded writes, %0d ROM words",ncases,checks,steps,reads,writes,ROM_WORDS);
        $finish;
    end
endmodule
