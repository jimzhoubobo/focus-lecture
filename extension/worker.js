importScripts('key.js','video.js')
chrome.runtime.onMessage.addListener(({page,index,dub,ms},sender,reply)=>{
  if(dub){
    if(!sender.tab||sender.frameId!==0||dub!==focusVideo(sender.tab.url||sender.url)||
      !Number.isInteger(ms)||ms<0||ms>999999999)return
    fetch('http://127.0.0.1:18633/dub/'+dub+'/'+ms,{headers:{'X-Focus':TOKEN},signal:AbortSignal.timeout(8000)})
      .then(r=>r.ok?r.json():{error:'服务版本不匹配，请重启本机服务'})
      .then(reply).catch(()=>reply({error:'请启动本机服务后重试'}))
    return true
  }
  if(!/^https:\/\/www\.bilibili\.com\/video\/BV1ob411y7L9/.test(sender.url) ||
    !Number.isInteger(page)||page<1||page>12||!Number.isInteger(index)||index<0||index>300) return
  fetch('http://127.0.0.1:18633/'+page+'/'+index,{headers:{'X-Focus':TOKEN},signal:AbortSignal.timeout(28000)})
    .then(async r=>reply(r.ok?{wav:await r.text()}:{error:'音轨获取失败，已恢复原声'}))
    .catch(()=>reply({error:'请启动本机服务后重试'}))
  return true
})
