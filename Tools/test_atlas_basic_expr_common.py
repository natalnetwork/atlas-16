"""Repartition native numeric expression code to common ROM, no ISA change."""
import argparse,json,tempfile
from pathlib import Path
from build_atlas_os_overlay_candidate import build
from atlas_instruction_image import verify_image

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("sdk",type=Path);a.add_argument("--font",type=Path,required=True)
    a.add_argument("--baseline",action="store_true");opt=a.parse_args()
    args=dict(desktop_shell=True,monitor_page=True,basic_arrays=True,basic_strings=True,
              editor_test=True,basic_slices=True,basic_compare=True,basic_input=True,
              basic_prompt=True,basic_mod=True,basic_string_input=True,basic_val=True,
              basic_str=True,basic_concat=True)
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/"base";b=build(opt.sdk,opt.font,p,**args)
        q=Path(temp)/"candidate"
        c=build(opt.sdk,opt.font,q,**args) if opt.baseline else build(opt.sdk,opt.font,q,**args,basic_expr_common=True)
        l=json.loads((q/"labels.json").read_text())
        assert l["BASIC_EXPR"][0] is None, l["BASIC_EXPR"]
        assert l["BASIC_EXPR_FROM"][0] is None and l["BE_VAL"][0] is None
        assert l["BASIC_CONTROL"][0]==1 and l["BASIC_LINE"][0]==1
        assert c["common_linked_words"]<=24576 and c["page1_words"]<=b["page1_words"]-1000
        assert c["published_pages"]==3 and c["page0_words"]==b["page0_words"] and c["page2_words"]==b["page2_words"]
        manifest=json.loads((q/"manifest.json").read_text())
        verify_image((q/"instruction_store.rom16le").read_bytes(),manifest,manifest["image_sha256"])
        print("PASS common expression partition",b["common_linked_words"],b["page1_words"],"->",c["common_linked_words"],c["page1_words"],manifest["image_sha256"])
if __name__=="__main__":main()
