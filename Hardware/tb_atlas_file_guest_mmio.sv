`timescale 1ns/1ps
// Source-only CPU + host peer. No physical aperture. Go flag and frame
// initial RAM loads are the test's explicit substitute for a linked SYS caller.
module tb_atlas_file_guest_mmio;
    reg clk=0,rst=1,cpu_rst=1,run_cpu=0;
    reg plus=1,service=1,irq_context=0;
    reg live=0,recovered=0,arm=0,revoke=0;
    reg [63:0] live_boot=0,live_lease=0,hboot=0,hlease=0;
    reg [15:0] live_owner=0,hwd=0;
    reg [31:0] hid=0;
    reg hc=0,hio=0,hiow=0;
    reg [2:0] hcmd=0;
    reg direct=0,dr=0,dw=0,dret=0;
    reg [2:0] doff=0;
    reg [15:0] dwd=0;
    wire armed,req_valid,arm_ready,fenced,hrdy,hcmd_ready,hrvalid,hrej;
    wire [63:0] boot,lease; wire [15:0] owner,hrd,mmio_data;
    wire [31:0] rid;wire [2:0] state;
    wire [8:0] cpu_words,host_words;
    wire [15:0] addr,alu,inst;wire [14:0] pc;
    wire we,ri,wi,retire,valid;
    reg [15:0] rom[0:32767],ram[0:16383];reg[15:0] sync_inst=0;
    wire select=addr>=16'h66c0&&addr<=16'h66c7;
    assign inst=sync_inst;
    always @(posedge clk)begin
       sync_inst<=rom[pc];
       if(we&&addr<16384)ram[addr]<=alu;
    end
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(cpu_rst||rst),.hold(!run_cpu),.instruction(inst),
       .mem_in(select?mmio_data:(addr<16384?ram[addr]:16'd0)),.mem_out(alu),.mem_addr(addr),.mem_write(we),
       .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),
       .irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_accept(),.irq_return_request(1'b0),
       .irq_return_commit(),.irq_context_valid());
    atlas_file_guest_mmio dut(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(plus),
       .service_active(service),.irq_context(irq_context),
       .cpu_select(direct?1'b1:select),.cpu_retire(direct?dret:retire),
       .cpu_read_intent(direct?dr:ri),.cpu_write_intent(direct?dw:wi),
       .cpu_offset(direct?doff:addr[2:0]),.cpu_wdata(direct?dwd:alu),.cpu_rdata(mmio_data),
       .trusted_live(live),.trusted_arm_valid(arm),.trusted_recovered(recovered),
       .trusted_boot(live_boot),.trusted_lease(live_lease),.trusted_owner(live_owner),
       .trusted_revoke(revoke),.trusted_arm_ready(arm_ready),
       .armed(armed),.state_code(state),.fenced(fenced),.req_valid(req_valid),
       .req_boot(boot),.req_lease(lease),.req_owner(owner),.req_id(rid),.cpu_words(cpu_words),
       .host_cmd_valid(hc),.host_cmd(hcmd),.host_boot(hboot),.host_lease(hlease),.host_id(hid),.host_cmd_ready(hcmd_ready),
       .host_io_valid(hio),.host_io_write(hiow),.host_wdata(hwd),.host_io_ready(hrdy),.host_rvalid(hrvalid),.host_rdata(hrd),
       .host_rejected(hrej),.host_words(host_words));
    integer retires=0,guest_cmds=0,guest_writes=0,guest_fetches=0,guest_reads=0,clocks=0;
    always @(posedge clk)begin
       clocks++;
       if(retire)begin
          retires++;
          if(select&&wi&&!ri)case(addr[2:0])
            0:guest_cmds++;2:guest_writes++;3:guest_fetches++;default:;
          endcase
          if(select&&ri&&!wi&&addr[2:0]==4)guest_reads++;
       end
       if(we&&!retire)$fatal(1,"nonretired write");
       if(run_cpu&&retire&&inst!==rom[pc])$fatal(1,"wrong instruction");
    end
    task tick;begin #5;clk=1;#5;clk=0;#1;end endtask
    reg[1023:0] romfile;
    integer rc,k,n;
    reg [63:0] op,a,b,c;
    reg [15:0] data;
    initial begin
       if(!$value$plusargs("rom=%s",romfile))$fatal(1,"ROM arg");
       for(k=0;k<32768;k++)rom[k]=0;
       for(k=0;k<16384;k++)ram[k]=0;
       $readmemh(romfile,rom);
       repeat(3)tick;rst=0;cpu_rst=0;
       rc=$fscanf(32'h80000000,"%h %h %h %h",op,a,b,c);
       while(rc==4)begin
         data=0;
         case(op)
           0:begin live=1;live_boot=a;live_lease=b;live_owner=c[15:0];recovered=c[16];arm=1;tick;end
           1:begin // execute real CPU until queued, done or bounded steps
              run_cpu=1;n=0;
              while(n<a&&(!b[0]||!req_valid)&&(!b[1]||ram[11]==0))begin tick;n++;end
              run_cpu=0;
           end
           2:begin if(a>=282)$fatal(1,"bad initial frame data");ram[4096+a]=b[15:0];end
           3:begin if(ram[10]!=0)$fatal(1,"old go");ram[11]=0;ram[10]=1;end
           4:begin hboot=a;hlease=b;hid=c[31:0];tick;end
           5:begin hc=1;hcmd=a[2:0];tick;end
           6:begin hio=1;hiow=0;tick;end
           7:begin hio=1;hiow=1;hwd=a[15:0];tick;end
           8:begin live=a[0];service=a[1];plus=a[2];irq_context=a[3];revoke=a[4];tick;end
           9:begin cpu_rst=1;tick;cpu_rst=0;end
           10:begin if(a>=16384)$fatal(1,"bad RAM read");data=ram[a];end
           11:begin direct=1;doff=a[2:0];dret=a[3];dr=a[4];dw=a[5];dwd=b[15:0];#1;data=mmio_data;tick;end
           12:begin live_owner=a[15:0];tick;end
           13:begin tick;end
           default:$fatal(1,"bad fixture operation");
         endcase
         $display("R %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",state,armed,fenced,req_valid,rid,boot,lease,owner,hrej,hrvalid,hrd,cpu_words,host_words,data,ram[11],retires,guest_cmds,guest_writes,guest_fetches,guest_reads,clocks);
         $fflush();
         arm=0;recovered=0;revoke=0;hc=0;hio=0;direct=0;dr=0;dw=0;dret=0;
         rc=$fscanf(32'h80000000,"%h %h %h %h",op,a,b,c);
       end
       $finish;
    end
endmodule
