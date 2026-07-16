const http = require('http');

async function get(path) {
  return new Promise((resolve) => {
    http.get('http://localhost:3000' + path, { headers: { 'Accept': 'text/html' } }, (res) => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => resolve({ status: res.statusCode, data }));
    }).on('error', e => resolve({ status: 0, data: e.message }));
  });
}

async function main() {
  // 1. 首页
  const home = await get('/');
  console.log('1. / 状态:', home.status);
  console.log('   含app:', home.data.includes('id="app"'));

  // 2. 测试页
  const test = await get('/test');
  console.log('2. /test 状态:', test.status);
  console.log('   含TestPage:', test.data.includes('TestPage'));
  console.log('   含app:', test.data.includes('id="app"'));

  // 3. 测试页 (with Accept header from browser)
  const opts = { hostname: 'localhost', port: 3000, path: '/test', method: 'GET', headers: { 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' } };
  await new Promise((resolve) => {
    const req = http.request(opts, (res) => {
      let d = '';
      res.on('data', c => d += c);
      res.on('end', () => {
        console.log('3. /test (browser) 状态:', res.statusCode);
        console.log('   含app:', d.includes('id="app"'));
        console.log('   长度:', d.length);
        resolve();
      });
    });
    req.end();
  });

  // 4. 通过Vite测试/views/testpage.vue是否变换成功
  await new Promise((resolve) => {
    http.get('http://localhost:3000/src/views/TestPage.vue', (res) => {
      let d = '';
      res.on('data', c => d += c);
      res.on('end', () => {
        console.log('4. TestPage.vue 状态:', res.statusCode);
        console.log('   含template:', d.includes('template'));
        console.log('   含el-result:', d.includes('el-result'));
        resolve();
      });
    });
  });
}

main().catch(e => console.log('ERROR:', e.message));
