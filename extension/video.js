// Resolve the current URL again on each request, including SPA navigation.
function focusVideo(href) {
  const u=new URL(href)
  const bv=u.pathname.match(/^\/video\/(BV[A-Za-z0-9]{10})\/?$/)?.[1]
  const p=u.searchParams.get('p')||'1'
  if(u.origin==='https://www.bilibili.com'&&bv&&/^[1-9]\d{0,3}$/.test(p))return 'b/'+bv+'/'+p
  const id=u.searchParams.get('v')||''
  if(u.origin==='https://www.youtube.com'&&u.pathname==='/watch'&&/^[a-zA-Z0-9_-]{11}$/.test(id))return 'y/'+id+'/1'
  return ''
}
