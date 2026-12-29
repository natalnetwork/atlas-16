// MIT — optional protected, synchronous coherent authority snapshot.
// No physical map or authorization provider; observer admission is external.
module atlas_ne2000_authority_view(
    input logic clk,rst,observer_fence,observer_authorized,
    input logic source_authorized,
    input logic [63:0] source_lifetime,source_lease,source_session,
    input logic req_valid,req_write,
    input logic [3:0] req_offset,
    input logic [31:0] req_wdata,
    input logic [3:0] req_byteenable,
    output logic req_ready,
    input logic rsp_ready,
    output logic rsp_valid,rsp_error,
    output logic [31:0] rsp_rdata
);
    logic held_q,active_q,invalid_q,reply_q,error_q;
    logic [191:0] snapshot_q;
    logic [31:0] data_q;
    wire allowed=!rst&&!observer_fence&&observer_authorized;
    wire [191:0] source_tuple={source_session,source_lease,source_lifetime};
    wire malformed=source_authorized&&(source_lifetime==0||source_lease==0||source_session==0);
    wire source_active=source_authorized&&!malformed;
    wire changed=held_q&&(source_tuple!=snapshot_q||source_active!=active_q||malformed);
    wire invalid=held_q&&(invalid_q||changed);
    wire [31:0] status={29'b0,invalid,held_q&&active_q&&!invalid,held_q};
    wire [191:0] words=invalid?192'b0:snapshot_q;
    assign req_ready=allowed&&!reply_q;
    assign rsp_valid=allowed&&reply_q;
    assign rsp_error=rsp_valid&&error_q;
    assign rsp_rdata=rsp_valid?data_q:32'b0;
    wire take=req_valid&&req_ready;

    always_ff @(posedge clk)begin
        if(!allowed)begin
            held_q<=0;active_q<=0;invalid_q<=0;snapshot_q<=0;
            reply_q<=0;error_q<=0;data_q<=0;
        end else begin
            if(changed)invalid_q<=1;
            if(rsp_valid&&rsp_ready)begin reply_q<=0;error_q<=0;data_q<=0;end
            if(take)begin
                reply_q<=1;error_q<=1;data_q<=0;
                if(req_byteenable==4'hf)begin
                    if(req_write)begin
                        if(req_offset==0&&req_wdata==1&&!held_q)begin
                            held_q<=1;active_q<=source_active;invalid_q<=malformed;
                            snapshot_q<=source_tuple;error_q<=0;
                            data_q<={29'b0,malformed,source_active,1'b1};
                        end else if(req_offset==0&&req_wdata==2&&held_q)begin
                            data_q<=status;error_q<=0;
                            held_q<=0;active_q<=0;invalid_q<=0;snapshot_q<=0;
                        end
                    end else begin
                        case(req_offset)
                          0:begin error_q<=0;data_q<=32'h4e413031;end
                          1:begin error_q<=0;data_q<=status;end
                          2:if(held_q)begin error_q<=0;data_q<=words[31:0];end
                          3:if(held_q)begin error_q<=0;data_q<=words[63:32];end
                          4:if(held_q)begin error_q<=0;data_q<=words[95:64];end
                          5:if(held_q)begin error_q<=0;data_q<=words[127:96];end
                          6:if(held_q)begin error_q<=0;data_q<=words[159:128];end
                          7:if(held_q)begin error_q<=0;data_q<=words[191:160];end
                          default:begin end
                        endcase
                    end
                end
            end
        end
    end
endmodule
