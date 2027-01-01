#!/usr/bin/env python3
"""Exact document-board reset qualification transform; no physical operation.
Keep legacy render() intact for reproducibility of R1-R5 packages.
"""
from prepare_file_document_continuity_board import render
from prepare_file_board_shell import replace_once
from review_atlas_document_v4_map import require

ANCHOR='    wire [4:0] host_addr;'
INSTANCE='''    // Board key reset: immediate asynchronous assertion and release
    // only after three CLOCK_50 edges. No raw KEY0 fanout downstream.
    wire qualified_key0_n;
    atlas_board_key_reset board_key(.clk(CLOCK_50),.key_n(KEY[0]),
        .qualified_key_n(qualified_key0_n));
'''

def qualify(source):
 require(source==render() and source.count('KEY[0]')==11 and 'qualified_key0_n' not in source,'unexpected legacy document board shell')
 changed=replace_once(source.replace('KEY[0]','qualified_key0_n'),ANCHOR,INSTANCE+ANCHOR)
 require(changed.count('KEY[0]')==1 and changed.count('qualified_key0_n')==13,'raw key escaped qualifier')
 return changed

def verify(source,candidate):
 require(candidate==qualify(source),'not the exact qualified-reset shell')
 require('.continuity_external_loss(!qualified_key0_n||port_reset_active||!file_board_ready||overlay_host_protocol_fault)' in candidate,'continuity loss not retained')
 require('wire [1:0] core_key={KEY[1],qualified_key0_n&&!client_hold};' in candidate and '.reset_reset_n(qualified_key0_n)' in candidate,'client hold or Qsys reset changed')
 return True

def render_qualified():return qualify(render())
