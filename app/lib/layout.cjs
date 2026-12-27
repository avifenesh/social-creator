const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url'),{chromium}=require('playwright'),sharp=require('sharp')
const [mode,src,to,w='1080',h='1350',length,fps='30']=process.argv.slice(2)
if (!to||!src||!['capture','cards','motion'].includes(mode)) {
 console.error('cards|capture PAGE.html NEW_DIR [width height] or motion PAGE.html NEW_DIR width height seconds fps. Local trusted documents only.');process.exit(2)
}
;(async()=>{
 const mac=process.platform==='darwin'
 const installed='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
 const binary=process.env.SOCIAL_BROWSER||(mac&&fs.existsSync(installed)?installed:undefined)
 const full=mac&&fs.existsSync(chromium.executablePath())
 const browser=await chromium.launch({executablePath:binary,channel:!binary&&full?'chromium':undefined,headless:true,args:['--disable-gpu','--disable-webgl','--disable-background-networking']})
 try{
  const watchdog=setTimeout(()=>browser.close(),540000);watchdog.unref()
  const cfg={width:Number(w),height:Number(h)},out=path.resolve(to)
  const page=await browser.newPage({viewport:cfg,serviceWorkers:'block'})
  await page.route('**/*',r=>/^(file|data|blob):/.test(r.request().url())?r.continue():r.abort())
  const resources={}
  const {fileURLToPath}=require('url')
  page.on('request',request=>{
    if(request.url().startsWith('file:')){
      const file=fileURLToPath(request.url())
      if(fs.existsSync(file)&&fs.statSync(file).isFile())
        resources[file]=require('node:crypto').createHash('sha256').update(fs.readFileSync(file)).digest('hex')
    }
  })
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
    const cdp=await page.context().newCDPSession(page)
    for(let i=0;i<(n||1);i++){
     const el=n?items.nth(i):page.locator('body')
     const name=String(i+1).padStart(2,'0')+'.png'
     const overflow=await el.evaluate(card=>{
       const errors=[], runs=[], bound=card.getBoundingClientRect()
       const outside=(r,b)=>r.left<b.left-2||r.right>b.right+2||r.top<b.top-2||r.bottom>b.bottom+2
       for(const x of card.querySelectorAll('[data-check]')){
         if(outside(x.getBoundingClientRect(),bound)||
           (x.clientWidth && x.scrollWidth>x.clientWidth+2)||
           (x.clientHeight && x.scrollHeight>x.clientHeight+2 && getComputedStyle(x).overflowY!=='visible'))
           errors.push('box '+x.innerText.slice(0,60))
       }
       const walker=document.createTreeWalker(card,NodeFilter.SHOW_TEXT)
       while(walker.nextNode()){
         const text=walker.currentNode, owner=text.parentElement
         if(!text.data.trim()||owner.closest('script,style,template,noscript')||
           getComputedStyle(owner).visibility!=='visible')continue
         const range=document.createRange()
         range.selectNodeContents(text)
         const name=text.data.trim().slice(0,48)
         for(const rect of range.getClientRects()){
           if(!rect.width||!rect.height)continue
           if(outside(rect,bound))errors.push('edge '+name)
           for(let parent=owner;parent&&parent!==card;parent=parent.parentElement){
             const style=getComputedStyle(parent), b=parent.getBoundingClientRect()
             if((style.overflowX!=='visible'&&(rect.left<b.left-2||rect.right>b.right+2))||
               (style.overflowY!=='visible'&&(rect.top<b.top-2||rect.bottom>b.bottom+2))){
               errors.push('clipped '+name);break
             }
           }
           const intentional=owner.closest('[data-overlap-reason]')?.dataset.overlapReason?.trim()
           if(intentional)continue
           for(const prev of runs){
             const b=prev.rect
             const w=Math.min(rect.right,b.right)-Math.max(rect.left,b.left)
             const h=Math.min(rect.bottom,b.bottom)-Math.max(rect.top,b.top)
             // Line boxes include font leading. Ignore touching runs and normal descenders.
             if(prev.text!==text && w>2 && h>0.3*Math.min(b.height,rect.height))
               errors.push('collision '+prev.name+' / '+name)
           }
           runs.push({text,rect,name})
         }
       }
       return [...new Set(errors)]
     })
     if(overflow.length)throw Error('Check layout '+name+': '+overflow)
     // Static cards may be below the first viewport. Capturing exact document
     // coordinates also avoids waiting for animation ticks on a sleeping display.
     const clip=n?await el.evaluate(e=>{
       const b=e.getBoundingClientRect()
       return {x:b.x+scrollX,y:b.y+scrollY,width:b.width,height:b.height,scale:1}
     }):null
     const buf=clip?Buffer.from((await cdp.send('Page.captureScreenshot',{format:'png',clip,captureBeyondViewport:true})).data,'base64'):await page.screenshot()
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
  console.log(JSON.stringify({path:out,items:fs.readdirSync(out).length,resources,...cfg}))
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
