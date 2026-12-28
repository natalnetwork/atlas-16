/* Configured lexical highlighting and indentation reference for AtlasEdit.
 * No script, regex or executable code is accepted from a setup file.
 * This module describes/paints source; it does not parse or compile a language.
 */
(function(root){
"use strict";
const KINDS=["plain","keyword","builtin","constant","number","string","comment","operator"];
const IDS=["basic","python","c","jack","hack"];
const plain={id:"plain",name:"Klartext",extensions:[],caseInsensitive:false,
 words:{keyword:[],builtin:[],constant:[]},comments:{line:[],lineWords:[],block:[]},
 strings:{quotes:[],multiline:[],escape:"none"},numbers:{hex:false,suffix:""},indent:{kind:"none",size:2,open:[],close:[],middle:[],ifEnd:""}};
const isObj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const word=/^[A-Za-z_][A-Za-z0-9_]{0,63}$/;
function required(condition,message){if(!condition)throw Error("Setup: "+message);}
function list(a,valid,max=256){required(Array.isArray(a)&&a.length<=max&&a.every(valid),"ungültige Liste");return a;}
function small(x){return typeof x==="string"&&x.length>0&&x.length<=4&&/^[!-~]+$/.test(x);}
function words(a){return list(a,x=>typeof x==="string"&&word.test(x));}
function validate(raw){
 required(isObj(raw)&&raw.version===1&&isObj(raw.colors),"Version/Farben");
 const colors={};for(const theme of ["text","gui"]){
  const c=raw.colors[theme];required(isObj(c),"Farbschema "+theme);colors[theme]={};
  for(const k of KINDS){required(typeof c[k]==="string"&&/^#[0-9a-f]{6}$/i.test(c[k]),"Farbe "+theme+"/"+k);colors[theme][k]=c[k];}
 }
 const seen=new Set(),exts=new Set();
 const languages=list(raw.languages,isObj,5).map(p=>{
  required(IDS.includes(p.id)&&!seen.has(p.id),"doppelte oder unbekannte Sprache");seen.add(p.id);
  required(typeof p.name==="string"&&p.name.length>=1&&p.name.length<=40,"Sprachname");
  required(typeof p.caseInsensitive==="boolean","caseInsensitive");
  const extensions=list(p.extensions,x=>typeof x==="string"&&/^\.[a-z0-9]{1,12}$/i.test(x),16).map(x=>x.toLowerCase());
  required(extensions.length>=1,"Dateiendung fehlt");
  for(const x of extensions){required(!exts.has(x),"doppelte Dateiendung "+x);exts.add(x);}
  required(isObj(p.words)&&isObj(p.comments)&&isObj(p.strings)&&isObj(p.numbers)&&isObj(p.indent),"Sprachregeln fehlen");
  const w={};for(const k of ["keyword","builtin","constant"])w[k]=words(p.words[k]);
  const comments={line:list(p.comments.line,small,8),lineWords:words(p.comments.lineWords),block:list(p.comments.block,x=>Array.isArray(x)&&x.length===2&&x.every(small),4)};
  const strings={quotes:list(p.strings.quotes,x=>x==='"'||x==="'",2),multiline:list(p.strings.multiline,x=>x==='"""'||x==="'''",2),escape:p.strings.escape};
  required(["none","double","backslash"].includes(strings.escape),"String-Escape");
  required(typeof p.numbers.hex==="boolean"&&typeof p.numbers.suffix==="string"&&/^[uUlL]{0,4}$/.test(p.numbers.suffix),"Zahlenregeln");
  const i=p.indent;required(["none","explicit","colon","braces"].includes(i.kind)&&Number.isInteger(i.size)&&i.size>=1&&i.size<=8,"Einrückung");
  required(i.ifEnd===""||word.test(i.ifEnd),"Einrückungsabschluss");
  return {id:p.id,name:p.name,extensions,caseInsensitive:p.caseInsensitive,words:w,comments,strings,numbers:{hex:p.numbers.hex,suffix:p.numbers.suffix},
    indent:{kind:i.kind,size:i.size,open:words(i.open),close:words(i.close),middle:words(i.middle),ifEnd:i.ifEnd}};
 });
 required(seen.size===IDS.length,"alle fünf Sprachen müssen vorhanden sein");
 return {version:1,colors,languages};
}
function detect(setup,name){
 const lower=String(name).toLowerCase(),index=lower.lastIndexOf(".");
 const ext=index<0?"":lower.slice(index);
 return setup.languages.find(p=>p.extensions.includes(ext))||plain;
}
function lex(text,p){
 const result=Array(text.length).fill("plain"),n=text.length,fold=s=>p.caseInsensitive?s.toUpperCase():s;
 const sets={};for(const k of ["keyword","builtin","constant"])sets[k]=new Set(p.words[k].map(fold));
 const fill=(a,b,k)=>{for(let j=a;j<b;j++)result[j]=k;};
 let i=0,lineBlank=true;
 const wordStart=c=>/[A-Za-z_]/.test(c||""),wordPart=c=>/[A-Za-z0-9_]/.test(c||"");
 while(i<n){
  const c=text[i];
  if(c==="\n"){lineBlank=true;i++;continue;}
  if(c===" "||c==="\t"||c==="\r"){i++;continue;}
  const block=p.comments.block.find(b=>text.startsWith(b[0],i));
  if(block){const end=text.indexOf(block[1],i+block[0].length),j=end<0?n:end+block[1].length;fill(i,j,"comment");lineBlank=false;i=j;continue;}
  const lc=p.comments.line.find(x=>text.startsWith(x,i));
  if(lc){let j=text.indexOf("\n",i);if(j<0)j=n;fill(i,j,"comment");i=j;continue;}
  const multi=p.strings.multiline.find(q=>text.startsWith(q,i));
  const q=multi||p.strings.quotes.find(q=>q===c);
  if(q){
   let j=i+q.length;
   while(j<n){
    if(!multi&&text[j]==="\n")break;
    if(p.strings.escape==="backslash"&&text[j]==="\\"&&j+1<n&&text[j+1]!=="\n"){j+=2;continue;}
    if(text.startsWith(q,j)){
     if(!multi&&p.strings.escape==="double"&&text.startsWith(q+q,j)){j+=2*q.length;continue;}
     j+=q.length;break;
    }
    j++;
   }
   fill(i,j,"string");i=j;lineBlank=false;continue;
  }
  if(wordStart(c)){
   let j=i+1;while(j<n&&wordPart(text[j]))j++;
   const w=fold(text.slice(i,j));
   if(lineBlank&&p.comments.lineWords.map(fold).includes(w)){
    j=text.indexOf("\n",i);if(j<0)j=n;fill(i,j,"comment");i=j;continue;
   }
   for(const k of ["keyword","builtin","constant"])if(sets[k].has(w)){fill(i,j,k);break;}
   i=j;lineBlank=false;continue;
  }
  if(/[0-9]/.test(c)){
   let j=i+1;
   if(p.numbers.hex&&c==="0"&&/[xX]/.test(text[j]||"")&&/[0-9a-f]/i.test(text[j+1]||"")){
    j++;while(j<n&&/[0-9a-f]/i.test(text[j]))j++;
   }else while(j<n&&/[0-9]/.test(text[j]))j++;
   while(j<n&&p.numbers.suffix.includes(text[j]))j++;
   fill(i,j,"number");i=j;lineBlank=false;continue;
  }
  if("+-*/%&|^~!<>=?:;,.()[]{}@".includes(c))result[i]="operator";
  lineBlank=false;i++;
 }
 return result;
}
const countLeading=s=>s.match(/^ */)[0].length;
function codeText(text,p){const kind=lex(text,p);return [...text].map((c,i)=>c==="\n"?"\n":kind[i]==="comment"||kind[i]==="string"?" ":c).join("");}
function indentPlan(text,caret,p){
 required(Number.isInteger(caret)&&caret>=0&&caret<=text.length,"Cursor");
 const start=caret===0?0:text.lastIndexOf("\n",caret-1)+1;
 const end0=text.indexOf("\n",caret),end=end0<0?text.length:end0,atEnd=caret===end;
 const line=text.slice(start,atEnd?end:caret),oldIndent=countLeading(line),size=p.indent.size;
 const clean=codeText(text.slice(0,atEnd?end:caret),p).split("\n");
 const current=clean[clean.length-1],prev=clean.slice(0,-1);
 const fold=s=>p.caseInsensitive?s.toUpperCase():s;
 const first=s=>fold(s.trim().match(/^[A-Za-z_][A-Za-z0-9_]*/)?.[0]||"");
 const opens=s=>p.indent.open.map(fold).includes(first(s))&&(first(s)!=="IF"||!p.indent.ifEnd||fold(s.trim().match(/(?:^|[^A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)$/)?.[1]||"")===fold(p.indent.ifEnd));
 const closes=s=>p.indent.close.map(fold).includes(first(s));
 const middle=s=>p.indent.middle.map(fold).includes(first(s));
 let target=oldIndent,next=oldIndent;
 if(p.indent.kind==="explicit"){
  let depth=0;
  for(const row of prev){if(closes(row)||middle(row))depth=Math.max(0,depth-1);if(opens(row)||middle(row))depth++;}
  const here=Math.max(0,depth-Number(closes(current)||middle(current)));
  target=atEnd?here*size:oldIndent;
  next=atEnd?(here+Number(opens(current)||middle(current)))*size:oldIndent+size*Number(opens(current)||middle(current));
 }else if(p.indent.kind==="braces"){
  const delta=row=>[...row].reduce((d,c)=>d+(c==="{"?1:c==="}"?-1:0),0);
  let depth=0;for(const row of prev)depth=Math.max(0,depth+delta(row));
  const leading=current.trim().match(/^}+/)?.[0].length||0;
  target=atEnd?Math.max(0,depth-leading)*size:oldIndent;
  next=atEnd?Math.max(0,depth+delta(current))*size:Math.max(0,oldIndent+delta(current)*size);
 }else if(p.indent.kind==="colon"){
  const orig=text.slice(0,start).split("\n");orig.pop();
  let prevIndent=-1;for(let i=prev.length-1;i>=0;i--)if(prev[i].trim()){prevIndent=countLeading(orig[i]||"");break;}
  if(atEnd&&middle(current)&&oldIndent>0&&prevIndent<=oldIndent)target=Math.max(0,oldIndent-size);
  next=target+size*Number(p.indent.open.map(fold).includes(first(current))&&current.trimEnd().endsWith(":"));
 }
 return {start,end,atEnd,oldIndent,targetIndent:Math.min(256,target),nextIndent:Math.min(256,next)};
}
const api={validate,detect,lex,indentPlan};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasEditLanguages=api;
})(globalThis);
