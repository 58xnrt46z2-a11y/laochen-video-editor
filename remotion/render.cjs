const {bundle}=require('@remotion/bundler');
const {selectComposition,renderMedia,ensureBrowser}=require('@remotion/renderer');
const fs=require('node:fs');
const path=require('node:path');

(async()=>{
  const browserExecutable=process.env.LAOCHEN_BROWSER||null;
  const opts={browserExecutable,chromeMode:'headless-shell'};
  if(process.argv[2]==='check'){
    await ensureBrowser(opts);
    console.log('Remotion browser ready');
    return;
  }
  const folder=path.resolve(process.argv[2]);
  const inputProps=JSON.parse(fs.readFileSync(path.join(folder,'timeline.json'),'utf8'));
  const serveUrl=await bundle({entryPoint:path.join(__dirname,'index.jsx'),
    publicDir:path.join(folder,'public'),enableCaching:false});
  const base={...opts,serveUrl,inputProps,timeoutInMilliseconds:90000};
  const composition=await selectComposition({...base,id:'Talk'});
  let last=-1;
  await renderMedia({...base,composition,codec:'h264',outputLocation:path.join(folder,'silent.mp4'),
    crf:17,muted:true,concurrency:Number(process.env.LAOCHEN_JOBS||2),
    onProgress:({progress})=>{let n=Math.floor(progress*10); if(n>last){console.log(n*10+'%');last=n}}});
})().catch(e=>{console.error(e);process.exitCode=1});
