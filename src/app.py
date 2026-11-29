from dataclasses import dataclass
from math import isfinite
from secrets import token_hex

from flask import Blueprint, Flask, abort, current_app, flash, redirect
from flask import render_template, request, url_for

from varasto import Varasto


@dataclass
class Warehouse:
    product_name: str
    stock: Varasto


web = Blueprint("web", __name__)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(SECRET_KEY=token_hex(32))
    if test_config is not None:
        app.config.update(test_config)
    app.extensions["warehouses"] = {}
    app.register_blueprint(web)
    return app


def nonnegative_number(field, label):
    try:
        value = float(request.form.get(field, ""))
    except ValueError as error:
        raise ValueError(f"{label} must be a non-negative number.") from error
    if not isfinite(value) or value < 0:
        raise ValueError(f"{label} must be a finite, non-negative number.")
    return value


def warehouse_from_form():
    name = request.form.get("product_name", "").strip()
    if not name:
        raise ValueError("Product name is required.")
    capacity = nonnegative_number("capacity", "Capacity")
    volume = nonnegative_number("volume", "Initial volume")
    if volume > capacity:
        raise ValueError("Initial volume cannot exceed capacity.")
    return Warehouse(name, Varasto(capacity, volume))


def render_index(status=200):
    return render_template(
        "index.html", warehouses=current_app.extensions["warehouses"]
    ), status


@web.get("/")
def index():
    return render_index()


@web.post("/warehouses")
def create_warehouse():
    try:
        warehouse = warehouse_from_form()
    except ValueError as error:
        flash(str(error), "error")
        return render_index(400)
    warehouses = current_app.extensions["warehouses"]
    warehouses[len(warehouses) + 1] = warehouse
    flash(f"Created warehouse for {warehouse.product_name}.", "success")
    return redirect(url_for("web.index"), code=303)


def change_stock(warehouse, action, amount):
    if action == "add":
        previous = warehouse.stock.saldo
        warehouse.stock.lisaa_varastoon(amount)
        actual = warehouse.stock.saldo - previous
        message = f"Added {actual:g} to {warehouse.product_name}."
    else:
        actual = warehouse.stock.ota_varastosta(amount)
        message = f"Removed {actual:g} from {warehouse.product_name}."
    flash(message, "success")


@web.post("/warehouses/<int:warehouse_id>/<action>")
def update_warehouse(warehouse_id, action):
    warehouse = current_app.extensions["warehouses"].get(warehouse_id)
    if warehouse is None or action not in ("add", "remove"):
        abort(404)
    try:
        amount = nonnegative_number("amount", "Amount")
    except ValueError as error:
        flash(str(error), "error")
        return render_index(400)
    change_stock(warehouse, action, amount)
    return redirect(url_for("web.index"), code=303)
