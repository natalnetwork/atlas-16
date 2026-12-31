// Actual synchronous Hack CPU + bank bridge + bank adapter, delayed
// synthetic four-bank DDR backing for the relocated ATX3 candidate.
// No full-top hardware/physical DDR claim.
`timescale 1ns/1ps
module tb_atx3_banked #(parameter RENDER_TEST=0, SNAPSHOT_TEST=0, SNAPSHOT_COLD=0);
  logic clk=0,rst=1,cpu_rst=1,loading=1;
  logic [14:0] pc;
  logic [15:0] inst,addr,alu,bank_data;
  logic hold,owned,fault,valid,ri,wi,retire,legacy_we;
  logic qv,qr,qw,sv,sr,se;
  logic [15:0] qa,qd,sd;
  logic mv,mr,mw,rv,rr,re;
  logic [25:0] ma,saved_addr;
  logic [15:0] md,rd,saved_data;
  logic pending=0,saved_write,saved_error;
  integer delay_count=0,clock_count=0,reads=0,writes=0,retired=0;
  reg [15:0] localram[0:16383],external[0:16383];
  wire [15:0] local_data=addr<16384 ? localram[addr] : text_select ? text_rdata :
    (RENDER_TEST && addr==24709 ? 16'h8000 : 16'hxxxx);
  logic rendering=0,pixel_clk=0,pixel_rst=1;
  wire text_select=RENDER_TEST && rendering && addr>=24704 && addr<=24707;
  wire [15:0] text_rdata,stage_data;
  wire stage_start,stage_put,stage_commit,stage_abort,stage_ready,put_ready,pending_text,reject_text;
  wire [11:0] stage_count;
  wire front_valid,front_bank;
  integer snapshot_dump=0;
  reg [1023:0] snapshot_dump_file;
  integer snapshot_pc,snapshot_end_pc,snapshot_capture,snapshot_checks=0,snapshot_count=0,snapshot_retires=0,event_retires_expected,event_retires_before,cycle_pairs=0;
  reg [15:0] expected_snapshot[0:511];
  wire snapshot_exec=SNAPSHOT_TEST && pc>=snapshot_pc && pc<snapshot_end_pc;
  integer text_pc,render_status,render_count=0,cell_checks=0,puts=0,starts=0,commits=0;
  reg [15:0] expected_cells[0:3603];
  reg [1023:0] fontfile;
  generate if(RENDER_TEST)begin:text_test
    always #0.7 pixel_clk=~pixel_clk;
    atlas_854_text_mmio regs(.clk(clk),.rst(rst),.cpu_select(text_select),
      .cpu_write(legacy_we),.cpu_addr(addr[1:0]),.cpu_wdata(alu),.cpu_rdata(text_rdata),
      .stage_start(stage_start),.stage_put(stage_put),.stage_commit(stage_commit),
      .stage_abort(stage_abort),.stage_data(stage_data),.stage_ready(stage_ready),
      .put_ready(put_ready),.pending(pending_text),.reject(reject_text),.stage_count(stage_count));
    atlas_720_text_mode #(.FONT_FILE("atlas_native12x21.hex")) plane(
      .sys_clk(clk),.sys_rst(rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
      .stage_start(stage_start),.stage_put(stage_put),.stage_commit(stage_commit),
      .stage_abort(stage_abort),.stage_data(stage_data),.stage_ready(stage_ready),
      .put_ready(put_ready),.pending(pending_text),.reject(reject_text),.stage_count(stage_count),
      .front_valid(front_valid),.front_bank(front_bank));
    always @(posedge clk) if(!rst)begin
      if(stage_start)begin
        if(!stage_ready || puts!=0) $fatal(1,"bad text START");
        starts=starts+1;
      end
      if(stage_put)begin
        if(!put_ready||puts>=3604||stage_data!==expected_cells[puts])
          $fatal(1,"text stage word %d app %d event %d actual=%h expected=%h",puts,i,k,stage_data,expected_cells[puts]);
        puts=puts+1;cell_checks=cell_checks+1;
      end
      if(stage_commit)begin
        if(puts!=3604||stage_count!=3604) $fatal(1,"bad text commit");
        commits=commits+1;puts=0;
      end
      if(stage_abort||reject_text)$fatal(1,"unexpected text rejection");
    end
    task check_front;
      integer c;
      begin
        for(c=0;c<3604;c=c+1)begin
          if((front_bank?plane.text1[c]:plane.text0[c])!==expected_cells[c])
            $fatal(1,"published cell mismatch %d",c);
          cell_checks=cell_checks+1;
        end
      end
    endtask
  end endgenerate
  integer f,apps,i,j,k,l,n,mem,nevents,kind,mode,val,want,committed,bank,marker,inject;
  integer load_pc,event_pc,init_pc,ret,active,cycles,total,event_count,ext_index,cap,banknum;
  reg [1023:0] romfile,fixture;
  reg [15:0] wordval;
  hack_rom rom(.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
  hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(rst|cpu_rst),
    .hold(hold),.instruction(inst),.mem_in(owned?bank_data:local_data),
    .mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),.instruction_valid(valid),
    .mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc));
  atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),
    .instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),
    .mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),
    .req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),
    .rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
  atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),
    .cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),
    .cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),
    .mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),
    .mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
  assign mr=!pending && !rv && clock_count%3!=0;
  function automatic logic code_address(input logic [15:0] a);
   begin code_address=(a>=14752 && a<14752+(n<1632?n:1632)) ||
     (n>1632 && a>=2368 && a<2368+n-1632);end
  endfunction
  task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
  task run;
    begin
      cpu_rst=1; pulse;cpu_rst=0;
      cycles=0;
      while(pc!==ret && !fault && cycles<12000000) begin pulse;cycles=cycles+1;end
      if(inject) begin
        if(!fault || pc===ret) $fatal(1,"expected bank fail-stop app=%d event=%d",i,k);
      end else if(pc!==ret || fault) $fatal(1,"banked guest timeout/fault app=%d event=%d pc=%h",i,k,pc);
      total=total+cycles;
    end
  endtask
  always @(posedge clk) begin
    clock_count<=clock_count+1;
    if(rst) begin pending<=0;rv<=0;rd<=0;re<=0;end
    else begin
      if(mv&&mr) begin
        banknum=ma[25:12];cap=(banknum<210)?64+mem:3764;
        if(SNAPSHOT_COLD && snapshot_exec && (mw || banknum!=208+active || !window.write_protect))$fatal(1,"cold capture external ownership");
        if(rendering && (mw || banknum!=210+active || !window.write_protect))$fatal(1,"renderer window ownership");
        if(loading || banknum<208 || banknum>211 || ma[11:0]>=cap) $fatal(1,"external bounds %h",ma);
        if(mw && (banknum!=(208+1-active) && banknum!=(210+1-active))) $fatal(1,"active bank write %h",ma);
        if(!mw && (banknum==(208+active) || banknum==(210+active)) && !window.write_protect) $fatal(1,"active read without WP");
        if(mw && window.write_protect) $fatal(1,"protected backend write");
        pending<=1;saved_addr<=ma;saved_write<=mw;saved_data<=md;
        saved_error<=(inject==1 && mw && banknum==(208+1-active) && ma[11:0]==3) ||
          (SNAPSHOT_COLD && inject==2 && !mw && banknum==208+active && ma[11:0]==64);
        delay_count<=2+(clock_count%3);
        if(mw)writes<=writes+1;else reads<=reads+1;
      end
      if(pending) begin
        if(delay_count>0)delay_count<=delay_count-1;
        else begin
          pending<=0;rv<=1;re<=saved_error;
          ext_index=(saved_addr[25:12]-208)*4096+saved_addr[11:0];
          rd<=external[ext_index];
          if(saved_write&&!saved_error)external[ext_index]<=saved_data;
        end
      end
      if(rv&&rr)rv<=0;
    end
    if(!rst&&!cpu_rst) begin
      if(retire)begin
        retired<=retired+1;
        if(snapshot_exec)snapshot_retires<=snapshot_retires+1;
      end
      if(hold&&(retire||legacy_we))$fatal(1,"retire during hold");
      if(SNAPSHOT_COLD && snapshot_exec && !owned && addr>=256 && addr<320+mem && ((retire&&ri)||legacy_we))$fatal(1,"cold capture accessed local event workspace");
      // Even a write suppressed by the adapter would violate the
      // trusted native owner's invariant if aimed at a published bank.
      if(qv&&qr&&qw&&qa[15:12]==4'h7&&
        (window.bank_index==208+active||window.bank_index==210+active))
        $fatal(1,"attempted active write");
      if(retire&&ri&&!owned&&!(addr==143 ||
        (SNAPSHOT_TEST && addr==3735) || (snapshot_exec && (addr==155||addr==2785||addr==2804||addr==2805||addr==2806||addr==3527||addr==3529||addr==3610||addr==3611||(addr>=3732&&addr<=(SNAPSHOT_COLD?3755:3752))||(addr>=256&&addr<=1343))) ||
        (rendering&&(addr==20||addr==2785||addr==2805||addr==2806||addr==24709||text_select||
         (addr>=2928&&addr<2998)||(addr>=10000&&addr<13604)||(addr>=13609&&addr<=13613))) || (loading&&(addr==20||addr==44||addr==131||
        (addr>=4096&&addr<4096+n)||(addr>=2784&&addr<2794))) ||
        (!loading&&(addr==20||addr==2785||code_address(addr)||(addr>=2800&&addr<2850)||
          (addr>=2850&&addr<2914)||(addr>=2914&&addr<2917)||(addr>=256&&addr<320+mem)))))
        $fatal(1,"local read addr=%h pc=%h loading=%d app=%d event=%d",addr,pc,loading,i,k);
      if(legacy_we&&!owned) begin
        if(!((snapshot_exec && ((addr>=3738&&addr<=(SNAPSHOT_COLD?3755:3752))||(addr>=5500&&addr<=6011))) || (rendering&&(text_select||(addr>=2929&&addr<2998)||(addr>=10000&&addr<13604)||(addr>=13609&&addr<=13613)))||
          (loading&&((addr>=2785&&addr<2794)||code_address(addr)))||
          (!loading&&((addr>=2804&&addr<2850)||(addr>=2850&&addr<2914)||(addr>=2914&&addr<2917)||(addr>=256&&addr<320+mem)))))
          $fatal(1,"local write addr=%h pc=%h app=%d event=%d",addr,pc,i,k);
        if(!text_select)localram[addr]<=alu;
      end
    end
  end
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
       !$value$plusargs("return_pc=%d",ret)||!$value$plusargs("load_pc=%d",load_pc)||
       !$value$plusargs("event_pc=%d",event_pc)||!$value$plusargs("init_pc=%d",init_pc))$fatal(1,"missing fixture arguments");
    if(SNAPSHOT_TEST && (!$value$plusargs("snapshot_pc=%d",snapshot_pc)||!$value$plusargs("snapshot_end_pc=%d",snapshot_end_pc)))$fatal(1,"missing snapshot entry");
    if(SNAPSHOT_COLD && $value$plusargs("snapshot_dump=%s",snapshot_dump_file))begin
      snapshot_dump=$fopen(snapshot_dump_file,"w");if(!snapshot_dump)$fatal(1,"snapshot dump open failed");
    end
    if(RENDER_TEST && !$value$plusargs("text_pc=%d",text_pc))$fatal(1,"missing text entry");
    $readmemh(romfile,rom.rom_mem);
    f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",apps)!=1)$fatal(1,"bad fixture");
    total=0;event_count=0;inject=0;
    for(i=0;i<apps;i=i+1) begin
      rst=1;cpu_rst=1;pixel_rst=1;pulse;rst=0;inject=0;loading=1;active=0;
      for(j=0;j<16384;j=j+1)begin localram[j]=16'hdead;external[j]=16'hdead;end
      if($fscanf(f,"%d %d %d",n,mem,nevents)!=3||n<12||n>2048||mem<1||mem>2048)$fatal(1,"bad header");
      for(j=0;j<n;j=j+1)begin if($fscanf(f,"%h",wordval)!=1)$fatal(1,"bad word");localram[4096+j]=wordval;end
      // Initialize actual selector using actual CPU, not a hierarchy write.
      localram[143]=init_pc;run;
      if(window.bank_index!=14'h567||!window.write_protect)$fatal(1,"bank init");
      localram[20]=2;localram[44]=12;localram[131]=2*n;localram[2784]=ret;localram[143]=load_pc;run;
      if(localram[2785]!==1)$fatal(1,"loader failed app %d",i);
      for(j=0;j<n;j=j+1)
        if((j<1632?localram[14752+j]:localram[2368+j-1632])!==localram[4096+j])$fatal(1,"split copy mismatch");
      for(j=4096;j<6144;j=j+1)localram[j]=16'hdead;
      loading=0;localram[2805]=0;localram[2806]=0;localram[143]=event_pc;
      for(k=0;k<nevents;k=k+1)begin
        if($fscanf(f,"%d %d %d %d %d %d %d %d",kind,mode,val,want,committed,bank,marker,inject)!=8)$fatal(1,"bad event");
        localram[20]=marker;localram[2800]=ret;localram[2801]=kind;localram[2802]=mode;localram[2803]=val;
        if(SNAPSHOT_TEST)begin
          // A test fixture supplies only authority, never the document or
          // copied state. Capture is requested before the actual event.
          localram[155]=14;localram[3527]=77;localram[3610]=77;localram[3611]=77;localram[3529]=mode;
          localram[3732]=1;localram[3733]=k+1;localram[3734]=0;localram[3738]=0;
          if($fscanf(f,"%d %d",snapshot_capture,event_retires_expected)!=2)$fatal(1,"missing snapshot request");
          localram[3735]=snapshot_capture;
          for(l=5500;l<=6011;l=l+1)localram[l]=16'hdead;
        end
        active=localram[2806];event_retires_before=retired;run;
        if(SNAPSHOT_COLD && !inject)begin
          if(retired-event_retires_before!=event_retires_expected)$fatal(1,"cold capture ordinary event retire count changed actual=%d expected=%d",retired-event_retires_before,event_retires_expected);
          cycle_pairs=cycle_pairs+1;
        end
        if(localram[2804]!==want||localram[2805]!==committed||localram[2806]!==bank)$fatal(1,"committed result mismatch app=%d event=%d actual %d %d %d expected %d %d %d",i,k,localram[2804],localram[2805],localram[2806],want,committed,bank);
        if(!inject&&(window.bank_index!=14'h567||!window.write_protect))$fatal(1,"bank not restored");
        for(l=0;l<64+mem;l=l+1)
          if($fscanf(f,"%h",wordval)!=1||external[bank*4096+l]!==wordval)$fatal(1,"state mismatch app=%d event=%d word=%d",i,k,l);
        for(l=0;l<3764;l=l+1)
          if($fscanf(f,"%h",wordval)!=1||external[(2+bank)*4096+l]!==wordval)$fatal(1,"frame mismatch app=%d event=%d word=%d",i,k,l);
        if(SNAPSHOT_TEST)begin
          if(SNAPSHOT_COLD && (snapshot_capture==1||snapshot_capture==3) && want==1)begin
            // The previous local work copy is deliberately invalidated.
            // A cold save may read only the committed protected bank.
            for(l=256;l<320+mem;l=l+1)localram[l]=16'hdead;
            active=bank;localram[143]=snapshot_pc;
            if(snapshot_capture==3)inject=2;
            run;
            if(snapshot_capture==3)begin
              if(!fault||window.bank_index!=208+bank||!window.write_protect||localram[3738]!==0)$fatal(1,"cold capture read failure did not fail closed");
            end else if(window.bank_index!=14'h567||!window.write_protect)$fatal(1,"cold capture bank not restored");
            for(l=256;l<320+mem;l=l+1)if(localram[l]!==16'hdead)$fatal(1,"cold capture disturbed local work state");
            localram[143]=event_pc;
          end
          for(l=0;l<512;l=l+1)if($fscanf(f,"%h",expected_snapshot[l])!=1)$fatal(1,"missing packed words");
          if(snapshot_capture==1 && want==1)begin
            if(localram[3738]!==1||localram[3739]!==external[bank*4096]||localram[3740]!==77||localram[3741]!==k+1||localram[3742]!==0||localram[3743]!==mode||localram[3744]!==bank)$fatal(1,"missing or incorrect snapshot committed metadata event=%d",k);
            for(l=0;l<512;l=l+1)begin
              if(localram[5500+l]!==expected_snapshot[l])$fatal(1,"snapshot byte mismatch event=%d word=%d",k,l);
              snapshot_checks=snapshot_checks+1;
            end
            if(snapshot_dump)begin
              $fwrite(snapshot_dump,"%04x %04x %04x %04x %04x %04x\n",localram[3741],localram[3742],localram[3739],localram[3740],localram[3743],localram[3744]);
              for(l=0;l<512;l=l+1)$fwrite(snapshot_dump,"%04x ",localram[5500+l]);
              $fwrite(snapshot_dump,"\n");
            end
            snapshot_count=snapshot_count+1;
          end else if(SNAPSHOT_COLD && snapshot_capture==3)begin
            if(localram[3738]!==0)$fatal(1,"failed cold capture published marker");
            for(l=5500;l<=6011;l=l+1)if(localram[l]!==0)$fatal(1,"failed cold capture did not leave zero output");
          end else begin
            if(localram[3738]!==0)$fatal(1,"snapshot published on failed or unrequested event");
            for(l=5500;l<=6011;l=l+1)if(localram[l]!==16'hdead)$fatal(1,"unexpected snapshot writes");
          end
        end
        event_count=event_count+1;
        if(RENDER_TEST)begin
          if($fscanf(f,"%d",render_status)!=1)$fatal(1,"missing text status");
          if(render_status==0)for(l=0;l<3604;l=l+1)
            if($fscanf(f,"%h",expected_cells[l])!=1)$fatal(1,"missing text cell");
          if(render_status>=0)begin
            active=bank;rendering=1;localram[143]=text_pc;localram[2928]=ret;
            run;
            if(localram[2929]!==render_status)$fatal(1,"render status actual=%d expected=%d",localram[2929],render_status);
            if(window.bank_index!=14'h567||!window.write_protect)$fatal(1,"render bank not restored");
            if(render_status==0)begin
              for(l=0;l<3604;l=l+1)begin
                if(localram[10000+l]!==expected_cells[l])$fatal(1,"shadow mismatch");
                cell_checks=cell_checks+1;
              end
              // First commit: pixel reset holds acknowledgment back. A
              // second call must return busy without opening a new stage.
              if(pixel_rst)begin
                if(!pending_text)$fatal(1,"missing pending text");
                run;if(localram[2929]!==1||!pending_text)$fatal(1,"busy renderer");
                pixel_rst=0;
              end
              cpu_rst=1;
              cycles=0;
              while(!stage_ready&&cycles<2000000)begin pulse;cycles=cycles+1;end
              if(!stage_ready||!front_valid)$fatal(1,"text publication timeout");
              text_test.check_front;
              render_count=render_count+1;
            end
            rendering=0;localram[143]=event_pc;
          end
        end
      end
    end
    $fclose(f);if(snapshot_dump)$fclose(snapshot_dump);
    $display("PASS banked ATX3 synchronous CPU/bridge/window %0d images %0d events, %0d clocks, %0d retires, %0d external reads %0d writes, %s",apps,event_count,total,retired,reads,writes, RENDER_TEST ? "renderer fixture" : "injected fail-stop");
    if(SNAPSHOT_COLD)$display("PASS cold snapshot %0d ordinary event retirements unchanged",cycle_pairs);
    if(SNAPSHOT_TEST)$display("PASS actual YIELD snapshot %0d captures, %0d exact packed words, %0d serializer retires",snapshot_count,snapshot_checks,snapshot_retires);
    if(RENDER_TEST)begin
      if(starts!=commits||commits!=render_count)$fatal(1,"unexpected text publication count");
      $display("PASS native ATX3 TEXT actual CPU/bank/window/MMIO/720p plane %0d accepted frames, %0d exact cell checks",render_count,cell_checks);
    end
    $finish;
  end
endmodule
