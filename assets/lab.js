'use strict';
(()=>{
const bench=document.querySelector('.bench');
const single=(s)=>bench.querySelector(s);
const all=(s)=>Array.from(bench.querySelectorAll(s));
const groups=all('.chooser');
const num=n=>n.toLocaleString('en-US');
function bars(values){
  all('.bars>div').forEach((row,i)=>{
    row.querySelector('i').style.setProperty('--fill',values[i]/Math.max(...values)*100+'%');
    row.querySelector('b').textContent=num(values[i]);
  });
}
const presets={alt:'21212121',burst:'22221111',idle:'22201111'};
let events=presets.burst.split('').map(Number);
function refresh(){
  const args=groups.map(g=>g.querySelector('[aria-pressed=true]')?.dataset.value);
  if (bench.id==='kwt'){
    const rows=Number(args[0]), cycles=16*Math.ceil(99/rows)*64, base=71667;
    single('.gridpe').innerHTML='<i></i>'.repeat(rows*16);
    bars([cycles,base]);
    single('output').textContent=rows*16+' 个 PE，理想重叠下每层至少约 '+num(Math.max(base,cycles))+' 拍。'+(cycles>base?'计算时间更长。':'共享端口占用时间更长。');
  }
  if(bench.id==='sram'){
    const key=args.join('-')+'-';
    const dense=window.sweep[key+'dense'],sparse=window.sweep[key+'indexed'],auto=window.sweep[key+'adaptive'];
    const diff=auto[2]/dense[2]-1;
    bars([dense[2],sparse[2],auto[1],auto[2]]);
    single('output').textContent='自适应编码占 '+num(auto[0])+' 字节，'+num(auto[3])+' 块走索引，'+num(auto[4])+' 块回退定长。行内打包后'+(diff===0?'与定长读取次数相同。':'比定长'+(diff>0?'多读 ':'少读 ')+Math.abs(diff*100).toFixed(1)+'%。');
  }
  if(bench.id==='apb'){
    const key=parseInt(events.join(''),3)*5;
    const values=window.apbSamples.slice(key,key+5).split('');
    const wave=(label,level)=>{
      const d=events.map((e,i)=>(i?'V':'M0 ')+(level(e)?5:31)+'h50').join('');
      return '<div><span>'+label+'</span><svg viewBox="0 0 400 36" preserveAspectRatio="none" aria-hidden="true"><path d="'+d+'" stroke="currentColor" stroke-width="2" vector-effect="non-scaling-stroke" fill="none"/></svg></div>';
    };
    single('.signals').innerHTML=wave('VALID',s=>s!==0)+wave('READY',s=>s===1);
    all('.events button').forEach((btn,i)=>{
      const v=events[i],label=['空','传','停'][v];
      btn.textContent=label;
      btn.dataset.kind=v;
      btn.setAttribute('aria-label','第 '+(i+1)+' 拍，'+['空拍','传输','反压'][v]+'，点击切换');
    });
    single('.readings').innerHTML=['传输','反压','空拍','最长阻塞','中断'].map((k,i)=>'<div><span>'+k+'</span><b>'+(i===4?(values[i]==='1'?'触发':'无'):values[i])+'</b></div>').join('');
  }
}
groups.forEach(g=>g.querySelectorAll('button').forEach(btn=>btn.addEventListener('click',()=>{
  g.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
  if(bench.id==='apb')events=presets[btn.dataset.value].split('').map(Number);
  refresh();
})));
all('.events button').forEach((btn,i)=>btn.addEventListener('click',()=>{
 events[i]=(events[i]+1)%3;
 all('.chooser button').forEach(b=>b.setAttribute('aria-pressed',String(presets[b.dataset.value]===events.join(''))));
 refresh();
}));
refresh();
if('IntersectionObserver' in window){
 const tracker=new IntersectionObserver(changes=>{
   for(const x of changes)if(x.isIntersecting)document.querySelectorAll('aside a').forEach(a=>a.classList.toggle('active',a.hash==='#'+x.target.id));
 },{rootMargin:'-12% 0px -68% 0px'});
 document.querySelectorAll('.body section').forEach(s=>tracker.observe(s));
}
})();
