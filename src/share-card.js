// Create a link preview from the same portrait, fonts and monogram as the site.
// Converting the local fonts to paths keeps the result consistent on GitHub Actions.
import sharp from 'sharp';
import opentype from 'opentype.js';
import {readFile} from 'node:fs/promises';
import {resolve,sep} from 'node:path';
import {waveArtwork} from './waves.js';

const width=1200, height=630;
const font = async name => opentype.parse(await readFile('fonts/'+name+'.ttf').then(b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.length)));
const innerSvg = svg => svg.replace(/^<svg[^>]*>/,'').replace(/<\/svg>\s*$/,'');
const measure=(face,text,size,spacing)=>face.getAdvanceWidth(text,size,{letterSpacing:spacing});

function line(face,text,x,y,size,limit,color,spacing=0) {
  const scale=Math.min(1,limit/measure(face,text,size,spacing));
  const path=face.getPath(text,x,y,size*scale,{letterSpacing:spacing});
  return '<path fill="'+color+'" d="'+path.toPathData(2)+'"/>';
}

// Keep the two lines close in length, including after a change of position.
function roleLines(face,text) {
  const words=text.trim().split(/\s+/);
  const length=s=>measure(face,s,33,-.012);
  if (length(text)<=580 || words.length<2) return [text];
  const options=words.slice(1).map((_,i)=>[words.slice(0,i+1).join(' '),words.slice(i+1).join(' ')]);
  const score=lines=>Math.max(...lines.map(length)) + (/\b(of|at|in|for|and)$/i.test(lines[0]) ? 80 : 0);
  return options.sort((a,b)=>score(a)-score(b))[0];
}

export async function makeCard(p) {
  const portrait=resolve('public',p.portrait.replace(/^\/+/, ''));
  if (!portrait.startsWith(resolve('public/assets')+sep)) throw new Error('Use a profile photo from public/assets');
  const [serif,sans,bold,md,curves,picture]=await Promise.all([
    font('source-serif-display'),font('dm-sans-regular'),font('dm-sans-semibold'),
    readFile('public/assets/md.svg','utf8').then(innerSvg),waveArtwork().then(innerSvg),
    sharp(portrait).rotate().resize(492,height,{fit:'cover',position:'centre'}).toBuffer()
  ]);
  const role=roleLines(sans,p.role);
  const label=new URL(p.website).hostname.replace(/^www\./,'');
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}">
    <defs><linearGradient id="navy" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#0d2441"/><stop offset="1" stop-color="#173f6e"/></linearGradient></defs>
    <rect width="1200" height="630" fill="url(#navy)"/>
    <g fill="none" transform="translate(126 350) scale(.82)" opacity=".78">${curves}</g>
    <g transform="translate(65 58)">${md.replace('#102c50','#c3dcff')}</g>
    ${line(serif,p.name,60,253,113,588,'#ffffff',-.036)}
    ${role.map((part,i)=>line(sans,part,66,330+i*42,33,580,'#f5f9ff',-.012)).join('')}
    ${line(bold,p.university,66,388+(role.length-1)*42,31,580,'#b4d7ff',-.012)}
    <path d="M66 546h45" stroke="#92b9e8" stroke-width="2"/>
    ${line(sans,label,128,554,24,495,'#deebfc',.02)}
  </svg>`;
  return sharp(Buffer.from(svg)).composite([{input:picture,top:0,left:708}])
    .jpeg({quality:91,mozjpeg:true,chromaSubsampling:'4:4:4'}).toBuffer();
}
