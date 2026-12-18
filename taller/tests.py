from django.core.management import call_command
from rest_framework.test import APITestCase


class ApiTests(APITestCase):
    def setUp(self):
        call_command("cargar_datos", verbosity=0)

    def post(self, url, data):
        return self.client.post(url, data, format="json")

    # ---------- CRUD exitoso ----------
    def test_crud_cliente(self):
        r = self.post("/api/clientes/", {"rut": "11222333-4", "nombre": "Ana", "correo": "ana@x.cl", "telefono": "+56955555555"})
        self.assertEqual(r.status_code, 201)
        pk = r.json()["id"]
        self.assertEqual(self.client.get(f"/api/clientes/{pk}/").status_code, 200)
        self.assertEqual(self.client.patch(f"/api/clientes/{pk}/", {"nombre": "Ana B"}, format="json").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/clientes/{pk}/").status_code, 200)

    def test_rut_normalizado(self):
        r = self.post("/api/clientes/", {"rut": "11.222.333-k", "nombre": "A", "correo": "k@x.cl", "telefono": "+56955555555"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["rut"], "11222333-K")

    def test_filtro_categorias_activas(self):
        r = self.client.get("/api/categorias/?activa=true")
        self.assertEqual(len(r.json()), 2)
        r = self.client.get("/api/categorias/?activa=false")
        self.assertEqual(len(r.json()), 1)

    def test_vehiculo_incluye_propietario_y_patente_normalizada(self):
        r = self.post("/api/vehiculos/", {"patente": "zz9988", "marca": "A", "modelo": "B", "anio": 2010, "propietario": 1})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["patente"], "ZZ9988")
        self.assertIn("propietario_nombre", r.json())

    def test_orden_incluye_datos_legibles(self):
        r = self.client.get("/api/ordenes/1/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["vehiculo_patente"], "ABCD12")
        self.assertEqual(r.json()["categoria_nombre"], "Mantención Preventiva")

    # ---------- 400 ----------
    def test_rut_invalido(self):
        for rut in ["12345678", "1234 5678-9", "abc-1"]:
            r = self.post("/api/clientes/", {"rut": rut, "nombre": "A", "correo": "z@x.cl", "telefono": "+56955555555"})
            self.assertEqual(r.status_code, 400, rut)

    def test_correo_duplicado(self):
        r = self.post("/api/clientes/", {"rut": "11222333-4", "nombre": "A", "correo": "pedro.soto@example.com", "telefono": "+56955555555"})
        self.assertEqual(r.status_code, 400)

    def test_anio_y_patente_invalidos(self):
        base = {"patente": "QQ1234", "marca": "A", "modelo": "B", "anio": 2010, "propietario": 1}
        self.assertEqual(self.post("/api/vehiculos/", {**base, "anio": 1959}).status_code, 400)
        self.assertEqual(self.post("/api/vehiculos/", {**base, "anio": 2028}).status_code, 400)
        self.assertEqual(self.post("/api/vehiculos/", {**base, "patente": "AB12"}).status_code, 400)

    def test_orden_reglas(self):
        base = {"folio": "OT-9", "vehiculo": 1, "categoria": 1, "diagnostico": "corto", "costo_total": "1000", "estado": "INGRESADA"}
        self.assertEqual(self.post("/api/ordenes/", {**base, "costo_total": "0"}).status_code, 400)
        r = self.post("/api/ordenes/", {**base, "categoria": 3})  # inactiva
        self.assertEqual(r.status_code, 400)
        self.assertIn("categoria", r.json())
        self.assertEqual(self.post("/api/ordenes/", {**base, "estado": "FINALIZADA"}).status_code, 400)
        ok = {**base, "estado": "FINALIZADA", "diagnostico": "Diagnóstico suficientemente largo"}
        self.assertEqual(self.post("/api/ordenes/", ok).status_code, 201)

    def test_patch_finalizar_con_diagnostico_corto(self):
        # OT-0001 tiene diagnóstico largo; la dejamos corta y luego intentamos finalizar
        self.client.patch("/api/ordenes/1/", {"diagnostico": "corto"}, format="json")
        r = self.client.patch("/api/ordenes/1/", {"estado": "FINALIZADA"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_put_a_categoria_inactiva(self):
        o = self.client.get("/api/ordenes/1/").json()
        o["categoria"] = 3
        self.assertEqual(self.client.put("/api/ordenes/1/", o, format="json").status_code, 400)

    def test_borrar_cliente_con_ordenes_da_400(self):
        self.assertEqual(self.client.delete("/api/clientes/1/").status_code, 400)

    # ---------- 404 ----------
    def test_404(self):
        for recurso in ["clientes", "categorias", "vehiculos", "ordenes"]:
            self.assertEqual(self.client.get(f"/api/{recurso}/9999/").status_code, 404)
            self.assertEqual(self.client.delete(f"/api/{recurso}/9999/").status_code, 404)

    def test_solo_json(self):
        r = self.client.get("/api/clientes/")
        self.assertEqual(r["Content-Type"], "application/json")

    def test_ordenes_de_un_vehiculo_y_filtro_patente(self):
        r = self.client.get("/api/vehiculos/1/ordenes/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual({o["vehiculo"] for o in r.json()}, {1})
        self.assertEqual(self.client.get("/api/vehiculos/9999/ordenes/").status_code, 404)
        self.assertEqual(len(self.client.get("/api/ordenes/?patente=ABCD12").json()), 2)

    def test_mixins_aplican_las_mismas_validaciones(self):
        r = self.client.get("/mixins/ordenes/1/")
        self.assertEqual(r.json()["vehiculo"]["patente"], "ABCD12")
        base = {"folio": "OT-50", "vehiculo_id": 1, "categoria_id": 3, "diagnostico": "x", "costo_total": "10"}
        self.assertEqual(self.post("/mixins/ordenes/", base).status_code, 400)  # categoría inactiva
        self.assertEqual(self.post("/mixins/ordenes/", {**base, "categoria_id": 1}).status_code, 201)

    def test_404_tiene_mensaje_json(self):
        r = self.client.get("/api/clientes/9999/")
        self.assertEqual(r.json(), {"error": "Cliente no encontrado."})
        self.assertEqual(self.client.get("/api/noexiste/").status_code, 404)

    def test_pagina_de_inicio(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/html", r["Content-Type"])

    def test_telefono(self):
        base = {"rut": "11222333-4", "nombre": "A", "correo": "t@x.cl"}
        for malo in ["abc", "123", "+56 9 1234 56ab", "1234567890123"]:
            self.assertEqual(self.post("/api/clientes/", {**base, "telefono": malo}).status_code, 400, malo)
        r = self.post("/api/clientes/", {**base, "telefono": "+56 9 1234-5678"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["telefono"], "+56912345678")  # normalizado
