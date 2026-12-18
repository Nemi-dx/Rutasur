from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404
from rest_framework import generics, mixins
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CategoriaServicio, Cliente, OrdenTrabajo, Vehiculo
from .serializers import (
    CategoriaServicioSerializer,
    ClienteSerializer,
    OrdenTrabajoDetalleSerializer,
    OrdenTrabajoSerializer,
    VehiculoSerializer,
)


# ---------------------------------------------------------------------------
# Listado y creación (vistas basadas en funciones): GET y POST
# ---------------------------------------------------------------------------
def listar_o_crear(request, queryset, serializer_class):
    if request.method == 'POST':
        serializer = serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)
    return Response(serializer_class(queryset, many=True).data)


@api_view(['GET', 'POST'])
def cliente_list(request):
    return listar_o_crear(request, Cliente.objects.order_by('id'), ClienteSerializer)


@api_view(['GET', 'POST'])
def categoria_list(request):
    categorias = CategoriaServicio.objects.order_by('id')
    activa = request.query_params.get('activa')  # ?activa=true | false
    if activa:
        categorias = categorias.filter(activa=activa.lower() in ('true', '1'))
    return listar_o_crear(request, categorias, CategoriaServicioSerializer)


@api_view(['GET', 'POST'])
def vehiculo_list(request):
    vehiculos = Vehiculo.objects.select_related('propietario').order_by('id')
    return listar_o_crear(request, vehiculos, VehiculoSerializer)


@api_view(['GET', 'POST'])
def orden_trabajo_list(request):
    ordenes = OrdenTrabajo.objects.select_related('vehiculo', 'categoria').order_by('id')
    patente = request.query_params.get('patente')  # ?patente=ABCD12
    if patente:
        ordenes = ordenes.filter(vehiculo__patente=patente.upper())
    return listar_o_crear(request, ordenes, OrdenTrabajoSerializer)


# ---------------------------------------------------------------------------
# Detalle (APIView): GET, PUT, PATCH y DELETE
# ---------------------------------------------------------------------------
class BaseDetailAPIView(APIView):
    modelo = None
    serializer_class = None
    nombre = ''

    def get_object(self, pk):
        try:
            return self.modelo.objects.get(pk=pk)
        except self.modelo.DoesNotExist:
            return None

    def no_encontrado(self):
        return Response({'error': f'{self.nombre} no encontrado.'}, status=404)

    def get(self, request, pk):
        objeto = self.get_object(pk)
        if objeto is None:
            return self.no_encontrado()
        return Response(self.serializer_class(objeto).data)

    def put(self, request, pk):
        return self.actualizar(request, pk, partial=False)

    def patch(self, request, pk):
        return self.actualizar(request, pk, partial=True)

    def actualizar(self, request, pk, partial):
        objeto = self.get_object(pk)
        if objeto is None:
            return self.no_encontrado()
        serializer = self.serializer_class(objeto, data=request.data, partial=partial)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)

    def delete(self, request, pk):
        objeto = self.get_object(pk)
        if objeto is None:
            return self.no_encontrado()
        try:
            objeto.delete()
        except ProtectedError:
            return Response(
                {'error': 'No se puede eliminar: tiene órdenes de trabajo asociadas.'},
                status=400,
            )
        return Response({'message': f'{self.nombre} eliminado exitosamente.'})


class ClienteDetailAPIView(BaseDetailAPIView):
    modelo = Cliente
    serializer_class = ClienteSerializer
    nombre = 'Cliente'


class CategoriaDetailAPIView(BaseDetailAPIView):
    modelo = CategoriaServicio
    serializer_class = CategoriaServicioSerializer
    nombre = 'Categoría'


class VehiculoDetailAPIView(BaseDetailAPIView):
    modelo = Vehiculo
    serializer_class = VehiculoSerializer
    nombre = 'Vehículo'


class OrdenTrabajoDetailAPIView(BaseDetailAPIView):
    modelo = OrdenTrabajo
    serializer_class = OrdenTrabajoSerializer
    nombre = 'Orden de trabajo'


# ---------------------------------------------------------------------------
# Versión con mixins de las órdenes (mismas validaciones) y órdenes por vehículo
# ---------------------------------------------------------------------------
class OrdenListCreateMixinView(mixins.ListModelMixin, mixins.CreateModelMixin,
                               generics.GenericAPIView):
    queryset = OrdenTrabajo.objects.select_related('vehiculo', 'categoria').order_by('-fecha_creacion')
    serializer_class = OrdenTrabajoDetalleSerializer

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)


class OrdenDetailMixinView(mixins.RetrieveModelMixin, mixins.UpdateModelMixin,
                           mixins.DestroyModelMixin, generics.GenericAPIView):
    queryset = OrdenTrabajo.objects.select_related('vehiculo', 'categoria')
    serializer_class = OrdenTrabajoDetalleSerializer

    def get(self, request, pk):
        return self.retrieve(request, pk)

    def put(self, request, pk):
        return self.update(request, pk)

    def patch(self, request, pk):
        return self.partial_update(request, pk)

    def delete(self, request, pk):
        return self.destroy(request, pk)


class VehiculoOrdenesListView(mixins.ListModelMixin, generics.GenericAPIView):
    serializer_class = OrdenTrabajoSerializer

    def get_queryset(self):
        get_object_or_404(Vehiculo, pk=self.kwargs['pk'])
        return OrdenTrabajo.objects.select_related('vehiculo', 'categoria').filter(
            vehiculo_id=self.kwargs['pk'])

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)
