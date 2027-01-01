// Two independent world spaces. Only this camera function returns screen coordinates.
const Lab = (() => {
  const A=[[1,0,1],[0,1,2],[1,-1,-1]], dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
  const apply=u=>A.map(row=>dot(row,u)), input=t=>[2-t,1-2*t,t];
  const plane=(x,y)=>[x,y,x-y], target=s=>[2,1,s], residual=b=>b[2]-(b[0]-b[1]);
  const r=Math.sqrt(29), ob=[[.8,.6,0],[-1.2/r,1.6/r,5/r]];
  const front=[[1,0,0],[0,0,1],44,[146,163]];
  const camera={top:[[1,0,0],[0,1,0],52,[146,177]],side:front,section:front,
    oblique:[...ob,35,[169,145]],source:[[-1/Math.sqrt(2),1/Math.sqrt(2),0],[-1/Math.sqrt(6),-1/Math.sqrt(6),2/Math.sqrt(6)],21,[225,118]]};
  function project(p,v){const [i,j,k,[x,y]]=camera[v];return [x+k*dot(i,p),y-k*dot(j,p)];}
  const n=a=>Number(a.toFixed(3)), xy=p=>p.map(n).join(','), point=(x,y,z)=>[x,y,z];
  function draw(v,s,t=0){
    const p=a=>project(a,v);
    let out='';
    const line=(a,b,c,more='')=>{out+='<line class="'+c+'" x1="'+n(p(a)[0])+'" y1="'+n(p(a)[1])+'" x2="'+n(p(b)[0])+'" y2="'+n(p(b)[1])+'" '+more+'/>';};
    const label=(a,dx,dy,txt,c='axis-label')=>{out+='<text class="'+c+'" x="'+n(p(a)[0]+dx)+'" y="'+n(p(a)[1]+dy)+'">'+txt+'</text>';};
    const poly=(a,c)=>{out+='<polygon class="'+c+'" points="'+a.map(k=>xy(p(k))).join(' ')+'"/>';};
    const circle=(a,rad,c,role)=>{out+='<circle class="'+c+'" data-role="'+role+'" data-frame="'+v+':'+s+'" cx="'+n(p(a)[0])+'" cy="'+n(p(a)[1])+'" r="'+rad+'"/>';};
    const axis=(a,b,txt,dx,dy)=>{line(a,b,'axis');const [x,y]=p(b),[ax,ay]=p(a),d=Math.atan2(y-ay,x-ax);
      const tip=sign=>[x-7*Math.cos(d)+sign*3*Math.sin(d),y-7*Math.sin(d)-sign*3*Math.cos(d)];
      out+='<polygon class="arrow" points="'+[tip(1),[x,y],tip(-1)].map(xy).join(' ')+'"/>';label(b,dx,dy,txt);};
    // The clipped display window is not the full unbounded mathematical set.
    const xl=-.8,xh=3.4,yl=-.7,yh=2.6;
    const q=plane(2,1), b=target(s);
    if(v==='source'){
      if(residual(b)!==0) return '<text x="240" y="125" text-anchor="middle" class="empty">∅</text><text x="240" y="159" text-anchor="middle" class="axis-label">没有输入能产生这个输出</text>';
      const o=[0,0,0];axis(o,[4.6,0,0],'u₁',5,6);axis(o,[0,5.2,0],'u₂',1,-8);axis(o,[0,0,2.8],'u₃',-16,-5);
      line(input(-2),input(2),'solution');circle(input(t),7,'input-dot','input');label(input(t),-43,-8,'u('+t+')','point-label');
      label(o,8,18,'O');return out;
    }
    if(v!=='section'){
      poly([plane(xl,yl),plane(xh,yl),plane(xh,yh),plane(xl,yh)],'plane');
      for(let i=0;i<=3;i++) line(plane(i,yl),plane(i,yh),'grid-line');
      for(let i=0;i<=2;i++) line(plane(xl,i),plane(xh,i),'grid-line');
    }
    if(v==='top'){
        axis([-.97,0,0],[4.65,0,0],'b₁',5,4);axis([0,-.82,0],[0,3.02,0],'b₂',7,7);
        for(let i=1;i<=3;i++) label([i,0,0],-4,18,i,'tick');
        for(let i=1;i<=2;i++) label([0,i,0],-19,4,i,'tick');
        label([0,0,0],-17,17,'O');
      }else if(v==='oblique'){
        axis([0,0,0],[4.25,0,0],'b₁',4,6);axis([0,0,0],[0,5.15,0],'b₂',4,-6);axis([0,0,0],[0,0,3.4],'b₃',-18,-5);
        label([0,0,0],-16,16,'O');
        line(plane(xl,1),plane(xh,1),'cut');label(plane(xl,1),-40,22,'b₂ = 1','tick');
    }else{
      // Same camera for the full side projection and the analytically intersected slice.
      if(v==='section'){
        for(let i=-1;i<=3;i++) line(point(i,1,-1.5),point(i,1,2.75),'section-grid');
        for(let i=-1;i<=2;i++) line(point(-1,1,i),point(4.25,1,i),'section-grid');
      }
      axis([-1.15,1,0],[4.55,1,0],'b₁',5,5);
      axis([0,1,-1.65],[0,1,3.05],'b₃',6,0);
      for(let i=1;i<=3;i++)label([i,1,0],-4,18,i,'tick');
      for(const i of [-1,1,2])label([0,1,i],-23,5,String(i).replace('-','−'),'tick');
      label([0,1,0],-16,17,'0','tick');
      if(v==='section'){line(plane(-.58,1),plane(3.62,1),'cut','data-role="section-line"');label(plane(3.62,1),5,2,'b₃ = b₁ − 1','line-label');}
    }
    if(v!=='top' && s!==1){line(q,b,'gap');}
    circle(q,5,'q-dot','q');circle(b,9,'b-ring','b');
    if(v==='top'||s===1){label(b,16,-13,v==='top'?'b、q 的投影':'b = q','point-label');}
    else{label(q,-24,s>1?15:-5,'q','point-label');label(b,14,s<1?5:-4,'b','point-label');}
    return out;
  }
  return {apply,input,plane,target,residual,project,draw};
})();
if(typeof module!=='undefined')module.exports=Lab;
