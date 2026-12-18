from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from taller.models import CategoriaServicio, Cliente, OrdenTrabajo, Vehiculo


class Command(BaseCommand):
    help = "Carga los datos mínimos de prueba (3 clientes, 3 categorías, 4 vehículos, 6 órdenes)."

    def handle(self, *args, **options):
        if Cliente.objects.exists():
            self.stdout.write("Ya existen datos; no se cargó nada.")
            return

        c1 = Cliente.objects.create(rut="12345678-5", nombre="María González Rojas",
                                    correo="maria.gonzalez@example.com", telefono="+56911111111")
        c2 = Cliente.objects.create(rut="9876543-3", nombre="Transportes Austral Ltda.",
                                    correo="contacto@austral.example.com", telefono="+56922222222")
        c3 = Cliente.objects.create(rut="15111222-K", nombre="Pedro Soto Vera",
                                    correo="pedro.soto@example.com", telefono="+56933333333")

        mant = CategoriaServicio.objects.create(
            nombre="Mantención Preventiva", activa=True,
            descripcion="Cambio de aceite, filtros y revisión general.")
        frenos = CategoriaServicio.objects.create(
            nombre="Frenos", activa=True,
            descripcion="Reparación y cambio de pastillas, discos y líquido de frenos.")
        diag = CategoriaServicio.objects.create(
            nombre="Diagnóstico Electrónico", activa=False,
            descripcion="Escaneo y diagnóstico computarizado (servicio discontinuado).")

        v1 = Vehiculo.objects.create(patente="ABCD12", marca="Toyota", modelo="Hilux",
                                     anio=2020, propietario=c1)
        v2 = Vehiculo.objects.create(patente="GHJK34", marca="Chevrolet", modelo="Sail",
                                     anio=2018, propietario=c2)
        v3 = Vehiculo.objects.create(patente="LMNP56", marca="Hyundai", modelo="HD65",
                                     anio=2022, propietario=c2)
        v4 = Vehiculo.objects.create(patente="RSTV78", marca="Kia", modelo="Morning",
                                     anio=2015, propietario=c3)

        ordenes = [
            ("OT-0001", v1, mant, "Ingreso para mantención de 10.000 km.", 85000, "INGRESADA"),
            ("OT-0002", v2, frenos, "Ruido en frenos delanteros.", 120000, "INGRESADA"),
            ("OT-0003", v3, mant, "Cambio de aceite y filtros en proceso.", 95000, "EN_REPARACION"),
            ("OT-0004", v4, frenos, "Cambio de pastillas y rectificado de discos.", 150000, "EN_REPARACION"),
            ("OT-0005", v1, frenos, "Se reemplazaron pastillas y líquido de frenos; prueba de ruta OK.", 110000, "FINALIZADA"),
            ("OT-0006", v2, mant, "Mantención completa realizada, vehículo entregado al cliente.", 99990, "FINALIZADA"),
        ]
        ahora = timezone.now()
        for i, (folio, veh, cat, diagnostico, costo, estado) in enumerate(ordenes):
            orden = OrdenTrabajo.objects.create(folio=folio, vehiculo=veh, categoria=cat,
                                                diagnostico=diagnostico, costo_total=costo,
                                                estado=estado)
            # fecha_creacion es auto_now_add; la escalonamos para que los datos sean realistas
            OrdenTrabajo.objects.filter(pk=orden.pk).update(
                fecha_creacion=ahora - timedelta(days=len(ordenes) - i))

        self.stdout.write(self.style.SUCCESS("Datos de prueba cargados."))
