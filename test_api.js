const http = require('http');
http.get('http://localhost:3000/api/insights/domain/analyze/7/', r => {
  let d = '';
  r.on('data', c => d += c);
  r.on('end', () => {
    try {
      const j = JSON.parse(d);
      console.log('Status:', r.statusCode);
      console.log('Has dimensions:', !!j.dimensions);
      console.log('Has ai:', !!j.ai_analysis);
      console.log('Has heatmap:', !!j.heatmap);
      const dims = j.dimensions || {};
      console.log('Dim count:', Object.keys(dims).length);
      console.log('Sales GMV trend:', !!dims.sales_overview);
      console.log('Behavior DAU:', !!dims.user_behavior);
      console.log('Hotness:', !!dims.product_hotness);
      console.log('Funnel:', !!dims.funnel);
      if (j.ai_analysis) console.log('AI summary:', (j.ai_analysis.executive_summary || '').substring(0, 80));
    } catch(e) {
      console.log('FAIL:', e.message);
      console.log('Raw:', d.substring(0, 300));
    }
  });
}).on('error', e => console.log('CONN:', e.message));
