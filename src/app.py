from math import isfinite
from secrets import token_hex

from flask import Flask, abort, flash, redirect
from flask import render_template, request, url_for

from varasto import Varasto


app = Flask(__name__)
app.config["SECRET_KEY"] = token_hex(32)
warehouses = {}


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
    return {"product_name": name, "stock": Varasto(capacity, volume)}


@app.get("/")
def index(status=200):
    return render_template("index.html", warehouses=warehouses), status


@app.post("/warehouses")
def create_warehouse():
    try:
        warehouse = warehouse_from_form()
    except ValueError as error:
        flash(str(error), "error")
        return index(400)
    warehouses[len(warehouses) + 1] = warehouse
    flash(f"Created warehouse for {warehouse['product_name']}.", "success")
    return redirect(url_for("index"), code=303)


def change_stock(warehouse, action, amount):
    stock = warehouse["stock"]
    if action == "add":
        previous = stock.saldo
        stock.lisaa_varastoon(amount)
        actual = stock.saldo - previous
        flash(f"Added {actual:g} to {warehouse['product_name']}.", "success")
    else:
        actual = stock.ota_varastosta(amount)
        flash(
            f"Removed {actual:g} from {warehouse['product_name']}.", "success"
        )


@app.post("/warehouses/<int:warehouse_id>/<action>")
def update_warehouse(warehouse_id, action):
    warehouse = warehouses.get(warehouse_id)
    if warehouse is None or action not in ("add", "remove"):
        abort(404)
    try:
        amount = nonnegative_number("amount", "Amount")
    except ValueError as error:
        flash(str(error), "error")
        return index(400)
    change_stock(warehouse, action, amount)
    return redirect(url_for("index"), code=303)
