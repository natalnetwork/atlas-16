// Single-sector CPU <-> HPS ownership transport, no media IO here.
// One core clock, 256 x 16-bit SRAM, explicit token on each host operation.
// All control/staging words only valid under protocol ownership; no RAM
// reset required, invalid reads return zero. The host chooses a fresh
// nonzero session after reset. Do not retry an uncertain media write.
module atlas_sector_transport #(parameter SPLIT_CPU_STAGE=0) (
    input logic clk,rst,
    input logic cpu_cmd_valid,
    input logic [2:0] cpu_cmd, // 0 ACK, 1 PREP, 2 READ, 3 WRITE, 4 CANCEL
    input logic [31:0] cpu_lba,
    input logic cpu_io_valid,cpu_io_write,
    input logic [7:0] cpu_index,
    input logic [15:0] cpu_wdata,
    // These two inputs are used only by the mutually exclusive CPU-MMIO
    // wrapper, not by generic transport clients.
    input logic cpu_stage_write,
    input logic [7:0] cpu_stage_index,
    output logic cpu_io_ready,cpu_rvalid,
    output logic [15:0] cpu_rdata,
    output logic armed,busy,done,error,buffer_valid,staged,cpu_rejected,
    output logic [7:0] error_code,host_error,
    input logic host_arm_valid,
    input logic [31:0] host_arm_session,
    output logic host_arm_ready,
    output logic req_valid,req_write,
    output logic [31:0] req_lba,req_session,req_id,
    input logic host_action_valid,
    input logic [1:0] host_action, // 0 CLAIM, 1 SUCCESS, 2 ERROR
    input logic [31:0] host_session,host_id,
    output logic host_action_ready,
    input logic [7:0] host_done_error,
    input logic host_io_valid,host_io_write,
    input logic [7:0] host_index,
    input logic [15:0] host_wdata,
    output logic host_io_ready,host_rvalid,
    output logic [15:0] host_rdata
);
    localparam [7:0] E_NOT_ARMED=1,E_STAGE=2,E_HOST=3,E_PARTIAL=4,
        E_CANCEL=5,E_UNCERTAIN=6,E_EXHAUSTED=7;
    typedef enum logic [2:0] {IDLE,STAGE,QUEUED,CLAIMED,DONE,FAIL} state_t;
    state_t state;
    (* ramstyle = "M10K, no_rw_check" *) logic [15:0] ram[0:255];
    logic [255:0] cpu_seen,host_seen;
    logic [31:0] session,next_id;
    logic [15:0] ram_q;
    wire match=host_session==req_session&&host_id==req_id;
    wire cancel_active=cpu_cmd_valid&&cpu_cmd==4&&(state==QUEUED||state==CLAIMED);
    assign busy=state==QUEUED||state==CLAIMED;
    assign done=state==DONE||state==FAIL;
    assign error=state==FAIL;
    assign buffer_valid=state==DONE&&!req_write;
    assign staged=state==STAGE&&(&cpu_seen);
    assign req_valid=!rst&&state==QUEUED;
    // Explicit index transfer and one synchronous read response; a write
    // is never treated as a read. No simultaneous operations to the RAM.
    assign cpu_io_ready=!rst&&!cpu_cmd_valid&&((state==STAGE&&cpu_io_write)||
        (buffer_valid&&!cpu_io_write));
    assign host_io_ready=!rst&&!cancel_active&&!host_action_valid&&state==CLAIMED&&match&&
        (host_io_write!=req_write);
    assign host_action_ready=!rst&&!cancel_active&&match&&
        ((state==QUEUED&&host_action==0)||(state==CLAIMED&&(host_action==1||host_action==2)));
    assign host_arm_ready=!rst&&!armed&&state==IDLE&&!cpu_cmd_valid&&host_arm_session!=0;
    assign cpu_rdata=cpu_rvalid?ram_q:16'b0;
    assign host_rdata=host_rvalid?ram_q:16'b0;
    wire cpu_fire=cpu_io_valid&&cpu_io_ready;
    wire host_fire=host_io_valid&&host_io_ready;
    // In the CPU MMIO wrapper, offset 5 is a data write, offset 4 a
    // fetch/index selection, and offset 0 a command. They cannot overlap.
    // Therefore the stage bitmap write uses the pre-existing registered
    // index and the exact offset-5 strobe; no memory-read ALU or command
    // decode is needed in this path. Generic clients retain their original
    // simultaneous command/IO rejection. Actual RAM controls unchanged.
    wire cpu_seen_fire=SPLIT_CPU_STAGE ?
        (!rst&&state==STAGE&&cpu_stage_write) : (cpu_fire&&cpu_io_write);
    wire [7:0] cpu_seen_index=SPLIT_CPU_STAGE ? cpu_stage_index : cpu_index;
    // CPU and host ownership states are mutually exclusive. Mux the
    // request before the memory, rather than expressing two independent
    // indexed read/write ports. Quartus sees one address, one read output,
    // one write port; no simultaneous read/write value is observable.
    wire ram_access=cpu_fire||host_fire;
    wire [7:0] ram_addr=cpu_fire?cpu_index:host_index;
    wire [15:0] ram_wdata=cpu_fire?cpu_wdata:host_wdata;
    wire ram_write=ram_access&&(cpu_fire?cpu_io_write:host_io_write);
    always @(posedge clk)begin
        if(ram_write)ram[ram_addr]<=ram_wdata;
        ram_q<=ram[ram_addr];
    end
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;armed<=0;session<=0;next_id<=1;
            req_write<=0;req_lba<=0;req_session<=0;req_id<=0;
            cpu_seen<=0;host_seen<=0;error_code<=0;host_error<=0;
            cpu_rejected<=0;cpu_rvalid<=0;host_rvalid<=0;
        end else begin
            cpu_rvalid<=cpu_fire&&!cpu_io_write;
            host_rvalid<=host_fire&&!host_io_write;
            cpu_rejected<=cpu_io_valid&&!cpu_io_ready;
            if(host_arm_valid&&host_arm_ready)begin session<=host_arm_session;armed<=1;next_id<=1;end
            if(cpu_seen_fire)cpu_seen[cpu_seen_index]<=1;
            if(host_fire)host_seen[host_index]<=1;
            // Legal CPU cancellation wins over a simultaneous host result.
            if(cancel_active)begin
                state<=FAIL;error_code<=(state==CLAIMED&&req_write)?E_UNCERTAIN:E_CANCEL;
                host_error<=0;cpu_seen<=0;host_seen<=0;
            end else if(cpu_cmd_valid&&!busy)begin
                case(cpu_cmd)
                    0:if(done||state==STAGE)begin state<=IDLE;cpu_seen<=0;host_seen<=0;error_code<=0;host_error<=0;end
                       else if(state!=IDLE)cpu_rejected<=1;
                    1:if(state==IDLE||state==STAGE)begin state<=STAGE;cpu_seen<=0;host_seen<=0;end
                       else cpu_rejected<=1;
                    2,3:if(state==IDLE||state==STAGE)begin
                        error_code<=0;host_error<=0;host_seen<=0;
                        if(!armed)begin state<=FAIL;error_code<=E_NOT_ARMED;end
                        else if(cpu_cmd==3&&!staged)begin state<=FAIL;error_code<=E_STAGE;end
                        else if(next_id==0)begin state<=FAIL;error_code<=E_EXHAUSTED;armed<=0;end
                        else begin state<=QUEUED;req_lba<=cpu_lba;req_write<=cpu_cmd==3;
                            req_session<=session;req_id<=next_id;next_id<=next_id+1'b1;end
                        cpu_seen<=0;
                    end else cpu_rejected<=1;
                    default:cpu_rejected<=1;
                endcase
            end else begin
                // A disallowed CPU command during host work cannot block
                // the host claim, progress or terminal action.
                if(cpu_cmd_valid)cpu_rejected<=1;
                if(host_action_valid&&host_action_ready)case(host_action)
                    0:begin state<=CLAIMED;host_seen<=0;end
                    1:if(&host_seen)begin state<=DONE;error_code<=0;host_error<=0;end
                      else begin state<=FAIL;error_code<=E_PARTIAL;host_error<=0;end
                    2:begin state<=FAIL;error_code<=E_HOST;host_error<=host_done_error;end
                    default: ;
                endcase
            end
        end
    end
endmodule
