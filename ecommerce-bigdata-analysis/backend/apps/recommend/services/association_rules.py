"""
商品关联规则挖掘模块（FP-Growth 算法）
========================================
基于 Spark MLlib 风格的并行化 FP-Growth 算法实现，
用于挖掘电商交易数据中的商品关联关系，支撑交叉销售推荐。
"""

import logging
import pandas as pd
import numpy as np
from collections import defaultdict
from itertools import combinations

logger = logging.getLogger(__name__)


class FPTreeNode:
    """FP 树节点"""
    def __init__(self, item, count=1, parent=None):
        self.item = item
        self.count = count
        self.parent = parent
        self.children = {}
        self.node_link = None

    def increment(self, count=1):
        self.count += count


class FPTree:
    """FP 树"""

    def __init__(self, transactions, min_support):
        self.min_support = min_support
        self.header_table = defaultdict(list)
        self.root = FPTreeNode(None, 0, None)
        self._build(transactions)

    def _build(self, transactions):
        """构建 FP 树"""
        # 第一次扫描：统计项频率
        item_count = defaultdict(int)
        for trans in transactions:
            for item in trans:
                item_count[item] += 1

        # 过滤不满足最小支持度的项
        self.frequent_items = {item for item, cnt in item_count.items()
                               if cnt >= self.min_support}
        if not self.frequent_items:
            return

        # 按频率降序排序
        sorted_items = sorted(self.frequent_items,
                              key=lambda x: (item_count[x], x), reverse=True)
        self.item_rank = {item: i for i, item in enumerate(sorted_items)}

        # 第二次扫描：构建 FP 树
        for trans in transactions:
            filtered = [item for item in trans if item in self.frequent_items]
            if not filtered:
                continue
            filtered.sort(key=lambda x: self.item_rank[x])
            current = self.root
            for item in filtered:
                if item not in current.children:
                    new_node = FPTreeNode(item, 1, current)
                    current.children[item] = new_node
                    self.header_table[item].append(new_node)
                else:
                    current.children[item].increment(1)
                current = current.children[item]


def mine_fp_tree(header_table, min_support, prefix, frequent_itemsets):
    """
    递归挖掘 FP 树，提取频繁项集
    """
    sorted_items = sorted(header_table.items(),
                          key=lambda x: sum(n.count for n in x[1]))
    for item, node_list in sorted_items:
        support = sum(n.count for n in node_list)
        new_prefix = prefix + [item]
        frequent_itemsets.append((frozenset(new_prefix), support))
        # 构建条件模式基
        conditional_patterns = []
        for node in node_list:
            path = []
            current = node.parent
            while current and current.item is not None:
                path.append(current.item)
                current = current.parent
            if path:
                path.reverse()
                conditional_patterns.extend([path] * node.count)

        if not conditional_patterns:
            continue

        # 构建条件 FP 树
        cond_item_count = defaultdict(int)
        for pattern in conditional_patterns:
            for p in pattern:
                cond_item_count[p] += 1
        cond_frequent = {item for item, cnt in cond_item_count.items()
                         if cnt >= min_support}
        if not cond_frequent:
            continue

        # 递归
        cond_header = defaultdict(list)
        cond_root = FPTreeNode(None, 0, None)
        for pattern in conditional_patterns:
            filtered = [p for p in pattern if p in cond_frequent]
            if len(filtered) < 2:
                continue
            filtered.sort(key=lambda x: cond_item_count[x], reverse=True)
            current = cond_root
            for p in filtered:
                if p not in current.children:
                    new_node = FPTreeNode(p, 1, current)
                    current.children[p] = new_node
                    cond_header[p].append(new_node)
                else:
                    current.children[p].increment(1)
                current = current.children[p]

        if cond_header:
            mine_fp_tree(cond_header, min_support, new_prefix,
                         frequent_itemsets)


class AssociationRuleMiner:
    """关联规则挖掘器"""

    def __init__(self, min_support=0.02, min_confidence=0.4, min_lift=1.2):
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.min_lift = min_lift

    def mine_rules(self, transactions, total_transactions=None):
        """
        挖掘关联规则

        Args:
            transactions: list of frozenset，每个元素是一个购物篮（商品集合）
            total_transactions: 总交易数，用于计算支持度

        Returns:
            list[dict]: 关联规则列表
        """
        if not transactions:
            return []

        total = total_transactions or len(transactions)
        abs_min_support = max(1, int(total * self.min_support))

        # 构建 FP 树并挖掘频繁项集
        fp_tree = FPTree(transactions, abs_min_support)
        if not fp_tree.frequent_items:
            logger.warning('未发现满足最小支持度的频繁项')
            return []

        frequent_itemsets = []
        mine_fp_tree(fp_tree.header_table, abs_min_support, [],
                     frequent_itemsets)

        # 生成关联规则
        rules = []
        for itemset, support in frequent_itemsets:
            if len(itemset) < 2:
                continue
            support_ratio = support / total

            # 枚举所有可能的规则
            for i in range(1, len(itemset)):
                for antecedent in combinations(itemset, i):
                    antecedent = frozenset(antecedent)
                    consequent = itemset - antecedent
                    if not consequent:
                        continue

                    # 计算前项支持度
                    ant_support = sum(
                        s for iset, s in frequent_itemsets
                        if iset == antecedent
                    )
                    if ant_support == 0:
                        continue

                    confidence = support / ant_support
                    if confidence < self.min_confidence:
                        continue

                    # 计算提升度
                    cons_support = sum(
                        s for iset, s in frequent_itemsets
                        if iset == consequent
                    )
                    lift = confidence / (cons_support / total) if cons_support > 0 else 0
                    if lift < self.min_lift:
                        continue

                    rules.append({
                        'antecedent': [str(a) for a in antecedent],
                        'consequent': [str(c) for c in consequent],
                        'support': round(support_ratio, 4),
                        'confidence': round(confidence, 4),
                        'lift': round(lift, 4),
                        'antecedent_count': int(ant_support),
                    })

        # 按提升度降序排序
        rules.sort(key=lambda x: x['lift'], reverse=True)
        return rules

    def analyze_dataset(self, dataset_id):
        """
        分析指定数据集，挖掘商品关联规则

        从 Dataset 模型读取文件，提取商品列并进行关联分析。
        支持阈值自动降级：如果高阈值挖不出规则，自动降低重试。
        """
        import importlib
        mod = importlib.import_module('apps.import.models')
        Dataset = mod.Dataset
        _smart_read_csv = self._get_smart_reader()

        try:
            dataset = Dataset.objects.get(id=dataset_id)
        except Dataset.DoesNotExist:
            return {'error': f'数据集(ID={dataset_id})不存在'}

        if not dataset.file_path:
            return {'error': '数据集文件路径为空'}

        # 读取数据（_smart_read_csv 返回 (df, enc, sep) 三元组）
        try:
            result = _smart_read_csv(dataset.file_path)
            if result is None or result[0] is None or len(result[0]) == 0:
                return {'error': '数据为空或无法解析'}
            df = result[0]
        except Exception as e:
            return {'error': f'读取数据失败: {e}'}

        # 构建交易 baskets
        transactions, basket_key = self._build_baskets(df)

        if len(transactions) < 5:
            return {
                'dataset_id': dataset_id,
                'dataset_name': dataset.name,
                'total_baskets': len(transactions),
                'rules': [],
                'message': f'交易数量不足（仅{len(transactions)}个购物篮），无法挖掘有效规则。当前数据集可能不适合购物篮分析，建议使用含用户ID/订单号等分组字段的数据。',
            }

        # 多级阈值策略：先按用户阈值尝试，失败则自动降级
        threshold_levels = [
            {'min_support': self.min_support, 'min_confidence': self.min_confidence, 'min_lift': self.min_lift},
            {'min_support': max(0.005, self.min_support / 2), 'min_confidence': max(0.1, self.min_confidence * 0.6), 'min_lift': max(1.0, self.min_lift * 0.8)},
            {'min_support': 0.003, 'min_confidence': 0.08, 'min_lift': 1.0},
        ]

        rules = []
        actual_level_idx = 0
        for idx, level in enumerate(threshold_levels):
            test_miner = AssociationRuleMiner(
                min_support=level['min_support'],
                min_confidence=level['min_confidence'],
                min_lift=level['min_lift'],
            )
            rules = test_miner.mine_rules(transactions)
            if len(rules) > 0:
                actual_level_idx = idx
                break

        if not rules:
            return {
                'dataset_id': dataset_id,
                'dataset_name': dataset.name,
                'total_baskets': len(transactions),
                'basket_key': basket_key,
                'rules': [],
                'threshold_used': {'min_support': self.min_support, 'min_confidence': self.min_confidence, 'min_lift': self.min_lift},
                'message': f'未挖掘到满足阈值的关联规则。共 {len(transactions)} 个购物篮，分篮策略：{basket_key}。建议降低支持度/置信度阈值重试。',
            }

        # 构建商品共现网络（用于可视化）
        co_occurrence = defaultdict(lambda: defaultdict(int))
        for rule in rules:
            for a in rule['antecedent']:
                for c in rule['consequent']:
                    co_occurrence[a][c] += 1

        network_nodes = list(set(
            [a for r in rules for a in r['antecedent']] +
            [c for r in rules for c in r['consequent']]
        ))
        network_links = []
        seen_pairs = set()
        for rule in rules:
            key = (tuple(rule['antecedent']), tuple(rule['consequent']))
            if key not in seen_pairs:
                seen_pairs.add(key)
                network_links.append({
                    'source': rule['antecedent'][0],
                    'target': rule['consequent'][0],
                    'value': int(rule['lift'] * 100),
                    'lift': rule['lift'],
                })

        return {
            'dataset_id': dataset_id,
            'dataset_name': dataset.name,
            'total_baskets': len(transactions),
            'total_rules': len(rules),
            'basket_key': basket_key,
            'rules': rules[:50],  # 返回前 50 条规则
            'network': {
                'nodes': [{'id': n, 'name': n} for n in network_nodes[:30]],
                'links': network_links[:30],
            },
            'threshold_used': {
                'min_support': threshold_levels[actual_level_idx]['min_support'],
                'min_confidence': threshold_levels[actual_level_idx]['min_confidence'],
                'min_lift': threshold_levels[actual_level_idx]['min_lift'],
                'auto_adjusted': actual_level_idx > 0,
            },
            'summary': self._generate_summary(rules, basket_key),
        }

    def _build_baskets(self, df):
        """
        从 DataFrame 构建购物篮数据集

        尝试多种分篮策略，自动选择最优方案
        """
        baskets = []
        basket_key = ''
        cols_lower = {c.lower(): c for c in df.columns}

        # 策略 1：按店铺分组（如果有店铺列）
        shop_match = None
        for key in ['店名', 'shop', 'store', '店铺', 'brand', '品牌']:
            if key in cols_lower:
                shop_match = cols_lower[key]
                break

        # 策略 2：按商品名称/类别聚合
        product_match = None
        for key in ['title', 'name', 'product', '商品名称', '商品标题',
                     'productcategory', 'category', '品类']:
            if key in cols_lower:
                product_match = cols_lower[key]
                break

        cat_match = None
        for key in ['category', 'productcategory', '品类', '商品类别']:
            if key in cols_lower:
                cat_match = cols_lower[key]
                break

        # 策略 3：尝试匹配用户/订单ID（真正的购物篮分组字段）
        user_match = None
        for key in ['user_id', 'userid', 'uid', 'user', '用户id', '买家id',
                     'customer_id', 'member_id', 'session_id']:
            if key in cols_lower:
                user_match = cols_lower[key]
                break

        order_match = None
        for key in ['order_id', 'orderid', 'oid', 'order', '订单号', '订单id',
                    'transaction_id', 'bill_no', 'receipt_no']:
            if key in cols_lower:
                order_match = cols_lower[key]
                break

        # ===== 选择最优策略 =====
        best_strategy = None
        best_count = 0

        # 策略 A：按用户/订单ID 分组（最准确的购物篮）
        group_col = user_match or order_match
        if group_col and product_match:
            grouped = df.groupby(group_col)[product_match].apply(
                lambda x: frozenset(x.dropna().unique())
            )
            candidate = grouped.tolist()
            candidate = [b for b in candidate if len(b) >= 2]
            if len(candidate) > best_count:
                best_strategy = (candidate, f'按「{group_col}」分篮，以「{product_match}」为项')
                best_count = len(candidate)

        # 策略 B：按店铺分组，商品名为项
        if shop_match and product_match:
            grouped = df.groupby(shop_match)[product_match].apply(
                lambda x: frozenset(x.dropna().unique())
            )
            candidate = grouped.tolist()
            candidate = [b for b in candidate if len(b) >= 2]
            if len(candidate) > best_count:
                best_strategy = (candidate, f'按「{shop_match}」分篮，以「{product_match}」为项')
                best_count = len(candidate)

        # 策略 C：按品类分组
        if cat_match and product_match:
            grouped = df.groupby(cat_match)[product_match].apply(
                lambda x: frozenset(x.dropna().unique())
            )
            candidate = grouped.tolist()
            candidate = [b for b in candidate if len(b) >= 2]
            if len(candidate) > best_count:
                best_strategy = (candidate, f'按「{cat_match}」分篮，以「{product_match}」为项')
                best_count = len(candidate)

        # 策略 D：按商品名称做滑窗分组（模拟购物篮）
        if product_match:
            products = df[product_match].dropna().unique().tolist()
            window = max(5, min(30, len(products) // 15 + 1))
            candidate = []
            for i in range(0, len(products), window):
                basket = frozenset(products[i:i + window])
                if len(basket) >= 2:
                    candidate.append(basket)
            if len(candidate) > best_count:
                best_strategy = (candidate, f'以「{product_match}」为项，滑窗分组(window={window})')
                best_count = len(candidate)

        # 策略 E：使用品类作为项
        if cat_match:
            categories = df[cat_match].dropna().unique().tolist()
            window = max(5, min(20, len(categories) // 10 + 1))
            candidate = []
            for i in range(0, len(categories), window):
                basket = frozenset(categories[i:i + window])
                if len(basket) >= 2:
                    candidate.append(basket)
            if len(candidate) > best_count:
                best_strategy = (candidate, f'以「{cat_match}」为项，滑窗分组')

        # 策略 F：兜底——使用所有非数值列为项
        if not best_strategy:
            text_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()
            if text_cols:
                for col in text_cols[:3]:
                    items = df[col].dropna().unique().tolist()
                    window = max(5, min(20, len(items) // 10 + 1))
                    for i in range(0, len(items), window):
                        basket = frozenset(items[i:i + window])
                        if len(basket) >= 2:
                            baskets.append(basket)
                if baskets:
                    best_strategy = (baskets, f'以「{",".join(text_cols[:3])}」为项，滑窗分组')

        if best_strategy:
            return best_strategy
        return [], '无法构建购物篮（数据集列结构不匹配）'

    def _get_smart_reader(self):
        """获取 import 视图中的智能 CSV 读取函数"""
        import importlib
        views = importlib.import_module('apps.import.views')
        return views._smart_read_csv

    def _generate_summary(self, rules, basket_key):
        """生成可读的分析摘要"""
        if not rules:
            return '未挖掘到满足阈值的关联规则，建议降低最小支持度或置信度阈值。'
        top = rules[0]
        summary = []
        summary.append(f'分篮策略：{basket_key}')
        summary.append(f'共挖掘 {len(rules)} 条有效关联规则')
        summary.append(f'最强规则：「{" + ".join(top["antecedent"])}」→「{" + ".join(top["consequent"])}」'
                       f'（支持度={top["support"]:.2%}，置信度={top["confidence"]:.1%}，提升度={top["lift"]:.2f}）')
        high_lift = [r for r in rules if r['lift'] > 3]
        if high_lift:
            summary.append(f'高价值规则（提升度>3）{len(high_lift)} 条，建议优先应用于交叉销售推荐')
        return '；'.join(summary)
