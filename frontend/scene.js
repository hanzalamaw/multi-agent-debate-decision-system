import * as THREE from 'three';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
export const AG=[['Logic',0xcfd3d6,()=>new THREE.OctahedronGeometry(.62)],['Emotion',0xb8444f,()=>new THREE.SphereGeometry(.58,48,48)],
['Log Kya Kahenge',0xd08a3c,()=>new THREE.DodecahedronGeometry(.6)],['The Comment Section',0x8fa58b,()=>new THREE.IcosahedronGeometry(.6,1)],
['FOMO vs JOMO',0xc9784a,()=>new THREE.TorusKnotGeometry(.4,.14,120,16)],['Bestie',0xd9a5a0,()=>new THREE.TorusGeometry(.42,.2,24,64)],
['Pre-Mortem',0x5f8a8b,()=>new THREE.TetrahedronGeometry(.74)],["Devil's Advocate",0x9a3b49,()=>new THREE.ConeGeometry(.5,1.2,6)]];
const R=4.1,V=THREE.Vector3; let renderer,scene,cam,comp,bloom,clock=new THREE.Clock(),agents=[],judge,rings=[],motes,mv=1,mouse={x:0,y:0},ang=0,camR=11.8,camH=5.4,tgt=new V(0,.9,0),want=new V(0,.9,0),arcs=[],active=-1,labels=[],spin=1,boost=0;
const pos=i=>agents[i].pos;
export function init(canvas){
 renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;
 scene=new THREE.Scene();scene.background=new THREE.Color(0x07070a);scene.fog=new THREE.FogExp2(0x07070a,.035);
 const pm=new THREE.PMREMGenerator(renderer);scene.environment=pm.fromScene(new RoomEnvironment(),.04).texture;scene.environmentIntensity=.45;
 cam=new THREE.PerspectiveCamera(46,1,.1,200);cam.position.set(0,26,34);
 scene.add(new THREE.HemisphereLight(0xefe8da,0x0a0a10,.35));const d=new THREE.DirectionalLight(0xffe2b0,1.6);d.position.set(6,10,5);scene.add(d);
 const pl=new THREE.PointLight(0xc9a45c,40,18);pl.position.set(0,2.2,0);scene.add(pl);
 const dark=new THREE.MeshPhysicalMaterial({color:0x101013,metalness:.9,roughness:.32,clearcoat:1,clearcoatRoughness:.2});
 const table=new THREE.Mesh(new THREE.CylinderGeometry(6.2,6.5,.22,128),dark);table.position.y=-.12;scene.add(table);
 const brass=new THREE.MeshStandardMaterial({color:0xc9a45c,metalness:1,roughness:.25,emissive:0x4a3510,emissiveIntensity:.5});
 const edge=new THREE.Mesh(new THREE.TorusGeometry(6.35,.035,12,200),brass);edge.rotation.x=Math.PI/2;edge.position.y=0;scene.add(edge);
 const lm=new THREE.LineBasicMaterial({color:0xc9a45c,transparent:true,opacity:.28});
 [1.6,2.8,R,5.2].forEach(r=>{const pts=[];for(let i=0;i<=160;i++){const a=i/160*Math.PI*2;pts.push(new V(Math.cos(a)*r,.0,Math.sin(a)*r))}scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),lm))});
 for(let i=0;i<8;i++){const a=i/8*Math.PI*2;scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new V(Math.cos(a)*1.8,0,Math.sin(a)*1.8),new V(Math.cos(a)*R,0,Math.sin(a)*R)]),lm))}
 const lw=document.getElementById('labels');
 AG.forEach(([n,c,g],i)=>{const a=i/8*Math.PI*2+Math.PI/8;const grp=new THREE.Group();grp.position.set(Math.cos(a)*R,0,Math.sin(a)*R);
  const mat=new THREE.MeshPhysicalMaterial({color:c,metalness:.85,roughness:.18,clearcoat:1,emissive:c,emissiveIntensity:.08,envMapIntensity:1.4});
  const m=new THREE.Mesh(g(),mat);m.position.y=1.25;grp.add(m);
  const ped=new THREE.Mesh(new THREE.CylinderGeometry(.34,.5,.34,40),dark);ped.position.y=.17;grp.add(ped);
  const halo=new THREE.Mesh(new THREE.TorusGeometry(.78,.012,8,90),new THREE.MeshBasicMaterial({color:c,transparent:true,opacity:.5}));halo.rotation.x=Math.PI/2;halo.position.y=.36;grp.add(halo);
  const beam=new THREE.Mesh(new THREE.CylinderGeometry(.03,.55,7,32,1,true),new THREE.MeshBasicMaterial({color:c,transparent:true,opacity:0,blending:THREE.AdditiveBlending,depthWrite:false,side:THREE.DoubleSide}));beam.position.y=3.6;grp.add(beam);
  const pulse=new THREE.Mesh(new THREE.RingGeometry(.7,.76,80),new THREE.MeshBasicMaterial({color:c,transparent:true,opacity:0,side:THREE.DoubleSide,depthWrite:false}));pulse.rotation.x=-Math.PI/2;pulse.position.y=.03;grp.add(pulse);
  scene.add(grp);agents.push({grp,m,mat,beam,pulse,halo,pos:grp.position.clone().setY(1.3),seed:Math.random()*9,s:1});
  const l=document.createElement('div');l.className='lbl';l.textContent=n;lw.appendChild(l);labels.push(l)});
 judge=new THREE.Group();const core=new THREE.Mesh(new THREE.OctahedronGeometry(.62),new THREE.MeshPhysicalMaterial({color:0xe6cf9a,metalness:1,roughness:.12,emissive:0xc9a45c,emissiveIntensity:.6,clearcoat:1}));core.scale.y=1.7;core.position.y=1.7;judge.add(core);
 [[1.05,.02,0],[1.4,.02,1],[1.75,.025,2]].forEach(([r,t,k])=>{const rg=new THREE.Mesh(new THREE.TorusGeometry(r,t,12,160),brass);rg.position.y=1.7;rg.userData.k=k;judge.add(rg);rings.push(rg)});scene.add(judge);judge.userData.core=core;
 const N=2200,p=new Float32Array(N*3),sp=[];for(let i=0;i<N;i++){const r=3+Math.random()*22,a=Math.random()*6.283;p[i*3]=Math.cos(a)*r;p[i*3+1]=Math.random()*14-2;p[i*3+2]=Math.sin(a)*r;sp.push(.2+Math.random())}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));motes=new THREE.Points(g,new THREE.PointsMaterial({color:0xebd6a2,size:.045,transparent:true,opacity:.7,blending:THREE.AdditiveBlending,depthWrite:false,sizeAttenuation:true}));motes.userData.sp=sp;scene.add(motes);
 comp=new EffectComposer(renderer);comp.addPass(new RenderPass(scene,cam));bloom=new UnrealBloomPass(new THREE.Vector2(512,512),.55,.7,.22);comp.addPass(bloom);comp.addPass(new OutputPass());
 const rs=()=>{renderer.setSize(innerWidth,innerHeight);comp.setSize(innerWidth,innerHeight);cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix()};rs();addEventListener('resize',rs);
 addEventListener('pointermove',e=>{mouse.x=e.clientX/innerWidth-.5;mouse.y=e.clientY/innerHeight-.5});loop();
}
const tmp=new V();
function loop(){requestAnimationFrame(loop);const dt=Math.min(clock.getDelta(),.05),t=clock.elapsedTime;
 ang+=dt*.07*(1+boost);const cx=Math.cos(ang+mouse.x*1.2)*camR,cz=Math.sin(ang+mouse.x*1.2)*camR;
 cam.position.lerp(tmp.set(cx,camH-mouse.y*2.2,cz),.04);tgt.lerp(want,.05);cam.lookAt(tgt);
 agents.forEach((a,i)=>{const act=i===active;a.m.rotation.y+=dt*(act?1.6:.35);a.m.rotation.x=Math.sin(t*.6+a.seed)*.25;
  const ty=1.25+Math.sin(t*1.1+a.seed)*.1+(act?.45:0);a.m.position.y+=(ty-a.m.position.y)*.08;a.s+=((act?1.28:1)-a.s)*.08;a.m.scale.setScalar(a.s);
  a.mat.emissiveIntensity+=((act?.9:.08)-a.mat.emissiveIntensity)*.08;a.halo.rotation.z+=dt*(act?2:.3);
  const v=a.grp.position.clone().add(new V(0,2.7,0)).project(cam);const l=labels[i];l.style.left=((v.x*.5+.5)*innerWidth)+'px';l.style.top=((-v.y*.5+.5)*innerHeight)+'px';l.style.opacity=v.z<1?1:0;l.classList.toggle('on',act)});
 rings.forEach(r=>{const k=r.userData.k;r.rotation.x=t*(.4+k*.25)*spin;r.rotation.y=t*(.3+k*.2)*spin;});judge.userData.core.rotation.y+=dt*(.6+spin);judge.position.y=Math.sin(t*.8)*.08;
 const pa=motes.geometry.attributes.position,sp=motes.userData.sp;for(let i=0;i<sp.length;i++){let y=pa.getY(i)+dt*.12*sp[i]*mv;if(y>12)y=-2;pa.setY(i,y)}pa.needsUpdate=true;motes.rotation.y+=dt*.01*mv;
 arcs=arcs.filter(a=>{if(a.dead){scene.remove(a.obj);return false}return true});
 comp.render();}
export function speak(i){active=i;const a=agents[i];want.set(a.grp.position.x*.35,1.0,a.grp.position.z*.35);
 gsap.fromTo(a.beam.material,{opacity:.34},{opacity:0,duration:2.2,ease:'power2.out'});
 a.pulse.scale.setScalar(1);a.pulse.material.opacity=.8;gsap.to(a.pulse.scale,{x:5,y:5,z:5,duration:1.8,ease:'power2.out'});gsap.to(a.pulse.material,{opacity:0,duration:1.8});
 gsap.fromTo(bloom,{strength:.95},{strength:.55,duration:1.4})}
export function arc(i,j){const a=pos(i),b=pos(j),m=a.clone().add(b).multiplyScalar(.5);m.y+=2.4+a.distanceTo(b)*.22;m.multiplyScalar(1);
 const pts=new THREE.QuadraticBezierCurve3(a,m,b).getPoints(70),g=new THREE.BufferGeometry().setFromPoints(pts);g.setDrawRange(0,0);
 const mat=new THREE.LineBasicMaterial({color:0xebd6a2,transparent:true,opacity:.95,blending:THREE.AdditiveBlending}),line=new THREE.Line(g,mat),o={n:0};scene.add(line);
 const rec={obj:line,dead:false};arcs.push(rec);gsap.to(o,{n:71,duration:1.1,ease:'power2.inOut',onUpdate:()=>g.setDrawRange(0,Math.floor(o.n))});
 gsap.to(mat,{opacity:0,delay:3.2,duration:1.5,onComplete:()=>{rec.dead=true}})}
export function verdictMode(){gsap.to(window,{duration:0});const o={s:spin,c:camR,b:0};gsap.to(o,{s:7,c:8.6,duration:2.2,ease:'power3.inOut',onUpdate:()=>{spin=o.s;camR=o.c}});
 gsap.fromTo(bloom,{strength:2.2},{strength:.8,duration:2.6});boost=3;mv=4;want.set(0,1.7,0);active=-1;setTimeout(()=>{mv=1.6},2500)}
export function reset(){spin=1;camR=11.8;boost=0;mv=1;active=-1;want.set(0,.9,0)}
export function intro(){camR=11.8;cam.position.set(0,26,34);gsap.fromTo(bloom,{strength:2},{strength:.55,duration:3})}
