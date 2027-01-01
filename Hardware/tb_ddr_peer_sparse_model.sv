// Simulation-only independent sparse 128MiB aperture with checked full line
// tags, byte enables and bounded response delay. No address aliasing or
// physical accesses; uninitialized test lines read zero. Not synthesizable.
module atlas_test_ddr_peer(
 input logic clk,rst,
 input logic [26:0] av_address,input logic [7:0] av_burstcount,input logic av_read,av_write,
 input logic [255:0] av_writedata,input logic [31:0] av_byteenable,
 output logic av_waitrequest,av_readdatavalid,output logic [255:0] av_readdata
);
 localparam integer SLOT_BITS=18,SLOTS=1<<SLOT_BITS;
 localparam [26:0] BASE=27'h0400000,LIMIT=27'h0800000;
 // Per-slot generation, not a 262144-bit vector update for every
 // write. Four-state uninitialized metadata is never considered a hit.
 // Reset advances the test-only generation once, invalidating all
 // lines with the same externally observable behavior as clearing used.
 reg [31:0] generation=1,slot_generation[0:SLOTS-1];
 reg in_reset=0;
 reg [21:0] tag[0:SLOTS-1];
 reg [255:0] data[0:SLOTS-1];
 reg pending=0;reg [255:0] line_value=0;
 integer cycle_count=0,delay_count=0,reads=0,writes=0,allocated=0;
 assign av_waitrequest=pending||cycle_count%5==1;
 function automatic integer slot_for(input [21:0] address);
   integer position;
   begin
      position=(int'(address)^(int'(address)>>SLOT_BITS))&(SLOTS-1);
      for(integer p=0;p<SLOTS;p++)begin
        if(slot_generation[position]!==generation||tag[position]===address)begin return position;end
        position=(position+1)&(SLOTS-1);
      end
      return -1;
   end
 endfunction
 always @(posedge clk)begin
   av_readdatavalid<=0;
   if(rst)begin
     if(!in_reset)begin
       if(generation==32'hffffffff)$fatal(1,"synthetic DDR generation exhausted");
       generation<=generation+1;
     end
     in_reset<=1;pending<=0;cycle_count<=0;delay_count<=0;reads<=0;writes<=0;allocated<=0;av_readdata<=0;
   end
   else begin
     in_reset<=0;
     cycle_count<=cycle_count+1;
     if(pending)begin
       if(delay_count==0)begin av_readdata<=line_value;av_readdatavalid<=1;pending<=0;end
       else delay_count<=delay_count-1;
     end
     if((av_read||av_write)&&!av_waitrequest)begin
       integer slot;reg [21:0] offset;reg [255:0] value;
       if(av_read==av_write||av_address<BASE||av_address>=LIMIT||av_burstcount!=1)
          $fatal(1,"synthetic DDR protocol/aperture violation %h",av_address);
       offset=22'(av_address-BASE);slot=slot_for(offset);
       if(slot<0)$fatal(1,"synthetic sparse DDR exhausted");
       value=slot_generation[slot]===generation?data[slot]:256'b0;
       if(av_read)begin
          if(av_byteenable!==32'hffffffff)$fatal(1,"read mask");
          reads<=reads+1;line_value<=value;pending<=1;delay_count<=cycle_count%7;
       end else begin
          if($countones(av_byteenable)!=2)$fatal(1,"write mask");
          for(integer b=0;b<32;b++)if(av_byteenable[b])value[b*8+:8]=av_writedata[b*8+:8];
          if(slot_generation[slot]!==generation)begin slot_generation[slot]<=generation;tag[slot]<=offset;allocated<=allocated+1;end
          data[slot]<=value;writes<=writes+1;
       end
     end
   end
 end
endmodule
