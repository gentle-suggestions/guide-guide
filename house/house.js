/* House theme switch: the Light and Dark buttons every house page carries, top right above the
   masthead. Paste this inline in a <script> straight after the house <style>, so a saved choice is
   on the page before it paints. It puts the two buttons at the top of the first .page itself; the
   page writes no markup for them. A page opens in the reader's system setting; a press sets
   data-theme on <html>, which house.css answers, and is remembered in that browser. */
(function(){
  var KEY='house-theme', root=document.documentElement, dark=matchMedia('(prefers-color-scheme:dark)');
  try{ var saved=localStorage.getItem(KEY); if(saved==='light'||saved==='dark') root.dataset.theme=saved }catch(e){}
  function mark(){
    var now=root.dataset.theme||(dark.matches?'dark':'light');
    document.querySelectorAll('.theme button').forEach(function(b){ b.setAttribute('aria-pressed',String(b.dataset.set===now)) });
  }
  function build(){
    if(document.querySelector('.theme')) return;
    var box=document.createElement('div');
    box.className='theme'; box.setAttribute('role','group'); box.setAttribute('aria-label','Page colours');
    ['light','dark'].forEach(function(t){
      var b=document.createElement('button');
      b.type='button'; b.dataset.set=t; b.textContent=t==='light'?'Light':'Dark';
      b.addEventListener('click',function(){ root.dataset.theme=t; try{ localStorage.setItem(KEY,t) }catch(e){} mark() });
      box.appendChild(b);
    });
    (document.querySelector('.page')||document.body).prepend(box);
    mark();
  }
  if(dark.addEventListener) dark.addEventListener('change',mark);
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',build); else build();
})();
