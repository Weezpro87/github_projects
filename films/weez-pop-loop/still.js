// node still.js WORK_DIR [names] : renders button stills. WORK_DIR holds relief.bin and node_modules/three
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const work=path.resolve(process.argv[2]),want=(process.argv[3]||'rise,red,macro').split(','),ss=process.argv[4]||1;
const shots={
 rise:{rim:1,key:0,red:0,press:0,cam:[0,-4.9,7.2],look:[0,-.06,-.15],fov:23},
 red:{rim:.8,key:1,red:1,press:0,cam:[0,-4.9,7.2],look:[0,-.06,-.15],fov:23},
 macro:{rim:1,key:.8,red:1,press:0,cam:[-1.3,-3.5,2.7],look:[.02,-.02,0],fov:22}};
const types={'.html':'text/html','.js':'text/javascript','.bin':'application/octet-stream'};
const srv=http.createServer((q,s)=>{const u=new URL(q.url,'http://x').pathname;
 const f=u.startsWith('/three/')?path.join(work,'node_modules',u):u.startsWith('/work/')?path.join(work,u.slice(6)):path.join(__dirname,path.basename(u));
 fs.readFile(f,(e,d)=>{s.writeHead(e?404:200,{'content-type':types[path.extname(f)]||'text/plain'});s.end(d)})}).listen(0,'127.0.0.1',async()=>{
 const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const pg=await b.newPage({viewport:{width:1920,height:1080}});pg.on('console',m=>console.log(m.text()));pg.on('pageerror',e=>console.log('ERR',e.message));
 await pg.goto(`http://127.0.0.1:${srv.address().port}/button.html?ss=${ss}`);await pg.waitForFunction('window.ready',null,{timeout:90000});
 for(const n of want){const t=Date.now();const d=await pg.evaluate(s=>{draw(s);return document.querySelector('canvas').toDataURL('image/png')},shots[n]);
  fs.writeFileSync(path.join(work,n+'.raw.png'),Buffer.from(d.split(',')[1],'base64'));console.log(n,Date.now()-t,'ms')}
 await b.close();srv.close()});
