from django.urls import path
from . import views

urlpatterns = [
    path('recommend/rules/', views.association_rules, name='recommend-rules'),
    path('recommend/hot-predict/', views.hot_prediction, name='recommend-hot-predict'),
]
