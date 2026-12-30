'use strict';

const nav = document.getElementById('nav');
const toggle = document.querySelector('.toggle');
const openMenu = state => {
  nav.classList.toggle('open', state);
  toggle.setAttribute('aria-expanded',String(state));
};
toggle.hidden=false;
toggle.addEventListener('click',()=>openMenu(toggle.getAttribute('aria-expanded')!=='true'));
document.addEventListener('click',e=>{ if (!toggle.contains(e.target)) openMenu(false); });
document.addEventListener('keydown',e=>{
  if(e.key==='Escape' && nav.classList.contains('open')) {
    openMenu(false); toggle.focus();
  }
});
document.addEventListener('focusin', e=>{
  if(!nav.contains(e.target) && !toggle.contains(e.target)) openMenu(false);
});
const setActive = () => {
  let current = document.body.dataset.page;
  for(const a of nav.children){
    if(a.dataset.page===current) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
};
window.addEventListener('hashchange',setActive);
setActive();

if (navigator.clipboard?.writeText) {
  const copy = document.querySelector('.copy-button');
  const label = document.getElementById('copy-status');
  const mail = document.getElementById('mail');
  let reset;
  copy.hidden=false;
  copy.addEventListener('click',async ()=>{
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(mail.textContent);
      copy.classList.add('copied');
      label.textContent='Email address copied';
    } catch {
      const selection = window.getSelection(), range = document.createRange();
      range.selectNodeContents(mail); selection.removeAllRanges(); selection.addRange(range);
      label.textContent='Email selected. Use your device’s Copy command.';
    }
    reset=setTimeout(()=>{copy.classList.remove('copied');label.textContent='';},2800);
  });
}

const tools = document.querySelector('.tools');
if (tools){
  tools.hidden=false;
  const buttons = [...tools.querySelectorAll('button[data-type]')];
  const search = tools.querySelector('input');
  const empty = document.querySelector('.empty');
  const status = document.querySelector('.result-status');
  const sections=[...document.querySelectorAll('.paper-group[data-group]')];
  const clean = text => text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]/g,'');
  const papers = sections.flatMap(section=>[...section.querySelectorAll('.entry')].map(entry=>({
    entry, type:section.dataset.group, words:clean((entry.dataset.doi||'')+' '+[...entry.querySelectorAll('h3,p')].map(e=>e.textContent).join(' ')+' '+section.querySelector('h2').textContent)})));
  let category='all';
  function refresh(sync){
    const words=search.value.trim().split(/\s+/).map(clean);
    let count=0;
    for(const button of buttons)button.setAttribute('aria-pressed',String(category===button.dataset.type));
    for(const item of papers){
      const matches=(category==='all'||category===item.type) && words.every(word=>item.words.includes(word));
      item.entry.hidden=!matches;
      if(matches)count++;
    }
    for(const section of sections) section.hidden=!section.querySelector('.entry:not([hidden])');
    empty.hidden=count>0;
    status.textContent=count+(count===1?' publication':' publications');
    if(sync){
      const params=new URLSearchParams();
      if(category!=='all')params.set('type',category);
      if(search.value.trim())params.set('q',search.value.trim());
      if (location.protocol !== "file:") history.replaceState(null,'',location.pathname+(params.size?'?'+params:''));
    }
  }
  for(const button of buttons)button.addEventListener('click',()=>{category=button.dataset.type;refresh(true);});
  search.addEventListener('input',()=>refresh(true));
  document.querySelector('.reset').addEventListener('click',()=>{
    search.value='';category='all';refresh(true);search.focus();
  });
  const params = new URLSearchParams(location.search);
  if(buttons.some(b=>b.dataset.type===params.get('type')))category=params.get('type');
  search.value=params.get('q')||'';
  refresh(false);
}
