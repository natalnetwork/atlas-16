/* Atlas16 resource-designer project format, host-side proof of concept.
 * The current BASIC APP target can emit only actual SYS36..38 widgets.
 * No generated code for unimplemented OS controls or language backends.
 */
(function(root){
"use strict";
const W=854,H=480,MAX_NODES=64;
const ROOTS=["surface","window","dialog","messagebox","menu"];
const KINDS=["label","button","textview","group","box","textfield","checkbox","radio","list","scrollbar","slider","icon","image","menu-title","menu-item","separator","dropdown","progress"];
const NORMAL=KINDS.filter(k=>!["menu-title","menu-item"].includes(k));
const CHILDREN=Object.freeze({
 surface:NORMAL,window:NORMAL,dialog:NORMAL,messagebox:NORMAL,
 group:NORMAL,box:NORMAL,menu:["menu-title"],"menu-title":["menu-item","separator"]
});
function accepts(parent,child){return Object.hasOwn(CHILDREN,parent)&&CHILDREN[parent].includes(child);}
const EXTENSIONS={bas:"Atlas BASIC",c:"Atlas C",py:"Atlas Python",jack:"Jack",asm:"Hack Assembly"};
const fail=msg=>{throw new Error(msg);};
function exact(o,keys){
 if(!o||typeof o!=="object"||Array.isArray(o)||Object.keys(o).sort().join(",")!==keys.slice().sort().join(","))fail("Invalid record fields");
}
function integer(v,min,max){if(!Number.isInteger(v)||v<min||v>max)fail("Invalid integer or range");return v;}
function ascii(v,max,multi=false){if(typeof v!=="string"||v.length>max||[...v].some(c=>!(c==="\n"&&multi)&&!(c>=" "&&c<="~")))fail("Only bounded ASCII text is allowed");return v;}
function name(v){if(typeof v!=="string"||!/^[A-Z][A-Z0-9_]{0,23}$/.test(v))fail("Object name: A-Z, 0-9, underscore");return v;}
function target(v){if(typeof v!=="string"||!/^[A-Za-z0-9][A-Za-z0-9_.-]{0,15}$/.test(v)||!Object.hasOwn(EXTENSIONS,v.split(".").at(-1).toLowerCase())||!v.includes("."))fail("Select a supported Atlas source filename");return v;}
function rect(o,limitW,limitH){integer(o.x,0,limitW-1);integer(o.y,0,limitH-1);integer(o.w,1,limitW-o.x);integer(o.h,1,limitH-o.y);}
function validate(p){
 exact(p,["version","target","nextId","root","nodes"]);
 if(p.version!==1)fail("Unsupported resource version");
 target(p.target);integer(p.nextId,1,65536);
 exact(p.root,["kind","title","x","y","w","h"]);
 if(!ROOTS.includes(p.root.kind))fail("Unsupported resource root");
 ascii(p.root.title,80);rect(p.root,W,H);
 if(p.root.kind==="surface"&&(p.root.x!==0||p.root.y!==0||p.root.w!==W||p.root.h!==H))fail("APP surface must be 854x480");
 if(!Array.isArray(p.nodes)||p.nodes.length>MAX_NODES)fail("Object count limit 64");
 let seen=new Map(),names=new Set();
 for(const n of p.nodes){
  exact(n,["id","parent","kind","name","x","y","w","h","text"]);
  integer(n.id,1,65535);integer(n.parent,0,65535);name(n.name);
  if(seen.has(n.id)||names.has(n.name)||n.id>=p.nextId)fail("Duplicate or unallocated object ID/name");
  if(!KINDS.includes(n.kind))fail("Unknown widget kind");
  ascii(n.text,n.kind==="textview"?1024:80,n.kind==="textview");
  seen.set(n.id,n);names.add(n.name);
 }
 for(const n of p.nodes){
  let parent=n.parent?seen.get(n.parent):p.root;
  if(!parent||!accepts(parent.kind,n.kind))fail("Parent type "+(parent?.kind||"?")+" cannot contain "+n.kind);
  rect(n,parent.w,parent.h);
  let visited=new Set([n.id]),a=n;
  while(a.parent){if(visited.has(a.parent))fail("Cyclic resource");visited.add(a.parent);a=seen.get(a.parent);if(!a)fail("Unknown parent");}
 }
 return p;
}
function copy(p){return JSON.parse(JSON.stringify(p));}
function canonical(p){
 validate(p);
 // Stable explicit key order, preserve object order (paint order).
 let root={kind:p.root.kind,title:p.root.title,x:p.root.x,y:p.root.y,w:p.root.w,h:p.root.h};
 let nodes=p.nodes.map(n=>({id:n.id,parent:n.parent,kind:n.kind,name:n.name,x:n.x,y:n.y,w:n.w,h:n.h,text:n.text}));
 return JSON.stringify({version:1,target:p.target,nextId:p.nextId,root,nodes},null,2)+"\n";
}
function parse(s){if(typeof s!=="string"||s.length>131072)fail("Resource import limit");return validate(JSON.parse(s));}
function newProject(file="FORM.BAS",kind="surface"){
 if(!ROOTS.includes(kind))fail("Invalid root");
 let box=kind==="surface"?{x:0,y:0,w:W,h:H}:kind==="menu"?{x:0,y:0,w:W,h:100}:{x:80,y:50,w:620,h:360};
 return validate({version:1,target:file,nextId:1,root:{kind,title:"Atlas16",...box},nodes:[]});
}
function add(p,n){validate(p);if(p.nextId>65535)fail("Resource IDs exhausted");let q=copy(p);q.nodes.push({...n,id:q.nextId++});return validate(q);}
function update(p,id,patch){validate(p);if(Object.hasOwn(patch,"id"))fail("Object IDs never change");let q=copy(p),i=q.nodes.findIndex(n=>n.id===id);if(i<0)fail("Unknown object");q.nodes[i]={...q.nodes[i],...patch};return validate(q);}
function remove(p,id){validate(p);if(!p.nodes.some(n=>n.id===id))fail("Unknown object");let q=copy(p),gone=new Set([id]);for(let i=0;i<MAX_NODES;i++){let size=gone.size;for(const n of q.nodes)if(gone.has(n.parent))gone.add(n.id);if(size===gone.size)break;}q.nodes=q.nodes.filter(n=>!gone.has(n.id));return validate(q);}
// Paint and hit-test order is depth-first: siblings back to front, each
// container and its children together. Ordering consumes no extra fields.
function absolute(p){
 validate(p);const out=[];
 function visit(parent,x,y){
  for(const n of p.nodes.filter(n=>n.parent===parent)){
   const absX=x+n.x,absY=y+n.y;
   out.push({...n,absX,absY});visit(n.id,absX,absY);
  }
 }
 visit(0,p.root.x,p.root.y);return out;
}
function allowedParents(p,kind,id=0){
 validate(p);if(!KINDS.includes(kind))fail("Unknown widget kind");
 const excluded=new Set(id?[id]:[]);
 for(let i=0;i<MAX_NODES;i++){let size=excluded.size;for(const n of p.nodes)if(excluded.has(n.parent))excluded.add(n.id);if(size===excluded.size)break;}
 return [...(accepts(p.root.kind,kind)?[0]:[]),...p.nodes.filter(n=>!excluded.has(n.id)&&accepts(n.kind,kind)).map(n=>n.id)];
}
function arrange(p,ids,op){
 validate(p);
 const horizontal=["left","right","hcenter","hspace"].includes(op);
 if(!horizontal&&!["top","bottom","vcenter","vspace"].includes(op))fail("Unknown arrangement");
 const space=op.endsWith("space");
 if(!Array.isArray(ids)||ids.length<(space?3:2)||new Set(ids).size!==ids.length)fail("Select "+(space?3:2)+" distinct objects");
 const q=copy(p),ns=ids.map(id=>q.nodes.find(n=>n.id===id));
 if(ns.some(n=>!n)||ns.some(n=>n.parent!==ns[0].parent))fail("Select objects with the same parent");
 const a=horizontal?"x":"y",z=horizontal?"w":"h";
 const lo=Math.min(...ns.map(n=>n[a])),hi=Math.max(...ns.map(n=>n[a]+n[z]));
 if(space){
  const gap=hi-lo-ns.reduce((sum,n)=>sum+n[z],0);
  if(gap<0)fail("Not enough space for nonoverlapping distribution");
  ns.sort((n,m)=>n[a]-m[a]||n.id-m.id);
  let prefix=0;
  ns.forEach((n,i)=>{n[a]=lo+prefix+Math.round(i*gap/(ns.length-1));prefix+=n[z];});
 }else{
  for(const n of ns)n[a]=op==="left"||op==="top"?lo:op==="right"||op==="bottom"?hi-n[z]:Math.round((lo+hi-n[z])/2);
 }
 return validate(q);
}
function reorder(p,id,op){
 validate(p);if(!["front","back","forward","backward"].includes(op))fail("Unknown layer command");
 const q=copy(p),n=q.nodes.find(n=>n.id===id);if(!n)fail("Unknown object");
 const indices=q.nodes.map((x,i)=>x.parent===n.parent?i:-1).filter(i=>i>=0);
 const siblings=indices.map(i=>q.nodes[i]),at=siblings.findIndex(x=>x.id===id);
 const to=op==="front"?siblings.length-1:op==="back"?0:op==="forward"?Math.min(at+1,siblings.length-1):Math.max(at-1,0);
 siblings.splice(at,1);siblings.splice(to,0,n);indices.forEach((i,j)=>q.nodes[i]=siblings[j]);
 return validate(q);
}
// Pure resize calculation: opposite edge stays fixed, child bounds
// are retained, and pointer travel cannot cross the parent or invert.
function resizeGeometry(p,id,edge,dx,dy){
 validate(p);
 if(!['n','ne','e','se','s','sw','w','nw'].includes(edge)||!Number.isFinite(dx)||!Number.isFinite(dy))fail("Invalid resize delta");
 const n=p.nodes.find(q=>q.id===id);if(!n)fail("Unknown object");
 const parent=n.parent?p.nodes.find(q=>q.id===n.parent):p.root;
 let minW=1,minH=1;
 for(const child of p.nodes)if(child.parent===id){minW=Math.max(minW,child.x+child.w);minH=Math.max(minH,child.y+child.h);}
 const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
 let x=n.x,y=n.y,right=n.x+n.w,bottom=n.y+n.h;
 dx=Math.round(dx);dy=Math.round(dy);
 if(edge.includes('w'))x=clamp(x+dx,0,right-minW);
 if(edge.includes('e'))right=clamp(right+dx,x+minW,parent.w);
 if(edge.includes('n'))y=clamp(y+dy,0,bottom-minH);
 if(edge.includes('s'))bottom=clamp(bottom+dy,y+minH,parent.h);
 return {x,y,w:right-x,h:bottom-y};
}
function language(file){return EXTENSIONS[target(file).split(".").at(-1).toLowerCase()];}
function literal(text){return '"'+text.replaceAll('"','""')+'"';}
function generate(p,compile){
 validate(p);let lang=language(p.target),diagnostics=[];
 const blocked=()=>({ok:false,language:lang,diagnostics,source:null,bytes:null});
 if(lang!=="Atlas BASIC"){diagnostics.push(lang+": ATX3 GUI backend not yet implemented");return blocked();}
 if(p.root.kind!=="surface")diagnostics.push("Root "+p.root.kind+": OS window/dialog/menu service not yet implemented");
 const flat=absolute(p).filter(n=>n.kind!=="group");
 if(flat.length>32)diagnostics.push("Native frame supports at most 32 visible widgets");
 if(flat.filter(n=>n.kind==="textview").length>1)diagnostics.push("Native frame supports one TEXTVIEW");
 for(const n of flat){
  if(!["label","button","textview"].includes(n.kind))diagnostics.push(n.name+": "+n.kind+" is design-only");
  if(n.kind==="textview"&&n.text.includes("\n"))diagnostics.push(n.name+": multi-line code export not yet supported; use a single line");
 }
 if(diagnostics.length)return blocked();
 const buttons=flat.filter(n=>n.kind==="button");
 let code=["APP GUI","REM Generated layout; event handlers are editable in AtlasEdit.","DIM ACTIONID","ON START","  ACTIONID=0","ENDON"];
 if(buttons.length){
  code.push("ON ACTION","  ACTIONID=EVENTVALUE()");
  for(const n of buttons)code.push("  REM "+n.name+" action "+n.id);
  code.push("ENDON");
 }
 code.push("DRAW GUI");
 for(const n of flat){
  let x=n.absX,y=n.absY,t=literal(n.text);
  if(n.kind==="label")code.push("  LABEL "+[x,y,t].join(","));
  else if(n.kind==="button")code.push("  BUTTON "+[x,y,n.w,n.h,n.id,t].join(","));
  else if(n.kind==="textview")code.push("  TEXTVIEW "+[x,y,n.w,n.h,t,0].join(","));
 }
 code.push("ENDDRAW");
 let source=code.join("\n")+"\n";
 if(typeof compile!=="function"){diagnostics.push("Compiler is required to verify generated source");return blocked();}
 try {let bytes=compile(source);return {ok:true,language:lang,diagnostics,source,bytes};}
 catch(err){diagnostics.push("Compiler: "+String(err.message||err));return blocked();}
}
const api=Object.freeze({W,H,ROOTS:Object.freeze(ROOTS),KINDS:Object.freeze(KINDS),validate,canonical,parse,newProject,add,update,remove,absolute,allowedParents,arrange,reorder,resizeGeometry,language,generate});
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasResourceDesigner=api;
})(globalThis);
