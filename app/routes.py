import csv
import json
from decimal import Decimal, InvalidOperation
from io import StringIO

from flask import Blueprint, Response, current_app, jsonify, render_template, request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from app.db_models import OptimizationResult
from app.extensions import csrf, db
from app.services import InvalidInput, solve, validate

main = Blueprint("main", __name__)


@main.route("/", methods=["GET", "POST"])
def home():
    if request.method == "GET":
        return render_template("index.html")
    lengths = request.form.getlist("cut_length")
    quantities = request.form.getlist("quantity")
    raw = request.form.get("stock_length")
    try:
        if len(lengths) != len(quantities):
            raise InvalidInput("Each cut length must have a quantity.")
        if not raw and lengths:
            raise InvalidInput("Please enter a valid stock length.")
        rows = [dict(length=l_val, quantity=q) for l_val, q in zip(lengths, quantities)]
        stock, cuts = validate(raw, rows, form=True)
    except InvalidInput as exc:
        return render_template("index.html", error=str(exc))
    stocks, summary = solve(stock, cuts)
    try:
        db.session.add(
            OptimizationResult(
                stocks_used=summary["stocks_used"],
                waste=summary["waste"],
                utilization=summary["utilization"],
            )
        )
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return render_template(
            "index.html", error="Unable to save optimization results. Please try again."
        )
    return render_template("index.html", stocks=stocks, stock_length=stock, **summary)


@main.route("/history")
def history():
    try:
        results = (
            OptimizationResult.query.order_by(
                OptimizationResult.created_at.desc(), OptimizationResult.id.desc()
            )
            .limit(10)
            .all()
        )
        return render_template("history.html", results=results)
    except SQLAlchemyError:
        return render_template(
            "history.html", results=[], error="Unable to fetch optimization history."
        )


@main.route("/export")
def export_history():
    try:
        results = OptimizationResult.query.order_by(
            OptimizationResult.created_at.desc(), OptimizationResult.id.desc()
        ).all()
    except SQLAlchemyError:
        return render_template(
            "history.html",
            results=[],
            error="Unable to export optimization history. Please try again.",
        ), 503

    output = StringIO()
    csv_writer = csv.writer(output)
    csv_writer.writerow(["ID", "Stocks Used", "Waste", "Utilization", "Created At"])

    for result in results:
        csv_writer.writerow(
            [
                result.id,
                result.stocks_used,
                result.waste,
                result.utilization,
                result.created_at,
            ]
        )

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=history.csv"},
    )


@main.app_errorhandler(HTTPException)
def api_http_error(exc):
    if not request.path.startswith("/api/"):
        return exc
    response = exc.get_response()
    response.data = current_app.json.dumps({"error": exc.name})
    response.content_type = "application/json"
    return response


@main.post("/api/optimize")
@csrf.exempt
def optimize_api():
    if not request.is_json:
        return jsonify(error="Unsupported Media Type"), 415
    try:
        # Decode the original tokens before any binary float conversion.
        data = json.loads(request.get_data(), parse_float=Decimal)
    except (ValueError, InvalidOperation, RecursionError):
        return jsonify(error="Malformed JSON request."), 400
    if not isinstance(data, dict):
        return jsonify(error="JSON body must be an object"), 400
    try:
        stock, cuts = validate(data.get("stock_length"), data.get("cuts"))
        _, summary = solve(stock, cuts)
        return jsonify(summary)
    except InvalidInput as exc:
        return jsonify(error=str(exc)), 400
    except Exception as exc:
        current_app.logger.error("Optimization failed (%s)", type(exc).__name__)
        return jsonify(error="Internal Server Error"), 500


@main.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1 FROM optimization_results LIMIT 1"))
    except SQLAlchemyError:
        return jsonify(status="unavailable"), 503
    return jsonify(status="ok")
