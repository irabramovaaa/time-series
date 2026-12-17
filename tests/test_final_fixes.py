from io import BytesIO
import sqlite3
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

from app.main import app
from app.analysis.service import AnalysisService
from app.analysis.errors import AnalysisInputError
from app.analysis import pipeline
from scripts.process_incoming import process_incoming_file


def test_demo_route_removed():
    assert app.test_client().get('/analysis').status_code == 404


def test_fast_limit_boundary(monkeypatch):
    monkeypatch.setattr(pipeline, 'FAST_MAX_OBSERVATIONS', 20)
    data = pd.DataFrame({'timestamp': pd.date_range('2024-01-01', periods=21, freq='h'), 'value': 1.0})
    assert len(AnalysisService().analyze(data.iloc[:20])['data']) == 20
    with pytest.raises(AnalysisInputError) as error:
        AnalysisService().analyze(data)
    assert error.value.code == 'INPUT_TOO_LONG'
    assert error.value.details['max_observations'] == 20


def test_fast_limit_after_preparation(monkeypatch):
    from app.analysis.preprocessing import TimeSeriesPreprocessor
    monkeypatch.setattr(pipeline, 'FAST_MAX_OBSERVATIONS', 10)
    data = pd.DataFrame({'timestamp':['2024-01-01','2024-01-02'], 'value':[1,2]})
    service = AnalysisService(pipeline=pipeline.AnalysisPipeline(preprocessor=TimeSeriesPreprocessor(frequency='h')))
    with pytest.raises(AnalysisInputError) as error:
        service.analyze(data)
    assert error.value.code == 'INPUT_TOO_LONG'


def test_archive_retry_and_repair(tmp_path):
    content = Path('data/demo/mixed.csv').read_bytes()
    source = tmp_path / 'input.csv'
    source.write_bytes(content)
    processed = tmp_path / 'processed'
    processed.mkdir()
    database = tmp_path / 'history.db'
    with patch('scripts.process_incoming.os.replace', side_effect=OSError('interrupted')):
        assert not process_incoming_file(source, database, processed)
    assert source.exists() and not list(processed.iterdir())
    assert process_incoming_file(source, database, processed)
    archived = next(processed.iterdir())
    assert archived.read_bytes() == content
    archived.write_bytes(b'partial')
    source.write_bytes(content)
    with patch('scripts.process_incoming.AnalysisService', side_effect=AssertionError('repeat analysis')):
        assert process_incoming_file(source, database, processed)
    assert archived.read_bytes() == content and not source.exists()
    db = sqlite3.connect(database)
    try:
        assert db.execute('SELECT count(*) FROM analysis_runs').fetchone()[0] == 1
    finally:
        db.close()
