from django.urls import path
from .views import calculate_routes

urlpatterns = [
    path("routes/", calculate_routes, name="calculate-routes"),
]