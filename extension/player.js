(()=>{
const step=5.85
const durations=[1025,1118,1123,1012,830,934,1107,1246,759,339,1340,983]
function page(){
  if(!/^\/video\/BV1ob411y7L9\/?$/.test(location.pathname)) return 0
  const n=Number(new URL(location.href).searchParams.get('p')||1)
  return durations[n-1]?n:0
}
const host=document.createElement('div')
host.style.cssText='position:fixed;top:38vh;right:12px;z-index:2147483646;pointer-events:none'
const root=host.attachShadow({mode:'open'})
root.innerHTML=`<style>
section{pointer-events:auto;font:13px system-ui;color:#eefafa;background:#112735f2;border:1px solid #36505c;padding:5px;border-radius:14px;box-shadow:0 3px 16px #00152629}
header{display:flex;align-items:center;gap:4px}
button{font:inherit;border:none;cursor:pointer;background:#55e1be;color:#102632;border-radius:9px;padding:7px 10px;font-weight:600}
button:hover{filter:brightness(1.1)}
#grip,#more{background:none;color:#c2dedf;font-size:16px;padding:4px}
#grip{cursor:grab;touch-action:none;user-select:none}
#more{min-width:24px}
#options{padding:7px 5px 4px}input{vertical-align:middle;accent-color:#55e1be}
small{display:block;font-size:12px;color:#c7dada;margin:4px 5px 2px;max-width:186px}
[hidden]{display:none!important}
#subs{position:fixed;bottom:15%;left:50%;transform:translateX(-50%);width:max-content;max-width:68vw;pointer-events:none;text-align:center;background:#081720e6;color:white;font:18px/1.55 system-ui;padding:9px 16px;border-radius:10px;white-space:pre-line}
#subs:empty{display:none}#subs span{font-size:14px;color:#d5e2ea;display:block}
</style><section><header><span id="grip" title="拖动专注听课">⠿</span><button>弱化配乐</button><button id="dub">中文配音</button><button id="more" aria-label="专注听课设置" aria-expanded="false">⋯</button></header>
<div id="options" hidden><label><input type="checkbox"> 双语字幕 · Serena 好奇学姐</label></div>
<small hidden></small></section><div id="subs"></div>`
const grip=root.querySelector('#grip'), more=root.querySelector('#more'), options=root.querySelector('#options')
function position(x,y){
  const r=host.getBoundingClientRect()
  host.style.right='auto'
  host.style.left=Math.max(0,Math.min(x,innerWidth-r.width-6))+'px'
  host.style.top=Math.max(0,Math.min(y,innerHeight-r.height-86))+'px'
}
let drag
grip.onpointerdown=e=>{
  const r=host.getBoundingClientRect()
  drag=[e.clientX-r.left,e.clientY-r.top]
  grip.setPointerCapture(e.pointerId)
}
grip.onpointermove=e=>{if(drag)position(e.clientX-drag[0],e.clientY-drag[1])}
grip.onlostpointercapture=()=>{drag=null}
function fit(){
  if(!host.isConnected)return
  const r=host.getBoundingClientRect()
  if(host.style.left||r.bottom>innerHeight-86)position(r.left,r.top)
}
new ResizeObserver(fit).observe(host)
window.addEventListener('resize',fit)
more.onclick=()=>{
  options.hidden=!options.hidden
  more.setAttribute('aria-expanded',String(!options.hidden))
}
const btn=root.querySelector('button'), status=root.querySelector('small')
const dubBtn=root.querySelector('#dub'), subs=root.querySelector('#subs'), bilingual=root.querySelector('input')
let session, currentVideo
function show(message){
  status.textContent=message
  status.hidden=!message
}
function clear(s){
  for(const node of s.nodes.values())node.stop()
  s.nodes.clear()
  s.origin=null
}
function restore(s){
  clear(s)
  if(s.active){s.active=false;s.v.muted=s.wasMuted??false}
}
function stop(message=''){
  const s=session
  session=null
  if(s){s.events.abort();restore(s);s.ctx.close()
    if(s.id&&s.v.isConnected){
      s.v.muted=s.wasMuted
      if(s.held&&s.id===focusVideo(location.href))s.v.play().catch(()=>{})
    }
  }
  subs.replaceChildren()
  dubBtn.textContent='中文配音'
  btn.textContent='弱化配乐'
  show(message)
}
async function fetchPart(s,i){
  s.busy=true
  try{
    const r=await chrome.runtime.sendMessage({page:s.page,index:i})
    if(session!==s)return
    if(!r?.wav)return stop(r?.error||'请刷新页面')
    const buf=Uint8Array.fromBase64?Uint8Array.fromBase64(r.wav):Uint8Array.from(atob(r.wav),c=>c.charCodeAt(0))
    s.cache.set(i,await s.ctx.decodeAudioData(buf.buffer))
    if(s.cache.size>8)s.cache.delete(s.cache.keys().next().value)
  }catch{if(session===s)stop('连接中断，请刷新后重试')}
  finally{s.busy=false}
}
function tick(){
  if(!chrome.runtime.id){
    if(session)stop()
    host.remove()
    clearInterval(timer)
    return
  }
  const p=page()
  const id=focusVideo(location.href)
  if(id!==currentVideo){
    currentVideo=id
    bilingual.checked=false
    subs.replaceChildren()
    options.hidden=true
    more.setAttribute('aria-expanded','false')
  }
  btn.hidden=!p
  if(id&&!host.isConnected)document.body.append(host)
  if(!id)host.remove()
  const parent=document.fullscreenElement||document.body
  if(id&&parent!==host.parentNode&&parent.tagName!=='VIDEO')parent.append(host)
  const s=session
  if(!s)return
  if(s.id)return tickDub(s,id)
  const {v,ctx,cache,nodes}=s
  if(!chrome.runtime.id||!v.isConnected||p!==s.page||Math.abs(v.duration-durations[p-1])>2)return stop()
  if(v.playbackRate!==1)return stop('请切回 1 倍速后开启')
  if(s.active&&!v.muted)return stop()
  if(ctx.state!=='running')return stop('音频暂停，请重新开启')
  const t=v.currentTime, i=Math.floor(t/step)
  const need=[i,i+1,i+2].filter(j=>j*step<v.duration-.01)
  const missing=need.find(j=>!cache.has(j))
  if(!s.busy&&missing!==undefined)fetchPart(s,missing)
  if(!cache.has(i)||(!s.active&&need.length>1&&!cache.has(i+1))){
    restore(s)
    status.textContent='正在分离 · 准备好后自动切换'
    return
  }
  if(v.paused||v.seeking||v.readyState<3){clear(s);status.textContent='已准备 · 等待播放';return}
  if(!s.active&&v.muted)return stop('请先取消播放器静音')
  s.gain.gain.value=v.volume*1.585
  const now=ctx.currentTime
  if(s.origin===null||Math.abs(now-s.origin-t)>.10){
    clear(s)
    s.origin=now-t
  }
  if(!s.active){s.active=true;v.muted=true}
  for(const j of need){
    if(!cache.has(j)||nodes.has(j))continue
    const node=ctx.createBufferSource()
    node.buffer=cache.get(j)
    node.connect(s.gain)
    const when=s.origin+j*step
    node.start(Math.max(now,when),Math.max(0,now-when))
    nodes.set(j,node)
  }
  for(const j of nodes.keys())if(j<i-1)nodes.delete(j)
  status.textContent='弱配乐播放中 · 本机处理'
}
btn.onclick=e=>{
  if(!e.isTrusted)return
  if(session?.id)stop()
  if(session)return stop()
  const v=document.querySelector('.bpx-player-video-wrap video, video')
  if(!v||!Number.isFinite(v.duration)||Math.abs(v.duration-durations[page()-1])>2)return stop('请先播放对应分集')
  if(v.muted)return stop('请先取消播放器静音')
  const ctx=new AudioContext({sampleRate:44100})
  const gain=ctx.createGain()
  gain.connect(ctx.destination)
  const s=session={v,ctx,gain,page:page(),cache:new Map(),nodes:new Map(),events:new AbortController(),origin:null}
  for(const event of ['pause','seeking','waiting','ended'])v.addEventListener(event,()=>clear(s),{signal:s.events.signal})
  status.hidden=false
  btn.textContent='恢复原声'
  status.textContent='正在准备本机音频…'
  ctx.resume().then(()=>{if(session===s)tick()}).catch(()=>{if(session===s)stop('音频启动失败，请重试')})
}
function segment(s,t){
  return [...s.cache.values()].find(x=>x.start<=t&&t<x.end)
}
async function requestDub(s,t){
  if(s.busy||performance.now()<s.nextPoll)return
  s.busy=true
  const ms=Math.round(t*1000)
  try{
    const data=await chrome.runtime.sendMessage({dub:s.id,ms})
    if(session!==s)return
    if(data?.pending){s.nextPoll=performance.now()+600;return}
    if(!data?.wav)return stop(data?.error||'请刷新视频页面')
    if(Math.abs(data.duration-s.v.duration)>3)return stop('音轨与画面时长不符，请确认分集或等待广告结束')
    data.buffer=await s.ctx.decodeAudioData(Uint8Array.from(atob(data.wav),c=>c.charCodeAt(0)).buffer)
    delete data.wav
    s.cache.set(data.start,data)
    if(s.cache.size>6){
      const farthest=[...s.cache.keys()].sort((a,b)=>Math.abs(b-s.v.currentTime)-Math.abs(a-s.v.currentTime))[0]
      s.cache.delete(farthest)
    }
  }catch{if(session===s)stop('配音服务连接中断')}
  finally{s.busy=false}
}
function tickDub(s,id){
  const {v,ctx}=s
  if(!chrome.runtime.id||!v.isConnected||s.id!==id||document.querySelector('.ad-showing'))return stop()
  if(v.playbackRate!==1)return stop('请切回 1 倍速后开启')
  if(s.active&&!v.muted){
    if(!id.startsWith('y/'))return stop()
    v.muted=true
  }
  if(v.ended)return stop()
  if(ctx.state!=='running'||v.seeking)return
  if(!Number.isFinite(v.duration)){
    show('等待视频加载…')
    return
  }
  const t=Math.floor(v.currentTime*1000)/1000
  const part=segment(s,t)
  if(!part){
    clear(s)
    subs.replaceChildren()
    if(v.duration-t<.15)return stop()
    // Hold once per gap. Respect a manual play while the request is pending.
    if(!s.waiting){
      s.waiting=true
      s.since=performance.now()
      s.held=s.initial||!v.paused
      s.initial=false
      if(!v.paused)v.pause()
    }
    if(s.held&&!v.paused)s.held=false
    if(!s.held&&s.active){
      s.active=false
      v.muted=s.wasMuted
    }
    const sec=Math.floor((performance.now()-s.since)/1000)
    show('配音准备中 · '+sec+' 秒'+(s.held?' · 自动续播':''))
    requestDub(s,t)
    return
  }
  if(!s.active){s.active=true;v.muted=true}
  s.waiting=false
  if(s.held||s.initial){
    s.held=s.initial=false
    if(v.paused)v.play().catch(()=>{if(session===s)show('配音已就绪 · 请点播放')})
  }
  const next=segment(s,part.end)
  let last=part
  for(let i=0;i<3&&last.end-t<45;i++){
    const ahead=segment(s,last.end)
    if(!ahead)break
    last=ahead
  }
  if(!v.paused&&last.end-t<45&&last.end<Math.min(v.duration,part.duration)-.1)
    requestDub(s,last.end)
  const cue=part.cues.findLast(c=>c.at<=t)
  const label=bilingual.checked&&cue&&t<cue.until+1?cue.text:''
  const english=label&&part.lang!=='zh'?cue.original:''
  if(subs.textContent!==label+english){
    subs.textContent=label
    if(english){const line=document.createElement('span');line.textContent=english;subs.append(line)}
  }
  if(v.paused||v.readyState<3){clear(s);status.textContent='配音已准备 · 等待播放';return}
  s.gain.gain.value=v.volume||s.initialGain
  const now=ctx.currentTime
  if(s.origin===null||Math.abs(now-s.origin-t)>.10){clear(s);s.origin=now-t}
  for(const item of [part,next]){
    if(!item||s.nodes.has(item.start))continue
    const node=ctx.createBufferSource()
    node.buffer=item.buffer
    node.connect(s.gain)
    const when=s.origin+item.start
    node.start(Math.max(now,when),Math.max(0,now-when))
    s.nodes.set(item.start,node)
  }
  for(const k of s.nodes.keys())if(k<part.start)s.nodes.delete(k)
  const route={zh:'中文字幕',en:'英文字幕翻译',asr:'英语识别翻译'}[part.lang]
  status.textContent='中文配音中 · '+route+' · 已备 '+Math.ceil(last.end-t)+' 秒'
}
dubBtn.onclick=e=>{
  if(!e.isTrusted)return
  if(session?.id)return stop()
  if(session)stop()
  const v=document.querySelector('.bpx-player-video-wrap video,video.html5-main-video,video')
  if(document.querySelector('.ad-showing'))return stop('请等待广告结束')
  if(!v)return stop('视频加载中，请稍后重试')
  const ctx=new AudioContext(), gain=ctx.createGain()
  gain.connect(ctx.destination)
  const s=session={id:focusVideo(location.href),v,ctx,gain,events:new AbortController(),
    nodes:new Map(),cache:new Map(),origin:null,nextPoll:0,
    initial:true,wasMuted:v.muted,initialGain:v.volume?0:.35}
  for(const event of ['pause','seeking','waiting','ended'])v.addEventListener(event,()=>clear(s),{signal:s.events.signal})
  if(s.id.startsWith('y/')){
    // YouTube reapplies its saved mute state when pausing or seeking.
    v.addEventListener('volumechange',()=>{
      if(s.active&&!v.muted)v.muted=true
    },{signal:s.events.signal})
  }
  show('正在准备中文配音…')
  dubBtn.textContent='恢复原声'
  ctx.resume().then(()=>{if(session===s)tick()}).catch(()=>{if(session===s)stop('音频启动失败，请重试')})
}

window.addEventListener('pagehide',()=>stop())
const timer=setInterval(tick,120)
tick()
})()
