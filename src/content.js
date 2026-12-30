import profile from '../content/profile.json';
import academic from '../content/academic.json';

export {profile, academic};
const prefix = import.meta.env.BASE_URL.replace(/\/+$/, '');
export function local(path = '/') {
  if (!path) return undefined;
  if (typeof path !== 'string' || path.startsWith('//') || path.includes('..') || /[:\\]/.test(path))
    throw new Error('Invalid internal path: ' + path);
  return prefix + '/' + path.replace(/^\/+/, '');
}
export function web(href) {
  if (!href) return undefined;
  const url = new URL(href);
  if (!['https:', 'http:'].includes(url.protocol)) throw new Error('Expected web URL');
  return url.href;
}
export function paragraphs(s) {return (s || '').split(/\n\s*\n/).map(x=>x.trim()).filter(Boolean)}
export const doi = paper => (paper.doi || '').trim().toLowerCase().replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:\s*)/i,'');
export function publishedDoiUrl(paper) {
  const id=doi(paper);
  if (paper.link_title===false || paper.category==='working' || !/^10\.\d{4,9}\/\S+$/.test(id)) return;
  // A working paper may still carry its preprint DOI when its status changes.
  if (/^10\.(2139\/ssrn\.|48550\/arxiv\.)/i.test(id)) return;
  return 'https://doi.org/'+id.split('/').map(encodeURIComponent).join('/');
}
export const groups = [
  ['journal','Journal articles','Journal publications','h.uu2jahupy9xe'],
  ['working','Working papers','Working papers','h.bgycdxw8t44f'],
  ['conference','Conference','Refereed conference proceedings','h.bitaw1n5gwy6'],
  ['professional','Professional','Professional publications','h.fc7smo9z7qns']
];
function records(files) {
  return Object.entries(files).map(([path,data])=>({...data,slug:path.split('/').pop().slice(0,-5)}))
    .filter(x=>!x.draft).sort((a,b)=>(Number(b.year)||0)-(Number(a.year)||0) || (a.order??0)-(b.order??0) || a.title.localeCompare(b.title));
}
export const papers=records(import.meta.glob('../content/papers/*.json',{import:'default',eager:true}));
export const projects=profile.show_projects ? records(import.meta.glob('../content/projects/*.json',{import:'default',eager:true})).filter(project=>!project.paper||papers.some(p=>p.slug===project.paper)) : [];
export const paperBySlug=slug=>papers.find(p=>p.slug===slug);
export const sectionNames = {
  positions:'Appointments',education:'Education',editorial:'Editorial positions',service:'Academic service',
  courses:'Teaching',students:'PhD supervision',awards:'Research and teaching awards',grants:'Grants'
};
