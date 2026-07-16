from django.urls import path
from . import views

urlpatterns = [
    path('export/report/<int:dataset_id>/', views.export_report, name='export-report'),
    path('export/data/<int:dataset_id>/', views.export_data, name='export-data'),
]
