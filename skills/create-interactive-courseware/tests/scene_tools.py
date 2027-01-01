"""Small geometry fixtures only. No network and no downloaded assets at playback."""
import os, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / 'assets/runtime'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader'])
    q=b.new_page(offline=True)
    q.set_content('<div id="old"><button>R</button></div><div id="dest"></div><svg><path d="M0 0H100"/><circle/><g/><g/><text>R</text></svg><canvas style="width:340px;height:260px"></canvas>')
    q.add_script_tag(path=str(root/'scene-tools.js'))
    q.add_script_tag(path=str(root/'spatial.js'))
    q.evaluate("""()=>{
      const tools=CourseSceneTools, svg=document.querySelector('svg'),[p,d,a,b,r]=svg.children;
      tools.path(p,d,.25);tools.camera(svg,[0,0,100,100],[10,20,50,50],.5);
      const move=tools.terms([{node:r,from:[0,0,1],to:[20,40,0]}]);move(.5);
      tools.switchAt(a,b,.5);
      const btn=old.firstChild;btn.focus();tools.handoff(btn,dest);
      if(d.cx.baseVal.value!==25||svg.viewBox.baseVal.width!==75||r.getAttribute('transform')!=='translate(10 20)'||a.style.display!=='none'||document.activeElement!==btn||dest.firstChild!==btn)throw Error('scene state');
      move(0);tools.switchAt(a,b,0);
      if(b.style.display!=='none'||r.getAttribute('opacity')!=='1')throw Error('reverse');
      let clicks=0;
      btn.addEventListener('click',()=>clicks++);
      tools.handoff(btn,old);tools.handoff(btn,dest);btn.click();
      if(clicks!==1||btn.getAnimations().length>1||document.activeElement!==btn)throw Error('handoff interrupted');
      const second=r.cloneNode();svg.append(second);
      const combine=tools.terms([{node:r,from:[10,0,1],to:[20,0,1]},
                                 {node:second,from:[30,0,1],to:[20,0,0]}]);
      for(const t of [0,.49,.5,1,.1,0]){
        combine(t);tools.switchAt(a,b,t);tools.path(p,d,t);
        tools.camera(svg,[0,0,100,100],[10,20,50,50],t);
        const vb=svg.viewBox.baseVal;
        if(Math.abs(d.cx.baseVal.value-100*t)>.01||Math.abs(vb.y-20*t)>.01||
           Math.abs(vb.x-10*t)>.01||Math.abs(vb.width-(100-50*t))>.01)throw Error('path or camera');
        if((a.style.display==='none')!==(t>=.5)||(b.style.display==='none')!==(t<.5))throw Error('half topology');
        if(Math.abs(+second.getAttribute('opacity')-(1-t))>.001)throw Error('term fade');
        if(t===1&&r.getAttribute('transform')!==second.getAttribute('transform'))throw Error('term convergence');
      }
      let fell=false;CourseSpatial({canvas:document.createElement('canvas'),fallback:()=>fell=true});if(!fell)throw Error('fallback')
    }""")
    folder=Path(os.environ['NODE_PATH'])/'three/build'
    core=(folder/'three.core.min.js').read_bytes()
    mod=(folder/'three.module.min.js').read_bytes()
    q.route("https://local.invalid/**",lambda r:r.fulfill(content_type='application/javascript',body=core if 'core' in r.request.url else mod,headers={'Access-Control-Allow-Origin':'*'}))
    q.evaluate("""async()=>{
     const T=await import('https://local.invalid/three.module.min.js'),mesh=new T.Mesh(new T.BoxGeometry(),new T.MeshStandardMaterial()),canvas=document.querySelector('canvas');
     const saved=mesh.material;let samples=[],fails=[];
     const controls=CourseSpatial({THREE:T,canvas,model:mesh,fallback:r=>fails.push(r),onSlice:z=>samples.push(z)});
     if(!controls)throw Error('no WebGL '+fails);
     const dot=new T.Vector3(.4,0,0),x=controls.project(mesh,dot).x;
     controls.view({azimuth:Math.PI/2});if(Math.abs(controls.project(mesh,dot).x-x)<1||samples.length!==1)throw Error('camera changed slice');
     for(const z of [.25,-.35,0]){
       controls.setSlice(z);
       const plane=mesh.material.clippingPlanes[0];
       if(samples.at(-1)!==z || Math.abs(plane.distanceToPoint(new T.Vector3(.1,.2,z)))>1e-8)
         throw Error('world cut disagrees with section z='+z);
     }
     controls.view({azimuth:0,elevation:0});
     controls.setSlice(.25);
     const at=z=>controls.project(mesh,new T.Vector3(0,0,z));
     if(at(.1).retained||!at(.3).retained||!at(.25).inside||Math.abs(at(.3).x-170)>.01)throw Error('clipped label');
     controls.shell(mesh,.2);
     if(mesh.material.opacity!==.2 || !mesh.material.transparent || mesh.material.depthWrite || saved.opacity!==1)throw Error('shell');
     controls.shell(mesh,1);
     if(mesh.material.opacity!==1 || mesh.material.transparent || !mesh.material.depthWrite)throw Error('shell restoration');
     // Actual rendered pixel, not just a camera/plane property.
     const gl=canvas.getContext('webgl2'),pixel=new Uint8Array(4);
     function centerAlpha(z){
       controls.setSlice(z);
       gl.readPixels(gl.drawingBufferWidth>>1,gl.drawingBufferHeight>>1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
       return pixel[3];
     }
     if(centerAlpha(.6)!==0||centerAlpha(-.6)<240)throw Error('cut pixels');
     canvas.dispatchEvent(new Event('webglcontextlost'));if(mesh.material!==saved||fails.length!==1)throw Error('cleanup');
     const count=samples.length;controls.setSlice(0);
     if(samples.length!==count||!canvas.hidden)throw Error('stale callback')
    }""")
    b.close()
print('PASS: continuity, path, algebra, camera, topology, WebGL2 clipping and fallback')
