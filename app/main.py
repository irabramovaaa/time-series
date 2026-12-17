from contextlib import contextmanager

from flask import Flask, jsonify, render_template, request
import pandas as pd
import json
import sqlite3

from app.paths import database_path
from app.storage import AnalysisRepository
from app.analysis.errors import AnalysisInputError
from app.analysis.service import AnalysisService

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

@contextmanager
def open_repository():
    db = sqlite3.connect(database_path(app.root_path))
    try:
        repository = AnalysisRepository(db)
        yield repository
    finally:
        db.close()


@app.errorhandler(413)
def file_too_large(error):
    return "размер файла превышает 10 мб", 413

@app.route("/")
def index():
    return render_template("upload.html")

@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")

    if file is None or file.filename == "":
        return "файл не выбран", 400

    try:
        data = pd.read_csv(file)
    except pd.errors.EmptyDataError:
        return "файл пустой", 400
    except (pd.errors.ParserError, UnicodeDecodeError):
        return "не удалось прочитать CSV, проверьте формат и кодировку UTF-8", 400

    if data.empty:
        return "в файле нет наблюдений", 400

    missing_columns = {"timestamp", "value"} - set(data.columns)
    if missing_columns:
        return f"в файле отсутствуют столбцы: {', '.join(sorted(missing_columns))}", 400

    service = AnalysisService()
    try:
        result = service.analyze(data, include_data=True)
    except AnalysisInputError as error:
        return jsonify(error.to_dict()), 400

    with open_repository() as repository:
        result_json = json.dumps(result, ensure_ascii=False)
        repository.save_run(file.filename, result_json)

    return jsonify(result)

@app.route("/history")
def history():
    with open_repository() as repository:
        runs = repository.get_runs()
    return jsonify(runs)

@app.route("/history/<int:run_id>")
def history_detail(run_id):
    with open_repository() as repository:
        run = repository.get_run(run_id)
    if run is None:
        return jsonify({"error": "запуск не найден"}), 404
    result = json.loads(run[3])
    return jsonify(result)