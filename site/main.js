const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)]
const motion=!matchMedia('(prefers-reduced-motion: reduce)').matches
const palette=['#77c6fc','#3675ed','#4434bd','#d52280','#ff672d']
const modes=[
 ['Capacity','Allowed units per parcel',['<10','10–14','15–24','25–49','50+'],palette,p=>[10,15,25,50,Infinity].findIndex(t=>p[2]<t)],
 ['Transit','Distance band',['½ mile','¼ mile','200 ft'],['#629ee8','#4931c8','#ff5826'],p=>['Half','Quarter','200ft'].indexOf(p[3])],
 ['Equity','Equity priority level',['Outside','High','Highest'],['#a1afc2','#5341ce','#d52280'],p=>['Outside','High','Highest'].indexOf(p[4])],
 ['Soft sites','Redevelopment indicator',['Other','Soft site','Unknown'],['#9cacc1','#dc235f','#c5bcb0'],p=>p[5]<0?2:p[5]],
 ['Overview','Study area',['Mapped parcels'],['#3378eb'],()=>0]
]
const hero=$('#atlas canvas'), stage=$('.stage canvas'), key=$('#atlas .key')
let mode=0,filter=-1,chapter=-1,z=1,x=0,y=0,drag,locked=false,view
const tip=document.createElement('div'),ring=document.createElement('div')
tip.className='tip';ring.className='ring';$('#atlas').append(tip,ring)
function legend(el,m,interactive){
 const [,title,names,colors]=modes[m]
 el.innerHTML='<strong>Berkeley</strong> · '+title+'<div></div>'
 names.forEach((n,i)=>{
 const b=document.createElement(interactive?'button':'span')
 b.style.setProperty('--dot',colors[i]);b.textContent=n
 if(interactive){
 b.setAttribute('aria-pressed',filter===i)
 b.title='Toggle '+n
 b.onclick=()=>{filter=filter===i?-1:i;clearTip();update();key.querySelectorAll('button')[i].focus({preventScroll:true})}
 }
 el.lastChild.append(b)
 })
}
function render(c,m,zoom=1,dx=0,dy=0,baseOnly=false){
 const w=c.clientWidth,h=c.clientHeight,d=Math.min(devicePixelRatio,2),mobile=w<=760,story=c===stage
 const scale=(story?Math.min(w/5900,h/5900):mobile?w/5700:Math.max(w/10700,h/6500))*zoom
 const cx=w*(story?.51:mobile?.52:.71)+dx,cy=h*(story?.44:mobile?.665:.46)+dy
 const ctx=c.getContext('2d')
 c.width=w*d;c.height=h*d;ctx.scale(d,d);ctx.save();ctx.translate(cx,cy);ctx.scale(scale,scale)
 ctx.fillStyle='#e9e8e0';ctx.fill(streets);ctx.strokeStyle='#a19f9577';ctx.lineWidth=.62/scale;ctx.stroke(streets)
 const colors=modes[m][3],batches=colors.map(()=>new Path2D())
 if(!baseOnly)for(const p of points){
 const i=modes[m][4](p),[a,b]=p,r=Math.min(15,(m===0?1.65+i*.45:i===0?1.5:2.65)*Math.sqrt(zoom)/scale)
 batches[i].moveTo(a+r,b);batches[i].arc(a,b,r,0,Math.PI*2)
 }
 batches.forEach((path,i)=>{ctx.globalAlpha=!story&&filter>=0&&filter!==i?.09:(m===2||m===3)&&i===0&&(story||filter<0)?.38:1;ctx.fillStyle=colors[i];ctx.fill(path)})
 ctx.globalAlpha=1;ctx.font='600 '+(mobile?11:14)/scale+'px Arial';ctx.textAlign='center';ctx.lineWidth=5/scale;ctx.strokeStyle='#fff';ctx.fillStyle='#172039'
 for(const [a,b,t] of [[-1480,-970,'North Berkeley'],[220,-590,'Downtown Berkeley'],[20,1650,'Ashby'],[1350,-870,'UC Berkeley']]){
 if(scale<.125&&(t==='UC Berkeley'||t==='North Berkeley'))continue
 ctx.strokeText(t,a,b);ctx.fillText(t,a,b)}
 ctx.restore()
 if(story)return
 const g=ctx.createLinearGradient(0,0,mobile?0:w,mobile?h:0)
 g.addColorStop(0,'#f8f7f1');g.addColorStop(mobile?.39:.29,'#f8f7f1fa');g.addColorStop(.55,'#f8f7f100')
 ctx.fillStyle=g;ctx.fillRect(0,0,w,h)
 if(c===hero)view={scale,cx,cy,w,h}
}
function clearTip(){locked=false;hero.classList.remove('dim');tip.hidden=ring.hidden=true}
function inspect(e){
 const {scale,cx,cy,w,h}=view,box=hero.getBoundingClientRect(),u=e.clientX-box.left,v=e.clientY-box.top
 let best=e.pointerType==='touch'?324:64,hit
 for(const p of points){
 const dist=(cx+scale*p[0]-u)**2+(cy+scale*p[1]-v)**2
 if(dist<best&&(filter<0||modes[mode][4](p)===filter)){best=dist;hit=p}
 }
 if(!hit){clearTip();return false}
 const a=cx+hit[0]*scale,b=cy+hit[1]*scale
 hero.classList.add('dim');ring.hidden=tip.hidden=false
 Object.assign(ring.style,{left:a+'px',top:b+'px',background:modes[mode][3][modes[mode][4](hit)]})
 tip.innerHTML='<b>'+hit[2].toLocaleString()+' allowed units</b><br>'+modes[1][2][modes[1][4](hit)]+' band · '+(hit[4]==='Outside'?'Outside EPC':hit[4]+' EPC')+'<br>'+['Other site','Soft site','Soft-site status unknown'][modes[3][4](hit)]+'<br><em>'+(locked?'Pinned · tap to release':'Click to pin')+'</em>'
 tip.style.left=Math.max(6,Math.min(w-tip.offsetWidth-6,a+14))+'px';tip.style.top=Math.min(h-tip.offsetHeight-8,Math.max(8,b-tip.offsetHeight-14))+'px'
 return true
}
function fade(c){if(motion)c.animate([{opacity:.48},{opacity:1}],{duration:300})}
function update(){
 all('.layers button').forEach((b,i)=>b.setAttribute('aria-pressed',mode===i))
 legend(key,mode,true);render(hero,mode,z,x,y);fade(hero)
}
modes.slice(0,4).forEach(([label],i)=>{
 const b=document.createElement('button');b.textContent=label;b.onclick=()=>{mode=i;filter=-1;clearTip();update()};$('.layers').append(b)
})
all('.controls button').forEach((btn,i)=>btn.onclick=()=>{
 const next=i===2?1:Math.max(.75,Math.min(5,z*(i?1/1.4:1.4)))
 x=i===2?0:x*next/z;y=i===2?0:y*next/z;z=next;if(i===2)filter=-1;clearTip();update()
})
hero.onpointerdown=e=>{hero.setPointerCapture(e.pointerId);drag={a:e.clientX,b:e.clientY,x,y}}
let frame
hero.onpointermove=e=>{
 if(!drag){if(!locked&&e.pointerType!=='touch')inspect(e);return}
 const dx=e.clientX-drag.a,dy=e.clientY-drag.b
 if(!drag.moved&&Math.hypot(dx,dy)<5)return
 drag.moved=true;clearTip();x=drag.x+dx;y=drag.y+dy
 if(!frame)frame=requestAnimationFrame(()=>{frame=0;render(hero,mode,z,x,y)})
}
hero.onpointerup=e=>{
 if(drag&&!drag.moved){if(locked)clearTip();else{locked=true;inspect(e)}}
 drag=null
}
hero.onlostpointercapture=()=>drag=null
hero.onpointerleave=()=>{if(!locked)clearTip()}
document.addEventListener('keydown',e=>{if(e.key==='Escape')clearTip()})
clearTip();update()
function revealMap(){
 const base=document.createElement('canvas')
 base.className='base';base.setAttribute('aria-hidden','true')
 hero.after(base);render(base,mode,z,x,y,true)
 base.animate([{opacity:1,offset:0},{opacity:1,offset:.22},{opacity:0}],{duration:1000,fill:'forwards'}).onfinish=()=>base.remove()

}
const chapters=all('#tour article'),sections=all('main>section'),links=all('.rail a')
// Share the camera projection across streets, parcels, labels and picking.
let yaw=0,tilt=.35,orbit=null,orbitFrame=0
const switcher=document.createElement('div'),ground=document.createElement('canvas')
switcher.className='dimension';switcher.hidden=true
$('.stage').append(switcher)
const pointer=document.createElement('div')
pointer.className='parcelPointer';pointer.hidden=true;$('.stage').append(pointer)
const scene=stage.getContext('2d'),ordered=points.slice().sort((a,b)=>a[1]-b[1])
let useDepth=true,pitch=0,animationId=0,layout,hoverFrame=0,picked=null
const buttons=[]
const stageKey=$('.stage .key')
function prepareScene(){
 const w=stage.clientWidth,h=stage.clientHeight,d=Math.min(devicePixelRatio,1.6)
 if(layout&&layout.w===w&&layout.h===h&&layout.d===d)return
 const scale=Math.min(w/6300,h/7800),cx=w*.5,cy=h*.495
 layout={w,h,d,scale,cx,cy}
 stage.width=Math.round(w*d);stage.height=Math.round(h*d)
 ground.width=ground.height=Math.ceil(9800*scale*d)
 const g=ground.getContext('2d')
 g.setTransform(d*scale,0,0,d*scale,ground.width/2,ground.height/2)
 g.fillStyle='#e9e8e0';g.fill(streets);g.strokeStyle='#a19f9577';g.lineWidth=.62/scale;g.stroke(streets)
 // Rasterize each marker style once, then stretch its shaded shaft to the data height.
 layout.styles=modes.map(([,,,colors],m)=>colors.map((color,i)=>{
 const radius=(m===0?1.5+.43*i:i===0?1.5:2.4)*(w<500?0.72:1)
 const sprite=document.createElement('canvas');sprite.width=24;sprite.height=48
 const c=sprite.getContext('2d')
 c.fillStyle=color;c.beginPath();c.arc(12,12,11,0,Math.PI*2);c.fill()
 c.fillRect(1,24,22,24)
 const light=c.createLinearGradient(1,0,23,0)
 light.addColorStop(0,'#ffffff45');light.addColorStop(.45,'#00000010');light.addColorStop(1,'#111d5188')
 c.fillStyle=light;c.fillRect(1,24,22,24)
 return {radius,sprite}
 }))
 layout.rows=ordered.map(p=>({p,x:cx+p[0]*scale,y:p[1]*scale,height:Math.min(p[2],100)*scale*9,styles:modes.map((m,i)=>layout.styles[i][m[4](p)])}))
}
function drawScene(m){
 const {w,h,d,cy,cx,scale,rows}=layout
 const angle=yaw*pitch,cs=Math.cos(angle),sn=Math.sin(angle)
 const squash=1-tilt*pitch,center=cy+h*.045*pitch
 const unit=scale*(1-.10*pitch),riseScale=pitch*Math.sqrt(tilt/.35)*(unit/scale)
 if(layout.angle!==angle||layout.unit!==unit){
   for(const row of rows){
     const [a,b]=row.p
     row.x=cx+(a*cs-b*sn)*unit
     row.y=(a*sn+b*cs)*unit
   }
   rows.sort((a,b)=>a.y-b.y)
   layout.angle=angle;layout.unit=unit
 }
 layout.squash=squash;layout.riseScale=riseScale
 scene.setTransform(d,0,0,d,0,0);scene.clearRect(0,0,w,h)
 scene.save();scene.translate(cx,center);scene.scale(1,squash);scene.rotate(angle)
 const side=ground.width/d*unit/scale
 scene.drawImage(ground,-side/2,-side/2,side,side);scene.restore()
 const raised=m===0&&pitch>0
 for(const row of rows){
 const {sprite,radius:r}=row.styles[m],x=row.x,y=center+row.y*squash
 const rise=raised?row.height*riseScale:0,cap=r*(1-.42*pitch)
 if(rise>.3)scene.drawImage(sprite,0,24,24,24,x-r,y-rise,2*r,rise)
 scene.drawImage(sprite,0,0,24,24,x-r,y-rise-cap,2*r,2*cap)
 }
 scene.font='600 '+(w<500?10:13)+'px Arial';scene.textAlign='center';scene.lineWidth=4;scene.strokeStyle='#fff';scene.fillStyle='#172039'
 for(const [a,b,label] of [[-1500,-1080,'North Berkeley'],[70,-560,'Downtown Berkeley'],[20,1650,'Ashby'],[1580,-1160,'UC Berkeley']]){
 const x=cx+(a*cs-b*sn)*unit,y=center+(a*sn+b*cs)*unit*squash
 scene.strokeText(label,x,y);scene.fillText(label,x,y)
 }
}
function showChapter(n){
 if(animationId)cancelAnimationFrame(animationId)
 animationId=0;picked=null;pointer.hidden=true
 prepareScene()
 const m=[4,1,0,2,3][n],start=pitch,end=n===2&&useDepth?1:0
 switcher.hidden=n!==2
 orbit=null;stage.classList.remove('spinning')
 resetView.hidden=n!==2||!useDepth
 stage.classList.toggle('orbit',!resetView.hidden)
 stage.tabIndex=resetView.hidden?-1:0
 stage.classList.toggle('depth',n===2)
 stage.setAttribute('aria-label',n===2?'Berkeley allowed units per parcel. Column heights capped at 100 units.':'Berkeley parcels by story chapter')
 buttons.forEach((b,i)=>b.setAttribute('aria-pressed',useDepth===(i===0)))
 legend(stageKey,m,false)
 const startTime=performance.now(),duration=motion?650*Math.abs(end-start):0
 function animate(now){
 const t=duration?Math.min(1,Math.max(0,(now-startTime)/duration)):1
 pitch=start+(end-start)*t*t*(3-2*t)
 drawScene(!end&&pitch>0?0:m)
 animationId=t<1?requestAnimationFrame(animate):0
 }
 animate(startTime)
}
for(const label of ['3D','2D']){
 const button=document.createElement('button');button.textContent=label
 button.onclick=()=>{if(useDepth===(label==='3D'))return;useDepth=label==='3D';showChapter(2)}
 switcher.append(button);buttons.push(button)
}
function probe(e){
 if(chapter!==2||animationId)return
 if(hoverFrame)cancelAnimationFrame(hoverFrame)
 hoverFrame=requestAnimationFrame(()=>{
 hoverFrame=0
 if(chapter!==2||animationId)return
 const box=stage.getBoundingClientRect(),u=e.clientX-box.left,v=e.clientY-box.top
 const {cy,h,rows,squash,riseScale}=layout
 let next=null,best=e.pointerType==='touch'?144:36
 if(e.type!=='pointerleave')for(let i=rows.length-1;i>=0;i--){
 const row=rows[i],dx=u-row.x
 if(dx*dx>best)continue
 const y=cy+h*.045*pitch+row.y*squash
 const dy=Math.max(0,v-y,y-row.height*riseScale-v)
 const dist=dx*dx+dy*dy
 if(dist<best){best=dist;next=row}
 }
 if(next===picked)return
 picked=next;pointer.hidden=!next
 if(next){
 pointer.style.left=next.x+'px'
 pointer.style.top=(cy+h*.045*pitch+next.y*squash-next.height*riseScale)+'px'
 }
 stageKey.firstChild.textContent=next?next.p[2].toLocaleString()+' units':'Berkeley'
 })
}
const resetView=document.createElement('button')
resetView.textContent='↺ Reset';resetView.className='resetView'
resetView.setAttribute('aria-label','Reset map rotation and tilt')
switcher.append(resetView)
function turn(angle,slope){
 yaw=Math.atan2(Math.sin(angle),Math.cos(angle))
 tilt=Math.min(.68,Math.max(.08,slope))
 if(hoverFrame)cancelAnimationFrame(hoverFrame)
 hoverFrame=0
 if(picked){picked=null;pointer.hidden=true;stageKey.firstChild.textContent='Berkeley'}
 if(!orbitFrame)orbitFrame=requestAnimationFrame(()=>{
   orbitFrame=0
   if(chapter===2&&useDepth&&!animationId)drawScene(0)
 })
}
resetView.onclick=()=>turn(0,.35)
stage.addEventListener('pointerdown',e=>{
 if(chapter!==2||e.button!==0||orbit)return
 if(!useDepth){probe(e);return}
 stage.setPointerCapture(e.pointerId)
 orbit={id:e.pointerId,x:e.clientX,y:e.clientY,yaw,tilt,moved:false}
})
stage.addEventListener('pointermove',e=>{
 if(!orbit){if(e.pointerType!=='touch')probe(e);return}
 if(e.pointerId!==orbit.id)return
 const dx=e.clientX-orbit.x,dy=e.clientY-orbit.y
 if(!orbit.moved&&Math.hypot(dx,dy)<5)return
 orbit.moved=true;stage.classList.add('spinning')
 turn(orbit.yaw+dx*2*Math.PI/layout.w,orbit.tilt+(e.pointerType==='touch'?0:dy/layout.h))
})
function releaseOrbit(e){
 if(!orbit||orbit.id!==e.pointerId)return
 const tap=!orbit.moved&&e.type==='pointerup'
 orbit=null;stage.classList.remove('spinning')
 if(tap)probe(e)
}
for(const name of ['pointerup','pointercancel','lostpointercapture'])stage.addEventListener(name,releaseOrbit)
stage.addEventListener('pointerleave',e=>{if(!orbit&&e.pointerType!=='touch')probe(e)})
stage.addEventListener('keydown',e=>{
 if(chapter!==2||!useDepth)return
 const steps={ArrowLeft:[-.19,0],ArrowRight:[.19,0],ArrowUp:[0,-.06],ArrowDown:[0,.06],Home:[-yaw,.35-tilt]}
 if(!Object.hasOwn(steps,e.key))return
 e.preventDefault();turn(yaw+steps[e.key][0],tilt+steps[e.key][1])
})
function scrollState(){
 const end=document.documentElement.scrollHeight-innerHeight
 $('#progress').style.transform='scaleX('+Math.min(1,scrollY/end)+')'
 $('.top').classList.toggle('solid',scrollY>50)
 const index=scrollY>=end-2?sections.length-1:Math.max(0,sections.findLastIndex(s=>s.getBoundingClientRect().top<innerHeight*.32))
 links.forEach((a,i)=>a.classList.toggle('is-active',index===i))
 const list=$('.rail ol'),item=links[index].parentElement
 list.style.setProperty('--offset',item.offsetTop+'px')
 list.style.setProperty('--row-height',links[index].offsetHeight+'px')
 const bounds=$('#tour').getBoundingClientRect()
 if(bounds.top>innerHeight||bounds.bottom<0){if(animationId)cancelAnimationFrame(animationId);animationId=0;pitch=0;chapter=-1;return}
 const n=Math.max(0,chapters.findLastIndex(a=>a.getBoundingClientRect().top<innerHeight*(innerWidth<=760?.75:.52)))
 if(n!==chapter){
 chapter=n;showChapter(n)
 chapters.forEach((a,i)=>a.classList.toggle('current',i===n))
 }
}
addEventListener('scroll',scrollState,{passive:true})
addEventListener('resize',()=>{chapter=-1;clearTip();render(hero,mode,z,x,y);scrollState()})
$('[href="#team"]').onclick=()=>$('#team').open=true
if(location.hash==='#team')$('#team').open=true
const dialog=$('dialog')
all('.plate').forEach(f=>{
 const media=f.querySelector('img,.bars')
 if(!media)return
 const btn=document.createElement('button');btn.className='expand';btn.textContent='⤢';btn.setAttribute('aria-label','Expand '+f.querySelector('figcaption b').textContent)
 function open(){
 const clone=media.cloneNode(true);clone.classList.add('visible')
 if(clone.tagName==='IMG')clone.loading='eager'
 dialog.querySelector('div').replaceChildren(clone,f.querySelector('figcaption').cloneNode(true))
 dialog.showModal()
 }
 btn.onclick=media.onclick=open;f.append(btn)
})
$('dialog button').onclick=()=>dialog.close()
dialog.onclick=e=>{if(e.target===dialog)dialog.close()}
if(motion){
 const stats=$('.stats')
 const counters=all('.stats b').map(el=>{
   const final=el.textContent
   el.setAttribute('aria-label',final)
   return {el,final,value:parseInt(final.replaceAll(',','')),suffix:final.includes('%')?'%':''}
 })
 let countFrame
 function countUp(){
   const start=performance.now()+250
   function tick(t){
     counters.forEach(({el,value,suffix,final},i)=>{
       const progress=Math.min(1,Math.max(0,(t-start-i*100)/920))
       el.textContent=progress===1?final:Math.round(value*(1-(1-progress)**3)).toLocaleString('en-US')+suffix
     })
     if(t<start+920+100*(counters.length-1))countFrame=requestAnimationFrame(tick)
   }
   tick(start)
 }
 const reveal=new IntersectionObserver(entries=>{
   for(const {target,isIntersecting,intersectionRatio} of entries){
     if(!isIntersecting){
       target.classList.remove('visible')
       if(target===stats)cancelAnimationFrame(countFrame)
       if(target===hero)$('#atlas .base')?.remove()
     }else if(intersectionRatio>=.08&&!target.classList.contains('visible')){
       target.style.setProperty('--rise',target.getBoundingClientRect().top>innerHeight/2?'-12px':'12px')
       target.classList.add('visible')
       if(target===stats)countUp()
       if(target===hero)revealMap()
     }
   }
 },{threshold:[0,.08]})
 all('main h2,main h3,.plate,.bars,#atlas .story,#atlas .layers,#atlas .controls,#atlas .key,.stats,#atlas canvas').forEach(el=>{
   el.classList.add('enter')
   reveal.observe(el)
 })
 $('#atlas').addEventListener('pointerdown',()=>$('#atlas .base')?.remove())
}
scrollState()
