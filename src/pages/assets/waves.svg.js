import {waveArtwork} from '../../waves.js';

export async function GET() {
  return new Response(await waveArtwork(), {
    headers: {'Content-Type':'image/svg+xml; charset=utf-8'}
  });
}
