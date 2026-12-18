import re
from datetime import date

from rest_framework import serializers

from .models import CategoriaServicio, Cliente, OrdenTrabajo, Vehiculo

RUT_REGEX = re.compile(r"^\d{7,8}-[\dK]$")
TELEFONO_REGEX = re.compile(r"^\+?\d{8,12}$")


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ["id", "rut", "nombre", "correo", "telefono"]

    def validate_rut(self, value):
        if any(c.isspace() for c in value):
            raise serializers.ValidationError("El RUT no puede contener espacios.")
        rut = value.replace(".", "").upper()  # normalización
        if not RUT_REGEX.match(rut):
            raise serializers.ValidationError(
                "Formato de RUT inválido. Use el formato 12345678-9 (con guion verificador)."
            )
        return rut

    def validate_telefono(self, value):
        # Se quitan espacios, guiones y paréntesis antes de validar (normalización)
        telefono = re.sub(r"[\s\-()]", "", value)
        if not TELEFONO_REGEX.match(telefono):
            raise serializers.ValidationError(
                "Teléfono inválido. Use solo números (8 a 12 dígitos), con + opcional al inicio. Ej: +56912345678."
            )
        return telefono


class CategoriaServicioSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaServicio
        fields = ["id", "nombre", "descripcion", "activa"]


class VehiculoSerializer(serializers.ModelSerializer):
    propietario_nombre = serializers.CharField(source="propietario.nombre", read_only=True)

    class Meta:
        model = Vehiculo
        fields = ["id", "patente", "marca", "modelo", "anio",
                  "propietario", "propietario_nombre"]

    def validate_anio(self, value):
        if not 1960 <= value <= 2027:
            raise serializers.ValidationError("El año debe estar entre 1960 y 2027.")
        return value

    def validate_patente(self, value):
        patente = value.strip().upper()  # normalización
        if len(patente) < 6 or not patente.isalnum():
            raise serializers.ValidationError(
                "La patente debe tener al menos 6 caracteres alfanuméricos."
            )
        return patente


class OrdenTrabajoSerializer(serializers.ModelSerializer):
    vehiculo_patente = serializers.CharField(source="vehiculo.patente", read_only=True)
    categoria_nombre = serializers.CharField(source="categoria.nombre", read_only=True)

    class Meta:
        model = OrdenTrabajo
        fields = ["id", "folio", "vehiculo", "vehiculo_patente",
                  "categoria", "categoria_nombre", "diagnostico",
                  "costo_total", "estado", "fecha_creacion"]
        read_only_fields = ["fecha_creacion"]

    def validate_costo_total(self, value):
        if value <= 0:
            raise serializers.ValidationError("El costo total debe ser mayor a 0.")
        return value

    def validate(self, attrs):
        # En PATCH algunos campos no vienen: se toman del objeto existente.
        def valor(campo):
            if campo in attrs:
                return attrs[campo]
            return getattr(self.instance, campo, None)

        errores = {}

        categoria = valor("categoria")
        if categoria is not None and not categoria.activa:
            errores["categoria"] = (
                f"La categoría '{categoria.nombre}' está inactiva; "
                "no se pueden crear ni actualizar órdenes con ella."
            )

        if valor("estado") == OrdenTrabajo.FINALIZADA:
            diagnostico = (valor("diagnostico") or "").strip()
            if len(diagnostico) < 15:
                errores["diagnostico"] = (
                    "Para dejar una orden FINALIZADA el diagnóstico "
                    "debe tener al menos 15 caracteres."
                )

        if errores:
            raise serializers.ValidationError(errores)
        return attrs


class OrdenTrabajoDetalleSerializer(OrdenTrabajoSerializer):
    """Versión con vehículo y categoría anidados (para las vistas con mixins).
    Al escribir se envían `vehiculo_id` y `categoria_id`."""

    vehiculo_id = serializers.PrimaryKeyRelatedField(
        queryset=Vehiculo.objects.all(), source="vehiculo", write_only=True
    )
    categoria_id = serializers.PrimaryKeyRelatedField(
        queryset=CategoriaServicio.objects.all(), source="categoria", write_only=True
    )
    vehiculo = VehiculoSerializer(read_only=True)
    categoria = CategoriaServicioSerializer(read_only=True)

    class Meta:
        model = OrdenTrabajo
        fields = ["id", "folio", "vehiculo_id", "vehiculo", "categoria_id", "categoria",
                  "diagnostico", "costo_total", "estado", "fecha_creacion"]
        read_only_fields = ["fecha_creacion"]
