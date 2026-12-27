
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

  /* 滑动切题：手指左滑进下一题、右滑回上一题，用的还是 rel=next / rel=prev 这一套，
   * 所以凡是题页（含未重建的老页）都自动有，不必重跑构建。
   * 判定先看方向：竖向划动一律放过（那是滚页面），只有确认是横向才拦默认行为。
   * 代码块、表格、输入框、横向滚动区里起手的不接，免得抢走它们自己的横向手势。 */
  var sx=null, sy=0, lock='';
  var BLOCK='pre,code,table,input,textarea,select,[data-noswipe],[data-scroll-x]';
  document.addEventListener('touchstart',function(e){
    if(e.touches.length!==1){sx=null;return;}
    var t=e.target;
    if(t.closest&&t.closest(BLOCK)){sx=null;return;}
    sx=e.touches[0].clientX; sy=e.touches[0].clientY; lock='';
  },{passive:true});
  document.addEventListener('touchmove',function(e){
    if(sx===null||e.touches.length!==1)return;
    var dx=e.touches[0].clientX-sx, dy=e.touches[0].clientY-sy;
    if(!lock&&(Math.abs(dx)>10||Math.abs(dy)>10)){
      lock=Math.abs(dx)>Math.abs(dy)*1.3?'x':'y';
    }
    if(lock==='x'&&e.cancelable)e.preventDefault();
  },{passive:false});
  document.addEventListener('touchend',function(e){
    if(sx===null||lock!=='x'){sx=null;return;}
    var t=e.changedTouches&&e.changedTouches[0];
    if(!t){sx=null;return;}
    var dx=t.clientX-sx; sx=null;
    if(Math.abs(dx)<56)return;                     /* 太短当作误触，不切 */
    var a=document.querySelector(dx<0?'a[rel=next]':'a[rel=prev]');
    if(a)a.click();
  },{passive:true});
})();
