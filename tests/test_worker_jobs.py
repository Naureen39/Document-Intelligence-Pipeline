from worker.app import jobs


class Recorder:
    def __init__(self, monkeypatch, fail_times=0):
        self.calls = []
        self.fail_times = fail_times
        monkeypatch.setattr(jobs, "mark_processing", lambda job_id: self.calls.append("processing"))
        monkeypatch.setattr(jobs, "mark_completed", lambda job_id, result, summary: self._complete())
        monkeypatch.setattr(jobs, "mark_failed", lambda job_id, error: self.calls.append(("failed", error)))

    def _complete(self):
        if self.fail_times > 0:
            self.fail_times -= 1
            raise RuntimeError("database unavailable")
        self.calls.append("completed")


def test_completes_on_first_attempt(monkeypatch):
    rec = Recorder(monkeypatch)
    sleeps = []
    assert jobs.process_job("j1", "Invoice #A1 Total 5", max_attempts=3, sleep=sleeps.append) is True
    assert rec.calls == ["processing", "completed"]
    assert sleeps == []


def test_retries_then_succeeds(monkeypatch):
    rec = Recorder(monkeypatch, fail_times=2)
    sleeps = []
    assert jobs.process_job("j1", "Invoice #A1 Total 5", max_attempts=3, delay=0.5, sleep=sleeps.append) is True
    assert rec.calls.count("processing") == 3
    assert rec.calls[-1] == "completed"
    assert not any(isinstance(c, tuple) for c in rec.calls)
    assert sleeps == [0.5, 0.5]


def test_marks_failed_after_last_attempt(monkeypatch):
    rec = Recorder(monkeypatch, fail_times=10)
    sleeps = []
    assert jobs.process_job("j1", "Invoice #A1 Total 5", max_attempts=3, sleep=sleeps.append) is False
    failed = [c for c in rec.calls if isinstance(c, tuple)]
    assert len(failed) == 1
    assert "after 3 attempts" in failed[0][1]
    assert len(sleeps) == 2
