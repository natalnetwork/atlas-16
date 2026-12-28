/* Validate an entire conventional ASCII .hack file before any guest input.
 * The parser never writes RAM; the UI sends native PUTHEX key commands. */
const AtlasMonitorImport=(()=>{
    const Export=typeof module!=="undefined"&&module.exports?require("./monitor_export.js"):AtlasMonitorExport;
    function parseHackBytes(bytes){
        function fail(){throw new RangeError(".hack muss 1–128 gültige 16-Bit-Binärwörter (ASCII, LF/CRLF) enthalten.")}
        if(!(bytes instanceof Uint8Array)||bytes.length<16||bytes.length>2304)fail();
        let text="";
        for(const b of bytes){if(b!==48&&b!==49&&b!==10&&b!==13)fail();text+=String.fromCharCode(b);}
        const lines=text.split(/\r?\n/);
        if(lines.at(-1)==="")lines.pop();
        if(lines.length<1||lines.length>128)fail();
        return lines.map(line=>{
            if(!/^[01]{16}$/.test(line))fail();
            const word=parseInt(line,2);if(!Export.validWord(word))fail();
            return word;
        });
    }
    return Object.freeze({parseHackBytes});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=AtlasMonitorImport;
