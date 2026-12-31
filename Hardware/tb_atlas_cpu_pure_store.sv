// R3: independent A/D ALU value for pure writes, including all 64 comp encodings.
module tb_atlas_cpu_pure_store;
 logic clk=0,rst=1,hold=0;
 logic [15:0] instruction=0,mem_in=0;
 wire [15:0] normal,storevalue,addr;
 wire ri,wi,retire;
 int checks=0;
 hack_cpu #(.STALLABLE(1),.PURE_STORE(1)) dut(.clk(clk),.rst(rst),.hold(hold),.instruction(instruction),.mem_in(mem_in),.mem_out(normal),.mem_addr(addr),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pure_store_data(storevalue),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 task tick; #2;clk=1;#2;clk=0;#2;endtask
 task load_a(input int v);instruction=16'(v&32767);tick();endtask
 logic [15:0] previous;
 initial begin
  tick();rst=0;
  for(int n=0;n<128;n++)begin
   load_a(n*257+19);
   // D=A; then modify A independently, including mixed signs through D=!D.
   instruction=16'hec10;tick();
   if(n[0])begin instruction=16'he350;tick();end
   load_a(n*179+3);
   if(n[1])begin instruction=16'hec60;tick();end // A=!A, including high bit
   for(int comp=0;comp<64;comp++)begin
    instruction={4'b1110,6'(comp),3'b001,3'b000};
    mem_in=16'(n*971+comp*719);#1;
    if(!retire||ri||!wi||storevalue!==normal)$fatal(1,"pure store value differs comp=%d vector=%d",comp,n);checks++;
    previous=storevalue;mem_in=~mem_in;#1;
    if(storevalue!==previous||storevalue!==normal)$fatal(1,"memory dependency comp=%d",comp);checks++;
    instruction={4'b1111,6'(comp),3'b001,3'b000};#1;
    if(!retire||!ri||!wi||storevalue!==previous)$fatal(1,"independent A/D output altered by M selection");checks++;
    hold=1;#1;if(retire)$fatal(1,"hold retired an instruction");hold=0;checks++;
   end
  end
  $display("PASS pure store %0d checks",checks);$finish;
 end
endmodule
