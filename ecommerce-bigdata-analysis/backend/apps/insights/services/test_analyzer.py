import json, os, importlib, traceback
mod = importlib.import_module('apps.import.models')
Dataset = mod.Dataset
from apps.insights.services.domain_ecommerce import EcommerceDomainAnalyzer

for ds_id in [5, 6]:
    try:
        ds = Dataset.objects.get(id=ds_id)
        if not ds.file_path:
            print(f'Dataset {ds_id}: no file path')
            continue
        if not os.path.exists(ds.file_path):
            print(f'Dataset {ds_id}: file not found at {ds.file_path}')
            continue
        analyzer = EcommerceDomainAnalyzer(ds)
        result = analyzer.analyze_all()
        s = result['dimensions']['sales_overview']['overview']
        b = result['dimensions']['user_behavior']
        print(f'--- Dataset {ds_id}: {ds.name} ---')
        print(f'  total_gmv={s["total_gmv"]}, orders={s["total_orders"]}, aov={s["avg_order_value"]}')
        print(f'  top_products={len(s.get("top_products",[]))} items')
        print(f'  total_users={b["total_users"]}')
        print(f'  category_revenue_categories={result["dimensions"]["sales_overview"]["category_revenue"]["data"]["categories"]}')
    except Exception as e:
        print(f'Dataset {ds_id}: ERROR={e}')
        traceback.print_exc()
