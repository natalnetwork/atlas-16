"""Generated document profile: independent metadata and HDL review, no physical permission."""
import json,re,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_file_document_qsys import MODULE,INSTANCE,EXPORT,OFFSET,SPAN,COMPONENT
from prepare_file_admin_profile import INSTANCE as ADMIN,OFFSET as ADMIN_OFFSET,SPAN as ADMIN_SPAN
from review_admin_file_qsys import window_metadata,window_hdl,EXPORTS as ADMIN_EXPORTS
from review_file_qsys import metadata as previous_metadata,hdl as previous_hdl,WINDOWS,roles,invert
from review_overlay_qsys_files import instances
from verify_extended_hps import require
EXPORTS={f'{EXPORT}_{k}':v for k,v in invert(roles(5)).items()}
EXPORTS[f'{EXPORT}_reset']=('Output',1)
ENDPOINTS={'overlay_ingress_slave':6,'file_windows_afsb':8,'file_windows_afge':5,ADMIN+'_slave':5,INSTANCE+'_slave':5}
def metadata(root):
 axi=previous_metadata(root)
 window_metadata(root,ADMIN,ADMIN_OFFSET,ADMIN_SPAN,2)
 window_metadata(root,INSTANCE,OFFSET,SPAN,2)
 return axi
def hdl(text,axi,submodules=None):
 f=previous_hdl(text,axi,module_name=MODULE,extra_exports={**ADMIN_EXPORTS,**EXPORTS},submodules=submodules,extra_endpoints={INSTANCE+'_slave':5})
 clean=re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S)
 require({row[0] for row in instances(clean,COMPONENT)}=={ADMIN,INSTANCE} and len(instances(clean,COMPONENT))==2,'exact two admin/document conduits required')
 window_hdl(text,axi,f,ADMIN,'file_admin',MODULE,ADMIN_EXPORTS,ENDPOINTS,submodules)
 window_hdl(text,axi,f,INSTANCE,EXPORT,MODULE,EXPORTS,ENDPOINTS,submodules)
 return f
def review(meta:Path,verilog:Path):
 require(meta.is_file() and verilog.is_file() and not meta.is_symlink() and not verilog.is_symlink(),'missing/unsafe generated inputs')
 require(meta.stat().st_size<20_000_000 and verilog.stat().st_size<10_000_000,'oversized generated inputs')
 raw=meta.read_bytes();require(b'<!DOCTYPE' not in raw.upper(),'DOCTYPE not allowed')
 axi=metadata(ET.fromstring(raw));fabric=hdl(verilog.read_text(),axi,submodules=verilog.parent/'submodules')
 windows={k:{'offset_bytes':v[1],'span_bytes':v[2]} for k,v in WINDOWS.items()}
 windows['admin']={'offset_bytes':ADMIN_OFFSET,'span_bytes':ADMIN_SPAN};windows['adw']={'offset_bytes':OFFSET,'span_bytes':SPAN}
 return {'status':'document_window_metadata_top_hdl_review_only','relative_windows':windows,'fabric':fabric,
         'physical_access_allowed':False,'generated_axi_completion_proven':False,'authority_proven':False,'full_qip_and_board_review_required':True}
