from django.http import JsonResponse
from django.urls import path
from django.views.generic import TemplateView

from taller.views import (
    CategoriaDetailAPIView,
    ClienteDetailAPIView,
    OrdenDetailMixinView,
    OrdenListCreateMixinView,
    OrdenTrabajoDetailAPIView,
    VehiculoDetailAPIView,
    VehiculoOrdenesListView,
    categoria_list,
    cliente_list,
    orden_trabajo_list,
    vehiculo_list,
)

urlpatterns = [
    path('', TemplateView.as_view(template_name='index.html'), name='inicio'),

    path('api/clientes/', cliente_list, name='cliente_list'),
    path('api/clientes/<int:pk>/', ClienteDetailAPIView.as_view(), name='cliente_detail'),

    path('api/categorias/', categoria_list, name='categoria_list'),
    path('api/categorias/<int:pk>/', CategoriaDetailAPIView.as_view(), name='categoria_detail'),

    path('api/vehiculos/', vehiculo_list, name='vehiculo_list'),
    path('api/vehiculos/<int:pk>/', VehiculoDetailAPIView.as_view(), name='vehiculo_detail'),
    path('api/vehiculos/<int:pk>/ordenes/', VehiculoOrdenesListView.as_view(), name='vehiculo-ordenes'),

    path('api/ordenes/', orden_trabajo_list, name='orden_trabajo_list'),
    path('api/ordenes/<int:pk>/', OrdenTrabajoDetailAPIView.as_view(), name='orden_trabajo_detail'),

    path('mixins/ordenes/', OrdenListCreateMixinView.as_view(), name='mixin-orden-list'),
    path('mixins/ordenes/<int:pk>/', OrdenDetailMixinView.as_view(), name='mixin-orden-detail'),
]


def not_found(request, exception=None):
    return JsonResponse({'error': 'Ruta no encontrada.'}, status=404)


handler404 = not_found
