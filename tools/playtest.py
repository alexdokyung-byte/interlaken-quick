"""자동 플레이 검사. 게임을 진짜 브라우저로 열어 이야기 9개, 추격, 등산, 활공까지 돌린다.

사용법: python3 tools/playtest.py
필요한 것: pip install playwright, 그리고 Chrome (다른 위치면 CHROME=경로)
three.js 를 인터넷에서 못 받는 곳이면 npm pack three@0.149.0 을 풀고 THREE_DIR=폴더 를 준다.
그림은 SHOTS=폴더 (기본 /tmp/iq-shots) 에 저장한다. 실제 휴대폰의 속도는 이 검사로 알 수 없다.
"""
import asyncio,os,sys
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));THREE=os.environ.get('THREE_DIR');SHOTS=os.environ.get('SHOTS','/tmp/iq-shots');os.makedirs(SHOTS,exist_ok=True)
JS={}
JS['map']=r"""()=>{const bad=[];for(const c of G.allCols){for(const i of[-1,0,1])for(const j of[-1,0,1]){const lx=c.a*i,lz=c.b*j,x=c.x+lx*c.c+lz*c.s,z=c.z-lx*c.s+lz*c.c;const n=G.nearRoad(x,z);if(n.q<G.HW+1&&c.h<900){bad.push([Math.round(c.x),Math.round(c.z),Math.round(c.a*2),+n.q.toFixed(1)]);}}}const sites=G.SITES.map(s=>{let q=1e9;for(const i of[-1,-.5,0,.5,1])for(const j of[-1,-.5,0,.5,1])q=Math.min(q,G.nearRoad(s[1]+s[3]/2*i,s[2]+s[4]/2*j).q);return[s[0],+q.toFixed(1),+(G.riverAt(s[1],s[2])[0]-10-s[4]/2).toFixed(0)]});return{houses:G.allCols.filter(c=>c.a>5).length,bad,sites}}"""
JS['traffic']=r"""()=>{G.P.heat=0;const s={};let stuck=0,off=0,n=0;for(let i=0;i<4000;i++){G.P.hp=100;G.P.dn=0;G.step1(1/40);if(i%100==0)for(const c of G.cars)if(c.ai&&c.kn<=0){n++;if(c.sp<.5)stuck++;if(G.nearRoad(c.x,c.z).q>G.HW+.5)off++}}const pd=G.peds.filter(p=>!p.sum&&!p.cop).map(p=>+G.nearRoad(p.x,p.z).q.toFixed(1));return{n,stopped:stuck,off,pd}}"""
JS['melee']=r"""()=>{const p=G.peds.find(p=>!p.sum);Object.assign(p,{x:G.P.x,z:G.P.z+1.6,dn:0,hp:100,fl:0});G.peds.forEach(q=>{if(q!=p&&!q.sum)q.x+=0});const h=[];G.setWep('fist');for(let i=0;i<90;i++){G.inp.gun=i%12<4?1:0;G.step1(1/40);h.push(p.hp)}G.inp.gun=0;return[...new Set(h)]}"""
JS['guns']=r"""()=>{const o={};for(const w of['pistol','shotgun','rifle']){G.inv.own[w]=1;G.inv.res[w]=60;G.setWep(w);const p=G.peds.filter(p=>!p.sum)[5];Object.assign(p,{x:G.P.x,z:G.P.z+7,dn:0,hp:100,fl:0,foe:0,st:0});G.camY=0;G.inp.gun=1;let n=0;while(!(p.dn>0)&&n++<200){p.x=G.P.x;p.z=G.P.z+7;G.P.hp=100;G.step1(1/40)}G.inp.gun=0;for(let i=0;i<60;i++)G.step1(1/40);o[w]=[n,G.inv.mag[w],G.inv.res[w]]}return o}"""
JS['mis']=r"""()=>{G.P.heat=0;G.P.hp=100;const log=[];let n=0;while(G.mi<G.MIS.length&&n++<9000){G.P.hp=100;const c=G.P.car;if(c)c.hp=100;const m=G.M,g=G.goalAt();
      if(G.P.gl){[G.P.x,G.P.z]=G.LANDAT;G.P.y=Math.min(G.P.y,1)}else if(m&&m.cur.t=='fly'){G.P.car=null;G.P.heat=0;[G.P.x,G.P.z]=m.cur.at;G.P.z+=1;G.use()}else if(m&&m.cur.t=='up'){G.P.heat=0;G.travel(1)}
      else if(m&&m.cur.t=='foes')m.foes.forEach(p=>{p.hp=0;p.dn=1e9});else if(m&&m.cur.t=='steal'&&G.P.car!=m.car){G.P.car=null;G.enter(m.car)}else if(m&&m.cur.t=='lose')G.P.heat=0;else if(m&&m.cur.t=='wreck')m.car.hp-=5;
      else if(!G.P.car&&!G.isUp(G.P.z)){G.enter(G.cars.find(c=>c.k=='sedan'&&c.hp>0))}
      else if(g&&n%8==0){const o=G.P.car||G.P;o.x=g[0];o.z=g[1];o.vx=o.vz=0;if(!m)G.P.heat=0}
      const a=G.mi;G.step1(1/40);if(G.mi!=a)log.push(a)}return{log,mi:G.mi,step:G.M&&G.M.cur.m,pos:[G.P.x,G.P.z]}}"""
JS['chase']=r"""()=>{if(!G.P.car)G.enter(G.cars.find(c=>c.k=='sedan'&&c.hp>0));{const n=G.nearRoad(50,-18),o=G.pose(n.e,n.d);Object.assign(G.P.car,{x:o.x,z:o.z,h:o.h})};let mx=0,bl=0,he=0,t0=performance.now();const g0=G.R_.info.memory.geometries;for(let i=0;i<3200;i++){G.P.heat=5;G.P.hp=100;G.P.dead=0;if(!G.P.car||G.P.car.hp<=0){const c=G.cars.find(c=>c.k=='sedan'&&!c.cop&&c.hp>0);if(c&&!G.P.car)G.enter(c)}if(G.P.car)G.P.car.hp=100;G.inp.gas=1;G.inp.x=Math.sin(i/70);G.step1(1/40);mx=Math.max(mx,G.cars.filter(c=>c.cop).length);bl+=G.cars.some(c=>c.blk)?1:0;he+=G.heliO.on}G.inp.gas=0;G.inp.x=0;return{mx,bl,he,peds:G.peds.length,cars:G.cars.length,ms:(performance.now()-t0)/3200,nan:G.cars.some(c=>isNaN(c.x+c.z+c.h+c.y))}}"""
JS['climb']=r"""()=>{G.phone(false);if(G.P.car)G.P.car=null;G.P.dead=0;G.P.dn=0;const c=G.cars.find(c=>c.k=='sedan'&&!c.cop&&c.hp>50);G.enter(c);G.P.heat=0;c.hp=100;const e0=G.NET.adj.wilderswil_gate.find(l=>l.e.alp).e,o=G.pose(e0,5,1,2);Object.assign(c,{x:o.x,z:o.z,y:0,h:o.h,vx:0,vz:0});const lg=[];let n=0,off=0;while(n++<6000){const p=G.roadPath(c.x,c.z,-10,452);let l=0,q=p[p.length-1];for(let i=1;i<p.length;i++){l+=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);if(l>12){q=p[i];break}}let a=Math.atan2(q[0]-c.x,q[1]-c.z)-c.h;while(a>Math.PI)a-=6.2832;while(a<-Math.PI)a+=6.2832;G.inp.x=Math.max(-1,Math.min(1,-a*2));const v=c.vf||0;G.inp.gas=v<13?1:0;G.inp.brk=v>16?1:0;c.hp=100;G.P.hp=100;G.P.heat=0;G.step1(1/40);if(G.nearRoad(c.x,c.z).q>8)off++;if(n%400==0)lg.push([Math.round(c.x),Math.round(c.y),Math.round(c.z)]);if(Math.hypot(c.x+10,c.z-452)<10)break}G.inp.gas=G.inp.brk=G.inp.x=0;return{n,off,lg}}"""
BUGS={}
BUGS['막다른 길 봉쇄']=(r"""()=>{const out=[];for(const k of ['west_pier','ost_pier','sphinx_deck']){const l=NET.adj[k][0];const o=pose(l.e,l.e.a==k?25:l.e.L-25,1);const c=mkCar('mini',o.x,o.z,0);P.car=c;P.x=o.x;P.z=o.z;const s=(l.e.a==k?-1:1);P.vx=o.tx*15*s;P.vz=o.tz*15*s;blT=0;try{block(.1,4);out.push('ok')}catch(e){out.push('오류')}P.car=null;rmCar(c)}return out.join()}""",lambda r:'오류' not in r)
BUGS['1인칭 하차 후 차체']=(r"""()=>{const r=[];for(const k of ['sedan','truck']){const c=mkCar(k,4,8,0);P.x=4;P.z=8;enter(c);fp=true;camera(.016);const in_=c.model?c.model.visible:c.b.visible;leave(true);camera(.016);r.push(k+' 운전중 '+(in_?'보임':'숨김')+' 하차후 '+((c.model?c.model.visible:true)&&c.b.visible?'보임':'투명'));rmCar(c)}fp=false;return r.join(' / ')}""",lambda r:'투명' not in r and '운전중 보임' not in r)
BUGS['버튼 핸들 스틱']=(r"""async()=>{const c=mkCar('mini',4,8,0);P.x=4;P.z=8;enter(c);$('steer').onclick();hud(.016);const v=getComputedStyle($('stick')).opacity;$('view').dispatchEvent(new PointerEvent('pointerdown',{pointerId:7,pointerType:'touch',clientX:80,clientY:600,bubbles:true}));const s=sid;up({pointerId:7});$('steer').onclick();leave(true);rmCar(c);hud(.016);return '투명도 '+v+', 스틱 잡힘 '+(s!=null)}""",lambda r:r=='투명도 0, 스틱 잡힘 false')
BUGS['쓰러진 가로등과 나무']=(r"""()=>{const a=props.find(p=>!p[2]&&!p.dn),t=props.find(p=>p[2]==1&&p[1]<165&&!p.dn);knock(a[0],a[1],0,.5);knock(t[0],t[1],0,.5);const y=glLamp.geometry.attributes.position.getY(a.pool);return '불빛 높이 '+y.toFixed(1)+', 나무 그늘 '+(typeof shades=='undefined'?'남음':(M4.fromArray(shades.instanceMatrix.array,t.sh*16),M4.elements[0]==0?'지움':'남음'))}""",lambda r:'-99' in r and '지움' in r)
BUGS['화질 전환 메모리']=(r"""async()=>{const n=()=>R.info.memory.textures;await setBloom(true);R.render(scene,cam);composer&&composer.render();await setBloom(false);const a=n();for(let i=0;i<4;i++){await setBloom(true);composer.render();await setBloom(false)}return a+' -> '+n()}""",lambda r:len(set(r.split(' -> ')))==1)
fails=[]
def check(name,ok,info=''):
    print(('통과  ' if ok else '실패  ')+name,info)
    if not ok:fails.append(name)
CARS={'교통: 흔들림, 급제동, 겹침, 중앙선':('''()=>{P.car=null;P.heat=0;P.x=-24;P.z=17;let n=0,spin=0,hard=0,over=0,off=0,opp=0;const last=new Map();for(let i=0;i<3200;i++){P.hp=100;P.dn=0;step1(1/40);const A=cars.filter(c=>c.ai);for(const c of A){const l=last.get(c);if(l&&Math.hypot(c.x-l.x,c.z-l.z)<3){n++;if(Math.abs(wrap(c.h-l.h))*40>2.2)spin++;if(Math.abs(c.sp-l.sp)*40>14)hard++;const q=nearRoad(c.x,c.z),o=pose(q.e,q.d),[a,b]=fwd(c.h);if(q.q>HW)off++;if(Math.min(q.d,q.e.L-q.d)>14&&((c.x-o.x)*-o.tz+(c.z-o.z)*o.tx)*(o.tx*a+o.tz*b>0?1:-1)<.4)opp++}last.set(c,{x:c.x,z:c.z,h:c.h,sp:c.sp})}if(i%10==0)for(let p=0;p<A.length;p++)for(let q=p+1;q<A.length;q++)if(Math.hypot(A[p].x-A[q].x,A[p].z-A[q].z)<2.1)over++}return{n,spin,hard,over,off,opp}}''',lambda r:r['spin']<r['n']*.01 and r['hard']<r['n']*.02 and r['over']<60 and r['off']<r['n']*.01 and r['opp']<r['n']*.04),
 '교통: 세워 둔 차를 비켜 가기':('''()=>{P.heat=0;const e=NET.ed.find(e=>e.a=='hoehe_c'&&e.b=='hoehe_e'),o=pose(e,42,1,3.1),c=mkCar('sedan',o.x,o.z,o.h);P.x=o.x;P.z=o.z;enter(c);const t=mkCar('mini',0,0,0),p=pose(e,22,1,3.1);Object.assign(t,{x:p.x,z:p.z,h:p.h,sp:6,ai:{e,dir:1,dist:22,w:0,of:3.1}});let ok=0;for(let i=0;i<2000&&!ok;i++){P.hp=100;step1(1/40);if((t.x-c.x)*o.tx+(t.z-c.z)*o.tz>8)ok=1}const m=Math.hypot(c.x-o.x,c.z-o.z);leave(true);return[ok,+m.toFixed(2)]}''',lambda r:r[0]==1 and r[1]<1.5)}
LAKE={'두 호수 한 바퀴':('''()=>{const out=[];regionStep(true);for(const [s,ks] of [['T',['unter_w','west_pier']],['B',['harder_base','ost_pier']]]){const c=mkCar('sedan',0,0,0);let path=[];const E=[];let k=ks[0];const n=Object.keys(NODES).filter(q=>new RegExp('^'+s+'\\\\d').test(q)).length;for(let i=0;i<n;i++){const l=NET.adj[k].find(l=>l.to==s+i);E.push(l);k=s+i}E.push(NET.adj[k].find(l=>l.to==ks[1]));for(const l of E)for(let d=0;d<l.e.L;d+=7){const o=pose(l.e,d,l.dir,2.5);path.push([o.x,o.z,o.h,l.e.L])}Object.assign(c,{x:path[0][0],z:path[0][1],h:path[0][2]});c.y=groundY(c.x,c.z);let i=2,t=0,off=0,mx=0,jump=0,wet=0,hit=0;P.x=c.x;P.z=c.z;while(i<path.length-1&&t<400){while(i<path.length-1&&Math.hypot(path[i][0]-c.x,path[i][1]-c.z)<13)i++;const y0=c.y,h0=c.hp;steerTo(c,path[i][0],path[i][1],1/40,.75);if(c.hp<h0)hit++;const q=nearRoad(c.x,c.z).q;mx=Math.max(mx,q);if(q>7)off++;jump=Math.max(jump,Math.abs(c.y-y0));if(lakeD(c.x,c.z).d<0)wet++;if(!out.st&&c.stk>1.3){(out.sp=out.sp||[]).push(Math.round(c.x)+','+Math.round(c.z))}t+=1/40}out.push([s,'길이',path.length*7,'초',Math.round(t),'끝',i>=path.length-1,'이탈',off,'최대거리',+mx.toFixed(1),'한걸음 높이',+jump.toFixed(2),'물',wet,'충돌',hit].join(' '));rmCar(c)}return out}''',lambda r:len(r)==2 and all('끝 true' in v and '이탈 0 ' in v and '물 0 ' in v for v in r)),
 '호숫길이 막히거나 물에 잠기지 않음':('''()=>{let b=0,w=0;for(const e of NET.ed)for(let d=0;d<e.L;d+=3)for(const f of[-4.5,0,4.5]){const o=pose(e,d,1,f);if(colsAt(o.x,o.z).some(c=>inO(c,o.x,o.z,.3)))b++;if(e.alp==2&&lakeD(o.x,o.z).d<3)w++}return[b,w]}''',lambda r:r==[0,0])}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':760},has_touch=True)).new_page();errs=[];missing=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:200]));pg.on('console',lambda m:errs.append(m.text[:300]) if m.type=='error' and 'Failed to load resource' not in m.text else None)
    async def serve(route):
        u=route.request.url
        if u.startswith('http://localhost:8123/'):
            f=os.path.join(ROOT,u.split(':8123/')[1].split('#')[0].split('?')[0] or 'index.html')
            if os.path.isfile(f):await route.fulfill(path=f)
            else:missing.append(u);await route.fulfill(status=404,body='')
        elif THREE and 'three@0.149.0/' in u:await route.fulfill(path=os.path.join(THREE,u.split('three@0.149.0/')[1]),content_type='text/javascript',headers={'access-control-allow-origin':'*'})
        elif THREE:await route.abort()
        else:await route.continue_()
    await pg.route('**/*',serve);E=pg.evaluate
    await pg.goto('http://localhost:8123/index.html#test')
    try:await pg.wait_for_function('window.assetLog',timeout=90000)
    except Exception:check('게임 시작',False,errs);sys.exit(1)
    check('게임 시작',True);log=await E('[assetLog,texOK]');check('에셋과 사진 재질',log[1] and all(k in log[0] for k in('sky','sedan','sport','mini','taxi','cop')) and '실패' not in log[0],log)
    await pg.wait_for_timeout(1500);await pg.screenshot(path=SHOTS+'/title.png');await pg.click('#start',timeout=60000);await pg.wait_for_timeout(3000);await pg.screenshot(path=SHOTS+'/start.png')
    g0=await E('G.R_.info.memory.geometries')
    r=await E(JS['map']);check('건물이 도로를 막지 않음',not r['bad'],r['bad'][:3])
    r=await E(JS['traffic']);check('교통 흐름',r['stopped']<r['n']*.5 and r['off']<r['n']*.1,{k:r[k] for k in('n','stopped','off')})
    r=await E(JS['melee']);check('격투',min(r)<=0,r)
    r=await E(JS['guns']);check('총 세 종류',all(v[0]<200 for v in r.values()),r)
    r=await E(JS['mis']);check('이야기 9개 완주',r['mi']==9 and r['log']==list(range(9)),r)
    r=await E(JS['chase']);check('수배 5단계 추격',not r['nan'] and r['mx']>=3 and r['cars']<60,r);print('      한 걸음 계산',round(r['ms'],3),'ms (이 컴퓨터 기준)')
    r=await E(JS['climb']);check('산길 등반',r['n']<6000 and r['off']<20,{k:r[k] for k in('n','off')})
    await E("()=>{const c=G.P.car;if(c){c.vx=c.vz=0;G.step1(1/40);G.use()}[G.P.x,G.P.z]=G.PEAK;G.P.y=115;G.P.heat=0;G.use()}")
    r=await E("()=>{const on=G.P.gl;let n=0;while(G.P.gl&&n++<4000)G.step1(1/40);return[on,n/40,G.P.y]}");check('패러글라이딩 활공과 착륙',r[0]==1 and r[1]<100,r)
    for k,(js,ok) in [*CARS.items(),*LAKE.items()]:
        r=await E(js);check(k,ok(r),r)
    for k,(js,ok) in BUGS.items():
        r=await E(js);check('재발 방지: '+k,ok(r),r)
    await E("G.phone(true)");await pg.wait_for_timeout(300);await E("G.phone(false)");await pg.click('#map');await pg.wait_for_timeout(700);await pg.screenshot(path=SHOTS+'/map.png');await pg.click('#map')
    await E("()=>{G.P.heat=0;G.P.x=-24;G.P.z=17;G.P.y=.08;G.day=.3}");await pg.wait_for_timeout(2500);await pg.screenshot(path=SHOTS+'/end.png')
    g1=await E('G.R_.info.memory.geometries');check('메모리가 계속 늘지 않음',g1-g0<150,[g0,g1])
    check('빠진 파일 없음',not missing,missing);check('실행 오류 없음',not errs,errs[:4]);await b.close()
asyncio.run(main());print('\n실패 %d'%len(fails));sys.exit(1 if fails else 0)
