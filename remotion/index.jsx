import React from 'react';
import {AbsoluteFill,Composition,registerRoot,Sequence,staticFile,OffthreadVideo,Img,
  useCurrentFrame,useVideoConfig,continueRender,cancelRender,delayRender} from 'remotion';

const clamp=x=>Math.max(0,Math.min(1,x));
const ease=x=>1-(1-clamp(x))**3;
const serif='"LCSerif","Songti SC","Noto Serif CJK SC","SimSun","Noto Sans CJK SC",serif';
const sans='"LCSans","PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif';

function Fonts({fonts}){
  const [id]=React.useState(()=>delayRender('Chinese fonts'));
  React.useEffect(()=>{
    Promise.all(Object.entries(fonts).map(async ([name,file])=>{
      const face=await new FontFace(name,'url('+staticFile(file)+')').load();
      document.fonts.add(face);
    })).then(()=>continueRender(id)).catch(e=>cancelRender(e));
  },[id,fonts]);
  return null;
}

function Talk({events,theme:t,chapters,fonts}){
  const f=useCurrentFrame();
  const {width:w,height:h,durationInFrames:len}=useVideoConfig();
  const s=Math.min(w,h)/1080, wide=w>h;
  const e=events.find(a=>f>=a.start&&f<a.end);
  const ch=chapters.filter(a=>a.start<=f).pop();
  const active=e?.type||'speaker',card=active==='chapter',note=active==='note';
  const distance=e?f-e.start:0,enter=ease((distance+1)/7);
  const x=t.focusX*100+'%',y=t.focusY*100+'%';
  const circle=Math.min(.805*w,.55*h);
  const title=ch?.title||'';
  const media={width:'100%',height:'100%',objectFit:'cover',objectPosition:x+' '+y};
  const punch=active==='focus'?1+.07*ease(distance/10):1;
  const shadow='0 '+3*s+'px '+12*s+'px #160E06E6,0 1px 3px #151208AA';
  function label(text,top,size,color,extra={}){
    if(!text)return null;
    const fontSize=Math.min(size*s,w*.83/(Math.max(1,Array.from(text).length)*1.08));
    return <div style={{position:'absolute',left:'5%',width:'90%',top:top*h,
      transform:'translateY(-50%)',fontWeight:700,letterSpacing:'.04em',
      fontFamily:serif,color,fontSize,lineHeight:1.22,textAlign:'center',
      whiteSpace:'nowrap',textShadow:shadow,...extra}}>{text}</div>;
  }
  const frameStyle=card?{position:'absolute',top:h*.397-circle/2,left:(w-circle)/2,width:circle,height:circle,
    overflow:'hidden',borderRadius:'50%',outline:5*s+'px solid #fffdf2',outlineOffset:9*s,
    transform:'scale('+(1+.09*(1-ease(distance/11)))+')',filter:'blur('+12*s*(1-ease(distance/9))+'px)'}
    :{position:'absolute',inset:0,overflow:'hidden',bottom:note?'25%':0};
  return <AbsoluteFill style={{background:'linear-gradient(135deg,#FAF7E9,'+t.paper+' 75%)'}}>
    <Fonts fonts={fonts}/>
    <div style={frameStyle}>
      <OffthreadVideo muted src={staticFile('master.mp4')} style={{...media,
        transform:'scale('+(card?1:t.zoom*punch)+')',transformOrigin:x+' '+y}}/>
    </div>
    {events.filter(a=>a.asset&&f>=a.start&&f<a.end).map(a=>
      <Sequence key={a.start} from={a.start} durationInFrames={a.end-a.start}>
        {a.image?<Img src={staticFile(a.asset)} style={{...media,transform:'scale('+(1+.045*(f-a.start)/(a.end-a.start))+')'}}/>:
          <OffthreadVideo muted src={staticFile(a.asset)} style={media}/>}
      </Sequence>)}
    {!card&&!note&&<AbsoluteFill style={{background:'linear-gradient(#1514094D,transparent 28%,transparent 53%,#0F0C068A 83%,#17130855)'}}/>}
    {card?<React.Fragment>
      <div style={{position:'absolute',top:h*.08,width:w,textAlign:'center',color:t.ink,
        fontSize:35*s,fontFamily:sans,letterSpacing:6*s}}>—　{String(ch.index).padStart(2,'0')}　—</div>
      {label(title,.755,76,t.ink,{textShadow:'none',fontFamily:sans,opacity:enter})}
      {title!==e.text&&label(e.text,.84,47,t.ink,{textShadow:'none',opacity:enter})}
    </React.Fragment>:<>
      {title&&label(title,.11,39,t.accent,{textAlign:'left',fontFamily:sans})}
      {note&&<AbsoluteFill style={{top:'75%',background:t.paper}}/>}
      {e&&label(e.text,note ? .846 : t.captionY,active==='focus'?75:note?54:52,
        note?t.ink:active==='focus'?t.accent:t.caption,{opacity:enter,
          marginTop:(1-enter)*19*s,fontFamily:active==='focus'?sans:serif,textShadow:note?'none':shadow})}
      {active==='focus'&&<div style={{position:'absolute',top:h*t.captionY+52*s,
        left:'40%',width:w*.20*ease(distance/10),height:5*s,background:t.accent,borderRadius:9}}/>}
    </>}
    {t.signature&&label(t.signature,.908,25,card||note?t.ink:t.caption,{opacity:.85,textShadow:'none'})}
    {chapters.length>1&&t.progress&&<div style={{position:'absolute',bottom:'3%',left:'5%',width:'90%',
      height:45*s,borderRadius:4*s,background:'#faf6e4dc',fontFamily:sans,color:t.ink}}>
      <div style={{width:100*(f+1)/len+'%',height:5*s,background:'#9A692D'}}/>
      {chapters.map((a,i)=><span key={a.start} style={{position:'absolute',left:a.start/len*100+'%',top:7*s,
        fontSize:24*s,borderLeft:'2px solid #7a6b4f',paddingLeft:6*s,maxWidth:Math.max(0,((chapters[i+1]?.start??len)-a.start)/len*w*.90-10*s),
        whiteSpace:'nowrap',overflow:'hidden',textOverflow:'ellipsis'}}>{a.title}</span>)}
    </div>}
  </AbsoluteFill>;
}

const Root=()=> <Composition component={Talk} id="Talk" fps={30} width={1080} height={1920}
  durationInFrames={30} calculateMetadata={({props})=>({width:props.width,height:props.height,durationInFrames:props.frames})}/>;
registerRoot(Root);
