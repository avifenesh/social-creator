const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url'),{chromium}=require('playwright'),sharp=require('sharp')
const [mode,src,to,w='1080',h='1350',length,fps='30']=process.argv.slice(2)
if (!to||!src||!['capture','cards','motion'].includes(mode)) {
 console.error('cards|capture PAGE.html NEW_DIR [width height] or motion PAGE.html NEW_DIR width height seconds fps. Local trusted documents only.');process.exit(2)
}
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.SOCIAL_BROWSER||undefined,headless:true,args:['--disable-gpu','--disable-webgl','--disable-background-networking']})
 try{
  const watchdog=setTimeout(()=>browser.close(),540000);watchdog.unref()
  const cfg={width:Number(w),height:Number(h)},out=path.resolve(to)
  const page=await browser.newPage({viewport:cfg,serviceWorkers:'block'})
  await page.route('**/*',r=>/^(file|data|blob):/.test(r.request().url())?r.continue():r.abort())
  let errors=[];page.on('pageerror',e=>errors.push(e.message))
  page.on('requestfailed',r=>errors.push('Resource failed: '+r.url().split('?')[0]))
  await page.goto(pathToFileURL(path.resolve(src)).href,{waitUntil:'load'})
  await page.evaluate(async()=>{await document.fonts.ready;await Promise.all(Array.from(document.images,x=>x.decode()))})
  if (errors.length) throw Error(errors.join(', '))
  if(fs.existsSync(out)&&(fs.lstatSync(out).isSymbolicLink()||fs.readdirSync(out).length))throw Error('Choose a new or empty output directory')
  const pending=[]
  if(mode==='motion') fs.mkdirSync(out,{recursive:true})
  if(mode==='motion'){
    if(!(length>0&&fps>0))throw Error('Provide positive duration and frame rate')
    await page.addScriptTag({path:require.resolve("gsap/dist/gsap.min.js")})
    await page.evaluate(()=>{if(window.initMotion)window.initMotion();if(typeof window.seek!=='function')throw Error('Define window.seek(seconds)')})
    for(let i=0;i<Math.round(length*fps);i++){
     await page.evaluate(t=>{window.seek(t)},i/fps)
     await page.screenshot({path:path.join(out,String(i).padStart(6,'0')+'.png'),omitBackground:true})
    }
  }else{
    const items=page.locator('[data-card]'),n=mode==='cards'?await items.count():0
    if(mode==='cards'&&!n)throw Error('Mark each slide with data-card')
    for(let i=0;i<(n||1);i++){
     const el=n?items.nth(i):page.locator('body')
     const name=String(i+1).padStart(2,'0')+'.png'
     const overflow=await el.evaluate(e=>{const b=e.getBoundingClientRect();return [...e.querySelectorAll('[data-check]')].filter(x=>{const v=x.getBoundingClientRect();return v.left<b.left-1||v.right>b.right+1||v.top<b.top-1||v.bottom>b.bottom+1||x.scrollWidth>x.clientWidth+2||(x.scrollHeight>x.clientHeight+2&&(getComputedStyle(x).overflowY!=='visible'||v.top+x.scrollHeight>b.bottom+1))}).map(x=>x.innerText.slice(0,75))})
     if(overflow.length)throw Error('Check layout '+name+': '+overflow)
     const buf=n?await el.screenshot():await page.screenshot()
     const m=await sharp(buf).metadata()
     if(m.width!==cfg.width||m.height!==cfg.height)throw Error('Unexpected dimensions '+m.width+'x'+m.height+' for '+name)
     pending.push([name,buf])
    }
  }
  if(errors.length)throw Error(errors.join(', '))
  if(pending.length){
   fs.mkdirSync(out,{recursive:true})
   for(const [name,buf] of pending)fs.writeFileSync(path.join(out,name),buf,{flag:'wx'})
  }
  console.log(JSON.stringify({path:out,items:fs.readdirSync(out).length,...cfg}))
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
