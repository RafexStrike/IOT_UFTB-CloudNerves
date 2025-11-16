from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('', views.login, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('accept/<str:ride_id>/', views.accept_ride, name='accept_ride'),
    path('reject/<str:ride_id>/', views.reject_ride, name='reject_ride'),
    path('pickup/<str:ride_id>/', views.pickup, name='pickup'),
    path('complete/<str:ride_id>/', views.complete_ride, name='complete_ride'),
    path('history/', views.history, name='history'),
    path('dashboard/data/', views.dashboard_data, name='dashboard_data'),  #
    path('logout/', views.logout_view, name='logout'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('remove-puller/<str:puller_id>/', views.remove_puller, name='remove_puller'),
    path('update-ride/<str:ride_id>/<str:status>/', views.update_ride, name='update_ride'),

]
