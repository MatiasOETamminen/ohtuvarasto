import unittest

from app import create_app


class TestWarehouseWeb(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})
        self.client = self.app.test_client()
        self.warehouses = self.app.extensions["warehouses"]

    def create_warehouse(self, name="Juice", capacity="100", volume="20.5"):
        return self.client.post("/warehouses", data={
            "product_name": name, "capacity": capacity, "volume": volume
        }, follow_redirects=True)

    def test_empty_list_and_creation_form(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No warehouses yet", response.data)
        self.assertIn(b' action="/warehouses"', response.data)

    def test_create_and_list_multiple_warehouses(self):
        self.create_warehouse()
        response = self.create_warehouse("Milk", "50", "10")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Juice", response.data)
        self.assertIn(b"Milk", response.data)
        self.assertIn(b"20.5", response.data)
        self.assertIn(b"100", response.data)
        self.assertIn(b"79.5", response.data)
        self.assertEqual(len(self.warehouses), 2)
        self.assertEqual(self.warehouses[2].product_name, "Milk")
        self.assertAlmostEqual(self.warehouses[1].stock.saldo, 20.5)

    def test_creation_redirects_to_list(self):
        response = self.client.post("/warehouses", data={
            "product_name": "Juice", "capacity": "10", "volume": "0"
        })
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/")

    def test_names_are_trimmed_and_duplicates_are_independent(self):
        self.create_warehouse(" Juice ")
        self.create_warehouse("Juice")
        self.client.post("/warehouses/1/add", data={"amount": "5"})
        self.assertEqual(self.warehouses[1].product_name, "Juice")
        self.assertAlmostEqual(self.warehouses[1].stock.saldo, 25.5)
        self.assertAlmostEqual(self.warehouses[2].stock.saldo, 20.5)

    def test_zero_capacity_and_volume_are_allowed(self):
        response = self.create_warehouse(capacity="0", volume="0")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.warehouses[1].stock.saldo, 0)
        self.assertEqual(self.warehouses[1].stock.tilavuus, 0)

    def test_invalid_creation_does_not_create_warehouse(self):
        cases = [
            {"product_name": ""}, {"product_name": "   "},
            {"capacity": "-1"}, {"capacity": "abc"},
            {"volume": "-1"}, {"volume": "101"},
            {"capacity": "nan"}, {"capacity": "inf"},
            {"volume": "nan"}, {"volume": "-inf"},
            {"volume": "abc"}, {"capacity": ""}, {"volume": ""}
        ]
        for invalid in cases:
            with self.subTest(invalid=invalid):
                data = {"product_name": "Juice", "capacity": "100",
                        "volume": "20"}
                data.update(invalid)
                response = self.client.post("/warehouses", data=data)
                self.assertEqual(response.status_code, 400)
                self.assertIn(b'class="notice error"', response.data)
                self.assertEqual(self.warehouses, {})

    def test_missing_creation_fields_are_rejected(self):
        for field in ("product_name", "capacity", "volume"):
            with self.subTest(field=field):
                data = {"product_name": "Juice", "capacity": "10",
                        "volume": "0"}
                del data[field]
                self.assertEqual(
                    self.client.post("/warehouses", data=data).status_code, 400
                )
        self.assertEqual(self.warehouses, {})

    def test_add_and_remove_fractional_stock(self):
        self.create_warehouse()
        response = self.client.post("/warehouses/1/add",
                                    data={"amount": "2.5"},
                                    follow_redirects=True)
        self.assertIn(b"Added 2.5 to Juice.", response.data)
        self.assertAlmostEqual(self.warehouses[1].stock.saldo, 23)
        response = self.client.post("/warehouses/1/remove",
                                    data={"amount": "1.25"},
                                    follow_redirects=True)
        self.assertIn(b"Removed 1.25 from Juice.", response.data)
        self.assertAlmostEqual(self.warehouses[1].stock.saldo, 21.75)

    def test_stock_updates_redirect(self):
        self.create_warehouse()
        for action in ("add", "remove"):
            response = self.client.post(f"/warehouses/1/{action}",
                                        data={"amount": "1"})
            self.assertEqual(response.status_code, 303)
            self.assertEqual(response.headers["Location"], "/")

    def test_overflow_and_overdraw_report_actual_amounts(self):
        self.create_warehouse()
        response = self.client.post("/warehouses/1/add",
                                    data={"amount": "200"},
                                    follow_redirects=True)
        self.assertAlmostEqual(self.warehouses[1].stock.saldo, 100)
        self.assertIn(b"Added 79.5", response.data)
        response = self.client.post("/warehouses/1/remove",
                                    data={"amount": "200"},
                                    follow_redirects=True)
        self.assertAlmostEqual(self.warehouses[1].stock.saldo, 0)
        self.assertIn(b"Removed 100", response.data)

    def test_invalid_stock_changes_leave_stock_unchanged(self):
        self.create_warehouse()
        for action in ("add", "remove"):
            for amount in ("-1", "abc", "", "nan", "inf", "-inf"):
                with self.subTest(action=action, amount=amount):
                    response = self.client.post(f"/warehouses/1/{action}",
                                                data={"amount": amount})
                    self.assertEqual(response.status_code, 400)
                    self.assertAlmostEqual(self.warehouses[1].stock.saldo, 20.5)
            response = self.client.post(f"/warehouses/1/{action}", data={})
            self.assertEqual(response.status_code, 400)

    def test_zero_stock_changes_are_allowed(self):
        self.create_warehouse()
        for action in ("add", "remove"):
            response = self.client.post(f"/warehouses/1/{action}",
                                        data={"amount": "0"})
            self.assertEqual(response.status_code, 303)
            self.assertAlmostEqual(self.warehouses[1].stock.saldo, 20.5)

    def test_unknown_warehouse_and_action_return_not_found(self):
        self.create_warehouse()
        for path in ("/warehouses/99/add", "/warehouses/99/remove",
                     "/warehouses/1/delete"):
            self.assertEqual(self.client.post(path).status_code, 404)
        self.assertAlmostEqual(self.warehouses[1].stock.saldo, 20.5)

    def test_get_requests_cannot_mutate_stock(self):
        self.create_warehouse()
        for path in ("/warehouses", "/warehouses/1/add",
                     "/warehouses/1/remove"):
            self.assertEqual(self.client.get(path).status_code, 405)
        self.assertAlmostEqual(self.warehouses[1].stock.saldo, 20.5)

    def test_product_names_are_html_escaped(self):
        response = self.create_warehouse("<script>alert(1)</script>")
        self.assertNotIn(b"<script>", response.data)
        self.assertIn(b"&lt;script&gt;", response.data)

    def test_app_instances_do_not_share_warehouses(self):
        self.create_warehouse()
        other_app = create_app({"TESTING": True})
        self.assertEqual(other_app.extensions["warehouses"], {})
        self.assertIn(b"No warehouses yet", other_app.test_client().get("/").data)

    def test_default_app_configuration(self):
        app = create_app()
        self.assertTrue(app.config["SECRET_KEY"])
        self.assertEqual(app.test_client().get("/").status_code, 200)

    def test_static_stylesheet_is_served(self):
        response = self.client.get("/static/style.css")
        self.assertEqual(response.status_code, 200)
        response.close()
