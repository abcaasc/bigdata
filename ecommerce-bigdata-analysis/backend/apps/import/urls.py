from django.urls import path
from . import views

urlpatterns = [
    # 文件导入
    path('import/upload/', views.upload_file, name='import-upload'),
    path('import/preview/', views.preview_data, name='import-preview'),
    path('import/detect-fields/', views.detect_fields, name='import-detect-fields'),
    path('import/classify-domain/', views.classify_domain, name='import-classify-domain'),
    path('import/confirm/', views.confirm_import, name='import-confirm'),
    path('import/task/<int:task_id>/status/', views.task_status, name='import-task-status'),
    path('import/task/<int:task_id>/report/', views.task_report, name='import-task-report'),

    # 大数据模式（HDFS + PySpark）
    path('import/bigdata/upload/', views.bigdata_upload, name='bigdata-upload'),
    path('import/bigdata/start/', views.bigdata_start_pipeline, name='bigdata-start-pipeline'),
    path('import/bigdata/task/<int:task_id>/status/', views.bigdata_task_status, name='bigdata-task-status'),

    # ML 深度数据分析
    path('ml/analyze/', views.ml_analyze, name='ml-analyze'),

    # 数据集交叉关联分析
    path('datasets/cross-analyze/', views.cross_analyze, name='dataset-cross-analyze'),

    # 数据集管理
    path('datasets/', views.dataset_list, name='dataset-list'),
    path('datasets/<int:dataset_id>/', views.dataset_detail, name='dataset-detail'),
    path('datasets/<int:dataset_id>/sample/', views.dataset_sample, name='dataset-sample'),
]
