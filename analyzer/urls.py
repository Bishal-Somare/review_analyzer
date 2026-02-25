from django.urls import path
from .views import AnalyzeReviewView

urlpatterns = [
    path("analyze/", AnalyzeReviewView.as_view(), name="analyze-review"),
]
