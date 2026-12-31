// node film.js WORK_DIR OUT_DIR frames|stills:LIST [worker/of] [wide|tall] : renders film frames as PNG
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const [,,w,o,what,part='0/1',shape='wide']=process.argv,work=path.resolve(w),out=path.resolve(o),[k,n]=part.split('/').map(Number),TOTAL=1356;
fs.mkdirSync(out,{recursive:true});
const list=what.startsWith('stills:')?what.slice(7).split(',').map(x=>Math.round(+x*24)):Array.from({length:TOTAL},(_,i)=>i).filter(i=>i%n===k&&!fs.existsSync(path.join(out,`f${String(i).padStart(4,'0')}.png`)));
const types={'.html':'text/html','.js':'text/javascript','.json':'application/json','.woff2':'font/woff2','.jpg':'image/jpeg'};
const srv=http.createServer((q,s)=>{const u=decodeURIComponent(new URL(q.url,'http://x').pathname);const f=u.startsWith('/three/')?path.join(work,'node_modules',u):u.startsWith('/work/')?path.join(work,u.slice(6)):path.join(__dirname,u);
 fs.readFile(f,(e,d)=>{s.writeHead(e?404:200,{'content-type':types[path.extname(f)]||'application/octet-stream'});s.end(d)})}).listen(0,'127.0.0.1',async()=>{
 const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),pg=await b.newPage({viewport:shape==='tall'?{width:1080,height:1920}:{width:1920,height:1080}});
 pg.on('console',m=>{if(!/GL Driver/.test(m.text()))console.log(m.text())});pg.on('pageerror',e=>console.log('ERR',e.message));
 await pg.goto(`http://127.0.0.1:${srv.address().port}/film.html${shape==='tall'?'?v':''}`);await pg.waitForFunction('window.ready',null,{timeout:120000});
 const bad=await pg.evaluate('captionGaps()');if(bad){console.log('CAPTIONS MISSING:',bad);process.exit(1)}
 for(const i of list){const t0=Date.now(),d=await pg.evaluate(t=>{seek(t);return document.getElementById('c').toDataURL('image/png')},i/24);
  const p=path.join(out,`f${String(i).padStart(4,'0')}.png`);fs.writeFileSync(p+'.tmp',Buffer.from(d.split(',')[1],'base64'));fs.renameSync(p+'.tmp',p);if(what!=='frames')console.log((i/24).toFixed(2),Date.now()-t0+'ms')}
 await b.close();srv.close()});
