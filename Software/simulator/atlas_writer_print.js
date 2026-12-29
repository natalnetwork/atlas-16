/* AtlasWriter offline A4 print reference. No filesystem, printer, network,
 * browser font lookup or device calls. Exact AFN1 bits and native cell wrap. */
const AtlasWriterPrint=(()=>{
    "use strict";
    const COLS=56, WIDTH=784, HEIGHT=1165, PAGE_H=841.89, LEFT=52.64,TOP=56.69,SCALE=.625;
    const bounded=(n,a,b)=>Number.isInteger(n)&&n>=a&&n<=b;
    function font(words){
        const header=[0x4641,0x314e,1,32,95,21];
        if(!words||words.length!==2003||header.some((v,i)=>words[i]!==v)||
            !bounded(words[6],1,16)||!bounded(words[7],words[6],32))
            throw Error("Invalid AFN1 font header");
        const signed=v=>v<32768?v:v-65536;
        const glyphs=[];
        for(let i=0;i<95;i++){
            const start=8+21*i;
            const a=Array.from(words.slice(start,start+21));
            if(a.some(v=>!bounded(v,0,65535)))throw Error("Invalid AFN1 word");
            let [w,h,left,top,advance,...rows]=a;
            left=signed(left);top=signed(top);
            if(!bounded(w,1,16)||!bounded(h,1,16)||!bounded(left,-16,16)||
                !bounded(top,-16,16)||!bounded(advance,1,32)||
                rows.some((v,j)=>j>=h?v!==0:(v>>>w)!==0))throw Error("Invalid AFN1 glyph");
            glyphs.push({w,h,left,top,rows});
        }
        return {ascent:words[6],pitch:Math.max(17,words[7]),glyphs};
    }
    function layout(text,words){
        if(typeof text!=="string"||text.length>1024||Array.from(text).some(ch=>ch!=="\n"&&!bounded(ch.charCodeAt(0),32,126)))
            throw Error("Writer requires <=1024 printable ASCII/LF characters");
        const f=font(words),pageRows=Math.floor(HEIGHT/f.pitch),pages=[[]];
        let row=0,col=0;
        function assure(r){const p=Math.floor(r/pageRows);while(pages.length<=p)pages.push([]);return p;}
        for(const ch of text){
            if(col===COLS){row++;col=0;}
            const p=assure(row);
            if(ch==="\n"){row++;col=0;assure(row);continue;}
            const g=f.glyphs[ch.charCodeAt(0)-32];
            const x=col*14+g.left,y=(row%pageRows)*f.pitch+f.ascent+g.top;
            col++;
            if(x<0||y<0||x+g.w>WIDTH||y+g.h>pageRows*f.pitch)continue;
            for(let dy=0;dy<g.h;dy++){
                const bits=g.rows[dy];let dx=0;
                while(dx<g.w){
                    if(!((bits>>>dx)&1)){dx++;continue;}
                    const start=dx;
                    while(dx<g.w&&((bits>>>dx)&1))dx++;
                    pages[p].push([x+start,y+dy,dx-start]);
                }
            }
        }
        return {columns:COLS,rowPitch:f.pitch,pageRows,pages};
    }
    function pdf(text,words){
        const plan=layout(text,words);
        const objects=["","<< /Type /Catalog /Pages 2 0 R >>",""],kids=[];
        for(const runs of plan.pages){
            const page=objects.length,stream=page+1;kids.push(page+" 0 R");
            objects.push("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Resources << >> /Contents "+stream+" 0 R >>");
            let content="0 g\n";
            for(const [x,y,w] of runs){
                content+=(LEFT+x*SCALE).toFixed(3)+" "+(PAGE_H-TOP-(y+1)*SCALE).toFixed(3)+" "+(w*SCALE).toFixed(3)+" 0.625 re\n";
            }
            if(runs.length)content+="f\n";
            objects.push("<< /Length "+content.length+" >>\nstream\n"+content+"endstream");
        }
        objects[2]="<< /Type /Pages /Count "+kids.length+" /Kids ["+kids.join(" ")+"] >>";
        let out="%PDF-1.4\n";const offsets=[0];
        for(let i=1;i<objects.length;i++){offsets.push(out.length);out+=i+" 0 obj\n"+objects[i]+"\nendobj\n";}
        const xref=out.length;
        out+="xref\n0 "+objects.length+"\n0000000000 65535 f \n";
        for(const offset of offsets.slice(1))out+=String(offset).padStart(10,"0")+" 00000 n \n";
        out+="trailer\n<< /Size "+objects.length+" /Root 1 0 R >>\nstartxref\n"+xref+"\n%%EOF\n";
        // All generated characters are ASCII; xref offsets are byte offsets.
        return Uint8Array.from(out,ch=>ch.charCodeAt(0));
    }
    function fontFromCPU(cpu){
        const m=cpu?.mem;
        if(!m||m[3000]!==1||!bounded(m[3001],0,1))throw Error("No verified native GUI font loaded");
        const sel=m[3001],bank=cpu.page(213+sel);
        if(!bank||bank.length!==4096)throw Error("Missing active AFN1 font bank");
        const words=Array.from(bank.slice(0,2003));font(words);
        if(m[3000]!==1||m[3001]!==sel||m[3034]!==words[6]||m[3035]!==words[7])
            throw Error("Active font changed or metrics mismatch");
        return words;
    }
    return Object.freeze({layout,pdf,fontFromCPU});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=AtlasWriterPrint;
