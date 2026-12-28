from django.urls import path

from . import views

app_name = 'crm'

urlpatterns = [
    # Autenticación y perfil
    path('login/', views.CRMLoginView.as_view(), name='login'),
    path('logout/', views.CRMLogoutView.as_view(), name='logout'),
    path('registro/', views.register_view, name='register'),
    path('perfil/', views.profile_view, name='profile'),

    # Dashboard y Estadísticas
    path('', views.dashboard_view, name='dashboard'),
    path('estadisticas/', views.statistics_view, name='statistics'),

    # CRUD Clientes
    path('clientes/', views.client_list_view, name='client_list'),
    path('clientes/nuevo/', views.client_create_view, name='client_create'),
    path('clientes/<int:pk>/', views.client_detail_view, name='client_detail'),
    path('clientes/<int:pk>/editar/', views.client_update_view, name='client_update'),
    path('clientes/<int:pk>/eliminar/', views.client_delete_view, name='client_delete'),

    # CRUD Interacciones
    path('interacciones/', views.interaction_list_view, name='interaction_list'),
    path('interacciones/nueva/', views.interaction_create_view, name='interaction_create'),
    path('interacciones/<int:pk>/editar/', views.interaction_update_view, name='interaction_update'),
    path('interacciones/<int:pk>/eliminar/', views.interaction_delete_view, name='interaction_delete'),

    # CRUD Empresas
    path('empresas/', views.company_list_view, name='company_list'),
    path('empresas/nueva/', views.company_create_view, name='company_create'),
    path('empresas/<int:pk>/', views.company_detail_view, name='company_detail'),
    path('empresas/<int:pk>/editar/', views.company_update_view, name='company_update'),
    path('empresas/<int:pk>/eliminar/', views.company_delete_view, name='company_delete'),

    # Comerciales
    path('comerciales/', views.sales_rep_list_view, name='sales_rep_list'),
    path('comerciales/<int:pk>/', views.sales_rep_detail_view, name='sales_rep_detail'),

    # Exportaciones CSV y Excel
    path('exportar/clientes/csv/', views.export_clients_csv_view, name='export_clients_csv'),
    path('exportar/clientes/excel/', views.export_clients_excel_view, name='export_clients_excel'),
    path('exportar/interacciones/csv/', views.export_interactions_csv_view, name='export_interactions_csv'),
    path('exportar/interacciones/excel/', views.export_interactions_excel_view, name='export_interactions_excel'),
]
