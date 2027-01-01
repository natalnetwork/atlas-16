#!/usr/bin/env python3
"""Opt-in isolated sector operand, applied to exact R6 or repo top variant."""
import argparse
from pathlib import Path

def once(source,old,new):
    if source.count(old)!=1:raise ValueError('missing or ambiguous sector-store anchor: '+old[:100])
    return source.replace(old,new,1)

def patch_cpu(source):
    source=once(source,'parameter integer PURE_STORE = 0 // separate A/D-only file-store datapath',
                'parameter integer PURE_STORE = 0, // separate A/D-only file-store datapath\n    parameter integer SECTOR_STORE = 0 // isolated A/D/sector-M datapath')
    source=once(source,'output wire [15:0] pure_store_data // valid only for a pure M-destination store',
                'output wire [15:0] pure_store_data, // valid only for a pure M-destination store\n    input logic [15:0] sector_mem_in, // local sector-MMIO readback, not general memory\n    output wire [15:0] sector_store_data // valid only at selected sector store')
    source=once(source,'    assign mem_addr  = {1\'b0, reg_a[14:0]};',
'''    // The sector device is addressed exclusively within 0x6480..6486.
    // For an accepted sector store its local readback is exactly Memory[A].
    // Unlike the pure file port, preserve every M-source RMW encoding.
    // Do NOT route through the unrelated peripheral/read-authority mux.
    // Architectural ALU, retirement, IRQ and actual write gates unchanged.
    generate if(SECTOR_STORE!=0)begin:independent_sector_store
        wire [5:0] sector_comp=c.comp;
        wire [15:0] sector_y=(inst_type==C_INST&&c.a_bit) ? sector_mem_in : reg_a;
        wire [15:0] sector_value /* synthesis keep */;
        hack_alu sector_alu(.x(reg_d),.y(sector_y),.comp(sector_comp),.out(sector_value),.zr(),.ng());
        assign sector_store_data=sector_value;
    end else begin:no_independent_sector_store
        assign sector_store_data=16'b0;
    end endgenerate
    assign mem_addr  = {1'b0, reg_a[14:0]};''')
    return source

def patch_top(source):
    has_r3='FILE_DOCUMENT_READ_PIPELINE=0' in source
    old='FILE_DOCUMENT_CANDIDATE=0, FILE_DOCUMENT_READ_PIPELINE=0)' if has_r3 else 'FILE_DOCUMENT_CANDIDATE=0)'
    source=once(source,old,old[:-1]+', FILE_DOCUMENT_SECTOR_STORE=0)')
    anchor='(FILE_DOCUMENT_READ_PIPELINE==0 || (FILE_DOCUMENT_READ_PIPELINE==1 && FILE_DOCUMENT_CANDIDATE==1 && FILE_SERVICE_CANDIDATE!=0));' if has_r3 else '(FILE_DOCUMENT_CANDIDATE==0 || (FILE_DOCUMENT_CANDIDATE==1 && FILE_SERVICE_CANDIDATE!=0));'
    condition='(FILE_DOCUMENT_SECTOR_STORE==0 || (FILE_DOCUMENT_SECTOR_STORE==1 && FILE_DOCUMENT_CANDIDATE==1 && FILE_SERVICE_CANDIDATE!=0'+(' && FILE_DOCUMENT_READ_PIPELINE==0' if has_r3 else '')+'));'
    source=once(source,anchor,anchor[:-1]+' &&\n        '+condition)
    gate='FILE_SERVICE_CANDIDATE!=0 || FILE_DOCUMENT_CANDIDATE!=0'+(' || FILE_DOCUMENT_READ_PIPELINE!=0' if has_r3 else '')
    source=once(source,'(('+gate+') && !FILE_CONFIG_VALID)', '(('+gate+' || FILE_DOCUMENT_SECTOR_STORE!=0) && !FILE_CONFIG_VALID)')
    source=once(source,'    wire [15:0] cpu_file_store_data;', '''    wire [15:0] cpu_file_store_data,cpu_sector_store_data;
    logic [15:0] storage_rd;''')
    source=once(source,'.PURE_STORE(FILE_SERVICE_CANDIDATE!=0 && FILE_CONFIG_VALID)) cpu_inst (',
                '.PURE_STORE(FILE_SERVICE_CANDIDATE!=0 && FILE_CONFIG_VALID),\n               .SECTOR_STORE(FILE_DOCUMENT_SECTOR_STORE!=0 && FILE_CONFIG_VALID)) cpu_inst (')
    source=once(source,'        .pure_store_data(cpu_file_store_data),',
                '        .pure_store_data(cpu_file_store_data),\n        .sector_mem_in(storage_rd),.sector_store_data(cpu_sector_store_data),')
    source=once(source,'    logic [15:0] storage_rd;\n    atlas_sector_mmio storage_mmio (',
                '''    // Actual legacy storage write strobe is unchanged. Only its data
    // cone can bypass unrelated file/CRC/echo read authority. Statically
    // disjoint address selection proves Memory[A] equals storage_rd at
    // every accepted sector write (including RMW).
    wire [15:0] sector_write_data = (FILE_DOCUMENT_SECTOR_STORE!=0 && FILE_CONFIG_VALID) ?
                                    cpu_sector_store_data : cpu_mem_out;
    atlas_sector_mmio storage_mmio (''')
    source=once(source,'.cpu_wdata(cpu_mem_out),.cpu_rdata(storage_rd),',
                '.cpu_wdata(sector_write_data),.cpu_rdata(storage_rd),')
    return source

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cpu',type=Path);p.add_argument('top',type=Path)
    a=p.parse_args();cpu=patch_cpu(a.cpu.read_text());top=patch_top(a.top.read_text())
    a.cpu.write_text(cpu);a.top.write_text(top)
