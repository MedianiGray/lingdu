
(function(){
  var root=document.documentElement;
  var fs=parseFloat(localStorage.getItem('ld.read.fs')||'1');
  var th=localStorage.getItem('ld.read.theme')||'';
  if(th) root.setAttribute('data-theme',th);
  root.style.setProperty('--fs',fs);
  function setFs(v){fs=Math.min(1.5,Math.max(.8,Math.round(v*100)/100));root.style.setProperty('--fs',fs);localStorage.setItem('ld.read.fs',fs);}
  document.addEventListener('click',function(e){
    var t=e.target.closest('[data-fs]'); if(t){setFs(fs+(t.dataset.fs==='+'?0.06:-0.06));return;}
    if(e.target.closest('[data-theme-toggle]')){
      var now=root.getAttribute('data-theme')==='dark'?'':'dark';
      if(now) root.setAttribute('data-theme',now); else root.removeAttribute('data-theme');
      localStorage.setItem('ld.read.theme',now);
    }
  });
  document.addEventListener('keydown',function(e){
    if(e.key==='ArrowRight'){var n=document.querySelector('a[rel=next]');if(n)n.click();}
    if(e.key==='ArrowLeft'){var p=document.querySelector('a[rel=prev]');if(p)p.click();}
  });
  /* 条目勾选：与主站阅读器同一个 store（tikuHub.vol.v1，key 为 卷:条目id，值 {b:背过次数,next:下次复习}）*/
  var VK='tikuHub.vol.v1';
  function vstore(){try{return JSON.parse(localStorage.getItem(VK)||'{}')||{}}catch(e){return {}}}
  function vsave(o){try{localStorage.setItem(VK,JSON.stringify(o))}catch(e){}}
  function knPaint(){
    var ol=document.querySelector('ol.kn'); if(!ol) return;
    var vol=ol.getAttribute('data-vol'), o=vstore(), d=0, n=ol.children.length;
    for(var i=0;i<n;i++){var li=ol.children[i];if(o[vol+':'+li.getAttribute('data-id')]){li.className='on';d++;}}
    var b=document.querySelector('.knbar b'); if(b) b.textContent=d;
    var t=document.querySelector('.knbar i'); if(t) t.textContent='共 '+n+' 条 · 点一条记「已背」，再点取消';
  }
  document.addEventListener('click',function(e){
    var li=e.target.closest?e.target.closest('ol.kn li'):null; if(!li) return;
    var ol=li.parentNode, vol=ol.getAttribute('data-vol'), id=li.getAttribute('data-id');
    if(!vol||!id) return;
    var o=vstore(), k=vol+':'+id;
    if(li.className==='on'){delete o[k];li.className='';}
    else{var r=o[k]||{};r.b=Math.min(9,(r.b||0)+1);r.next=Date.now()+86400000*Math.min(3,r.b);o[k]=r;li.className='on';}
    vsave(o); knPaint();
  });
  knPaint();
})();
