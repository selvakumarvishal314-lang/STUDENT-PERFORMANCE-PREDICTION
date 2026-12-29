
"""Flask dashboard with student prediction and user authentication."""

import io
import json
import os
from pathlib import Path
from datetime import timedelta

import pandas as pd

from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    send_file,
    send_from_directory,
)

from flask_login import login_required, current_user

from src.config import (
    ALL_FEATURES,
    CATEGORICAL_OPTIONS,
    DATA_PATH,
    FIGURES_DIR,
    METRICS_PATH,
)

from src.predict import (
    load_models,
    predict_dataframe,
    predict_single,
)

from extensions import db, login_manager, mail, oauth
from models import User
from auth import auth_bp


# --------------------------------------------------
# APPLICATION INITIALIZATION
# --------------------------------------------------

app = Flask(__name__)

app.config["TEMPLATES_AUTO_RELOAD"] = True

# Secret key
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError(
        "Set a secure SECRET_KEY environment variable."
    )


# --------------------------------------------------
# FILE UPLOAD SETTINGS
# --------------------------------------------------

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

Path(app.instance_path).mkdir(parents=True, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL",
    "sqlite:///student_users.db"
)

# Support PostgreSQL URLs from hosting providers.
if app.config["SQLALCHEMY_DATABASE_URI"].startswith(
    "postgres://"
):
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        app.config["SQLALCHEMY_DATABASE_URI"].replace(
            "postgres://",
            "postgresql://",
            1
        )
    )

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# --------------------------------------------------
# SESSION SETTINGS
# --------------------------------------------------

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("COOKIE_SECURE", "0") == "1"
)


# --------------------------------------------------
# EMAIL SETTINGS
# --------------------------------------------------

app.config["MAIL_SERVER"] = os.environ.get(
    "MAIL_SERVER",
    "smtp.gmail.com"
)

app.config["MAIL_PORT"] = int(
    os.environ.get("MAIL_PORT", "587")
)

app.config["MAIL_USE_TLS"] = True

app.config["MAIL_USERNAME"] = os.environ.get(
    "MAIL_USERNAME"
)

app.config["MAIL_PASSWORD"] = os.environ.get(
    "MAIL_PASSWORD"
)

app.config["MAIL_DEFAULT_SENDER"] = os.environ.get(
    "MAIL_USERNAME"
)


# --------------------------------------------------
# EXTENSION INITIALIZATION
# --------------------------------------------------

db.init_app(app)

login_manager.init_app(app)

mail.init_app(app)

oauth.init_app(app)

login_manager.login_view = "auth.login"


# --------------------------------------------------
# USER LOADER
# --------------------------------------------------

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# --------------------------------------------------
# GOOGLE OAUTH CONFIGURATION
# --------------------------------------------------

google_client_id = os.environ.get("GOOGLE_CLIENT_ID")

google_client_secret = os.environ.get("GOOGLE_CLIENT_SECRET")

if google_client_id and google_client_secret:

    oauth.register(
        name="google",
        client_id=google_client_id,
        client_secret=google_client_secret,
        server_metadata_url=(
            "https://accounts.google.com/"
            ".well-known/openid-configuration"
        ),
        client_kwargs={
            "scope": "openid email profile"
        },
    )


# --------------------------------------------------
# REGISTER AUTHENTICATION BLUEPRINT
# --------------------------------------------------

app.register_blueprint(auth_bp)


# --------------------------------------------------
# MODEL STATUS
# --------------------------------------------------

def _ensure_artifacts_hint() -> bool:

    try:
        load_models()
        return True

    except FileNotFoundError:
        return False


# --------------------------------------------------
# MAIN DASHBOARD
# --------------------------------------------------

@app.route("/")
@login_required
def index():

    return render_template(
        "index.html",
        models_ready=_ensure_artifacts_hint(),
        categorical_options=CATEGORICAL_OPTIONS,
    )


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.route("/api/health")
def health():

    return jsonify({
        "status": "ok",
        "models_ready": _ensure_artifacts_hint(),
        "dataset_ready": DATA_PATH.exists(),
    })


# --------------------------------------------------
# MODEL METRICS
# --------------------------------------------------

@app.route("/api/metrics")
@login_required
def get_metrics():

    if not METRICS_PATH.exists():

        return (
            jsonify({
                "error": (
                    "Metrics not found. "
                    "Run 'python -m src.train' first."
                )
            }),
            404,
        )

    data = json.loads(
        METRICS_PATH.read_text(encoding="utf-8")
    )

    return jsonify(data)


# --------------------------------------------------
# SINGLE STUDENT PREDICTION
# --------------------------------------------------

@app.route("/api/predict", methods=["POST"])
@login_required
def api_predict():

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):

        return jsonify({
            "error": "Request body must be a JSON object."
        }), 400

    try:

        result = predict_single(payload)

    except FileNotFoundError as exc:

        return jsonify({"error": str(exc)}), 503

    except ValueError as exc:

        return jsonify({"error": str(exc)}), 400

    return jsonify(result)


# --------------------------------------------------
# BATCH STUDENT PREDICTION
# --------------------------------------------------

@app.route("/api/predict-batch", methods=["POST"])
@login_required
def api_predict_batch():

    if "file" not in request.files:

        return jsonify({
            "error": (
                "Please upload a CSV file "
                "using the 'file' field."
            )
        }), 400

    upload = request.files["file"]

    if (
        not upload.filename
        or not upload.filename.lower().endswith(".csv")
    ):

        return jsonify({
            "error": "Only .csv files are supported."
        }), 400

    try:

        raw_bytes = upload.read()

        df = pd.read_csv(io.BytesIO(raw_bytes))

    except Exception as exc:

        return jsonify({
            "error": f"Unable to parse CSV file: {exc}"
        }), 400

    if df.empty:

        return jsonify({
            "error": "Uploaded CSV file contains no rows."
        }), 400

    if len(df) > 2000:

        return jsonify({
            "error": "Please upload at most 2,000 rows per batch."
        }), 400

    try:

        pred_df = predict_dataframe(df)

    except FileNotFoundError as exc:

        return jsonify({"error": str(exc)}), 503

    except ValueError as exc:

        return jsonify({"error": str(exc)}), 400

    summary = {

        "total_students": int(len(pred_df)),

        "average_predicted_score": round(
            float(pred_df["predicted_score"].mean()),
            1
        ),

        "pass_rate": round(
            float(
                (pred_df["pass_status"] == "Pass").mean() * 100
            ),
            1
        ),

        "at_risk_count": int(
            (pred_df["risk_level"] == "High Risk").sum()
        ),

        "band_counts": (
            pred_df["predicted_band"].value_counts().to_dict()
        ),
    }

    csv_buffer = io.StringIO()

    pred_df.to_csv(csv_buffer, index=False)

    return jsonify({

        "summary": summary,

        "columns": pred_df.columns.tolist(),

        "rows": (
            pred_df.head(200)
            .fillna("")
            .to_dict(orient="records")
        ),

        "truncated": len(pred_df) > 200,

        "csv_content": csv_buffer.getvalue(),

    })


# --------------------------------------------------
# SAMPLE BATCH CSV DOWNLOAD
# --------------------------------------------------

@app.route("/api/sample-batch-csv")
@login_required
def sample_batch_csv():

    if not DATA_PATH.exists():

        return jsonify({
            "error": (
                "Dataset not found. "
                "Run 'python -m src.generate_dataset'."
            )
        }), 404

    df = pd.read_csv(DATA_PATH)

    cols = ["student_id"] + ALL_FEATURES

    missing_columns = [
        col for col in cols if col not in df.columns
    ]

    if missing_columns:

        return jsonify({
            "error": (
                "Dataset is missing columns: "
                + ", ".join(missing_columns)
            )
        }), 500

    sample = df[cols].head(12)

    buf = io.BytesIO(
        sample.to_csv(index=False).encode("utf-8")
    )

    return send_file(
        buf,
        mimetype="text/csv",
        as_attachment=True,
        download_name="sample_students_batch.csv",
    )


# --------------------------------------------------
# STUDENT DATASET
# --------------------------------------------------

@app.route("/api/dataset")
@login_required
def get_dataset():

    if not DATA_PATH.exists():

        return jsonify({
            "error": (
                "Dataset not found. "
                "Run 'python -m src.generate_dataset'."
            )
        }), 404

    page = max(
        1,
        request.args.get("page", 1, type=int)
    )

    page_size = min(
        50,
        max(
            5,
            request.args.get("page_size", 12, type=int)
        )
    )

    band = request.args.get("band", "").strip()

    search = request.args.get(
        "search",
        ""
    ).strip().lower()

    df = pd.read_csv(DATA_PATH)

    if band and band != "All":

        df = df[
            df["performance_band"] == band
        ]

    if search:

        mask = (
            df["student_id"]
            .astype(str)
            .str.lower()
            .str.contains(search, na=False)
        )

        df = df[mask]

    total = int(len(df))

    total_pages = max(
        1,
        (total + page_size - 1) // page_size
    )

    page = min(page, total_pages)

    start = (page - 1) * page_size

    slice_df = df.iloc[
        start:start + page_size
    ]

    return jsonify({

        "total": total,

        "page": page,

        "page_size": page_size,

        "total_pages": total_pages,

        "columns": df.columns.tolist(),

        "rows": slice_df.to_dict(
            orient="records"
        ),

    })


# --------------------------------------------------
# MODEL FIGURES
# --------------------------------------------------

@app.route("/figures/<path:filename>")
@login_required
def serve_figure(filename: str):

    target = Path(FIGURES_DIR) / filename

    if not target.exists():

        return jsonify({
            "error": "Chart not found."
        }), 404

    return send_from_directory(
        FIGURES_DIR,
        filename
    )


# --------------------------------------------------
# USER INFORMATION
# --------------------------------------------------

@app.context_processor
def inject_user():

    return {
        "logged_in_user": current_user
    }


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

with app.app_context():

    db.create_all()


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    debug_mode = (
        os.environ.get("FLASK_DEBUG", "0") == "1"
    )

    port = int(
        os.environ.get("PORT", "5000")
    )

    print(
        "Starting Student Performance Prediction "
        f"Dashboard on port {port}"
    )

    app.run(
        host="0.0.0.0",
        port=port,
        debug=debug_mode
    )
