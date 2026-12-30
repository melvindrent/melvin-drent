import {makeCard} from '../share-card.js';
import {profile} from '../content.js';

export async function GET() {
  const bytes=await makeCard(profile);
  return new Response(new Uint8Array(bytes),{headers:{'Content-Type':'image/jpeg'}});
}
