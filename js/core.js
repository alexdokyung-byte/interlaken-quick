// core.js: 공통 도우미: 수학, 난수, 도형 굽기
const $=i=>document.getElementById(i),T=window.THREE;
if(!T)throw new Error('3D 엔진을 불러오지 못했습니다. 새로고침해 주세요');
/* ───────── 도우미 ───────── */
const {sin,cos,abs,min,max,PI,hypot,sqrt,floor,random,atan2,round,exp,sign}=Math;
const clamp=(v,a,b)=>min(b,max(a,v)),lerp=(a,b,t)=>a+(b-a)*t,rnd=(a,b)=>a+random()*(b-a),pick=a=>a[floor(random()*a.length)];
const wrap=a=>{while(a>PI)a-=2*PI;while(a<-PI)a+=2*PI;return a};
let seed=77;const sr=()=>(seed=(seed*16807)%2147483647)/2147483647,srr=(a,b)=>a+sr()*(b-a),sp=a=>a[floor(sr()*a.length)];
const won=n=>'CHF '+round(n).toLocaleString('ko-KR');
const canvas=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'),w,h);return c};
const tex=(c,rep)=>{const t=new T.CanvasTexture(c);t.anisotropy=8;t.encoding=T.sRGBEncoding;if(rep)t.wrapS=t.wrapT=T.RepeatWrapping;return t};
const box=(w,h,d)=>new T.BoxGeometry(w,h,d);
const M4=new T.Matrix4(),Q=new T.Quaternion(),E3=new T.Euler(),V=new T.Vector3(),S3=new T.Vector3(),COL=new T.Color();
const mat4=(p=[0,0,0],r=[0,0,0],s=[1,1,1])=>new T.Matrix4().compose(new T.Vector3(...p),new T.Quaternion().setFromEuler(new T.Euler(...r)),new T.Vector3(...s));
// 여러 도형을 색과 함께 하나로 굽기: 그리기 호출을 줄인다
const cap=(a,l,q=8)=>new T.CapsuleGeometry(a,l,3,q),sph=(a,w=10,h=8)=>new T.SphereGeometry(a,w,h),cyl=(a,b,h,n=10)=>new T.CylinderGeometry(a,b,h,n),dome=(a,t)=>new T.SphereGeometry(a,12,7,0,PI*2,0,t);
function bake(parts){const P=[],N=[],C=[],Y=[];for(const [g0,c,p,r,s,fm,ly] of parts){const g=(g0.index?g0.toNonIndexed():g0.clone()).applyMatrix4(mat4(p,r||undefined,s));if(fm)g.applyMatrix4(fm);COL.set(c);
 const a=g.attributes.position.array,n=g.attributes.normal.array;for(let i=0;i<a.length;i+=3){P.push(a[i],a[i+1],a[i+2]);N.push(n[i],n[i+1],n[i+2]);C.push(COL.r,COL.g,COL.b);Y.push(ly??-1)}}
 const o=new T.BufferGeometry();if(parts.some(p=>p[6]!=null))o.setAttribute('aL',new T.Float32BufferAttribute(Y,1));o.setAttribute('position',new T.Float32BufferAttribute(P,3));o.setAttribute('normal',new T.Float32BufferAttribute(N,3));o.setAttribute('color',new T.Float32BufferAttribute(C,3));return o}
