// One PCM voice: unsigned eight-bit samples, high byte first per
// 16-bit memory word, four-word FIFO, sample period in system clocks.
// Holds offered/accepted reads through stop, drains stale response.
// Input config latched on valid idle start; explicit error on invalid
// or busy start. IRQ refill = consumed block boundary, fault = missed
// sample deadline or invalid config/backend error.
module atlas_pcm_voice (
    input logic clk,rst,start,stop,clear_status,
    input logic [26:0] cfg_addr,
    input logic [15:0] cfg_len,cfg_rate,
    input logic cfg_loop,
    output logic active,busy,sample_valid,sample_strobe,
    output logic [7:0] sample,
    output logic refill_event,fault_event,fault_sticky,done_sticky,
    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_data,
    input logic mem_rsp_error
);
    typedef enum logic [1:0] {F_IDLE,F_OFFER,F_WAIT} fetch_t;
    fetch_t fetch_state;
    logic canceled;
    logic [15:0] fifo[0:3];
    logic [1:0] head,tail;
    logic [2:0] count;
    logic [25:0] start_addr,fetch_addr;
    logic [15:0] length_latched,rate_latched,samples_left,fetch_left,timer_count;
    logic loop_latched,low_next,started;
    wire [16:0] words=({1'b0,cfg_len}+17'd1)>>1;
    wire [27:0] last_addr={1'b0,cfg_addr}+{11'b0,words}-28'd1;
    wire config_ok=cfg_len!=0&&cfg_rate!=0&&!cfg_addr[26]&&!last_addr[27]&&!last_addr[26];
    wire accepted_start=start&&!busy&&config_ok&&!stop;
    wire reply=fetch_state==F_WAIT&&mem_rsp_valid;
    wire live_reply=reply&&!canceled&&active&&!stop;
    wire bad_reply=live_reply&&mem_rsp_error;
    wire push=live_reply&&!mem_rsp_error;
    wire due=active&&started&&timer_count==0&&samples_left!=0;
    wire pop=due&&count!=0&&(low_next||samples_left==1)&&!stop&&!bad_reply;
    assign busy=!rst&&(active||fetch_state!=F_IDLE);
    assign mem_req_valid=!rst&&fetch_state==F_OFFER;
    assign mem_rsp_ready=!rst&&fetch_state==F_WAIT;
    always_ff @(posedge clk)begin
        if(rst)begin
            fetch_state<=F_IDLE;canceled<=0;head<=0;tail<=0;count<=0;
            active<=0;sample<=8'h80;sample_valid<=0;sample_strobe<=0;
            refill_event<=0;fault_event<=0;fault_sticky<=0;done_sticky<=0;
            start_addr<=0;fetch_addr<=0;mem_req_addr<=0;length_latched<=0;
            rate_latched<=0;samples_left<=0;fetch_left<=0;timer_count<=0;
            loop_latched<=0;low_next<=0;started<=0;
        end else begin
            refill_event<=0;fault_event<=0;sample_strobe<=0;
            if(clear_status)begin fault_sticky<=0;done_sticky<=0;end
            case(fetch_state)
                F_IDLE:if(active&&fetch_left!=0&&count<4&&!stop)begin
                    mem_req_addr<=fetch_addr;fetch_state<=F_OFFER;canceled<=0;
                end
                F_OFFER:if(mem_req_valid&&mem_req_ready)fetch_state<=F_WAIT;
                F_WAIT:if(reply)begin fetch_state<=F_IDLE;end
                default:fetch_state<=F_IDLE;
            endcase
            if(push)begin
                fifo[tail]<=mem_rsp_data;tail<=tail+2'd1;
                fetch_addr<=fetch_addr+26'd1;fetch_left<=fetch_left-16'd1;
            end
            if(pop)head<=head+2'd1;
            case({push,pop})
                2'b10:count<=count+3'd1;
                2'b01:count<=count-3'd1;
                default: ;
            endcase
            if(start&&!accepted_start&&!stop)begin fault_event<=1;fault_sticky<=1;end
            if(stop||bad_reply)begin
                // Never retract OFFER or WAIT. In-flight response is
                // still accepted and intentionally dropped by stop.
                active<=0;started<=0;sample_valid<=0;sample<=8'h80;
                head<=0;tail<=0;count<=0;fetch_left<=0;samples_left<=0;
                if(fetch_state!=F_IDLE)canceled<=1;
                if(bad_reply)begin fault_event<=1;fault_sticky<=1;end
            end else if(accepted_start)begin
                active<=1;started<=0;sample_valid<=0;sample<=8'h80;
                fault_sticky<=0;done_sticky<=0;canceled<=0;
                head<=0;tail<=0;count<=0;low_next<=0;
                start_addr<=cfg_addr[25:0];fetch_addr<=cfg_addr[25:0];
                fetch_left<=words[15:0];length_latched<=cfg_len;
                samples_left<=cfg_len;rate_latched<=cfg_rate;
                loop_latched<=cfg_loop;timer_count<=0;
            end else if(active)begin
                if(!started)begin
                    if(count!=0)begin started<=1;timer_count<=0;end
                end else if(timer_count!=0)timer_count<=timer_count-16'd1;
                else if(samples_left==0)begin
                    // Last non-loop sample held for its full period.
                    active<=0;started<=0;sample_valid<=0;sample<=8'h80;
                    refill_event<=1;done_sticky<=1;
                end else begin
                    timer_count<=rate_latched-16'd1;
                    sample_strobe<=1;sample_valid<=1;
                    if(count==0)begin
                        // Deadline missed: output neutral, retain byte
                        // position; resume exact order once data arrives.
                        sample<=8'h80;fault_event<=1;fault_sticky<=1;
                    end else begin
                        sample<=low_next ? fifo[head][7:0] : fifo[head][15:8];
                        low_next<=!low_next;
                        samples_left<=samples_left-16'd1;
                        if(samples_left==1)begin
                            low_next<=0;
                            if(loop_latched)begin
                                samples_left<=length_latched;
                                fetch_addr<=start_addr;
                                fetch_left<=({1'b0,length_latched}+17'd1)>>1;
                                refill_event<=1;done_sticky<=1;
                            end
                        end
                    end
                end
            end
        end
    end
endmodule
