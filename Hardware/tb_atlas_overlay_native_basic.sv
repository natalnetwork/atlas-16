// Actual synchronous Hack CPU, verified overlay store, exact partitioned
// SDK0.11 BASIC routines; only reset fixture and return trampoline patched.
`timescale 1ns/1ps
module tb_atlas_overlay_native_basic #(parameter integer PAGE_COUNT=2, parameter integer ARRAY_TEST=0, parameter integer STRING_TEST=0, parameter integer SLICE_TEST=0, parameter integer COMPARE_TEST=0, parameter integer INPUT_TEST=0, parameter integer PROMPT_TEST=0, parameter integer MOD_TEST=0, parameter integer STRING_INPUT_TEST=0, parameter integer VAL_TEST=0, parameter integer CONCAT_TEST=0);
    localparam integer ROM_WORDS=24576+PAGE_COUNT*8192;
    localparam [2:0] LOAD_PAGES=PAGE_COUNT;
    reg clk=0,rst=1,cpu_reset=1,host_hold=1;
    reg [4:0] cmd=0;
    reg [15:0] load_addr=0,load_data=0;
    wire ready,blocked,active,pending,load_fault,sel_fault,irq_fault;
    wire [15:0] written,verified,selector,instr,addr,dout;
    wire [2:0] pages;
    wire [1:0] selected;
    wire [14:0] pc;
    wire we,retire,read_intent;
    reg [15:0] rom[0:ROM_WORDS-1],ram[0:16383],source[0:2047];
    wire [15:0] din=addr==16'h64a0 ? selector:addr<16384?ram[addr]:16'hxxxx;
    atlas_instruction_overlay store(.clk(clk),.rst(rst),.cpu_reset(cpu_reset),
      .hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(LOAD_PAGES),
      .load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),
      .load_active(active),.verify_pending(pending),.loader_fault(load_fault),.written_words(written),
      .verified_words(verified),.published_pages(pages),.pc(pc),.instruction(instr),
      .selector_write(we&&addr==16'h64a0),.selector_wdata(dout),.selector_rdata(selector),
      .selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(1'b0),
      .irq_request(1'b0),.irq_vector(15'd0),.irq_forward(),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(
      .clk(clk),.rst(cpu_reset||blocked),.hold(1'b0),.instruction(instr),
      .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),
      .instruction_valid(),.mem_read_intent(read_intent),.mem_write_intent(),.retire(retire),.pc(pc),
      .irq_mode(1'b1),.irq_valid(1'b0),.irq_vector(15'd0),.irq_accept(),
      .irq_return_request(1'b0),.irq_return_commit(),.irq_context_valid());
    integer f,count,i,j,n,budget,status,result,nout,errline,nidx,ret,gate,cycles,total=0;
    integer reads=0,writes=0,idx_checks=0,retired=0,load_checks=0,selector_writes=0;
    reg[1023:0] romfile,fixture;
    reg[15:0] wordval;
    task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
    task command(input [4:0] c,input [15:0] a,d);
        begin cmd=c;load_addr=a;load_data=d;pulse;end
    endtask
    function gate_access;
        input [15:0] a;
        begin gate_access=(pc>=gate&&pc<gate+16&&(a==9998||a==16'h64a0));end
    endfunction
    always @(posedge clk)if(retire)begin
        retired=retired+1;
        if(!ready||blocked||instr!==rom[pc+(pc>=24576?8192*selected:0)])
            $fatal(1,"bad overlay fetch PC %h page %d",pc,selected);
        if(read_intent)begin
            if(!gate_access(addr)&&!((addr>=4096&&addr<4224)||(addr>=4224&&addr<4276)||
                 (addr>=4280&&addr<=4301)||(addr>=4320&&addr<4448)||(addr>=4450&&addr<=4475)||
                 (addr>=4480&&addr<=4485)||(addr>=4512&&addr<4576)||(addr>=4580&&addr<=4595)||
                 (addr>=4600&&addr<=4688)||(addr>=4800&&addr<4864)||(ARRAY_TEST&&addr>=4864&&addr<5728)||(STRING_TEST&&addr>=5728&&addr<5820)||(SLICE_TEST&&addr>=5820&&addr<5834)||(COMPARE_TEST&&addr>=5834&&addr<5847)||(INPUT_TEST&&addr>=5847&&addr<=5868)||(PROMPT_TEST&&addr>=5869&&addr<=5875)||(MOD_TEST&&addr==5876)||(CONCAT_TEST&&addr>=5887&&addr<=5899)||(VAL_TEST&&addr>=5887&&addr<=5895)||(STRING_INPUT_TEST&&((addr>=5877&&addr<=5886)||(addr>=5900&&addr<6144)))||(addr>=256&&addr<256+n&&addr<2304)||
                 (addr>=2304&&addr<2304+7*ram[4602]&&addr<4096)))
                $fatal(1,"overlay invalid BASIC read case %0d addr %h pc %h",i,addr,pc);
            reads=reads+1;
        end
        if(we)begin
            if(!gate_access(addr)&&!((addr>=4096&&addr<4276)||(addr>=4280&&addr<=4301)||
                 (addr>=4320&&addr<4448)||(addr>=4450&&addr<=4475)||
                 (addr>=4482&&addr<=4485)||(addr>=4512&&addr<4576)||(addr>=4580&&addr<=4595)||
                 (addr>=4601&&addr<=4688)||(addr>=4800&&addr<4864)||(ARRAY_TEST&&addr>=4864&&addr<5728)||(STRING_TEST&&addr>=5728&&addr<5820)||(SLICE_TEST&&addr>=5820&&addr<5834)||(COMPARE_TEST&&addr>=5834&&addr<5847)||(INPUT_TEST&&addr>=5847&&addr<=5868)||(PROMPT_TEST&&addr>=5869&&addr<=5875)||(MOD_TEST&&addr==5876)||(CONCAT_TEST&&addr>=5887&&addr<=5899)||(VAL_TEST&&addr>=5887&&addr<=5895)||(STRING_INPUT_TEST&&((addr>=5877&&addr<=5886)||(addr>=5900&&addr<6144)))||(addr>=2304&&addr<2304+7*ram[4602]&&addr<4096)||
                 (addr>=10240&&addr<10272)))
                $fatal(1,"overlay invalid BASIC write case %0d addr %h pc %h",i,addr,pc);
            if(addr==16'h64a0)begin
                if(dout!=1||!gate_access(addr))$fatal(1,"unexpected selector write");
                selector_writes=selector_writes+1;
            end else ram[addr]<=dout;
            writes=writes+1;
        end
    end
    initial begin
        if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
           !$value$plusargs("return_pc=%d",ret)||!$value$plusargs("gate=%d",gate))$fatal(1,"missing fixture arguments");
        $readmemh(romfile,rom);f=$fopen(fixture,"r");
        if(!f||$fscanf(f,"%d",count)!=1)$fatal(1,"bad fixture");
        pulse;rst=0;command(1,0,0);
        for(j=0;j<ROM_WORDS;j=j+1)begin
            command(2,j,rom[j]);if(written!=j+1||ready)$fatal(1,"staged write");load_checks=load_checks+1;
        end
        for(j=0;j<ROM_WORDS;j=j+1)begin
            command(4,j,rom[j]);if(!pending||ready)$fatal(1,"verify pending");load_checks=load_checks+1;
            command(0,0,0);if(verified!=j+1||ready)$fatal(1,"verify readback");load_checks=load_checks+1;
        end
        command(8,0,0);if(!ready||!blocked||pages!=LOAD_PAGES||load_fault)$fatal(1,"publish");
        cmd=0;host_hold=0;
        for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
        for(i=0;i<count;i=i+1)begin
            if($fscanf(f,"%d %d %d %d %d %d %d",n,budget,status,result,nout,errline,nidx)!=7)$fatal(1,"bad case");
            for(j=256;j<2304;j=j+1)ram[j]=16'hdead;
            for(j=0;j<n&&j<2048;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad source");
                ram[256+j]=wordval;source[j]=wordval;
            end
            if(ARRAY_TEST)for(j=4864;j<5728;j=j+1)ram[j]=16'hdead;
            if(STRING_TEST)for(j=5728;j<5820;j=j+1)ram[j]=16'hdead;
            if(SLICE_TEST)for(j=5820;j<5834;j=j+1)ram[j]=16'hdead;
            if(COMPARE_TEST)for(j=5834;j<5847;j=j+1)ram[j]=16'hdead;
            if(INPUT_TEST)for(j=5847;j<=5868;j=j+1)ram[j]=16'hdead;
            if(PROMPT_TEST)for(j=5869;j<=5875;j=j+1)ram[j]=16'hdead;
            if(MOD_TEST)ram[5876]=16'hdead;
            if(CONCAT_TEST)for(j=5887;j<=5899;j=j+1)ram[j]=16'hdead;
            if(VAL_TEST)for(j=5887;j<=5895;j=j+1)ram[j]=16'hdead;
            if(STRING_INPUT_TEST)begin for(j=5877;j<=5886;j=j+1)ram[j]=16'hdead;for(j=5900;j<6144;j=j+1)ram[j]=16'hdead;end
            ram[4480]=ret;ram[4481]=n;ram[4482]=0;ram[4483]=99;ram[4484]=99;ram[4485]=99;ram[4600]=budget;
            cpu_reset=1;pulse;cpu_reset=0;cycles=0;
            while(pc!==ret&&cycles<3000000)begin pulse;cycles=cycles+1;end
            if(pc!==ret||selected!=1||sel_fault||irq_fault||ram[9998]!==0||
                ram[4482]!==16'(status)||ram[4483]!==16'(result)||ram[4484]!==16'(nout)||ram[4485]!==16'(errline)||ram[4600]!==16'(budget))
                $fatal(1,"banked BASIC case %0d result %h %h %h %h expected %h %h %h %h pc%h page%0d",i,ram[4482],ram[4483],ram[4484],ram[4485],status,result,nout,errline,pc,selected);
            for(j=0;j<nout;j=j+1)if($fscanf(f,"%h",wordval)!=1||ram[4512+j]!==wordval)$fatal(1,"output mismatch");
            for(j=0;j<nout;j=j+1)if($fscanf(f,"%h",wordval)!=1||ram[4800+j]!==wordval)$fatal(1,"tag mismatch");
            for(j=0;j<nidx;j=j+1)begin
                if($fscanf(f,"%h",wordval)!=1||ram[2304+j]!==wordval)$fatal(1,"index mismatch");idx_checks=idx_checks+1;
            end
            for(j=0;j<n&&j<2048;j=j+1)if(ram[256+j]!==source[j])$fatal(1,"source changed");
            total=total+cycles;
        end
        if(selector_writes!=count)$fatal(1,"expected one gate per case");
        $fclose(f);
        $display("PASS exact partitioned BASIC actual synchronous CPU+overlay RTL %0d programs, %0d clocks, %0d retires, %0d guarded reads/%0d writes, %0d index words, %0d load checks",count,total,retired,reads,writes,idx_checks,load_checks);
        $finish;
    end
endmodule
