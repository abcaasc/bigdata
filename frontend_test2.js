const http = require('http');

async function get(path) {
  return new Promise((resolve) => {
    http.get('http://localhost:3000' + path, (res) => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => resolve({ status: res.statusCode, data, headers: res.headers }));
    }).on('error', e => resolve({ status: 0, data: e.message }));
  });
}

async function main() {
  // 1. 验证DynamicDashboard.vue转换
  console.log('=== DynamicDashboard 编译检查 ===');
  const db = await get('/src/views/dynamic/DynamicDashboard.vue');
  console.log('状态:', db.status);

  // 检查是否包含Vue模板编译错误
  const lower = db.data.toLowerCase();
  if (lower.includes('error')) {
    console.log('发现ERROR关键词!');
    const lines = db.data.split('\n');
    lines.forEach((l, i) => {
      if (l.toLowerCase().includes('error') || l.toLowerCase().includes('warn')) {
        console.log(`  L${i}: ${l.substring(0, 200)}`);
      }
    });
  } else {
    console.log('无error关键词');
  }
  console.log('长度:', db.data.length);

  // 2. 检查所有关键组件
  console.log('\n=== 关键组件加载检查 ===');
  const files = [
    '/src/App.vue',
    '/src/views/ReportCenter.vue',
    '/src/views/DomainAnalysis.vue',
    '/src/views/UserManagement.vue',
    '/src/views/CompareAnalysis.vue',
    '/src/views/InsightsReport.vue',
    '/src/components/ErrorBoundary.vue',
    '/src/composables/usePageData.js',
  ];
  for (const f of files) {
    const r = await get(f);
    const ok = r.status === 200;
    console.log(`${ok ? '✅' : '❌'} ${f}: ${r.status} (${r.data.length}字节)`);
    if (!ok) {
      console.log(`   内容: ${r.data.substring(0, 100)}`);
    }
  }

  // 3. 检查注入store是否正常
  console.log('\n=== Store + Pinia 检查 ===');
  const store = await get('/src/store/index.js');
  console.log('含createPinia:', store.data.includes('createPinia'));
  console.log('含defineStore:', store.data.includes('defineStore'));

  // 4. api/index.js
  const api = await get('/src/api/index.js');
  console.log('\n=== api/index.js ===');
  console.log('含pendingMap:', api.data.includes('pendingMap'));
  console.log('含getRequestKey:', api.data.includes('getRequestKey'));
  console.log('长度:', api.data.length);
}

main().catch(e => console.log('ERROR:', e.message));
