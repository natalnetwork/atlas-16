// DOS1f4b2b: actual CPU, wide instruction store and protected record bank.
// Trusted fixture supplies the completed app/metadata proof context; the
// independent actual shell/loader/host test supplies its provenance.
`timescale 1ns/1ps
module tb_atlas_dos_owner_publish #(parameter integer CRC_OBSERVE=0,CRC_PRESENT=0,CRC_FAULT=0);
    localparam N=90112, AW=$clog2(N+1), PW=4, BW=3;
    localparam STATE=3521,COUNT=3522,BUSY=3526,LEASE=3250,AUTH=3527,REQUEST=3528,AMODE=3529,ACTIVE=3610,HIGH=3611;
    localparam QREQ=3300,QOUT=3230,QMOUNT=3341,QCOUNT=3342;
    logic clk=0,rst=1,cpu_rst=1,host_hold=1,running=0;
    logic [4:0] cmd=0;logic [AW-1:0] load_addr=0;logic [15:0] load_data=0,hal_status=1;
    wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
    wire [AW-1:0] written,verified;wire [PW-1:0] published;wire [BW-1:0] selected;
    wire [15:0] selector,inst,addr,alu,bank_data;wire [14:0] pc;
    wire hold,owned,fault,valid,ri,wi,retire,legacy_we;
    wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;wire [15:0] qa,qd,sd,md;wire [25:0] ma;
    reg [15:0] image[0:N-1],ram[0:16383],records[0:4095],head[0:4];
    reg [1023:0] romfile,fixture;
    reg pending=0,rv_q=0;reg [15:0] rd_q=0;reg [25:0] saved_addr;
    integer delay_count=0,clocks=0,reads=0,retired=0,checks=0,irq_count=0,irq_returns=0,wide_switch=0;
    integer entry_pc,return_pc,read_pc,commit_pc,timer_pc,owner_stop,phase_trap,restore_pc,restore_done,qentry,qreturn,toggle_pc;
    integer kind,count,sel,owner,mode,rows,f,i,j,oldreads,oldirq,oldswitch,oldret,oldclocks,commit_writes,positive=0;
    logic publishing=0,querying=0,inject_irq=0,flip_owner=0,flip_lease=0;
    // Same selected, retired-write and IRQ-isolation contract as actual
    // opt-in top; this fixture uses a separate eight-page instruction
    // store and protected-memory peer, not the physical board top.
    wire irq_forward,irq_accept,irq_return_commit,irq_context;
    wire crc_select=CRC_PRESENT&&!rst&&!cpu_rst&&!blocked&&!irq_context&&
                    !owned&&addr>=16'h6600&&addr<=16'h6607;
    wire crc_write=crc_select&&legacy_we&&retire;
    wire [15:0] crc_raw,crc_rdata;
    wire crc_busy,crc_clean;
    integer crc_soft_pc=0,crc_cap_reads=0,crc_ctrl_writes=0,crc_data_writes=0,
            crc_status_reads=0,crc_result_reads=0,crc_fallbacks=0,crc_expected=0,crc_input_index=0;
    generate if(CRC_PRESENT)begin:crc_candidate
        wire [2:0] off=crc_write&&ri?3'd7:addr[2:0];
        reg [1:0] session_reads=0;
        atlas_crc32_mmio mmio(.clk(clk),.rst(rst||cpu_rst||blocked),.enable(1'b1),
            .select(crc_select),.write(crc_write),.offset(off),.wdata(alu),.rdata(crc_raw));
        assign crc_busy=mmio.busy;
        assign crc_clean=!mmio.busy&&!mmio.active&&!mmio.fault&&mmio.accepted==0;
        always @(posedge clk)begin
            if(rst||cpu_rst||blocked||(crc_write&&addr==16'h6601))session_reads<=0;
            else if(crc_select&&retire&&ri&&!wi&&(addr==16'h6604||addr==16'h6605))session_reads<=session_reads+1'b1;
        end
        // Explicit fixture-only errors; no mutation to the actual endpoint.
        assign crc_rdata=CRC_FAULT==1&&addr==16'h6602&&crc_raw[12:8]==1 ? 16'h0102 :
                         CRC_FAULT==2&&addr==16'h6604 ? crc_raw^16'h0001 :
                         CRC_FAULT==3&&addr==16'h6602&&crc_raw[12:8]==1 ? 16'h0201 :
                         CRC_FAULT==4&&addr==16'h6602&&session_reads==2 ? 16'h0008 : crc_raw;
    end else begin:crc_absent
        assign crc_raw=0;assign crc_rdata=0;assign crc_busy=0;assign crc_clean=1;
    end endgenerate
    wire [15:0] local_data=addr<16384 ? ram[addr] : (addr==16'h64a0 ? selector : addr==16'h6481 ? hal_status : crc_select ? crc_rdata : 16'd0);
    wire irq_req=running&&inject_irq&&irq_count==oldirq&&!irq_context&&selected==4&&ram[BUSY]==1&&
                 (!CRC_OBSERVE||(CRC_PRESENT?crc_busy:pc==crc_soft_pc));
    wire irq_return=legacy_we&&addr==16'd25717&&alu==1;
    atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(legacy_we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
    hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(hold),.instruction(inst),.mem_in(owned?bank_data:local_data),.mem_out(alu),.mem_addr(addr),.mem_write(legacy_we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
    atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
    atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
    assign mr=!pending&&!rv_q&&clocks%3!=0;assign rv=rv_q;assign re=0;
    task ck(input logic ok,input string msg);checks++;if(ok!==1'b1)$fatal(1,"%s case=%0d kind=%0d pc=%0d sel=%0d marker=%0d",msg,i,kind,pc,selected,ram[LEASE+4]);endtask
    task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
    task command(input [4:0] op,input [AW-1:0] a,input [15:0] d);begin cmd=op;load_addr=a;load_data=d;tick;end endtask
    task load;begin command(1,0,0);for(integer k=0;k<N;k++)begin command(2,k,image[k]);ck(written==k+1&&!ready,"loaded");end
      for(integer k=0;k<N;k++)begin command(4,k,image[k]);ck(pending_verify,"verify pending");command(0,0,0);ck(verified==k+1&&!pending_verify&&!ready,"verified");end
      command(8,0,0);ck(ready&&blocked&&published==8&&!load_fault,"explicit eight pages");cmd=0;host_hold=0;cpu_rst=0;end endtask
    task start(input integer entry);begin ck(!hold&&!pending&&!rv_q&&!irq_context,"drained fixture PC placement");cpu.reg_pc=entry;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;end endtask
    task run(input integer target);integer steps;begin steps=0;while(pc!==target&&!fault&&steps<10000000)begin tick;steps++;end ck(pc==target&&steps<10000000&&!fault&&!sel_fault&&!irq_fault&&!load_fault,"bounded native target");end endtask
    always @(posedge clk)begin
      clocks<=clocks+1;
      if(rst)begin pending<=0;rv_q<=0;end else begin
        if(mv&&mr)begin
          ck(running&&!mw&&window.write_protect&&ma[25:12]==218,"only protected metadata read");
          if(publishing)begin ck(selected==4&&pc==read_pc+2&&ram[STATE]==4&&ram[LEASE+4]==6&&ram[3525]==11&&ma[11:0]==reads-oldreads&&ma[11:0]<16*count,"exact ordered native reread");end
          else ck(querying&&ram[STATE]==2&&ram[LEASE+4]==1&&ma[11:4]==ram[3329],"owner query protected record");
          if(publishing&&ma[11:0]==5&&flip_owner)begin flip_owner=0;ram[ACTIVE]<=ram[ACTIVE]^16'h0100;end
          if(publishing&&ma[11:0]==5&&flip_lease)begin flip_lease=0;ram[LEASE+3]<=ram[LEASE+3]^16'h0001;end
          saved_addr<=ma;pending<=1;delay_count<=2+clocks%3;reads<=reads+1;
        end
        if(pending)begin if(delay_count>0)delay_count<=delay_count-1;else begin pending<=0;rv_q<=1;rd_q<=records[saved_addr[11:0]];end end
        if(rv&&rr)rv_q<=0;
      end
      if(running)begin
        if(retire)begin retired<=retired+1;ck(inst===image[pc+(pc>=24576?8192*selected:0)],"exact fetched instruction");
          if(legacy_we&&addr==16'h64a0&&(alu==4||selected==4))begin ck(publishing&&ram[3525]==11&&((alu==4&&selected==3)||(alu==3&&selected==4)),"checked cold selector entry/return");wide_switch<=wide_switch+1;end
          if(CRC_OBSERVE)begin
            if(irq_context&&(ri||wi))ck(addr==21||addr==22||addr==25635||addr==25715||addr==25717,
                "actual timer ISR never touches CRC/scratch/foreign device");
            if(publishing&&selected==4&&pc==crc_soft_pc)crc_fallbacks++;
            if((ri||wi)&&addr>=16'h6600&&addr<=16'h6607)begin
              ck((publishing||querying)&&!irq_context&&!owned&&!hold&&ram[BUSY]==1&&
                 ((publishing&&selected==4)||(querying&&selected==3)),"CRC access only under existing private gate");
              if(legacy_we)begin
                ck(CRC_PRESENT&&crc_write&&!ri&&(addr==16'h6601||addr==16'h6603),"no RMW or unauthorized CRC store");
                if(publishing)begin
                  if(addr==16'h6601)begin crc_ctrl_writes++;if(alu==1)crc_input_index=0;end
                  else begin
                    ck(crc_input_index<19&&alu===ram[3280+crc_input_index],"exact relocated CRC buffer word");
                    crc_input_index++;
                    crc_data_writes++;
                  end
                end
              end else if(ri&&publishing)begin
                case(addr)
                  16'h6600:crc_cap_reads++;
                  16'h6602:crc_status_reads++;
                  16'h6604,16'h6605:crc_result_reads++;
                  default:$fatal(1,"unexpected CRC read");
                endcase
              end
            end
          end
        end
        if(hold)ck(!retire&&!legacy_we,"no retire during protected hold");
        if(irq_accept)irq_count<=irq_count+1;if(irq_return_commit)irq_returns<=irq_returns+1;
        if(legacy_we&&!owned)begin
          if(addr<16384)begin
            if(publishing&&selected==4&&pc>=commit_pc&&pc<=commit_pc+21)begin
              case(commit_writes)
                0:ck(pc==commit_pc+3&&addr==AUTH&&alu==owner,"owner first");
                1:ck(pc==commit_pc+7&&addr==AMODE&&alu==mode,"mode second");
                2:ck(pc==commit_pc+11&&addr==QCOUNT&&alu==count,"count third");
                3:ck(pc==commit_pc+13&&addr==REQUEST&&alu==0,"request consumed");
                4:ck(pc==commit_pc+15&&addr==QMOUNT&&alu==1,"mounted prepared");
                5:ck(pc==commit_pc+17&&addr==LEASE+4&&alu==1,"lease marker before ready");
                6:ck(pc==commit_pc+21&&addr==STATE&&alu==2&&ram[AUTH]==owner&&ram[AMODE]==mode&&ram[QMOUNT]==1&&ram[QCOUNT]==count&&ram[REQUEST]==0&&ram[LEASE+4]==1&&reads-oldreads==16*count,"ready status last");
                default:$fatal(1,"extra commit write");
              endcase
              commit_writes++;
            end
            if(addr==STATE&&alu==2)ck(publishing&&pc==commit_pc+21,"no other ready publication");
            if(addr==LEASE+4&&alu==1)ck(publishing&&pc==commit_pc+17,"no other valid lease publication");
            ram[addr]<=alu;
          end else ck(addr==16'h64a0||addr==16'd25635||addr==16'd25715||addr==16'd25717||
              (CRC_OBSERVE&&CRC_PRESENT&&crc_write&&!ri&&(addr==16'h6601||addr==16'h6603)),"no physical/HAL writes");
        end
      end
    end
    task setup;begin
      cpu_rst=1;tick;cpu_rst=0;store.bank=sel;window.bank_index=14'h567;window.write_protect=1;
      for(integer k=0;k<16384;k++)ram[k]=0;
      for(integer k=0;k<5;k++)begin ram[45+k]=head[k];ram[3203+k]=head[k];end
      for(integer k=0;k<count;k++)for(integer j=0;j<9;j++)ram[6912+9*k+j]=records[16*k+j];
      ram[244]=6912+9*count;ram[245]=count;ram[20]=2;ram[155]=14;ram[44]=12;ram[189]=1;ram[31]=2;ram[92]=1;ram[131]=1788;
      ram[ACTIVE]=owner;ram[HIGH]=owner;ram[2785]=1;ram[2802]=mode;ram[2805]=mode;ram[9664]=(mode==1?1:3);
      ram[STATE]=4;ram[COUNT]=count;ram[LEASE]=16'h1234;ram[LEASE+1]=16'h5678;ram[LEASE+2]=16'h9abc;ram[LEASE+3]=16'hdef0;
      for(integer k=0;k<4;k++)ram[LEASE+5+k]=ram[LEASE+k];ram[LEASE+4]=6;ram[REQUEST]=owner;hal_status=1;
    end endtask
    task check_cleared;begin ck(ram[STATE]==0&&ram[COUNT]==0&&ram[QMOUNT]==0&&ram[QCOUNT]==0&&ram[AUTH]==0&&ram[REQUEST]==0&&ram[AMODE]==0&&ram[LEASE+4]==0,"authority cleared");end endtask
    initial begin
      if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("return=%d",return_pc)||!$value$plusargs("read=%d",read_pc)||!$value$plusargs("commit=%d",commit_pc)||!$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("stop=%d",owner_stop)||!$value$plusargs("phase=%d",phase_trap)||!$value$plusargs("restore=%d",restore_pc)||!$value$plusargs("restore_done=%d",restore_done)||!$value$plusargs("qentry=%d",qentry)||!$value$plusargs("qreturn=%d",qreturn)||!$value$plusargs("toggle=%d",toggle_pc))$fatal(1,"args");
      if(CRC_OBSERVE&&!$value$plusargs("crc_soft=%d",crc_soft_pc))$fatal(1,"CRC fallback PC");
      $readmemh(romfile,image);tick;rst=0;load;f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",rows)!=1)$fatal(1,"fixture count");
      for(i=0;i<rows;i++)begin
        if($fscanf(f,"%d %d %d %d %d",kind,count,sel,owner,mode)!=5)$fatal(1,"row");
        for(j=0;j<5;j++)if($fscanf(f,"%h",head[j])!=1)$fatal(1,"header");
        for(j=0;j<count*16;j++)if($fscanf(f,"%h",records[j])!=1)$fatal(1,"record");
        setup;oldreads=reads;oldirq=irq_count;oldswitch=wide_switch;oldret=retired;oldclocks=clocks;commit_writes=0;inject_irq=kind==0;flip_owner=kind==10;flip_lease=kind==11;
        case(kind)
          1:ram[LEASE+4]=0;2:ram[REQUEST]=0;3:ram[HIGH]=owner+1;4:ram[2805]=3;5:ram[155]=13;6:ram[245]=count+1;7:ram[LEASE+3]^=1;8:records[14]^=1;9:hal_status=3;12:begin ram[3545]=1;ram[27]=1;end
          13:ram[9926]=1;14:ram[QMOUNT]=1;15:ram[131]=4097;16:ram[9664]=4;
        endcase
        crc_cap_reads=0;crc_ctrl_writes=0;crc_data_writes=0;crc_status_reads=0;crc_result_reads=0;crc_fallbacks=0;crc_input_index=0;
        running=1;publishing=1;start(entry_pc);run(kind==12?owner_stop:kind==13?phase_trap:return_pc);publishing=0;inject_irq=0;
        if(CRC_OBSERVE)begin
          crc_expected=(kind==0||kind==10||kind==11||kind==18||kind==19||kind==20)?count:
                       (kind==8||kind==21?1:0);
          ck(crc_cap_reads==crc_expected&&crc_clean,"exact CRC checks and cleared device session");
          if(!CRC_PRESENT)ck(crc_ctrl_writes==0&&crc_data_writes==0&&crc_result_reads==0&&crc_status_reads==0&&crc_fallbacks==crc_expected,"missing capability exact fallback");
          else begin
            ck(crc_ctrl_writes==3*crc_expected&&crc_data_writes==(CRC_FAULT==1||CRC_FAULT==3?crc_expected:19*crc_expected),"complete start/input/abort sequence");
            ck(crc_result_reads==(CRC_FAULT==1||CRC_FAULT==3?0:2*crc_expected)&&
               crc_fallbacks==(CRC_FAULT==1||CRC_FAULT==3||CRC_FAULT==4?crc_expected:0),"verified result or exact fallback");
          end
          $display("CRCOWNER %0d %0d %0d %0d %0d %0d %0d %0d",kind,count,crc_cap_reads,crc_ctrl_writes,crc_data_writes,crc_status_reads,crc_result_reads,crc_fallbacks);
        end
        if(kind==0||kind==18||kind==19||kind==20)begin
          positive++;ck(commit_writes==7&&ram[STATE]==2&&ram[LEASE+4]==1&&ram[AUTH]==owner&&ram[AMODE]==mode&&reads-oldreads==16*count&&wide_switch-oldswitch==2&&selected==sel&&window.bank_index==14'h567&&window.write_protect&&ram[BUSY]==0,"successful grant exact state/reads/selectors");
          ck(irq_count-oldirq==(kind==0?1:0)&&irq_returns==irq_count,"actual IRQ restored");
          if(kind==18)begin // stale mode cannot use the private read gate
            ram[2805]=(mode==1?2:1);ram[QREQ]=1;ram[QREQ+4]=1;ram[QREQ+5]=42;querying=1;start(qentry);run(qreturn);querying=0;ck(ram[QOUT]==10,"wrong mode denies native query");check_cleared;
          end else if(kind==19)begin // actual mode toggle invalidates grant
            start(toggle_pc);for(j=0;j<70&&ram[LEASE+4]!=0;j++)tick;ck(ram[LEASE+4]==0,"actual toggle revokes marker");ram[QREQ]=1;ram[QREQ+4]=1;ram[QREQ+5]=42;querying=1;start(qentry);run(qreturn);querying=0;ck(ram[QOUT]==10,"prior mode cannot regrant");check_cleared;
          end else if(kind==20)begin // owner trap retains in-flight HAL
            ram[3545]=1;ram[27]=1;start(restore_pc);run(owner_stop);ck(ram[3545]==1&&ram[27]==1,"pending HAL preserved");check_cleared;
          end else begin
            if(kind==0&&count==1)begin
              ram[QREQ]=1;ram[QREQ+1]=65535;ram[QREQ+4]=1;ram[QREQ+5]=42;querying=1;start(qentry);run(qreturn);querying=0;ck(ram[QOUT]==1&&ram[QOUT+1]==1&&ram[3301]==owner,"actual stamped private iterator open");
              ram[QREQ]=2;ram[QREQ+1]=65535;ram[QREQ+2]=1;querying=1;start(qentry);run(qreturn);querying=0;ck(ram[QOUT]==1&&ram[QOUT+2]==0&&ram[3574]==owner&&ram[3577]==1,"actual bound query record and ticket");
              for(j=0;j<9;j++)ck(ram[QOUT+3+j]==records[j],"query name exact");for(j=0;j<5;j++)ck(ram[QOUT+12+j]==records[9+j],"query metadata exact");
            end
            start(restore_pc);run(restore_done);check_cleared;ck(ram[ACTIVE]==0&&ram[HIGH]==owner,"owner close revokes grant but retains high water");
          end
        end else begin
          ck(commit_writes==0&&ram[STATE]!=2&&ram[QMOUNT]==0&&ram[AUTH]==0,"denied grant never ready");
          if(kind==1)ck(ram[STATE]==4&&reads==oldreads&&wide_switch==oldswitch,"unarmed inert state unchanged");
          else if(kind==12)ck(ram[3545]==1&&ram[27]==1,"pending owner trap retains HAL");
          else if(kind==13)ck(ram[9926]==1,"phase traps before any grant");
          else begin check_cleared;ck(reads-oldreads==(kind==8||kind==21?16:(kind==10||kind==11?16*count:0)),"exact denied read budget");end
        end
        if(CRC_OBSERVE)ck(crc_clean,"owner/query paths leave arithmetic session idle");
        running=0;$display("OWNER %0d %0d %0d %0d %0d %0d",kind,count,clocks-oldclocks,retired-oldret,reads-oldreads,wide_switch-oldswitch);
      end
      $display("PASS DOS1f4b2b owner gate %0d cases, %0d positive, %0d checks, %0d retires, %0d reads, %0d IRQs, %0d cold selector requests",rows,positive,checks,retired,reads,irq_count,wide_switch);$finish;
    end
endmodule
