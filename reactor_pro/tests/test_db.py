from backend import db


def test_sqlite_save_and_load(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "USE_POSTGRES", False)
    monkeypatch.setattr(db, "SQLITE_FILE", tmp_path / "t.db")
    db.init()
    first, second = db.save({"a": 1}), db.save({"a": 2})
    assert db.get(first) == {"id": first, "a": 1}
    assert [r["id"] for r in db.recent()] == [second, first]
    assert db.get(999) is None
