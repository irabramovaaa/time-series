import hashlib
import io
import os
import tempfile
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from app.analysis.errors import AnalysisInputError
from app.analysis.service import AnalysisService
from app.paths import data_directory, database_path
from app.storage import AnalysisRepository


def process_incoming_file(csv_path, db_path, processed_dir):
    try:
        content = csv_path.read_bytes()
        file_hash = hashlib.sha256(content).hexdigest()
        db = sqlite3.connect(db_path, timeout=30)
        try:
            repository = AnalysisRepository(db)
            run_id = repository.find_incoming_run(file_hash)
            created = False
            if run_id is None:
                data = pd.read_csv(io.BytesIO(content))
                result = AnalysisService().analyze(data, include_data=True)
                run_id, created = repository.save_incoming_run(
                    csv_path.name, json.dumps(result, ensure_ascii=False), file_hash
                )
        finally:
            db.close()

        # сохраняем те же байты, которые были переданы в анализ
        destination = processed_dir / f"{run_id}_{file_hash}.csv"
        if not destination.exists() or destination.read_bytes() != content:
            temporary = None
            try:
                # окончательный файл появляется только после полной записи
                with tempfile.NamedTemporaryFile(dir=processed_dir, suffix=".part", delete=False) as archive:
                    temporary = Path(archive.name)
                    archive.write(content)
                    archive.flush()
                    os.fsync(archive.fileno())
                os.replace(temporary, destination)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)

        # не удаляем исходник, если он изменился после чтения
        if csv_path.read_bytes() != content:
            raise ValueError("исходный файл изменился во время обработки")
        csv_path.unlink()
        print(f"{'обработан' if created else 'уже обработан'}: {csv_path.name}, id: {run_id}")
        return True
    except (OSError, UnicodeDecodeError, pd.errors.EmptyDataError,
            pd.errors.ParserError, AnalysisInputError, sqlite3.Error, ValueError) as error:
        print(f"не удалось обработать {csv_path.name}: {error}", file=sys.stderr)
        return False


def main():
    incoming_dir = data_directory() / "incoming"
    processed_dir = data_directory() / "processed"
    incoming_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    db_path = database_path()
    lock_db = sqlite3.connect(incoming_dir / ".processing-lock.db", timeout=0)
    try:
        try:
            # блокировка действует до закрытия соединения
            lock_db.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as error:
            print(f"обработка уже запущена или база блокировки недоступна: {error}", file=sys.stderr)
            return 1
        failed = False
        for csv_path in sorted(incoming_dir.glob("*.csv")):
            if csv_path.is_file() and not process_incoming_file(csv_path, db_path, processed_dir):
                failed = True
        return 1 if failed else 0
    finally:
        lock_db.close()


if __name__ == "__main__":
    sys.exit(main())
