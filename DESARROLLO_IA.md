# Registro de uso de IA


## 1. Endpoints RESTful y buenas prácticas con apoyo de IA

Usé la IA como apoyo para crear los endpoints RESTful de la API (`/api/clientes/`, `/api/categorias/`, `/api/vehiculos/` y `/api/ordenes/`) y para aplicar buenas prácticas:

- Rutas claras por recurso, con los métodos GET, POST, PUT, PATCH y DELETE.
- Respuestas siempre en formato JSON, con códigos HTTP correctos (200, 201, 400 y 404).
- Validaciones en los serializers (RUT, teléfono, año, patente, costo, categoría inactiva y cierre de orden), con mensajes de error claros.
- Datos legibles en las respuestas, como el nombre del propietario y la patente del vehículo.


## 2. Solución de bugs

También me ayudó a resolver errores simples que aparecieron al ejecutar el proyecto:

- `No module named 'rest_framework'`: faltaba instalar las librerías.
- Error 404 al abrir la dirección raíz del servidor: la API usa rutas que empiezan con `api/`.
- Lista vacía `[]` en la API: faltaba cargar los datos de prueba.

## Cómo lo revisé

Revisé el código generado, ejecuté el proyecto y probé los endpoints con la colección de Postman: casos correctos (200/201), errores de validación (400) e IDs inexistentes (404).
