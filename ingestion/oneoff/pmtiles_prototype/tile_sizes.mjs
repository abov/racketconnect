// ADR 0067 prototype: tile count and gzip bytes per zoom (0-9) of PMTiles archives. Needs `npm i pmtiles@4.3.0` next to it.
// Usage: node tile_sizes.mjs a.pmtiles [b.pmtiles ...]
import fs from 'fs'; import {PMTiles} from 'pmtiles';
class Src{constructor(p){this.b=fs.readFileSync(p);this.p=p}getKey(){return this.p}async getBytes(o,l){return {data:this.b.buffer.slice(this.b.byteOffset+o,this.b.byteOffset+o+l)}}}
for (const f of process.argv.slice(2)){
 const pm=new PMTiles(new Src(f)); const h=await pm.getHeader();
 const zs={}; // walk all tiles via getZxy over bounds per zoom
 const lon2x=(lon,z)=>Math.floor((lon+180)/360*2**z), lat2y=(lat,z)=>{const r=lat*Math.PI/180;return Math.floor((1-Math.log(Math.tan(r)+1/Math.cos(r))/Math.PI)/2*2**z)};
 for(let z=0;z<=Math.min(h.maxZoom,9);z++){let n=0,b=0,mx=0;for(let x=lon2x(h.minLon,z);x<=lon2x(h.maxLon,z);x++)for(let y=lat2y(h.maxLat,z);y<=lat2y(h.minLat,z);y++){const t=await pm.getZxy(z,x,y);if(t){n++;b+=t.data.byteLength;mx=Math.max(mx,t.data.byteLength)}}zs[z]=`${n} tiles ${(b/1024).toFixed(0)}KB max ${(mx/1024).toFixed(0)}KB`}
 console.log(f,h.tileCompression,`dir ${h.rootDirectoryLength+h.leafDirectoryLength}B`,JSON.stringify(zs,null,0));
}
