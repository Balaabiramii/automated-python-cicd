"""A tiny Flask API used to demonstrate an automated CI/CD pipeline."""

from flask import Flask, jsonify, request


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)

    @app.get("/health")
    def health():
        """Return a simple readiness response."""
        return jsonify(status="ok"), 200

    @app.post("/calculate")
    def calculate():
        """Calculate using two JSON numbers and an explicit operation."""
        if not request.is_json:
            return jsonify(error="Request body must be JSON."), 415

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Request body must be a JSON object."), 400

        missing = [key for key in ("a", "b", "operation") if key not in data]
        if missing:
            return jsonify(error="Missing required field(s).", fields=missing), 400

        a, b, operation = data["a"], data["b"], data["operation"]
        # bool subclasses int in Python, so exclude it explicitly.
        if isinstance(a, bool) or not isinstance(a, (int, float)):
            return jsonify(error="'a' must be a number."), 400
        if isinstance(b, bool) or not isinstance(b, (int, float)):
            return jsonify(error="'b' must be a number."), 400
        if not isinstance(operation, str):
            return jsonify(error="'operation' must be a string."), 400

        operations = {
            "add": lambda: a + b,
            "subtract": lambda: a - b,
            "multiply": lambda: a * b,
        }
        if operation == "divide":
            if b == 0:
                return jsonify(error="Cannot divide by zero."), 400
            result = a / b
        elif operation in operations:
            result = operations[operation]()
        else:
            allowed = list(operations) + ["divide"]
            return jsonify(error="Unsupported operation.", allowed=allowed), 400

        return jsonify(result=result), 200

    

    return app


app = create_app()
