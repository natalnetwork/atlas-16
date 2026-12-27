// MIT — standalone Atlas NE2000 probe/remote-DMA subset.
// Optional trusted RX publication and TX reservation/copy lease; no live Ethernet, CPU MMIO or host/DDR access.
// A single request is accepted on valid && ready; response is held until
// ready. Synchronous reset discards the response and clears registers,
// retaining the packet SRAM. See Spec/atlas_ne2000_v1.md.
module atlas_ne2000_probe #(
    parameter [47:0] MAC = 48'h024154160001, // offline locally administered fixture
    parameter ENABLE_FRAME = 0, // internal frame SRAM owner; no network endpoint
    parameter ENABLE_RX_COMMIT = 0, // requires ENABLE_FRAME; trusted local writer only
    parameter ENABLE_TX = 0, // requires RX_ENABLED; offline internal copy only
    parameter integer TX_TICKET_BITS = 64, // 1..64; reduced widths for saturation tests
    parameter ENABLE_LOCAL_TX_ABORT = 0
)(
    input  logic clk,rst,
    input  logic req_valid,req_write,req_word,
    input  logic [4:0] req_port,
    input  logic [15:0] req_wdata,
    output logic req_ready,
    output logic rsp_valid,
    input  logic rsp_ready,
    output logic rsp_error,
    output logic [15:0] rsp_rdata,
    output logic irq,
    // Optional internal frame engine lease. No external pin, CPU or HPS
    // mapping. Frame owner may use only NIC SRAM bytes; no host address.
    input logic frame_begin_valid,frame_end_valid,
    output logic frame_begin_ready,frame_end_ready,frame_owned,
    input logic frame_req_valid,frame_req_write,
    input logic [15:0] frame_addr,
    input logic [7:0] frame_wdata,
    output logic frame_req_ready,frame_rsp_valid,frame_rsp_error,
    output logic [7:0] frame_rdata,
    input logic frame_rsp_ready,
    input logic frame_commit_valid,
    output logic frame_commit_ready,
    input logic [7:0] frame_commit_next_page,frame_commit_status,
    input logic [15:0] frame_commit_count,
    // Separate trusted fault publication: 1=RXE (malformed), 2=OVW.
    // Requires the same exclusive drained lease as a successful commit.
    input logic frame_fault_valid,
    input logic [1:0] frame_fault_kind,
    output logic frame_fault_ready,
    output logic [7:0] rx_pstart,rx_pstop,rx_bnry,rx_curr,
    output logic [47:0] rx_station_mac,
    output logic rx_allow_broadcast,rx_monitor,rx_started,
    input logic tx_admit_ready,
    output logic tx_pending,tx_cancel_now,
    output logic tx_reserved,
    output logic [7:0] tx_tpsr,
    output logic [15:0] tx_tbcr,
    input logic tx_begin_valid,tx_end_valid,
    output logic tx_begin_ready,tx_end_ready,tx_owned,
    input logic tx_req_valid,
    input logic [15:0] tx_addr,
    output logic tx_req_ready,tx_rsp_valid,tx_rsp_error,
    output logic [7:0] tx_rdata,
    input logic tx_rsp_ready,
    output logic [63:0] tx_ticket,
    output logic tx_armed,
    input logic tx_snapshot_valid,tx_snapshot_ok,
    input logic [63:0] tx_snapshot_ticket,
    output logic tx_snapshot_ready,tx_snapshot_accepted,
    input logic tx_complete_valid,tx_complete_ok,
    input logic [63:0] tx_complete_ticket,
    output logic tx_complete_ready,tx_complete_accepted,
    // Optional trusted local cancellation (not external send completion).
    input logic tx_local_abort_valid,
    input logic [63:0] tx_local_abort_ticket,
    output logic tx_local_abort_ready,tx_local_abort_accepted
);
    localparam [1:0] IDLE=0,RAM_READ=1,RESP=2;
    localparam [1:0] NONE=0,DMA_READ=1,DMA_WRITE=2;
    localparam [15:0] RAM_START=16'h4000,RAM_END=16'h8000;
    logic [1:0] state,direction;
    logic [7:0] cr,isr,imr,dcr,rsr,tsr;
    logic [TX_TICKET_BITS-1:0] tx_sequence;
    // The full external width remains 64 even in reduced-width tests.
    assign tx_ticket=tx_pending&&!rst?64'(tx_sequence):64'b0;
    localparam RX_ENABLED=ENABLE_FRAME&&ENABLE_RX_COMMIT;
    localparam TX_ENABLED=RX_ENABLED&&ENABLE_TX;
    wire tx_plan_valid;
    generate if(TX_ENABLED) begin : tx_descriptor_plan
        atlas_ne2000_tx_plan planner(
            .pstart(rx_pstart),.pstop(rx_pstop),.bnry(rx_bnry),.curr(rx_curr),
            .tpsr(page0[4]),.tbcr({page0[6],page0[5]}),
            .valid(tx_plan_valid),.start_addr(),.frame_len());
    end else begin : tx_disabled
        assign tx_plan_valid=0;
    end endgenerate
    assign rx_pstart=RX_ENABLED?page0[1]:8'b0;
    assign rx_pstop=RX_ENABLED?page0[2]:8'b0;
    assign rx_bnry=RX_ENABLED?page0[3]:8'b0;
    assign rx_curr=RX_ENABLED?page1[7]:8'b0;
    assign rx_station_mac=RX_ENABLED?{page1[1],page1[2],page1[3],page1[4],page1[5],page1[6]}:48'b0;
    assign rx_allow_broadcast=RX_ENABLED&&page0[12][2];
    assign rx_monitor=RX_ENABLED&&page0[12][5];
    assign rx_started=RX_ENABLED&&!rst&&cr[1];
    logic [15:0] rsar,rbcr,ptr,remaining;
    logic [7:0] page0[0:15],page1[0:15];
    logic pending_word,pending_odd;

    // 8,192 words, byte-lane split. Each bank has one synchronous
    // read or write operation per accepted RAM data-port transaction.
    // No reset on arrays, no asynchronous read or host-memory alias.
    logic [7:0] ram_lo[0:8191],ram_hi[0:8191];
    logic [7:0] lo_q,hi_q;
    localparam [1:0] FR_IDLE=0,FR_READ=1,FR_RESP=2;
    logic [1:0] frame_state;
    logic frame_odd,frame_committed;
    logic byte_rsp_error;
    logic [7:0] byte_rdata;
    assign frame_rsp_error=tx_owned?1'b0:byte_rsp_error;
    assign frame_rdata=tx_owned?8'b0:byte_rdata;
    assign tx_rsp_error=tx_owned&&byte_rsp_error;
    assign tx_rdata=tx_owned?byte_rdata:8'b0;
    // Publication is internal, not an externally writable register. The
    // trusted writer proves exact geometry and byte response completeness.
    // Defend the boundary against malformed descriptor shape, competing
    // requests, repeat publication, or an active byte response.
    wire ring_shape=rx_pstart>8'h40&&rx_pstart<rx_pstop&&rx_pstop<=8'h80&&
        rx_curr>=rx_pstart&&rx_curr<rx_pstop&&rx_bnry>=rx_pstart&&rx_bnry<rx_pstop;
    wire commit_shape=ring_shape&&
        frame_commit_next_page>=rx_pstart&&frame_commit_next_page<rx_pstop&&
        frame_commit_next_page!=rx_curr&&frame_commit_next_page!=rx_bnry&&
        frame_commit_count>=16'd64&&frame_commit_count<=16'd1518&&
        !rx_monitor&&(frame_commit_status==8'h01||(frame_commit_status==8'h21&&rx_allow_broadcast));
    wire publish_ready=RX_ENABLED&&!rst&&frame_owned&&!frame_committed&&
        frame_state==FR_IDLE&&!frame_end_valid&&!frame_req_valid&&rx_started;
    assign frame_commit_ready=publish_ready&&commit_shape&&!frame_fault_valid;
    assign frame_fault_ready=publish_ready&&ring_shape&&!frame_commit_valid&&
        (frame_fault_kind==2'd1||(frame_fault_kind==2'd2&&!rx_monitor));
    wire commit_fire=frame_commit_valid&&frame_commit_ready;
    wire fault_fire=frame_fault_valid&&frame_fault_ready;
    // CPU wins a simultaneous lease request. No lease while a DMA
    // descriptor is active or a CPU response has not drained.
    assign frame_begin_ready=ENABLE_FRAME&&!rst&&!frame_owned&&
        state==IDLE&&direction==NONE&&cr[1]&&!req_valid&&!tx_reserved&&!tx_owned;
    assign frame_end_ready=ENABLE_FRAME&&!rst&&frame_owned&&frame_state==FR_IDLE;
    assign frame_req_ready=frame_end_ready&&!frame_end_valid&&
        (!RX_ENABLED||(!frame_committed&&!frame_commit_valid&&!frame_fault_valid));
    assign frame_rsp_valid=ENABLE_FRAME&&!rst&&frame_owned&&frame_state==FR_RESP;
    wire frame_accept=frame_req_valid&&frame_req_ready;
    wire frame_range=frame_addr>=RAM_START&&frame_addr<RAM_END;
    wire frame_rd=frame_accept&&frame_range&&!frame_req_write;
    wire frame_wr=frame_accept&&frame_range&&frame_req_write;
    // TX reservation selects a separate read-only owner. It is not
    // exposed as RX ownership, and accepts only bytes within the
    // admitted descriptor. CPU pending response drains independently.
    assign tx_begin_ready=TX_ENABLED&&!rst&&tx_reserved&&!tx_owned&&!frame_owned&&
        state==IDLE&&direction==NONE&&cr[1];
    assign tx_end_ready=TX_ENABLED&&!rst&&tx_owned&&frame_state==FR_IDLE;
    assign tx_req_ready=tx_end_ready&&!tx_end_valid;
    assign tx_rsp_valid=TX_ENABLED&&!rst&&tx_owned&&frame_state==FR_RESP;
    wire tx_accept=tx_req_valid&&tx_req_ready;
    wire [16:0] tx_limit={1'b0,tx_tpsr,8'b0}+{1'b0,tx_tbcr};
    wire tx_range=tx_addr>={tx_tpsr,8'b0}&&{1'b0,tx_addr}<tx_limit;
    wire tx_rd=tx_accept&&tx_range;
    wire [12:0] ram_addr=tx_owned?tx_addr[13:1]:
        frame_owned?frame_addr[13:1]:ptr[13:1];
    wire [15:0] step = req_word ? 16'd2 : 16'd1;
    wire accept=req_valid&&req_ready;
    wire port_width_ok=(!req_word||req_port==5'h10) &&
                       !(req_port>=5'h11&&req_port<5'h1f) &&
                       !(req_write&&!req_word&&req_wdata[15:8]!=0);
    wire data_ok=(direction==(req_write?DMA_WRITE:DMA_READ)) &&
                 (req_word==dcr[0]) && remaining>=step;
    wire ram_cycle=accept&&port_width_ok&&req_port==5'h10&&data_ok&&
                   ptr>=RAM_START&&ptr<RAM_END;
    wire ram_rd=(ram_cycle&&!req_write)||frame_rd||tx_rd;
    wire ram_wr=ram_cycle&&req_write;
    wire lo_we=(ram_wr&&(req_word||!ptr[0]))||(frame_wr&&!frame_addr[0]);
    wire hi_we=(ram_wr&&(req_word||ptr[0]))||(frame_wr&&frame_addr[0]);
    wire [7:0] lo_data=frame_owned?frame_wdata:req_wdata[7:0];
    wire [7:0] hi_data=frame_owned?frame_wdata:(req_word?req_wdata[15:8]:req_wdata[7:0]);
    always_ff @(posedge clk) begin
        if(lo_we) ram_lo[ram_addr]<=lo_data;
        else if(ram_rd) lo_q<=ram_lo[ram_addr];
    end
    always_ff @(posedge clk) begin
        if(hi_we) ram_hi[ram_addr]<=hi_data;
        else if(ram_rd) hi_q<=ram_hi[ram_addr];
    end

    wire [7:0] value=req_wdata[7:0];
    wire [2:0] rd=value[5:3];
    wire cmd_shape_ok=(value[7:6]<=1)&&!value[2]&&
                      (value[1:0]==1||value[1:0]==2)&&(rd!=0&&rd!=3);
    wire cmd_dma=(rd==1||rd==2);
    wire tx_cmd_ok=TX_ENABLED&&value==8'h26&&cr[1]&&
        direction==NONE&&!tx_pending&&tx_plan_valid&&tx_admit_ready&&!(&tx_sequence);
    // Widen before checking end to reject overflow.
    wire [16:0] dma_end={1'b0,rsar}+{1'b0,rbcr};
    wire prom_range=(rd==1&&rsar<32&&dma_end<=32);
    wire ram_range=(rsar>=RAM_START&&rsar<RAM_END&&dma_end<=17'h08000);
    wire descriptor_ok=(prom_range||ram_range)&&(!dcr[0]||!(rsar[0]||rbcr[0]));
    // Cancellation follows the same legal accepted guest operation as
    // register mutation. Suppress stale consumer handshakes on that edge.
    assign tx_cancel_now=tx_local_abort_accepted||(TX_ENABLED&&accept&&port_width_ok&&
        ((!req_write&&req_port==5'h1f)||
         (req_write&&req_port==0&&cmd_shape_ok&&value[0]&&
          (!cmd_dma||(direction==NONE&&descriptor_ok)))));

    // Distinct trusted report and completion handshakes. All offers are
    // consumed on a free status edge (even stale/mismatched), and
    // accepted marks only a state-changing event. Guest acceptance and
    // owned SRAM take priority. Already registered CPU responses are
    // independent: allow status while RESP/RAM_READ to avoid starvation
    // under continuous guest polling; never mutate a frozen response.
    wire status_slot=TX_ENABLED&&!rst&&!accept&&
        !frame_owned&&!tx_reserved&&!tx_owned;
    // Exact local abort wins over snapshot report and normal completion,
    // only after the actual reservation/lease has drained. Guest commands
    // and RX lease still have priority. An invalid key does not block them.
    assign tx_local_abort_ready=ENABLE_LOCAL_TX_ABORT&&status_slot;
    assign tx_local_abort_accepted=tx_local_abort_valid&&tx_local_abort_ready&&
        tx_pending&&tx_local_abort_ticket==tx_ticket;
    assign tx_snapshot_ready=status_slot&&!tx_local_abort_accepted;
    assign tx_complete_ready=status_slot&&!tx_local_abort_accepted;
    assign tx_snapshot_accepted=tx_snapshot_valid&&tx_snapshot_ready&&
        tx_pending&&!tx_armed&&tx_snapshot_ticket==tx_ticket;
    assign tx_complete_accepted=tx_complete_valid&&tx_complete_ready&&
        tx_pending&&tx_armed&&tx_complete_ticket==tx_ticket;

    function automatic [7:0] prom_byte(input [3:0] index);
        begin
            case(index)
                4'h0:prom_byte=MAC[47:40];
                4'h1:prom_byte=MAC[39:32];
                4'h2:prom_byte=MAC[31:24];
                4'h3:prom_byte=MAC[23:16];
                4'h4:prom_byte=MAC[15:8];
                4'h5:prom_byte=MAC[7:0];
                4'he,4'hf:prom_byte=8'h57;
                default:prom_byte=0;
            endcase
        end
    endfunction
    wire [7:0] prom_value=prom_byte(ptr[4:1]);

    // The frame lease excludes *all* CPU accesses, including reset-port
    // and config writes. Frame state/addresses are internal, never MMIO.
    assign req_ready=!rst&&state==IDLE&&!frame_owned&&!tx_reserved&&!tx_owned;
    always_ff @(posedge clk) begin
        if(rst) begin
            frame_owned<=0;frame_state<=FR_IDLE;frame_odd<=0;frame_committed<=0;
            byte_rsp_error<=0;byte_rdata<=0;tx_owned<=0;
        end else if(ENABLE_FRAME) begin
            if(frame_begin_valid&&frame_begin_ready) begin frame_owned<=1;frame_committed<=0;end
            if(tx_begin_valid&&tx_begin_ready)tx_owned<=1;
            if(tx_end_valid&&tx_end_ready)tx_owned<=0;
            if(commit_fire||fault_fire)frame_committed<=1;
            if(frame_end_valid&&frame_end_ready) frame_owned<=0;
            case(frame_state)
                FR_IDLE: if(frame_accept) begin
                    byte_rsp_error<=!frame_range;byte_rdata<=0;
                    if(frame_rd) begin frame_odd<=frame_addr[0];frame_state<=FR_READ;end
                    else frame_state<=FR_RESP;
                end else if(tx_accept)begin
                    byte_rsp_error<=!tx_range;byte_rdata<=0;
                    if(tx_rd)begin frame_odd<=tx_addr[0];frame_state<=FR_READ;end
                    else frame_state<=FR_RESP;
                end
                FR_READ: begin
                    byte_rdata<=frame_odd?hi_q:lo_q;
                    frame_state<=FR_RESP;
                end
                FR_RESP: if(tx_owned?tx_rsp_ready:frame_rsp_ready)frame_state<=FR_IDLE;
                default: frame_state<=FR_IDLE;
            endcase
        end
    end
    assign rsp_valid=!rst&&state==RESP;
    assign irq=!rst&&|(isr&imr&8'h7f);

    integer i;
    // Reset task describes only registers, never RAM contents.
    task automatic reset_registers;
        begin
            cr<=8'h21;isr<=8'h80;imr<=0;dcr<=0;rsr<=0;tsr<=0;
            tx_armed<=0;
            tx_reserved<=0;tx_pending<=0;tx_tpsr<=0;tx_tbcr<=0;
            rsar<=0;rbcr<=0;ptr<=0;remaining<=0;direction<=NONE;
            for(i=0;i<16;i=i+1)begin page0[i]<=0;page1[i]<=0;end
        end
    endtask
    always_ff @(posedge clk) begin
        if(rst)begin
            reset_registers();
            // Only coordinated shared hardware reset restarts sequence.
            tx_sequence<=0;
            state<=IDLE;rsp_error<=0;rsp_rdata<=0;
            pending_word<=0;pending_odd<=0;
        end else begin
            case(state)
                IDLE:if(accept)begin
                    state<=RESP;rsp_error<=0;rsp_rdata<=0;
                    if(!port_width_ok)rsp_error<=1;
                    else if(req_port==0)begin
                        if(!req_write)rsp_rdata<={8'h00,(cr|{5'b0,tx_pending,2'b0})};
                        else if(tx_cmd_ok)begin
                            cr<=8'h22;isr[7]<=0;
                            tx_reserved<=1;tx_pending<=1;tx_armed<=0;tsr<=0;
                            tx_sequence<=tx_sequence+TX_TICKET_BITS'(1);
                            tx_tpsr<=page0[4];tx_tbcr<={page0[6],page0[5]};
                        end else if(!cmd_shape_ok||(cmd_dma&&
                                (direction!=NONE||!descriptor_ok)))rsp_error<=1;
                        else begin
                            cr<=value;
                            if(value[0])begin tx_pending<=0;tx_armed<=0;end
                            isr[7]<=value[0];
                            if(cmd_dma)begin
                                ptr<=rsar;remaining<=rbcr;
                                if(rbcr==0)begin direction<=NONE;isr[6]<=1;end
                                else direction<=rd==1?DMA_READ:DMA_WRITE;
                            end else direction<=NONE;
                        end
                    end else if(req_port==5'h10)begin
                        if(!data_ok)rsp_error<=1;
                        else begin
                            // A descriptor was fully validated when armed.
                            // The byte pointer advances exactly once per accept.
                            ptr<=ptr+step;
                            remaining<=remaining-step;
                            rbcr<=remaining-step;
                            if(remaining==step)begin direction<=NONE;isr[6]<=1;end
                            if(!req_write)begin
                                if(ptr<32)rsp_rdata<=req_word?{prom_value,prom_value}:{8'h00,prom_value};
                                else begin
                                    pending_word<=req_word;pending_odd<=ptr[0];
                                    state<=RAM_READ;
                                end
                            end
                        end
                    end else if(req_port==5'h1f)begin
                        if(!req_write)reset_registers();
                    end else if(cr[7:6]==1)begin
                        if(req_write)begin
                            if(RX_ENABLED&&cr[1]&&req_port==7)rsp_error<=1;
                            else page1[req_port[3:0]]<=value;
                        end
                        else rsp_rdata<={8'h00,page1[req_port[3:0]]};
                    end else if(!req_write)begin
                        case(req_port)
                            3:if(RX_ENABLED)rsp_rdata<={8'h00,page0[3]};else rsp_error<=1;
                            4:if(TX_ENABLED)rsp_rdata<={8'h00,tsr};else rsp_error<=1;
                            7:rsp_rdata<={8'h00,isr};
                            12:if(RX_ENABLED)rsp_rdata<={8'h00,rsr};else rsp_error<=1;
                            8:rsp_rdata<={8'h00,ptr[7:0]};
                            9:rsp_rdata<={8'h00,ptr[15:8]};
                            default:rsp_error<=1;
                        endcase
                    end else begin
                        case(req_port)
                            7:isr<=isr&~(value&8'h7f);
                            15:imr<=value&8'h7f;
                            14:if(direction!=NONE||(value&8'h12)!=0)rsp_error<=1;
                               else dcr<=value;
                            8:if(direction!=NONE)rsp_error<=1;else rsar[7:0]<=value;
                            9:if(direction!=NONE)rsp_error<=1;else rsar[15:8]<=value;
                            10:if(direction!=NONE)rsp_error<=1;else rbcr[7:0]<=value;
                            11:if(direction!=NONE)rsp_error<=1;else rbcr[15:8]<=value;
                            1,2:if(RX_ENABLED&&cr[1])rsp_error<=1;else page0[req_port[3:0]]<=value;
                            12:if(RX_ENABLED&&(value&8'hdb)!=0)rsp_error<=1;else page0[12]<=value;
                            3,4,5,6,13:page0[req_port[3:0]]<=value;
                            default:rsp_error<=1;
                        endcase
                    end
                end
                RAM_READ:begin
                    rsp_rdata<=pending_word?{hi_q,lo_q}:
                               {8'h00,(pending_odd?hi_q:lo_q)};
                    state<=RESP;
                end
                RESP:if(rsp_ready)state<=IDLE;
                default:state<=IDLE;
            endcase
            if(tx_end_valid&&tx_end_ready)begin
                tx_reserved<=0;tx_tpsr<=0;tx_tbcr<=0;
            end
            // A good copy report arms only; its own edge cannot complete.
            // A failed private copy reports ABT/TXE without a host event.
            // No concurrent CPU write or RX publication in status_slot.
            if(tx_snapshot_accepted)begin
                if(tx_snapshot_ok)tx_armed<=1;
                else begin
                    tx_pending<=0;tx_armed<=0;tsr<=8'h08;isr[3]<=1;
                end
            end
            if(tx_local_abort_accepted)begin
                // Internal ABT/TXE: local send was abandoned. This is
                // not a claim about whether any external traffic occurred.
                tx_pending<=0;tx_armed<=0;tsr<=8'h08;isr[3]<=1;
            end
            if(tx_complete_accepted)begin
                tx_pending<=0;tx_armed<=0;
                tsr<=tx_complete_ok?8'h01:8'h08;
                if(tx_complete_ok)isr[1]<=1;
                else isr[3]<=1;
            end
            // A lease excludes every CPU transaction; no concurrent guest
            // ACK or config write can race this single-edge publication.
            if(commit_fire)begin
                page1[7]<=frame_commit_next_page;
                rsr<=frame_commit_status;
                isr[0]<=1;
            end
            // A fault never changes CURR or SRAM. RXE clears RSR;
            // OVW preserves the last receive status. Sticky ISR bits
            // are independent and W1C remains exclusively CPU-owned.
            if(fault_fire)begin
                if(frame_fault_kind==2'd1)begin
                    rsr<=0;
                    isr[2]<=1;
                end else isr[4]<=1;
            end
        end
    end
endmodule
