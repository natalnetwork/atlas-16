"""Source-only protected Document ROM menu integration experiment.

Retains every filesystem/app ownership check and the original scene gate.
This first slice does not migrate the rest of the AES desktop/app paths.
It is intentionally not an admissible physical ROM or released SDK.
"""
from atlas_dos_metadata import label,replace_once
from atlas_desktop_direct_launch import scene_stage

BASE='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7'

def transform(h,c,page7,font):
    # Reuse the independently audited fixed table update. The protected
    # page7 gate itself keeps every existing entry/return/owner/IRQ test.
    h,page7=scene_stage(h,page7,font)
    # Both keyboard paths ignore ESC at desktop scope (not inside apps).
    pattern='@25\nD=M\n@140\nD=D-A\n@SHELL_MODE_TEXT\nD;JEQ\n'
    a=h.index(label('SHELL_DESKTOP_POINTER_POLL'));b=h.index(label('DESKTOP_POINTER_CHECK_ACTIVE'))
    h=h[:a]+replace_once(h[a:b],pattern,pattern.replace('@SHELL_MODE_TEXT','@KEY_POLL'))+h[b:]
    h=replace_once(h,label('SHELL_DESKTOP_KEY')+pattern,label('SHELL_DESKTOP_KEY')+pattern.replace('@SHELL_MODE_TEXT','@KEY_POLL'))
    # Move the existing event 1 hit rectangle from the old visual X to
    # the explicit Text mode menu. Keeping the checked event path avoids
    # growing scarce common ROM. No other hit geometry is modified.
    a=h.index(label('APP_STATIC_HIT'));b=h.index(label('DESKTOP_HIT_NEXT_1'));body=h[a:b]
    body=replace_once(body,'@599\nD=D-A\n@DESKTOP_HIT_NEXT_1\nD;JLT\n@17\n','@344\nD=D-A\n@DESKTOP_HIT_NEXT_1\nD;JLT\n@110\n')
    body=replace_once(body,'@88\nD=D-A\n@DESKTOP_HIT_NEXT_1\nD;JLT\n@17\n','@0\nD=D-A\n@DESKTOP_HIT_NEXT_1\nD;JLT\n@26\n')
    h=h[:a]+body+h[b:]
    # Existing unimplemented Terminal icon/menu used to silently enter
    # TEXT. Until its protected modal integration, make those actions
    # inert in this isolated experiment. Preserve legacy app launcher
    # until its verified direct replacement is available.
    a=h.index(label('DESKTOP_LAUNCH_EVENT'));b=h.index(label('DESKTOP_EDITOR'));body=h[a:b]
    assert body.count('@SHELL_MODE_TEXT\nD;JEQ\n')==2
    h=h[:a]+body.replace('@SHELL_MODE_TEXT\nD;JEQ\n','@KEY_POLL\nD;JEQ\n')+h[b:]
    return h,c,page7
