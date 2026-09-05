import json
import os

import pytest

from src.decision_memory import DecisionMemory
from conftest import make_stability_metrics as _stability_metrics


def test_init_creates_storage_file_with_empty_list_when_missing(tmp_path):
    memory_path = tmp_path / "memory.json"
    DecisionMemory(memory_path=str(memory_path))
    assert memory_path.exists()
    assert json.loads(memory_path.read_text(encoding="utf-8")) == []


def test_init_creates_missing_parent_directories(tmp_path):
    memory_path = tmp_path / "nested" / "dir" / "memory.json"
    DecisionMemory(memory_path=str(memory_path))
    assert memory_path.exists()


def test_init_does_not_overwrite_an_existing_valid_storage_file(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory_path.write_text(json.dumps([{"criterion_state": "VALID"}]), encoding="utf-8")
    DecisionMemory(memory_path=str(memory_path))
    assert json.loads(memory_path.read_text(encoding="utf-8")) == [{"criterion_state": "VALID"}]


def test_init_falls_back_to_default_path_when_memory_path_is_none(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    memory = DecisionMemory(memory_path=None)
    assert memory.memory_path == "data/memory/decision_memory.json"
    assert (tmp_path / "data" / "memory" / "decision_memory.json").exists()


def test_init_falls_back_to_default_path_when_memory_path_is_blank_string(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    memory = DecisionMemory(memory_path="   ")
    assert memory.memory_path == "data/memory/decision_memory.json"


def test_record_decision_persists_entry_and_is_readable_back(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    memory.record_decision(
        criterion_state="VALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
        exploration_numbers=None,
        policy="ACT",
    )

    stored = json.loads(memory_path.read_text(encoding="utf-8"))
    assert len(stored) == 1
    entry = stored[0]
    assert entry["criterion_state"] == "VALID"
    assert entry["policy"] == "ACT"
    assert entry["ensemble_numbers"] == [1, 2, 3, 4, 5, 6]
    assert entry["exploration_numbers"] is None
    assert "timestamp" in entry and "T" in entry["timestamp"]


def test_record_decision_computes_window_overlap_min_from_window_sensitivity(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    memory.record_decision(
        criterion_state="WEAK_VALID",
        stability_metrics=_stability_metrics(overlaps=(0.9, 0.65, 0.72)),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )

    entry = json.loads(memory_path.read_text(encoding="utf-8"))[0]
    assert entry["stability_metrics"]["persistence_mean"] == 0.9
    assert entry["stability_metrics"]["robustness"] == 0.85
    assert entry["stability_metrics"]["entropy"] == 3.5
    assert entry["stability_metrics"]["window_overlap_min"] == 0.65


def test_record_decision_window_overlap_min_is_none_when_window_sensitivity_missing(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    memory.record_decision(
        criterion_state="INVALID",
        stability_metrics={"persistence_mean": 0.5, "robustness": 0.5, "entropy": 1.0},
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )

    entry = json.loads(memory_path.read_text(encoding="utf-8"))[0]
    assert entry["stability_metrics"]["window_overlap_min"] is None


def test_record_decision_window_overlap_min_is_none_when_window_sensitivity_is_empty_list(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    memory.record_decision(
        criterion_state="INVALID",
        stability_metrics=_stability_metrics(overlaps=()),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )

    entry = json.loads(memory_path.read_text(encoding="utf-8"))[0]
    assert entry["stability_metrics"]["window_overlap_min"] is None


def test_record_decision_defaults_policy_and_exploration_numbers_to_none_when_omitted(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    memory.record_decision(
        criterion_state="INVALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )

    entry = json.loads(memory_path.read_text(encoding="utf-8"))[0]
    assert entry["policy"] is None
    assert entry["exploration_numbers"] is None
    assert "extra" not in entry


def test_record_decision_stores_extra_keyword_arguments_under_extra_key(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    memory.record_decision(
        criterion_state="VALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
        confidence=0.92,
        note="corrida manual",
    )

    entry = json.loads(memory_path.read_text(encoding="utf-8"))[0]
    assert entry["extra"] == {"confidence": 0.92, "note": "corrida manual"}


def test_multiple_record_decision_calls_accumulate_in_order(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    memory.record_decision(
        criterion_state="VALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
        policy="ACT",
    )
    memory.record_decision(
        criterion_state="INVALID",
        stability_metrics=_stability_metrics(persistence=0.3),
        ensemble_numbers=[7, 8, 9, 10, 11, 12],
        policy="ABSTAIN",
    )

    stored = json.loads(memory_path.read_text(encoding="utf-8"))
    assert len(stored) == 2
    assert [entry["policy"] for entry in stored] == ["ACT", "ABSTAIN"]
    assert stored[1]["ensemble_numbers"] == [7, 8, 9, 10, 11, 12]


def test_record_decision_does_not_leave_a_temp_file_behind(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    memory.record_decision(
        criterion_state="VALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )

    assert list(tmp_path.iterdir()) == [memory_path]


def test_save_memory_leaves_original_file_untouched_when_write_fails(tmp_path, monkeypatch):
    # FASE 3 (v1.4.0): _save_memory sobreescribía data/memory/decision_memory.json
    # directamente (open(path, "w") trunca de inmediato). Si json.dump fallaba a
    # mitad de camino (proceso matado, disco lleno, etc.), el archivo quedaba
    # truncado/corrupto -- perdiendo todo el historial previo, no solo la
    # entrada nueva. Ahora escribe a un archivo temporal en el mismo directorio
    # y usa os.replace, que es atómico: o el archivo viejo completo sigue ahí,
    # o el nuevo completo lo reemplaza -- nunca un estado a medio escribir.
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))
    memory.record_decision(
        criterion_state="VALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )
    original_content = memory_path.read_text(encoding="utf-8")

    monkeypatch.setattr(
        "src.decision_memory.json.dump",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")),
    )

    with pytest.raises(RuntimeError):
        memory.record_decision(
            criterion_state="INVALID",
            stability_metrics=_stability_metrics(),
            ensemble_numbers=[7, 8, 9, 10, 11, 12],
        )

    assert memory_path.read_text(encoding="utf-8") == original_content
    leftover_files = [p for p in tmp_path.iterdir() if p != memory_path]
    assert leftover_files == []


def test_save_memory_leaves_original_file_untouched_when_replace_fails(tmp_path, monkeypatch):
    # Cubre el otro punto de falla de _save_memory (hallazgo de /code-review):
    # el test anterior solo fallaba dentro de json.dump, antes de que
    # os.replace() se llegara a invocar. Este fuerza el fallo en os.replace()
    # mismo (ej. un problema real de filesystem al reemplazar), y verifica
    # que el archivo original sigue intacto y no queda un temporal huérfano.
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))
    memory.record_decision(
        criterion_state="VALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )
    original_content = memory_path.read_text(encoding="utf-8")

    monkeypatch.setattr(
        "src.decision_memory.os.replace",
        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("boom")),
    )

    with pytest.raises(OSError):
        memory.record_decision(
            criterion_state="INVALID",
            stability_metrics=_stability_metrics(),
            ensemble_numbers=[7, 8, 9, 10, 11, 12],
        )

    assert memory_path.read_text(encoding="utf-8") == original_content
    leftover_files = [p for p in tmp_path.iterdir() if p != memory_path]
    assert leftover_files == []


def test_save_memory_preserves_existing_file_permission_bits(tmp_path, monkeypatch):
    # Hallazgo de /code-review: tempfile.mkstemp() crea el temporal en modo
    # 0o600 siempre (sin importar umask), y os.replace() conserva ese modo
    # en el archivo final -- sin este chmod, cada escritura iría angostando
    # los permisos de decision_memory.json. Verificamos que _save_memory
    # llama a os.chmod con el modo que ya tenía el archivo, en vez de dejar
    # pasar el 0o600 de mkstemp sin tocar.
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))
    memory.record_decision(
        criterion_state="VALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )
    expected_mode = os.stat(memory_path).st_mode & 0o777

    chmod_calls = []
    original_chmod = os.chmod

    def spy_chmod(path, mode):
        chmod_calls.append(mode)
        return original_chmod(path, mode)

    monkeypatch.setattr("src.decision_memory.os.chmod", spy_chmod)

    memory.record_decision(
        criterion_state="INVALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[7, 8, 9, 10, 11, 12],
    )

    assert chmod_calls == [expected_mode]


def test_save_memory_logs_warning_when_temp_file_cleanup_fails(tmp_path, monkeypatch, caplog):
    # Hallazgo de /code-review: antes, `except OSError: pass` en la limpieza
    # del temporal tras un fallo de escritura descartaba el error en
    # silencio -- un archivo .tmp huérfano se acumulaba sin ningún rastro
    # que le indicara a un operador dónde mirar.
    memory_path = tmp_path / "memory.json"
    memory = DecisionMemory(memory_path=str(memory_path))

    monkeypatch.setattr(
        "src.decision_memory.json.dump",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("write boom")),
    )
    monkeypatch.setattr(
        "src.decision_memory.os.remove",
        lambda *args, **kwargs: (_ for _ in ()).throw(PermissionError("cleanup boom")),
    )

    with caplog.at_level("WARNING", logger="quini6_lab.decision_memory"):
        with pytest.raises(RuntimeError):
            memory.record_decision(
                criterion_state="VALID",
                stability_metrics=_stability_metrics(),
                ensemble_numbers=[1, 2, 3, 4, 5, 6],
            )

    assert any("temporal" in record.message for record in caplog.records)


def test_record_decision_backs_up_and_warns_when_existing_file_is_malformed_json(tmp_path, caplog):
    memory_path = tmp_path / "memory.json"
    original_corrupt_content = "{not valid json"
    memory_path.write_text(original_corrupt_content, encoding="utf-8")
    memory = DecisionMemory(memory_path=str(memory_path))

    with caplog.at_level("WARNING", logger="quini6_lab.decision_memory"):
        memory.record_decision(
            criterion_state="VALID",
            stability_metrics=_stability_metrics(),
            ensemble_numbers=[1, 2, 3, 4, 5, 6],
        )

    # El archivo activo arranca de nuevo con la entrada nueva (no hay forma
    # de recuperar decisiones de JSON no parseable), pero el contenido
    # original corrupto queda preservado en un respaldo, y se loggea un
    # warning explícito -- ya no se pierde en silencio.
    stored = json.loads(memory_path.read_text(encoding="utf-8"))
    assert len(stored) == 1
    assert stored[0]["criterion_state"] == "VALID"

    backup_path = tmp_path / "memory.json.corrupt.bak"
    assert backup_path.exists()
    assert backup_path.read_text(encoding="utf-8") == original_corrupt_content
    assert any("corrupto" in record.message for record in caplog.records)


def test_record_decision_backs_up_and_warns_when_existing_file_is_a_json_object_not_a_list(
    tmp_path, caplog
):
    memory_path = tmp_path / "memory.json"
    original_content = json.dumps({"criterion_state": "VALID"})
    memory_path.write_text(original_content, encoding="utf-8")
    memory = DecisionMemory(memory_path=str(memory_path))

    with caplog.at_level("WARNING", logger="quini6_lab.decision_memory"):
        memory.record_decision(
            criterion_state="INVALID",
            stability_metrics=_stability_metrics(),
            ensemble_numbers=[1, 2, 3, 4, 5, 6],
        )

    stored = json.loads(memory_path.read_text(encoding="utf-8"))
    assert len(stored) == 1
    assert stored[0]["criterion_state"] == "INVALID"

    backup_path = tmp_path / "memory.json.corrupt.bak"
    assert backup_path.exists()
    assert backup_path.read_text(encoding="utf-8") == original_content
    assert any("formato esperado" in record.message for record in caplog.records)


def test_record_decision_timestamps_second_backup_when_a_corrupt_backup_already_exists(tmp_path):
    memory_path = tmp_path / "memory.json"
    memory_path.write_text("{first corrupt", encoding="utf-8")
    (tmp_path / "memory.json.corrupt.bak").write_text("{previous backup", encoding="utf-8")

    memory = DecisionMemory(memory_path=str(memory_path))
    memory.record_decision(
        criterion_state="VALID",
        stability_metrics=_stability_metrics(),
        ensemble_numbers=[1, 2, 3, 4, 5, 6],
    )

    # El respaldo previo no se pisa: el nuevo respaldo cae en un segundo
    # archivo con timestamp.
    assert (tmp_path / "memory.json.corrupt.bak").read_text(encoding="utf-8") == "{previous backup"
    timestamped_backups = list(tmp_path.glob("memory.json.corrupt.*.bak"))
    assert len(timestamped_backups) == 1
    assert timestamped_backups[0].read_text(encoding="utf-8") == "{first corrupt"
