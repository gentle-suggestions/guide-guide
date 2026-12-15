/* first screens: what the three pages share. The detail under the first screen (the proposal's own
   sections, as closed tabs), the empty place for a measurement, and the proposal's graph.
   <section class="rest" data-skip="pred"> leaves a section out where the first screen already shows it. */
(function(){
  var NS='http://www.w3.org/2000/svg';
  function el(name,attrs,text){ var e=document.createElementNS(NS,name); for(var k in attrs) e.setAttribute(k,attrs[k]); if(text!=null) e.textContent=text; return e }
  window.FS={el:el};

  var REST=[
    ['why','Why','One line',
      '<p class="lede">We are testing Claude\'s analysis of this circuit and its predictions for noise, distortion, and interference from other parts of the circuit.</p>'],
    ['sim','What we simulated','3 models, 1 graph',
      '<div class="rows"><span class="k">The circuit</span><span class="v">Both boards and the cables as one netlist.</span>'+
      '<span class="k">The copper</span><span class="v">What shares copper with what, on each board.</span>'+
      '<span class="k">The cables</span><span class="v">Each wire\'s resistance, inductance and capacitance.</span></div>'+
      '<p>The first result: the largest noise path is through the cables, not through either board. Power and sound use the same ground wires between the boards, so noise on the USB power leaks a little into the sound. High-pitched noise leaks the most.</p>'+
      '<figure><div class="graph" role="img" aria-label="Graph: how much of the noise on the USB power reaches the headphone jack, against pitch. About 95 dB down at 20 Hz, 61 dB down at 1 kHz, 41 dB down at 20 kHz."><svg class="plot"></svg></div>'+
      '<figcaption class="small soft">USB power is never perfectly steady: a charger or a laptop puts a little noise on it. This is how much of that noise the simulation says reaches the headphone jack, from low pitch on the left to high on the right. A low hum arrives about 10,000 times smaller, a mid tone 1,000 times, the highest audible pitch 100 times. First pass: the chips are not in the model yet.</figcaption></figure>'],
    ['meas','What we will measure','7 readings',
      '<svg class="board" viewBox="0 0 1902 1040" data-labels=\'[{"text": "Headphone jack", "to": [[1358.8, 604.7]]}, {"text": "USB-C", "to": [[884.1, 770.7]]}]\'><image href="art/pd.webp" width="1902" height="1040"/></svg>'+
      '<p>Everything is read at the headphone jack, with an audio analyzer. For one test a known ripple is put in at USB-C.</p>'+
      '<ul class="list"><li>Level and frequency response</li><li>Noise, and the tones in it</li><li>Distortion, from quiet to loud and from low pitch to high</li><li>The same into headphones, and where it clips</li><li>How much the left channel leaks into the right</li><li>How much USB power noise reaches the jack</li><li>The thump at power-up, pitch, and heat</li></ul>'+
      '<p>Each gets a predicted number and a confidence before the boards are measured.</p>'],
    ['pred','Six of the predictions','6 numbers',
      '<div class="tiles"><div class="paper" style="--paper:var(--teal)"><b>1.0 V</b><span class="small">the loudest signal at the jack, rms</span></div>'+
      '<div class="paper" style="--paper:var(--teal)"><b>0.005 %</b><span class="small">distortion of a 1 kHz tone</span></div>'+
      '<div class="paper" style="--paper:var(--teal)"><b>0.84 V</b><span class="small">clipping level into 32 ohm headphones</span></div>'+
      '<div class="paper"><b>29 µV</b><span class="small">noise with nothing playing</span></div>'+
      '<div class="paper"><b>1505 Hz</b><span class="small">a tone in that noise, from the processor</span></div>'+
      '<div class="paper" style="--paper:var(--yellow)"><b>1/1,000</b><span class="small">of the USB power noise reaches the jack, at 1 kHz</span></div></div>'],
    ['bench','What the bench needs','5 limits, 3 tools',
      '<p>An audio analyzer with noise and distortion well below the boards\':</p>'+
      '<div class="rows"><span class="k">Its own noise</span><span class="v">Under 3 µV. The boards: 29 µV.</span>'+
      '<span class="k">Its own distortion</span><span class="v">Under 0.0005 %. The boards: 0.005 %.</span>'+
      '<span class="k">Its input</span><span class="v">Balanced, for 1 V and more.</span>'+
      '<span class="k">Its reach</span><span class="v">To 90 kHz or higher.</span>'+
      '<span class="k">Its output</span><span class="v">Makes the test ripple.</span></div>'+
      '<p>Also a USB-C breakout, a plug with 32 and 16 ohm headphone loads, and a scope.</p>'],
    ['after','After the measurements','2 lines',
      '<p>We compare the measurements with the predictions and document the result. Where a prediction missed, we find which model was wrong and by how much.</p>'+
      '<p>If the PCB performance is worse than predicted, we will use that data to adjust for another attempt.</p>']
  ];

  var rest=document.querySelector('.rest');
  if(rest){
    var skip=(rest.dataset.skip||'').split(' '), html='<div class="head"><h2>The detail</h2><div class="rule"></div></div>';
    REST.forEach(function(r){
      if(skip.indexOf(r[0])>=0) return;
      html+='<button type="button" class="paper tab" aria-expanded="false" aria-controls="p-'+r[0]+'"><b>'+r[1]+'</b><span>'+r[2]+'</span></button>'+
            '<div class="panel" id="p-'+r[0]+'" hidden>'+r[3]+'</div>';
    });
    rest.innerHTML=html;
    rest.addEventListener('click',function(e){
      var b=e.target.closest('.tab'); if(!b) return;
      var p=document.getElementById(b.getAttribute('aria-controls')), open=p.hidden;
      p.hidden=!open; b.setAttribute('aria-expanded',open?'true':'false');
      if(window.Paper){ Paper.reseed(b); Paper.redraw() }
    });
    // a link to one tab: page.html#sim opens it
    var named=location.hash&&rest.querySelector('[aria-controls="p-'+location.hash.slice(1)+'"]');
    if(named){ document.getElementById(named.getAttribute('aria-controls')).hidden=false; named.setAttribute('aria-expanded','true') }
  }

  // the graph: USB bus to jack in dB against frequency, from the proposal's first-pass ngspice deck
  var F=[20,26.8,35.9,48.1,64.4,86.3,115.6,154.9,207.5,278,372.4,498.9,668.4,895.4,1199.6,1607,2152.9,2884.1,3863.8,5176.2,6934.5,9289.9,12445.5,16672.9,20000],
      D=[-95.3,-92.7,-90.2,-87.7,-85.1,-82.6,-80,-77.5,-75,-72.4,-69.9,-67.4,-64.8,-62.3,-59.8,-57.3,-54.8,-52.4,-50,-47.8,-45.7,-44,-42.6,-41.6,-41.1];
  function chart(box){
    var svg=box.querySelector('.plot'), W=svg.clientWidth||box.clientWidth, H=Math.round(Math.max(190,Math.min(270,W*0.6)));
    if(!W) return;
    svg.setAttribute('viewBox','0 0 '+W+' '+H); svg.style.height=H+'px';
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    var l=50,r=14,t=12,b=34,pw=W-l-r,ph=H-t-b, w=Paper.num(box,'--wiggle',.07);
    function px(f){ return l+10+Math.log(f/20)/Math.log(1000)*(pw-10) } function py(d){ return t+(-40-d)/60*ph }
    function stroke(cls,pts,o){ var p=el('path',{'class':cls}); svg.appendChild(p); Paper.mark(p,pts,o); return p }
    [-60,-80].forEach(function(v,i){ stroke('mk-thin',[[l,py(v)],[l+pw,py(v)]],{amp:1.6*w,wave:52,seed:31+i}) });
    stroke('mk',[[l,t],[l,t+ph],[l+pw,t+ph]],{amp:2*w,wave:45,seed:41});
    var pts=F.map(function(f,i){ return [px(f),py(D[i])] });
    var g=el('g',{style:'--paper:var(--yellow);--seed:23'}); svg.appendChild(g);
    Paper.cut(g,{top:pts,bottom:pts.map(function(q){ return [q[0],t+ph-3] })});
    [-40,-60,-80,-100].forEach(function(v){ svg.appendChild(el('text',{x:l-9,y:py(v)+4,'text-anchor':'end'},(v+'').replace('-','−'))) });
    [[20,'20 Hz'],[200,'200 Hz'],[2000,'2 kHz'],[20000,'20 kHz']].forEach(function(q,i){ svg.appendChild(el('text',{x:px(q[0]),y:t+ph+19,'text-anchor':i===3?'end':i?'middle':'start'},q[1])) });
    svg.appendChild(el('text',{x:l+10,y:t+10},'dB'));
  }

  // the empty place for a measurement: a dashed marker box round a question mark
  function slot(s,i){
    var W=s.offsetWidth, H=s.offsetHeight; if(!W) return;
    var svg=s.querySelector('svg'); if(!svg){ svg=el('svg',{'aria-hidden':'true'}); svg.appendChild(el('path',{})); s.appendChild(svg) }
    Paper.mark(svg.firstChild,[[2,2],[W-2,2],[W-2,H-2],[2,H-2],[2,2]],{amp:1.6*Paper.num(s,'--wiggle',.07),wave:45,seed:71+i});
  }

  function start(){
    Paper.onredraw(function(){
      document.querySelectorAll('.graph').forEach(chart);
      document.querySelectorAll('.slot').forEach(slot);
    });
    Paper.redraw();
  }
  if(window.Paper) start(); else window.addEventListener('load',function(){ if(window.Paper) start() });
})();
