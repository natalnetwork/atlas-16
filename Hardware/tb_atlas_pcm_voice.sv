// Synthetic byte patterns only. Independent delayed single-word responder,
// verifies byte order, exact sample cadence, backpressure and cancel/drain.
`timescale 1ns/1ps
module tb_atlas_pcm_voice;
    reg clk=0,rst=1,start=0,stop=0,clear_status=0,loop=0;
    always #10 clk=~clk;
    reg[26:0] cfg_addr=0;
    reg[15:0] len=0,rate=0;
    wire active,busy,sample_valid,sample_strobe,refill_event,fault_event,fault_sticky,done_sticky;
    wire[7:0] sample;
    wire req_valid,rsp_ready;
    wire[25:0] req_addr;
    reg allow_req=1,allow_rsp=1,force_error=0,pending=0,stall_second=0;
    reg[25:0] captured;
    wire req_ready=allow_req&&!pending;
    wire rsp_valid=pending&&allow_rsp&&!(stall_second&&captured==1);
    wire rsp_error=force_error;
    function automatic [15:0] pattern(input[25:0] a);
        case(a)
            26'h3fffffe:pattern=16'h1234;
            26'h3ffffff:pattern=16'h5678;
            0:pattern=16'habcd;
            1:pattern=16'hef21;
            default:pattern={a[7:0],~a[7:0]};
        endcase
    endfunction
    wire[15:0] rsp_data=pattern(captured);
    atlas_pcm_voice dut(.clk(clk),.rst(rst),.start(start),.stop(stop),.clear_status(clear_status),
        .cfg_addr(cfg_addr),.cfg_len(len),.cfg_rate(rate),.cfg_loop(loop),.active(active),.busy(busy),
        .sample_valid(sample_valid),.sample_strobe(sample_strobe),.sample(sample),
        .refill_event(refill_event),.fault_event(fault_event),.fault_sticky(fault_sticky),.done_sticky(done_sticky),
        .mem_req_valid(req_valid),.mem_req_ready(req_ready),.mem_req_addr(req_addr),
        .mem_rsp_valid(rsp_valid),.mem_rsp_ready(rsp_ready),.mem_rsp_data(rsp_data),.mem_rsp_error(rsp_error));
    integer checks=0,tick=0,reqs=0,strobe_count=0,faults=0,refills=0;
    integer last_strobe=0,max_fifo=0;
    reg[7:0] samples[0:127];
    integer cycles[0:127];
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s tick=%0d req=%0d sample=%h",msg,tick,reqs,sample);end
    endtask
    always @(posedge clk)begin
        if(rst)begin pending<=0;captured<=0;tick=0;end
        else begin
            tick=tick+1;
            ck(dut.count<=4,"no FIFO overflow");if(dut.count>max_fifo)max_fifo=dut.count;
            if(req_valid&&req_ready)begin pending<=1;captured<=req_addr;reqs=reqs+1;end
            if(rsp_valid&&rsp_ready)pending<=0;
            #1;
            if(sample_strobe)begin
                samples[strobe_count]=sample;cycles[strobe_count]=tick;
                strobe_count=strobe_count+1;
                ck(sample_valid,"sample strobe implies valid");
                last_strobe=tick;
            end
            if(fault_event)faults=faults+1;
            if(refill_event)refills=refills+1;
        end
    end
    task launch(input[26:0]a,input[15:0]n,r,input logic repeat_mode);
        begin @(negedge clk);cfg_addr=a;len=n;rate=r;loop=repeat_mode;start=1;
            @(posedge clk);@(negedge clk);start=0;end
    endtask
    task halt;
        begin @(negedge clk);stop=1;@(posedge clk);@(negedge clk);stop=0;end
    endtask
    integer base_s,base_r,base_f,base_ref,i;
    initial begin
        repeat(3)@(negedge clk);rst=0;
        launch(27'h3fffffe,3,12,0);
        wait(!busy);@(negedge clk);
        ck(reqs==2&&strobe_count==3&&samples[0]==8'h12&&samples[1]==8'h34&&samples[2]==8'h56,"odd length high then low byte, last physical word");
        ck(cycles[1]-cycles[0]==12&&cycles[2]-cycles[1]==12&&tick-last_strobe>=12,"precise sample period including final hold");
        ck(done_sticky&&refills==1&&!sample_valid&&!fault_sticky,"block completion/refill event");
        base_s=strobe_count;base_r=reqs;base_f=faults;
        launch(27'h3ffffff,3,12,0);@(negedge clk);
        ck(!busy&&!active&&fault_sticky&&faults==base_f+1&&reqs==base_r,"reject overflow no memory request");
        launch(27'h4000000,1,12,0);@(negedge clk);
        ck(!busy&&reqs==base_r,"reject physical address bit26");
        launch(0,0,12,0);@(negedge clk);ck(!busy,"zero length rejected");
        launch(0,2,0,0);@(negedge clk);ck(!busy,"zero rate rejected");
        // Offered request must remain unchanged even when the voice stops.
        allow_req=0;launch(0,8,20,0);wait(req_valid);@(negedge clk);
        ck(req_addr==0,"offer correct word");
        halt;repeat(4)begin @(negedge clk);ck(req_valid&&req_addr==0&&busy&&!active&&!sample_valid,"stopped offered request remains stable");end
        allow_req=1;wait(!busy);@(negedge clk);ck(strobe_count==base_s,"cancelled response discarded");
        // Loop one-byte descriptor, two phases repeated at exact cadence.
        base_s=strobe_count;base_ref=refills;
        launch(0,1,20,1);wait(strobe_count>=base_s+4);@(negedge clk);
        for(i=0;i<4;i=i+1)begin ck(samples[base_s+i]==8'hab,"loop restarts high byte");if(i>0)ck(cycles[base_s+i]-cycles[base_s+i-1]==20,"loop sample cadence");end
        ck(refills>=base_ref+4&&!fault_sticky,"loop refill events");
        halt;wait(!busy);@(negedge clk);
        // Underflow once FIFO drains; silence sample without losing order.
        base_s=strobe_count;base_f=faults;
        stall_second=1;launch(0,4,3,0);wait(strobe_count==base_s+1);@(negedge clk);
        wait(faults>base_f);@(negedge clk);
        ck(samples[base_s]==8'hab&&samples[base_s+1]==8'hcd&&samples[base_s+2]==8'h80&&fault_sticky,"empty FIFO produces silence and IRQ");
        stall_second=0;allow_rsp=1;wait(!busy);@(negedge clk);
        ck(samples[strobe_count-2]==8'hef&&samples[strobe_count-1]==8'h21,"resume remaining sample order");
        // Explicit DMA error terminates; no fabricated sample.
        base_f=faults;base_s=strobe_count;force_error=1;
        launch(0,2,10,0);wait(!busy);@(negedge clk);
        ck(faults==base_f+1&&fault_sticky&&strobe_count==base_s,"terminal DMA error");
        force_error=0;@(negedge clk);clear_status=1;@(posedge clk);@(negedge clk);clear_status=0;#1;
        ck(!fault_sticky&&!done_sticky,"status clear");
        // Stop while an accepted request awaits a response.
        base_s=strobe_count;allow_rsp=0;launch(0,8,12,0);wait(pending);halt;
        repeat(5)begin @(negedge clk);ck(busy&&!active&&rsp_ready&&!sample_valid,"drain held accepted request");end
        allow_rsp=1;wait(!busy);@(negedge clk);ck(strobe_count==base_s,"no cancelled sample");
        // Fill and drain all FIFO slots with enough rate margin.
        base_s=strobe_count;launch(0,40,20,0);wait(!busy);@(negedge clk);
        for(i=0;i<40;i=i+1)begin
            if(i%2==0)ck(samples[base_s+i]==8'(pattern(26'(i/2))>>8),"long high byte");
            else ck(samples[base_s+i]==8'(pattern(26'(i/2))),"long low byte");
        end
        ck(strobe_count==base_s+40&&max_fifo==4&&!fault_sticky,"all FIFO slots and exact long playback");
        $display("PASS PCM voice %0d checks req=%0d samples=%0d faults=%0d refills=%0d",checks,reqs,strobe_count,faults,refills);$finish;
    end
    initial begin #200000;$fatal(1,"PCM voice timeout");end
endmodule
