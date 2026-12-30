import {readFile} from 'node:fs/promises';
import settings from '../content/website.json';

// Keep one set of paths for the website and its social image.
export async function waveArtwork() {
  const svg=await readFile('public/assets/curves.svg','utf8');
  if (settings.waves!=='gold') return svg;
  return svg.replace(/stop-color="#[a-f0-9]{6}"/gi,'stop-color="#CC9933"')
    .replace('stop-opacity=".5"','stop-opacity=".67"')
    .replace('stop-opacity=".73"','stop-opacity=".93"')
    .replace('stop-opacity=".25"','stop-opacity=".38"');
}
