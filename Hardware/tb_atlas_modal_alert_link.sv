// AES1b exact linked IR2 shell key entry, native stage + protected installer.
// Seed completed GUI context explicitly; stop before renderer then exercise
// safe abort/return. Full draw/input/present is covered by functional+DOM.
`timescale 1ns/1ps
module tb_atlas_modal_alert_link;
    localparam N=90112, AW=$clog2(N+1);
    reg clk=0,rst=1,cpu_rst=1,host_hold=1,running=0;
    reg [4:0] cmd=0;reg [AW-1:0] load_addr=0;reg [15:0] load_data=0;
    wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
    wire [AW-1:0] written,verified;wire [3:0] published;wire [2:0] selected;
    wire [15:0] selector,inst,addr,alu,bank_data;wire [14:0] pc;
    wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
    wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;wire [15:0] qa,qd,sd,md;wire [25:0] ma;
    wire irq_forward,irq_accept,irq_return_commit,irq_context;
    reg [15:0] image[0:N-1],ram[0:32767],frames[0:8191],expected_frame[0:4095];
    reg [1023:0] romfile,fixture;
    reg pending=0,rv_q=0,err=0,saved_error=0;reg [15:0] rd_q=0,saved_read=0;
    integer delay_count=0,clocks=0,retired=0,checks=0,irq_count=0,irq_returns=0,irq_goal=0;
    integer entry_pc,draw_pc,abort_pc,return_pc,trap_pc,fail_pc,timer_pc;
    integer rows,f,i,j,k,sel,active,variant,inject,irq_n,trace_count,selector_writes,total_writes=0,total_reads=0,total_cycles=0,accepted=0,denied=0,failstop=0;
    integer count=85,offsets[0:84],steps,oldret,oldirq,oldcycles;
    wire irq_req=running&&irq_count<irq_goal&&!irq_context&&selected==5&&ram[3832]==1&&pc>=24576;
    wire irq_return=legacy_we&&addr==16'h6475&&alu==1;
    wire [15:0] local_data=addr==16'h64a0 ? selector : addr==16'h6474 ? {15'd0,irq_context} : ram[addr];
    atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(legacy_we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(hold),.instruction(inst),.mem_in(owned?bank_data:local_data),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
    atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
    atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
    assign mr=!pending&&!rv_q&&clocks%3!=0;assign rv=rv_q;assign re=err;
    task ck(input logic good,input string msg);begin checks++;if(good!==1'b1)$fatal(1,"%s case=%0d variant=%0d pc=%0d sel=%0d trace=%0d",msg,i,variant,pc,selected,trace_count);end endtask
    task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
    task command(input [4:0] op,input [AW-1:0] a,input [15:0] d);begin cmd=op;load_addr=a;load_data=d;tick;end endtask
    task load;begin command(1,0,0);for(integer n=0;n<N;n++)begin command(2,n,image[n]);ck(written==n+1&&!ready,"loaded");end
      for(integer n=0;n<N;n++)begin command(4,n,image[n]);ck(pending_verify,"verify pending");command(0,0,0);ck(verified==n+1&&!pending_verify&&!ready,"readback exact");end
      command(8,0,0);ck(ready&&blocked&&published==8&&!load_fault,"explicit eight page publish");cmd=0;host_hold=0;end endtask
    task start(input integer next_pc);begin ck(!hold&&!pending&&!rv_q&&!irq_context,"drained fixture PC placement");cpu.reg_pc=next_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;end endtask
    task run;begin steps=0;while(pc!==draw_pc&&pc!==return_pc&&pc!==trap_pc&&pc!==fail_pc&&!fault&&steps<500000)begin tick;steps++;end
      ck(steps<500000&&!load_fault&&!sel_fault&&!irq_fault,"bounded linked entry");total_cycles+=steps;end endtask
    function automatic [15:0] canary(input integer word);canary=16'hbabe^word;endfunction
    always @(posedge clk)begin
      clocks<=clocks+1;
      if(rst||cpu_rst)begin pending<=0;rv_q<=0;err<=0;end else begin
        if(mv&&mr)begin
          ck(running&&variant==0&&ram[3832]==1&&selected==5&&!irq_context,"only page5 modal installer peer");
          ck(ma[25:12]==211-active&&trace_count<2*count&&ma[11:0]==offsets[trace_count%count],"exact inactive-frame span");
          ck(mw==(trace_count<count)&&window.write_protect==!mw,"write then protected readback");
          k=(ma[25:12]-210)*4096+ma[11:0];
          if(mw)begin ck(md===expected_frame[ma[11:0]],"native fixed stage payload");frames[k]<=md;total_writes++;end else total_reads++;
          saved_read<=mw?0:frames[k];saved_error<=(inject==trace_count+1);trace_count++;
          pending<=1;delay_count<=2+clocks%3;
        end
        if(pending)begin if(delay_count>0)delay_count<=delay_count-1;else begin pending<=0;rv_q<=1;rd_q<=saved_read;err<=saved_error;end end
        if(rv_q&&rr)rv_q<=0;
      end
      if(running)begin
        if(hold)ck(!retire&&!legacy_we,"held core never retires");
        if(retire)begin retired++;ck(inst===image[pc+(pc>=24576?8192*selected:0)],"exact linked instruction");
          if(pc>=24576)ck(selected==5&&ram[3832]==1&&!irq_context,"page five lifetime");
          if(irq_context&&(ri||wi))ck(addr==21||addr==22||addr==25635||addr==25715||addr==25717,"timer private only");
        end
        if(irq_accept)irq_count<=irq_count+1;
        if(irq_return_commit)irq_returns<=irq_returns+1;
        if(legacy_we&&!owned)begin
          if(addr==16'h64a0)begin ck(!irq_context&&pc<24576,"selector only common foreground");selector_writes++;end
          else begin
            ck(addr==156||addr==3589||addr==3590||addr==9998||(addr>=3616&&addr<=3839)||(irq_context&&(addr==21||addr==22||addr==25635||addr==25715||addr==25717)),"bounded key/modal writes, no app/MMIO changes");
            if(addr==3725&&alu==1)ck(trace_count==2*count&&window.write_protect&&window.bank_index==14'h567,"receipt only after verified selector restoration");
            ram[addr]<=alu;
          end
        end
      end
    end
    initial begin
      if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("draw=%d",draw_pc)||!$value$plusargs("abort=%d",abort_pc)||!$value$plusargs("ret=%d",return_pc)||!$value$plusargs("trap=%d",trap_pc)||!$value$plusargs("fail=%d",fail_pc)||!$value$plusargs("timer=%d",timer_pc))$fatal(1,"args");
      $readmemh(romfile,image);tick;rst=0;load;
      f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",rows)!=1)$fatal(1,"fixture");
      for(j=0;j<4096;j++)if($fscanf(f,"%h",expected_frame[j])!=1)$fatal(1,"expected frame");
      ck(expected_frame[0]==4&&expected_frame[1]==49,"fixture exact bounded profile");
      for(j=0;j<36;j++)offsets[j]=j;for(j=36;j<85;j++)offsets[j]=260+j-36;
      for(i=0;i<rows;i++)begin
        cpu_rst=1;tick;cpu_rst=0;trace_count=0;selector_writes=0;
        if($fscanf(f,"%d %d %d %d %d",sel,active,variant,inject,irq_n)!=5)$fatal(1,"row");
        for(j=0;j<32768;j++)ram[j]=0;for(j=0;j<8192;j++)frames[j]=canary(j);
        ram[20]=2;ram[24]=1;ram[25]=142;ram[155]=14;ram[2785]=1;ram[2805]=2;ram[2806]=active;ram[3000]=1;ram[3610]=17;ram[3611]=17;ram[3590]=1;ram[13722]=0;ram[24709]=16'h8004;ram[25712]=1;ram[25713]=4;ram[25722]=timer_pc;
        case(variant)
          1:ram[9905]=1;
          2:ram[9926]=1;
          3:ram[3254]=1;
          4:ram[3527]=17;
          5:ram[25713]=1; // unsafe IRQ context rejects from page5
          6:ram[16'h620a]=1; // graphics device busy rejects from page5
          7:ram[25]=143; // unsupported key
          default:;
        endcase
        store.bank=sel;window.bank_index=14'h567;window.write_protect=1;
        oldret=retired;oldirq=irq_count;oldcycles=total_cycles;irq_goal=irq_count+irq_n;
        start(entry_pc);running=1;run;
        if(inject!=0)begin ck(fault&&pc!=draw_pc&&pc!=return_pc&&trace_count==inject&&ram[3725]!=1&&ram[3735]==0&&ram[3736]==0,"delayed failure no receipt");failstop++;end
        else if(variant!=0)begin ck(!fault&&pc==return_pc&&selected==sel&&trace_count==0&&ram[3832]==0&&ram[2806]==active&&ram[3590]==1,"refusal original app context");ck(selector_writes==((variant==5||variant==6)?2:0),"entry gate refusal scope");denied++;end
        else begin
          ck(pc==draw_pc&&!fault&&selected==5&&ram[3706]==1&&ram[3707]==1&&ram[3725]==1&&ram[3735]==1&&ram[3736]==211-active,"installed linked stage, no display change");
          ck(trace_count==170&&window.write_protect&&window.bank_index==14'h567&&ram[2806]==active&&ram[3590]==0&&ram[13744]==0,"verified exact inactive stage");
          for(j=0;j<85;j++)ck(frames[(1-active)*4096+offsets[j]]===expected_frame[offsets[j]],"actual exact content");
          // Explicit fixture simulates a known pre-display draw abort,
          // no renderer or real display ACK is fabricated.
          start(abort_pc);run;ck(pc==return_pc&&!fault&&selected==sel&&ram[3832]==0&&ram[3706]==0&&ram[3707]==1&&ram[3725]==0&&ram[3735]==0&&ram[3736]==0&&ram[2806]==active,"safe pre-presentation abort restores exact original selector");
          ck(selector_writes==2&&irq_count==oldirq+irq_n&&irq_count==irq_returns,"actual timer interrupts returned, exact selector entry/return");accepted++;
        end
        running=0;
        for(j=0;j<4096;j++)ck(frames[active*4096+j]===canary(active*4096+j),"active frame never touched");
        for(j=0;j<4096;j++)begin
          logic touched;touched=0;for(integer o=0;o<count;o++)if(j==offsets[o]&&o<trace_count)touched=1;
          if(touched)ck(frames[(1-active)*4096+j]===expected_frame[j],"exact acknowledged or attempted word");else ck(frames[(1-active)*4096+j]===canary((1-active)*4096+j),"untouched inactive tail");
        end
        ck(ram[3610]==17&&ram[3611]==17&&ram[2806]==active,"app owner/index unchanged");
        $display("AES1B_ROW %0d %0d %0d %0d %0d %0d %0d %0d",i,sel,variant,inject,trace_count,retired-oldret,irq_count-oldirq,total_cycles-oldcycles);
      end
      $display("PASS actual AES1b linked CPU/IR2/protected window %0d rows (%0d stage+abort,%0d denied,%0d failstop), %0d checks, %0d retires, %0d clocks, %0d writes,%0d reads, %0d timer returns",rows,accepted,denied,failstop,checks,retired,total_cycles,total_writes,total_reads,irq_returns);$finish;
    end
endmodule
