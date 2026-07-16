from django.urls import path
from . import views
from .services.analysis_api import domain_analyze

urlpatterns = [
    path('insights/generate/', views.generate_insights, name='insights-generate'),
    path('insights/<int:report_id>/result/', views.insights_result, name='insights-result'),
    path('insights/<int:report_id>/report/', views.insights_report, name='insights-report'),
    path('insights/<int:report_id>/report/export/', views.insights_report_export, name='insights-report-export'),
    path('insights/history/', views.insights_history, name='insights-history'),
    path('domain/analyze/<int:dataset_id>/', domain_analyze, name='domain-analyze'),
]
