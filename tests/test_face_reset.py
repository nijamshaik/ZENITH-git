import config
from reset_face_data import _run_cli_reset, reset_all_face_data


def test_face_reset_preserves_memory_and_settings(monkeypatch, tmp_path):
    samples = tmp_path / "samples"
    intruders = tmp_path / "intruders"
    registered_faces = tmp_path / "registered_faces"
    trainer_dir = tmp_path / "trainer"
    trainer_path = trainer_dir / "trainer.yml"
    users_file = tmp_path / "users.json"
    memory_dir = tmp_path / "memory"
    settings_file = tmp_path / "settings.json"

    for name, value in (
        ("SAMPLES_DIR", samples),
        ("INTRUDERS_DIR", intruders),
        ("REGISTERED_FACES_DIR", registered_faces),
        ("TRAINER_DIR", trainer_dir),
        ("TRAINER_PATH", trainer_path),
        ("USERS_FILE", users_file),
        ("MEMORY_DIR", memory_dir),
        ("SETTINGS_FILE", settings_file),
    ):
        monkeypatch.setattr(config, name, value)

    samples.mkdir()
    intruders.mkdir()
    (registered_faces / "user").mkdir(parents=True)
    trainer_dir.mkdir()
    memory_dir.mkdir()
    settings_file.write_text('{"USER_NAME": "Test"}', encoding="utf-8")
    users_file.write_text('{"1": "Test"}', encoding="utf-8")
    trainer_path.write_text("model", encoding="utf-8")
    (samples / "face.jpg").write_bytes(b"sample")
    (intruders / "failed.jpg").write_bytes(b"snapshot")
    (registered_faces / "user" / "face.jpg").write_bytes(b"face")
    (memory_dir / "long_term.json").write_text('{"facts": []}', encoding="utf-8")

    reset_all_face_data()

    assert not trainer_path.exists()
    assert list(samples.iterdir()) == []
    assert list(intruders.iterdir()) == []
    assert list(registered_faces.iterdir()) == []
    assert users_file.read_text(encoding="utf-8") == "{}"
    assert settings_file.exists()
    assert (memory_dir / "long_term.json").exists()


def test_face_reset_cli_cancels_without_exact_confirmation(monkeypatch):
    monkeypatch.setattr(config, "FACE_AUTH_ENABLED", False)
    monkeypatch.setattr("builtins.input", lambda prompt: "yes")

    assert _run_cli_reset() == 1
