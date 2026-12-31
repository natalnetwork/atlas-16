// CPU sector registers (0x6480 block) and HPS bridge words 0x10..0x1F.
// CPU writes must be retired/gated by caller. Both ports share core clock.
// Explicit INDEX then registered data/valid; no auto increment/side effect
// on plain combinational data read. Stale host ID cannot reach RAM.
module atlas_sector_mmio #(parameter SPLIT_CPU_STAGE=1) (
    input logic clk,rst,
    input logic cpu_write,
    input logic [3:0] cpu_offset,
    input logic [15:0] cpu_wdata,
    output logic [15:0] cpu_rdata,
    input logic hps_write,
    input logic [3:0] hps_offset,
    input logic [31:0] hps_wdata,
    output logic [31:0] hps_rdata
);
    logic [31:0] lba,host_session,host_id;
    logic [7:0] cpu_index,host_index;
    logic [15:0] cpu_hold,host_hold;
    logic cpu_read_valid,host_read_valid,cpu_rej,host_rej;
    wire armed,busy,done,error,buffer_valid,staged,protocol_rej,req_valid,req_write;
    wire [7:0] error_code,host_error;
    wire [31:0] req_session,req_id,req_lba;
    wire cpu_io_ready,cpu_rvalid,host_io_ready,host_rvalid,host_action_ready,host_arm_ready;
    wire [15:0] cpu_data,host_data;
    wire cpu_cmd=cpu_write&&cpu_offset==0&&cpu_wdata<=4;
    wire cpu_clear=cpu_write&&cpu_offset==0&&(cpu_wdata==0||cpu_wdata==5);
    wire cpu_ix=cpu_write&&cpu_offset==4&&cpu_wdata[15:8]==0&&!busy;
    wire cpu_dat=cpu_write&&cpu_offset==5;
    wire cpu_fetch=cpu_ix&&buffer_valid;
    wire host_ix=hps_write&&hps_offset==7&&hps_wdata[31:8]==0;
    wire host_dat=hps_write&&hps_offset==8&&hps_wdata[31:16]==0;
    wire host_fetch=host_ix&&busy&&req_write;
    wire host_arm=hps_write&&hps_offset==6&&hps_wdata==0;
    wire host_clear=hps_write&&hps_offset==6&&hps_wdata==4;
    wire host_do=hps_write&&hps_offset==6&&
        (hps_wdata==1||hps_wdata==2||(hps_wdata[31:16]==0&&hps_wdata[7:0]==3));
    wire host_token_ok=host_session==req_session&&host_id==req_id;
    atlas_sector_transport #(.SPLIT_CPU_STAGE(SPLIT_CPU_STAGE)) transport(.clk(clk),.rst(rst),.cpu_cmd_valid(cpu_cmd),.cpu_cmd(cpu_wdata[2:0]),.cpu_lba(lba),
        .cpu_io_valid(cpu_dat||cpu_fetch),.cpu_io_write(cpu_dat),.cpu_index(cpu_fetch?cpu_wdata[7:0]:cpu_index),
        .cpu_wdata(cpu_wdata),.cpu_stage_write(cpu_dat),.cpu_stage_index(cpu_index),.cpu_io_ready(cpu_io_ready),.cpu_rvalid(cpu_rvalid),.cpu_rdata(cpu_data),
        .armed(armed),.busy(busy),.done(done),.error(error),.buffer_valid(buffer_valid),.staged(staged),.cpu_rejected(protocol_rej),
        .error_code(error_code),.host_error(host_error),.host_arm_valid(host_arm),.host_arm_session(host_session),.host_arm_ready(host_arm_ready),
        .req_valid(req_valid),.req_write(req_write),.req_lba(req_lba),.req_session(req_session),.req_id(req_id),
        .host_action_valid(host_do),.host_action(hps_wdata[1:0]-2'd1),.host_session(host_session),.host_id(host_id),
        .host_done_error(hps_wdata[15:8]),.host_action_ready(host_action_ready),
        .host_io_valid(host_dat||host_fetch),.host_io_write(host_dat),.host_index(host_fetch?hps_wdata[7:0]:host_index),
        .host_wdata(hps_wdata[15:0]),.host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_data));
    always_ff @(posedge clk)begin
        if(rst)begin
            lba<=0;host_session<=0;host_id<=0;cpu_index<=0;host_index<=0;
            cpu_hold<=0;host_hold<=0;cpu_read_valid<=0;host_read_valid<=0;cpu_rej<=0;host_rej<=0;
        end else begin
            if(cpu_clear)cpu_rej<=0;
            if(protocol_rej)cpu_rej<=1;
            if(cpu_rvalid&&buffer_valid)begin cpu_hold<=cpu_data;cpu_read_valid<=1;end
            if(!buffer_valid)cpu_read_valid<=0;
            if(cpu_write)case(cpu_offset)
                0:if(cpu_cmd)cpu_read_valid<=0;else if(!cpu_clear)cpu_rej<=1;
                2:if(!busy)lba[15:0]<=cpu_wdata;else cpu_rej<=1;
                3:if(!busy)lba[31:16]<=cpu_wdata;else cpu_rej<=1;
                4:if(cpu_ix)begin cpu_index<=cpu_wdata[7:0];cpu_read_valid<=0;end else cpu_rej<=1;
                5:if(!cpu_io_ready)cpu_rej<=1;
                default:cpu_rej<=1;
            endcase
            if(host_clear)host_rej<=0;
            if(host_rvalid&&busy&&req_write&&host_token_ok)begin host_hold<=host_data;host_read_valid<=1;end
            if(!busy||!req_write||!host_token_ok)host_read_valid<=0;
            if(hps_write)case(hps_offset)
                4:begin host_session<=hps_wdata;host_read_valid<=0;end
                5:begin host_id<=hps_wdata;host_read_valid<=0;end
                6:begin
                    if(host_arm||host_do)host_read_valid<=0;
                    if((host_arm&&!host_arm_ready)||(host_do&&!host_action_ready)||(!host_arm&&!host_do&&!host_clear))host_rej<=1;
                end
                7:if(host_ix)begin host_index<=hps_wdata[7:0];host_read_valid<=0;
                        if(host_fetch&&!host_io_ready)host_rej<=1;
                    end else host_rej<=1;
                8:if(!host_dat||!host_io_ready)host_rej<=1;
                default:host_rej<=1;
            endcase
        end
    end
    wire cpu_visible=buffer_valid&&cpu_read_valid&&!rst;
    wire host_visible=busy&&req_write&&host_token_ok&&host_read_valid&&!rst;
    always_comb begin
        cpu_rdata=0;hps_rdata=0;
        if(!rst)begin
            case(cpu_offset)
                1:cpu_rdata={8'b0,cpu_visible,cpu_rej,staged,buffer_valid,error,done,busy,armed};
                2:cpu_rdata=lba[15:0];3:cpu_rdata=lba[31:16];4:cpu_rdata={8'b0,cpu_index};
                5:cpu_rdata=cpu_visible?cpu_hold:16'b0;
                6:cpu_rdata={host_error,error_code};default: ;
            endcase
            case(hps_offset)
                0:hps_rdata={24'b0,staged,buffer_valid,armed,error,done,busy,req_write&&busy,req_valid};
                1:hps_rdata=req_session;2:hps_rdata=req_id;3:hps_rdata=req_lba;
                4:hps_rdata=host_session;5:hps_rdata=host_id;7:hps_rdata={24'b0,host_index};
                8:hps_rdata=host_visible?{16'b0,host_hold}:32'b0;
                9:hps_rdata={30'b0,host_rej,host_visible};
                10:hps_rdata={16'b0,host_error,error_code};default: ;
            endcase
        end
    end
endmodule
