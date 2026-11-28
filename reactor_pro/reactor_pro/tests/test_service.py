import pytest

from backend import service


@pytest.fixture(scope="module")
def run():
    return {"id": 1, **service.run_campaign("ei", 3, 1.0, 2.0, 0)}


def test_campaign_shape(run):
    assert len(run["y"]) == service.CFG["n_initial"] + 3
    assert run["y"][run["best"]] == max(run["y"])


def test_summary(run):
    assert service.summary(run)["experiments"] == len(run["y"])


def test_predict(run):
    result = service.predict(run, run["X"][0])
    assert result["std"] >= 0


def test_predict_rejects_out_of_range(run):
    with pytest.raises(ValueError):
        service.predict(run, [999, 10, 1, 1])


def test_model_report():
    report = service.model_report()
    linear, _, engineered = report["models"]
    assert report["train"] == 105 and report["test"] == 45
    assert engineered["RMSE"] < linear["RMSE"]
    assert len(report["parity"]["predicted"]) == 45
