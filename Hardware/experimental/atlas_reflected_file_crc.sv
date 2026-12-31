// Private source-only CRC experiment. No production address or trust
// mechanism. Only independently qualified live file service may select
// this candidate. 280 request or 60 reply words, reflected IEEE CRC32.
module atlas_reflected_file_crc #(parameter integer PARALLEL=0)(
 input wire clk,rst,trusted_live,service_active,irq_context,select,retire,
 input wire read_intent,write_intent,input wire[2:0]offset,input wire[15:0]wdata,
 output reg[15:0]rdata);
 reg active,fault;
 reg[1:0]mode;
 reg[8:0]accepted;
 reg[31:0]crc;
 wire busy;
 wire[8:0]limit=mode==1?9'd280:9'd60;
 wire idle=!active&&!fault&&!busy;
 wire done=active&&!fault&&!busy&&accepted==limit;
 wire ready=active&&!fault&&!busy&&accepted<limit;
 wire access_ok=!rst&&trusted_live&&service_active&&!irq_context&&select;
 wire selected_write=access_ok&&retire&&write_intent;
 wire abort=selected_write&&!read_intent&&offset==1&&wdata==0;
 wire start=selected_write&&!read_intent&&offset==1&&(wdata==1||wdata==2)&&idle;
 wire push=selected_write&&!read_intent&&offset==3&&ready;
 wire illegal=selected_write&&!(abort||start||push);
 wire clear_engine=rst||!trusted_live||abort||illegal||start;
 function automatic[31:0]bit_step(input[31:0]state,input value);
   bit_step=(state>>1)^((state[0]^value)?32'hedb88320:32'd0);
 endfunction
 function automatic[31:0]word_step(input[31:0]state,input[15:0]word_value);
   integer i;reg[31:0]s;
   begin
      s=state;for(i=0;i<16;i=i+1)s=bit_step(s,word_value[i]);word_step=s;
   end
 endfunction
 generate if(PARALLEL!=0)begin:parallel_word
   assign busy=1'b0;
   always @(posedge clk)begin
      if(clear_engine)crc<=32'hffffffff;
      else if(push)crc<=word_step(crc,wdata);
   end
 end else begin:serial_bits
   reg[15:0]data;
   reg[4:0]remaining;
   assign busy=remaining!=0;
   always @(posedge clk)begin
      if(clear_engine)begin crc<=32'hffffffff;data<=0;remaining<=0;end
      else if(busy)begin crc<=bit_step(crc,data[0]);data<=data>>1;remaining<=remaining-1'b1;end
      else if(push)begin data<=wdata;remaining<=5'd16;end
   end
 end endgenerate
 always @(posedge clk)begin
   if(rst||!trusted_live||abort)begin active<=0;fault<=0;accepted<=0;mode<=0;end
   else if(illegal)begin active<=0;fault<=1;accepted<=0;mode<=0;end
   else if(start)begin active<=1;fault<=0;accepted<=0;mode<=wdata[1:0];end
   else if(push)accepted<=accepted+1'b1;
 end
 // Reads are pure (no consumption or advance). A held instruction can
 // observe combinatorial data, but only retired writes alter state.
 always @* begin
   rdata=0;
   if(access_ok&&read_intent&&!write_intent)case(offset)
     0:rdata=16'hc3f2;
     2:rdata={accepted,1'b0,mode,fault,done,busy,ready};
     4:if(done)rdata=~crc[15:0];
     5:if(done)rdata=~crc[31:16];
     default:;
   endcase
 end
endmodule
