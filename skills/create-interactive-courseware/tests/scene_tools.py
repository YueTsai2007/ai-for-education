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
     controls.setSlice(.25);if(samples[1]!==.25||mesh.material.clippingPlanes[0].constant!==.25)throw Error('clipping');
     canvas.dispatchEvent(new Event('webglcontextlost'));if(mesh.material!==saved||fails.length!==1)throw Error('cleanup')
    }""")
    b.close()
print('PASS: continuity, path, algebra, camera, topology, WebGL2 clipping and fallback')
