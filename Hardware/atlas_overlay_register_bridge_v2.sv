// M10-ROMBANK9e: distinct same-clock relative 32-bit slave to logical ATO2.
// No absolute HPS address, Qsys component, CDC or physical board binding.
// The external trusted supervisor owns lease_valid.
module atlas_overlay_register_bridge_v2(
    input logic clk,rst,lease_valid,
    input logic [5:0] avs_address,
    input logic avs_read,avs_write,
    input logic [3:0] avs_byteenable,
    input logic [31:0] avs_writedata,
    output logic [31:0] avs_readdata,
    output logic avs_waitrequest,
    output logic req_valid,
    input logic req_ready,
    output logic [3:0] req_opcode,
    output logic [31:0] req_epoch,req_sequence,
    output logic [3:0] req_pages,
    output logic [16:0] req_address,
    output logic [15:0] req_word,
    output logic [255:0] req_digest,
    input logic rsp_valid,
    output logic rsp_ready,
    input logic [31:0] rsp_epoch,rsp_sequence,
    input logic [3:0] rsp_code,
    input logic [15:0] rsp_word,
    input logic [31:0] capability,current_epoch,next_sequence,
    input logic [3:0] phase,
    input logic [255:0] verified_digest,
    input logic host_hold,image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
    input logic [16:0] written_words,verified_words,
    input logic [3:0] published_pages
);
    localparam logic [31:0] ATB2=32'h41544232,ATO2=32'h41544f32,GO=32'h474f2121,CLR=32'h434c5221,ACK=32'h41434b21;
    logic [12:0] stage_mask;
    logic [1:0] ack_mask;
    logic [31:0] ack_epoch,ack_sequence;
    logic pending,outstanding,bus_error;
    wire full_write=avs_write&&!avs_read&&avs_byteenable==4'hf;
    wire profile_ok=capability==ATO2;
    wire reply_visible=!rst&&lease_valid&&profile_ok&&outstanding&&!pending&&rsp_valid;
    assign avs_waitrequest=0; // relative zero-wait slave, not yet Qsys timing
    assign req_valid=!rst&&lease_valid&&profile_ok&&pending;
    assign rsp_ready=full_write&&avs_address==35&&avs_writedata==ACK&&
        reply_visible&&ack_mask==2'b11&&ack_epoch==rsp_epoch&&ack_sequence==rsp_sequence;

    // Status is live; a host reading a multiword snapshot must bracket it
    // with identity and lease reads. Reply fields are stable until ACK.
    always_comb begin
        avs_readdata=0;
        if(avs_read&&!avs_write&&avs_byteenable==4'hf)begin
            case(avs_address)
                0:avs_readdata=ATB2;
                1:begin
                    avs_readdata[0]=lease_valid&&profile_ok&&!rst;
                    avs_readdata[1]=outstanding&&lease_valid&&profile_ok&&!rst;
                    avs_readdata[2]=reply_visible;
                    avs_readdata[3]=bus_error;
                    avs_readdata[4]=host_hold;
                    avs_readdata[5]=cpu_blocked;
                    avs_readdata[6]=image_ready;
                    avs_readdata[7]=load_active;
                    avs_readdata[8]=verify_pending;
                    avs_readdata[12:9]=phase;
                    avs_readdata[16:13]=published_pages;
                    avs_readdata[17]=loader_fault;
                    avs_readdata[18]=pending&&lease_valid&&profile_ok&&!rst;
                end
                2:avs_readdata=capability;
                3:avs_readdata=current_epoch;
                4:avs_readdata=next_sequence;
                5:avs_readdata={15'b0,written_words};
                6,7,8,9,10,11,12,13:avs_readdata=verified_digest[255-32*(int'(avs_address)-6)-:32];
                14:avs_readdata={19'b0,stage_mask};
                15:avs_readdata={15'b0,verified_words};
                30:if(reply_visible)avs_readdata=rsp_epoch;
                31:if(reply_visible)avs_readdata=rsp_sequence;
                32:if(reply_visible)avs_readdata={rsp_word,12'b0,rsp_code};
                default:avs_readdata=0;
            endcase
        end
    end
    task automatic clear_stage;
        begin
            stage_mask<=0;req_opcode<=0;req_pages<=0;req_epoch<=0;req_sequence<=0;
            req_address<=0;req_word<=0;req_digest<=0;
        end
    endtask
    always_ff @(posedge clk)begin
        // Lease/profile loss overrides even an ACK on the same rising edge. No
        // stale staged field or outstanding response survives reconnection.
        if(rst||!lease_valid||!profile_ok)begin
            clear_stage();ack_mask<=0;ack_epoch<=0;ack_sequence<=0;
            pending<=0;outstanding<=0;bus_error<=0;
        end else begin
            if(pending&&req_ready)pending<=0;
            if(rsp_ready)begin
                outstanding<=0;ack_mask<=0;ack_epoch<=0;ack_sequence<=0;
                bus_error<=0;clear_stage();
            end
            if(avs_write)begin
                if(!full_write)bus_error<=1;
                else if(avs_address==35)begin
                    if(!rsp_ready)bus_error<=1; // wrong or incomplete ACK
                end else if(outstanding)begin
                    // No request staging during the entire request/reply
                    // lifetime, including compression latency.
                    if(reply_visible&&avs_address==33)begin ack_epoch<=avs_writedata;ack_mask[0]<=1;end
                    else if(reply_visible&&avs_address==34)begin ack_sequence<=avs_writedata;ack_mask[1]<=1;end
                    else bus_error<=1;
                end else begin
                    case(avs_address)
                        16:if(avs_writedata[31:8]==0)begin
                            req_opcode<=avs_writedata[3:0];req_pages<=avs_writedata[7:4];stage_mask[0]<=1;
                        end else bus_error<=1;
                        17:begin req_epoch<=avs_writedata;stage_mask[1]<=1;end
                        18:begin req_sequence<=avs_writedata;stage_mask[2]<=1;end
                        19:if(avs_writedata[31:17]==0)begin
                            req_address<=avs_writedata[16:0];stage_mask[3]<=1;
                        end else bus_error<=1;
                        36:if(avs_writedata[31:16]==0)begin
                            req_word<=avs_writedata[15:0];stage_mask[12]<=1;
                        end else bus_error<=1;
                        20,21,22,23,24,25,26,27:begin
                            req_digest[255-32*(int'(avs_address)-20)-:32]<=avs_writedata;
                            stage_mask[4'(avs_address-6'd16)]<=1;
                        end
                        28:if(avs_writedata==GO&&stage_mask==13'h1fff&&!bus_error&&!rsp_valid)begin
                            pending<=1;outstanding<=1;stage_mask<=0;ack_mask<=0;
                        end else bus_error<=1;
                        29:if(avs_writedata==CLR)begin clear_stage();bus_error<=0;ack_mask<=0;end
                           else bus_error<=1;
                        default:bus_error<=1;
                    endcase
                end
            end
        end
    end
endmodule
