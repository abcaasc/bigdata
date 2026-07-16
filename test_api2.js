const http = require('http');
function get(url, cb) {
  http.get(url, r => { let d=''; r.on('data',c=>d+=c); r.on('end',()=>cb(r.statusCode,d)); }).on('error',e=>cb(0,e.message));
}
get('http://localhost:3000/', (s,d) => console.log('FE:', s, d.includes('id="app"')));
setTimeout(() => {
  get('http://localhost:3000/api/domain/analyze/7/', (s,d) => {
    console.log('API:', s);
    if (s===200) {
      try { const j=JSON.parse(d); console.log('Dims:',!!j.dimensions, 'AI:',!!j.ai_analysis, 'Heat:',!!j.heatmap); }
      catch(e) { console.log('FAIL:', d.substring(0,200)); }
    } else { console.log('Fail:', d.substring(0,100)); }
  });
}, 500);
