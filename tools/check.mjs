// 배포 전 정적 검수. 사용법: node tools/check.mjs  (버전 표시까지 새로 쓰려면 --stamp)
import fs from 'fs';import os from 'os';import path from 'path';import {createHash} from 'crypto';import {execFileSync} from 'child_process';
process.chdir(path.join(path.dirname(new URL(import.meta.url).pathname),'..'));
const ORDER=['core','graphics','map','vehicles','characters','combat','player','traffic','missions','sound','input','ui','main'];
const bad=[],ok=[],read=f=>fs.existsSync(f)?fs.readFileSync(f,'utf8'):'',t=(name,pass,why='')=>(pass?ok:bad).push(name+(pass||!why?'':': '+why));
const ver=f=>createHash('sha256').update(read(f)).digest('hex').slice(0,8);
if(process.argv.includes('--stamp'))fs.writeFileSync('index.html',read('index.html').replace(/src="((?:js|assets)\/[\w-]+\.js)(?:\?v=\w+)?"/g,(m,f)=>`src="${f}?v=${ver(f)}"`));
const html=read('index.html'),tags=[...html.matchAll(/<script src="((?:js|assets)\/[\w-]+\.js)(?:\?v=(\w+))?"/g)];

// 1. 코드
const syntax=f=>{try{execFileSync(process.execPath,['--check',f],{stdio:'pipe'});return ''}catch(e){return String(e.stderr).split('\n').map(l=>l.trim()).filter(l=>/Error/.test(l)||/\.js:\d+$/.test(l)).join(' ')}};
for(const n of ORDER)if(fs.existsSync(`js/${n}.js`)){const e=syntax(`js/${n}.js`);t(`문법 js/${n}.js`,!e,e)}
t('js 폴더와 목록 일치',JSON.stringify(fs.readdirSync('js').sort())==JSON.stringify(ORDER.map(n=>n+'.js').sort()));
t('불러오는 순서',tags.map(m=>m[1]).join()==['assets/people.js',...ORDER.map(n=>`js/${n}.js`)].join());
const all=path.join(os.tmpdir(),`iq-all-${process.pid}.js`);fs.writeFileSync(all,ORDER.map(n=>read(`js/${n}.js`)).join('\n'));const e=syntax(all);fs.unlinkSync(all);t('파일끼리 이름 겹침 없음',!e,e);
t('버전 표시 최신',tags.every(m=>m[2]==ver(m[1])),'node tools/check.mjs --stamp 를 실행하세요');

// 2. 에셋
const code=ORDER.map(n=>read(`js/${n}.js`)).join('\n'),lays=((code.match(/LAYS=\[([^\]]+)\]/)||[])[1]||'').match(/\w+/g)?.map(k=>`assets/tex_${k}.jpg`),used=[...new Set([...code.matchAll(/'(assets\/[\w.-]+\.(?:hdr|glb|jpg|png))'/g)].map(m=>m[1]).concat(lays||[],'assets/people.js'))];
const miss=used.filter(f=>!fs.existsSync(f));t(`에셋 ${used.length}개 있음`,!miss.length,miss.join());
const doc=read('assets/README.md'),un=fs.readdirSync('assets').filter(f=>f!='README.md'&&!doc.includes('`'+f+'`'));t('모든 에셋의 출처 기록',!un.length,un.join());

// 3. 지우면 안 되는 출처 표기 (CC BY 4.0)
for(const [f,s] of[['index.html',html],['assets/README.md',doc]])t(`스포츠카 출처 표기 ${f}`,['Car Concept','Eric Chadwick','Darmstadt Graphics Group','CC BY 4.0'].every(k=>s.includes(k)));

// 4. 휴대폰 예산
const kb=d=>fs.readdirSync(d).reduce((s,f)=>s+fs.statSync(d+'/'+f).size,0)/1024;
t('코드 용량 400KB 이하',kb('js')<400,Math.round(kb('js'))+'KB');t('에셋 용량 6MB 이하',kb('assets')<6144,Math.round(kb('assets'))+'KB');
for(const f of fs.readdirSync('assets').filter(f=>f.endsWith('.glb'))){const b=fs.readFileSync('assets/'+f),j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12))),n=j.meshes.flatMap(m=>m.primitives).reduce((s,p)=>s+j.accessors[p.indices].count/3,0);t(`${f} ${n}면 (한도 10000)`,n<=10000)}
t('빛 번짐은 높음에서만',/setBloom\(qual==1\)/.test(code)&&/pr=min\(devicePixelRatio\|\|1,1\.25\)/.test(code));

for(const x of ok)console.log('통과  '+x);for(const x of bad)console.log('실패  '+x);console.log(`\n통과 ${ok.length}, 실패 ${bad.length}`);process.exit(bad.length?1:0);
