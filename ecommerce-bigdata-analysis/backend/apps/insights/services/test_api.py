import json, urllib.request

for ds_id in [5, 6]:
    url = f'http://localhost:8000/api/domain/analyze/{ds_id}/'
    resp = urllib.request.urlopen(url)
    data = json.loads(resp.read().decode())
    s = data['dimensions']['sales_overview']['overview']
    b = data['dimensions']['user_behavior']
    cat_rev = data['dimensions']['sales_overview']['category_revenue']['data']['categories']
    print(f'Dataset {ds_id}:')
    print(f'  gmv={s["total_gmv"]}, orders={s["total_orders"]}, aov={s["avg_order_value"]}')
    print(f'  top_products={len(s.get("top_products",[]))} items')
    print(f'  total_users={b["total_users"]}')
    print(f'  categories={cat_rev}')
    print()
