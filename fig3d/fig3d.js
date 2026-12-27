// The 3D figure. Loads figure.kb3 (built by tools/figure3d) and draws one move at a time on its own canvas.
// index.html imports this file; if anything here fails, the app keeps its stick figures.
import * as T from './three.min.js';

const SKIN=[180,188,203],SHORTS=[44,58,88],PRI=[232,50,31],SEC=[240,146,90],LINE=[58,15,22];
const rgb=c=>'vec3('+lin(c).map(v=>(v/255).toFixed(4)).join()+')';
const lin=c=>c.map(v=>{v/=255;return 255*(v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4));});
const FPS=30;                       // enough for smooth movement, and half the work of 60

async function read(url){
  const r=await fetch(url);if(!r.ok)throw new Error('figure '+r.status);
  const raw=await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const n=new DataView(raw).getUint32(0,true),h=JSON.parse(new TextDecoder().decode(new Uint8Array(raw,4,n)));
  return {h,at:(Type,off,len)=>new Type(raw,4+n+off,len)};
}

export async function load(url=new URL('figure.kb3',import.meta.url)){
  const {h,at}=await read(url),V=h.verts;
  const canvas=document.createElement('canvas');
  const gl=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'low-power'});
  gl.setClearColor(0,0);gl.shadowMap.enabled=true;gl.shadowMap.type=T.PCFShadowMap;
  const scene=new T.Scene(),cam=new T.PerspectiveCamera(25,1,.1,30);

  /* ---- lights and floor ---- */
  scene.add(new T.HemisphereLight(0xdfe8ff,0x6d7794,2.3));
  const sun=new T.DirectionalLight(0xfff3e2,3.0);sun.position.set(2.2,4.2,2.6);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);
  Object.assign(sun.shadow.camera,{left:-1.6,right:1.6,top:1.9,bottom:-1.6,near:.5,far:9});sun.shadow.bias=-.0006;sun.shadow.normalBias=.012;scene.add(sun,sun.target);
  const rim=new T.DirectionalLight(0xbcd0ff,1.5);rim.position.set(-1.8,2.4,-3);scene.add(rim);
  const floor=new T.Mesh(new T.PlaneGeometry(12,12),new T.ShadowMaterial({opacity:.30}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);

  /* ---- body ---- */
  const q16=at(Uint16Array,h.pos,V*3),pos=new Float32Array(V*3);
  for(let i=0;i<V*3;i++)pos[i]=q16[i]*h.posScale+h.posLo[i%3];
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.BufferAttribute(pos,3));
  g.setAttribute('normal',new T.BufferAttribute(at(Int8Array,h.nor,V*3),3,true));
  g.setAttribute('skinIndex',new T.BufferAttribute(at(Uint8Array,h.joints,V*4),4));
  g.setAttribute('skinWeight',new T.BufferAttribute(at(Uint8Array,h.weights,V*4),4,true));
  const light=new T.BufferAttribute(new Uint8Array(V*3),3,true);g.setAttribute('muscle',light);   // working, helping, groove
  g.setIndex(new T.BufferAttribute(at(V<65536?Uint16Array:Uint32Array,h.index,h.tris*3),1));
  const mask=n=>at(Uint8Array,h.masks+h.channels.indexOf(n)*V,V);
  g.setAttribute('shorts',new T.BufferAttribute(mask('shorts'),1,true));
  const bones=h.bones.map(b=>{const o=new T.Bone();o.position.fromArray(b.t);o.quaternion.fromArray(b.q);return o;});
  // colours are mixed for each pixel, so the hem and the muscle edges stay clean on a light mesh
  const skin=new T.MeshStandardMaterial({roughness:.52});
  skin.onBeforeCompile=s=>{
    s.vertexShader='attribute float shorts;attribute vec3 muscle;varying float vS;varying vec3 vM;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvS=shorts;vM=muscle;');
    s.fragmentShader='varying float vS;varying vec3 vM;\n'+s.fragmentShader.replace('#include <color_fragment>',
      'float e=max(fwidth(vS),.004);vec3 k=mix('+rgb(SKIN)+','+rgb(SHORTS)+',smoothstep(.5-e,.5+e,vS));k=mix(k,'+rgb(SEC)+',smoothstep(.12,.75,vM.y));k=mix(k,'+rgb(PRI)+',smoothstep(.12,.75,vM.x));k=mix(k,'+rgb(LINE)+',vM.z);diffuseColor.rgb=k;');
  };
  const fig=new T.Group();h.bones.forEach((b,i)=>(b.p<0?fig:bones[b.p]).add(bones[i]));
  const body=new T.SkinnedMesh(g,skin);
  body.castShadow=body.receiveShadow=true;body.frustumCulled=false;fig.add(body);fig.updateMatrixWorld(true);
  body.bind(new T.Skeleton(bones));scene.add(fig);

  /* ---- kettlebell: origin at the centre of the ball, handle along +z ---- */
  const R=.082,iron=new T.MeshStandardMaterial({color:0xffd166,roughness:.38}),bell=new T.Group();
  const ball=new T.SphereGeometry(R,32,20),bp=ball.attributes.position;for(let i=0;i<bp.count;i++)if(bp.getZ(i)<-R*.86)bp.setZ(i,-R*.86);ball.computeVertexNormals();
  const loop=new T.CatmullRomCurve3([[-.050,.055],[-.061,.085],[-.064,.120],[-.050,.152],[-.02,.160],[.02,.160],[.050,.152],[.064,.120],[.061,.085],[.050,.055]].map(p=>new T.Vector3(p[0],0,p[1])));
  for(const x of [ball,new T.TubeGeometry(loop,40,.0145,10)]){const o=new T.Mesh(x,iron);o.castShadow=o.receiveShadow=true;bell.add(o);}
  scene.add(bell);

  /* ---- moves ---- */
  const groove=mask('gr');
  // "delts" lights both sides, "delts.L" only the left
  const pick=list=>{const out=new Float32Array(V);for(const s of list){const [n,side]=s.split('.'),m=mask(n);for(let i=0;i<V;i++)if(!side||(side==='L')===(pos[i*3]>0))out[i]=Math.max(out[i],m[i]/255);}return out;};
  function paint(m){
    const a=pick(m.primary),b=pick(m.secondary),c=light.array;
    for(let i=0;i<V;i++){const p=a[i],q=b[i]*(1-p);c[i*3]=p*255;c[i*3+1]=q*255;c[i*3+2]=groove[i]*Math.min(1,Math.max(p,q)*3)*.42;}
    light.needsUpdate=true;
  }
  let cur=null,last=-1e9,shown=null;
  const qa=new T.Quaternion(),qb=new T.Quaternion(),S=1/32767;
  const quat=(q,a,i)=>q.set(a[i]*S,a[i+1]*S,a[i+2]*S,a[i+3]*S);
  function frame(){
    const [az,dist,cz,lz,ly]=cur.m.cam,r=az*Math.PI/180;
    cam.position.set(Math.sin(r)*dist,cz,Math.cos(r)*dist-ly);cam.lookAt(0,lz,-ly);
    const s=r-.35;sun.position.set(Math.sin(s)*3.2,4.4,Math.cos(s)*3.2-ly);   // light comes from beside the camera
    rim.position.set(Math.sin(s+2.7)*3.4,2.4,Math.cos(s+2.7)*3.4);sun.target.position.set(0,.3,-ly);
  }
  let size=[0,0];
  const stats={frames:0,secs:0,slow:0,prev:0};
  const F={
    canvas,stats,ids:Object.keys(h.moves),has:id=>!!h.moves[id],durOf:id=>h.moves[id].dur,lost:false,
    // flip mirrors the picture, so one set of poses does both sides
    show(id,flip,bellColour){
      const m=h.moves[id];canvas.style.transform=flip?'scaleX(-1)':'';iron.color.set(bellColour||'#ffd166');stats.prev=0;last=-1e9;shown=null;
      if(cur&&cur.id===id)return;
      cur={id,m,rot:at(Int16Array,m.rot,m.n*m.moving.length*4),root:at(Int16Array,m.root,m.n*3),bp:m.bell&&at(Int16Array,m.bell[0],m.n*3),bq:m.bell&&at(Int16Array,m.bell[1],m.n*4)};
      const fix=at(Int16Array,m.fix,m.still.length*4);m.still.forEach((b,i)=>quat(bones[b].quaternion,fix,i*4).normalize());
      bell.visible=!!m.bell;paint(m);frame();
    },
    // t: seconds into the move; now: clock time, used to hold the frame rate down
    draw(t,now){
      if(!cur||F.lost||now-last<1000/FPS-4)return false;
      if(t===shown&&canvas.clientWidth===size[0]&&canvas.clientHeight===size[1]){stats.prev=0;return false;}   // paused: nothing to redraw
      if(stats.prev&&now-stats.prev<1000){const d=now-stats.prev;stats.frames++;stats.secs+=d/1000;if(d>50)stats.slow++;}
      stats.prev=last=now;
      const w=canvas.clientWidth,ht=canvas.clientHeight,d=Math.min(2,window.devicePixelRatio||1);if(!w||!ht)return false;shown=t;size=[w,ht];
      if(canvas.width!==Math.round(w*d)||canvas.height!==Math.round(ht*d)){gl.setPixelRatio(d);gl.setSize(w,ht,false);cam.aspect=w/ht;cam.updateProjectionMatrix();}
      const {m,rot,root,bp,bq}=cur,u=((t%m.dur)+m.dur)%m.dur/m.dur*m.n,i=Math.floor(u)%m.n,j=(i+1)%m.n,f=u-Math.floor(u),nb=m.moving.length;
      for(let b=0;b<nb;b++){quat(qa,rot,(i*nb+b)*4);quat(qb,rot,(j*nb+b)*4);bones[m.moving[b]].quaternion.copy(qa).slerp(qb,f).normalize();}
      const L=(a,k)=>(a[i*3+k]+(a[j*3+k]-a[i*3+k])*f)*S*4;
      bones[0].position.set(L(root,0),L(root,1),L(root,2));
      if(bp){bell.position.set(L(bp,0),L(bp,1),L(bp,2));quat(qa,bq,i*4);quat(qb,bq,j*4);bell.quaternion.copy(qa).slerp(qb,f).normalize();}
      gl.render(scene,cam);return true;
    }
  };
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();F.lost=true;});
  return F;
}
