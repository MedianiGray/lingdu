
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
})();
