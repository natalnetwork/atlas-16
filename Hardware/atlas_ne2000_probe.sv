// MIT — standalone Atlas NE2000 probe/remote-DMA subset.
// No RX/TX frame engine, live Ethernet, CPU MMIO or host/DDR access.
// A single request is accepted on valid && ready; response is held until
// ready. Synchronous reset discards the response and clears registers,
// retaining the packet SRAM. See Spec/atlas_ne2000_v1.md.
module atlas_ne2000_probe #(
    parameter [47:0] MAC = 48'h024154160001, // offline locally administered fixture
    parameter ENABLE_FRAME = 0 // internal frame SRAM owner; no network endpoint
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
    input logic frame_rsp_ready
);
    localparam [1:0] IDLE=0,RAM_READ=1,RESP=2;
    localparam [1:0] NONE=0,DMA_READ=1,DMA_WRITE=2;
    localparam [15:0] RAM_START=16'h4000,RAM_END=16'h8000;
    logic [1:0] state,direction;
    logic [7:0] cr,isr,imr,dcr;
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
    logic frame_odd;
    // CPU wins a simultaneous lease request. No lease while a DMA
    // descriptor is active or a CPU response has not drained.
    assign frame_begin_ready=ENABLE_FRAME&&!rst&&!frame_owned&&
        state==IDLE&&direction==NONE&&cr[1]&&!req_valid;
    assign frame_end_ready=ENABLE_FRAME&&!rst&&frame_owned&&frame_state==FR_IDLE;
    assign frame_req_ready=frame_end_ready&&!frame_end_valid;
    assign frame_rsp_valid=ENABLE_FRAME&&!rst&&frame_owned&&frame_state==FR_RESP;
    wire frame_accept=frame_req_valid&&frame_req_ready;
    wire frame_range=frame_addr>=RAM_START&&frame_addr<RAM_END;
    wire frame_rd=frame_accept&&frame_range&&!frame_req_write;
    wire frame_wr=frame_accept&&frame_range&&frame_req_write;
    wire [12:0] ram_addr=frame_owned?frame_addr[13:1]:ptr[13:1];
    wire [15:0] step = req_word ? 16'd2 : 16'd1;
    wire accept=req_valid&&req_ready;
    wire port_width_ok=(!req_word||req_port==5'h10) &&
                       !(req_port>=5'h11&&req_port<5'h1f) &&
                       !(req_write&&!req_word&&req_wdata[15:8]!=0);
    wire data_ok=(direction==(req_write?DMA_WRITE:DMA_READ)) &&
                 (req_word==dcr[0]) && remaining>=step;
    wire ram_cycle=accept&&port_width_ok&&req_port==5'h10&&data_ok&&
                   ptr>=RAM_START&&ptr<RAM_END;
    wire ram_rd=(ram_cycle&&!req_write)||frame_rd;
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
    // Widen before checking end to reject overflow.
    wire [16:0] dma_end={1'b0,rsar}+{1'b0,rbcr};
    wire prom_range=(rd==1&&rsar<32&&dma_end<=32);
    wire ram_range=(rsar>=RAM_START&&rsar<RAM_END&&dma_end<=17'h08000);
    wire descriptor_ok=(prom_range||ram_range)&&(!dcr[0]||!(rsar[0]||rbcr[0]));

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
    assign req_ready=!rst&&state==IDLE&&!frame_owned;
    always_ff @(posedge clk) begin
        if(rst) begin
            frame_owned<=0;frame_state<=FR_IDLE;frame_odd<=0;
            frame_rsp_error<=0;frame_rdata<=0;
        end else if(ENABLE_FRAME) begin
            if(frame_begin_valid&&frame_begin_ready) frame_owned<=1;
            if(frame_end_valid&&frame_end_ready) frame_owned<=0;
            case(frame_state)
                FR_IDLE: if(frame_accept) begin
                    frame_rsp_error<=!frame_range;frame_rdata<=0;
                    if(frame_rd) begin frame_odd<=frame_addr[0];frame_state<=FR_READ;end
                    else frame_state<=FR_RESP;
                end
                FR_READ: begin
                    frame_rdata<=frame_odd?hi_q:lo_q;
                    frame_state<=FR_RESP;
                end
                FR_RESP: if(frame_rsp_ready)frame_state<=FR_IDLE;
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
            cr<=8'h21;isr<=8'h80;imr<=0;dcr<=0;
            rsar<=0;rbcr<=0;ptr<=0;remaining<=0;direction<=NONE;
            for(i=0;i<16;i=i+1)begin page0[i]<=0;page1[i]<=0;end
        end
    endtask
    always_ff @(posedge clk) begin
        if(rst)begin
            reset_registers();
            state<=IDLE;rsp_error<=0;rsp_rdata<=0;
            pending_word<=0;pending_odd<=0;
        end else begin
            case(state)
                IDLE:if(accept)begin
                    state<=RESP;rsp_error<=0;rsp_rdata<=0;
                    if(!port_width_ok)rsp_error<=1;
                    else if(req_port==0)begin
                        if(!req_write)rsp_rdata<={8'h00,cr};
                        else if(!cmd_shape_ok||(cmd_dma&&
                                (direction!=NONE||!descriptor_ok)))rsp_error<=1;
                        else begin
                            cr<=value;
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
                        if(req_write)page1[req_port[3:0]]<=value;
                        else rsp_rdata<={8'h00,page1[req_port[3:0]]};
                    end else if(!req_write)begin
                        case(req_port)
                            7:rsp_rdata<={8'h00,isr};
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
                            1,2,3,4,5,6,12,13:page0[req_port[3:0]]<=value;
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
        end
    end
endmodule
