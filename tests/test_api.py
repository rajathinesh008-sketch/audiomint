"""End-to-end API tests that exercise the real nine-stage pipeline."""

from __future__ import annotations

import csv
import io

from .conftest import siren_sequence, tone, wav_bytes


def test_upload_runs_pipeline_and_builds_report(client, account, completed_job):
    headers, _ = account
    job_id = completed_job

    job_response = client.get(f"/api/jobs/{job_id}", headers=headers)
    assert job_response.status_code == 200
    job = job_response.json()
    assert job["job"]["status"] == "completed"
    assert job["job"]["progress"] == 100
    assert job["job"]["stage"] == "completed"
    assert job["result_ready"] is True

    response = client.get(f"/api/jobs/{job_id}/result", headers=headers)
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["status"] == "completed"
    assert report["audio"]["title"] == "Pytest siren sequence"

    analysis = report["analysis"]
    for key in (
        "transcript",
        "speech_segments",
        "speakers",
        "sound_events",
        "music",
        "acoustic",
        "sources",
        "context",
        "risk",
        "warnings",
        "engines",
    ):
        assert key in analysis

    assert analysis["engines"]["preprocessing"] == "numpy-dsp"
    assert analysis["engines"]["speech_recognition"] == "unavailable"
    assert analysis["transcript"] == ""
    assert any("heuristic mode" in warning for warning in analysis["warnings"])

    assert analysis["acoustic"]["duration_seconds"] > 7
    assert analysis["acoustic"]["sample_rate"] == 16_000
    assert analysis["speakers"]["count"] >= 1
    assert analysis["sound_events"]["events"]
    labels = {item["label"] for item in analysis["sound_events"]["top_labels"]}
    assert labels & {"siren", "alarm", "scream", "crash", "gunshot"}

    assert analysis["music"]["engine"] in {"numpy-dsp", "librosa"}
    assert analysis["sources"]["stems"]
    assert len(analysis["sources"]["stems"]) == 4
    assert analysis["sources"]["engine"] == "dsp-filter-fallback"

    risk = analysis["risk"]
    assert risk["score"] >= 41, risk
    assert risk["severity"] in {"WARNING", "CRITICAL"}
    assert risk["category"] in {"Medical", "Police", "Fire/Rescue", "General"}
    assert risk["risk_factors"]
    assert risk["evidence"]
    assert risk["bands"]["CRITICAL"] == "71-100"

    emergency = report["emergency"]
    assert emergency["severity"] == risk["severity"]
    assert emergency["notification_mode"] == "simulation"
    assert emergency["notification_status"] == "simulated"
    assert emergency["acknowledged"] is False


def test_waveform_and_audio_download(client, account, completed_job):
    headers, _ = account
    report = client.get(f"/api/jobs/{completed_job}/result", headers=headers).json()
    audio_id = report["job"]["audio_id"]

    waveform = client.get(f"/api/audio/{audio_id}/waveform?buckets=200", headers=headers)
    assert waveform.status_code == 200
    body = waveform.json()
    assert body["sample_rate"] == 16_000
    assert body["duration_seconds"] > 7
    assert len(body["envelope"]) == 200
    assert all({"min", "max", "rms"} <= set(point) for point in body["envelope"])

    audio = client.get(f"/api/audio/{audio_id}/file", headers=headers)
    assert audio.status_code == 200
    assert audio.headers["content-type"].startswith("audio/")
    assert audio.content[:4] == b"RIFF"

    metadata = client.get(f"/api/audio/{audio_id}", headers=headers)
    assert metadata.status_code == 200
    assert metadata.json()["audio"]["source"] == "upload"


def test_stems_are_available_and_downloadable(client, account, completed_job):
    headers, _ = account
    stems = client.get(f"/api/jobs/{completed_job}/stems", headers=headers)
    assert stems.status_code == 200
    body = stems.json()
    assert body["mode"] == "4stem"
    names = {stem["name"] for stem in body["stems"]}
    assert names == {"vocals", "drums", "bass", "other"}

    for stem in body["stems"]:
        download = client.get(
            f"/api/jobs/{completed_job}/stems/{stem['name']}", headers=headers
        )
        assert download.status_code == 200
        assert download.content[:4] == b"RIFF"

    missing = client.get(f"/api/jobs/{completed_job}/stems/unknown", headers=headers)
    assert missing.status_code == 404


def test_history_list_and_detail(client, account, completed_job):
    headers, _ = account
    history = client.get("/api/history", headers=headers)
    assert history.status_code == 200
    body = history.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["job_id"] == completed_job
    assert item["status"] == "completed"
    assert item["result_id"]
    assert item["event_id"]
    assert item["severity"] in {"WARNING", "CRITICAL"}

    detail = client.get(f"/api/history/{completed_job}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["analysis"]["risk"]["score"] == item["risk_score"]


def test_csv_and_json_exports(client, account, completed_job):
    headers, _ = account
    csv_response = client.get(f"/api/export/{completed_job}.csv", headers=headers)
    assert csv_response.status_code == 200
    assert csv_response.headers["content-type"].startswith("text/csv")
    assert "attachment" in csv_response.headers["content-disposition"]
    rows = list(csv.reader(io.StringIO(csv_response.text)))
    assert len(rows) == 2
    header = rows[0]
    assert "risk_score" in header
    assert "severity" in header
    assert "sound_events" in header
    record = dict(zip(header, rows[1]))
    assert record["filename"] == "siren.wav"
    assert int(record["risk_score"]) >= 41

    json_response = client.get(f"/api/export/{completed_job}.json", headers=headers)
    assert json_response.status_code == 200
    assert json_response.headers["content-type"].startswith("application/json")
    exported = json_response.json()
    assert exported["analysis"]["risk"]["score"] == int(record["risk_score"])

    unsupported = client.get(f"/api/export/{completed_job}.xml", headers=headers)
    assert unsupported.status_code == 400


def test_emergency_acknowledge_and_manual_notification(client, account, completed_job):
    headers, _ = account
    report = client.get(f"/api/jobs/{completed_job}/result", headers=headers).json()
    event_id = report["emergency"]["id"]

    fetched = client.get(f"/api/emergency/{event_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["emergency"]["id"] == event_id

    by_job = client.get(f"/api/emergency/by-job/{completed_job}", headers=headers)
    assert by_job.status_code == 200

    acknowledged = client.post(f"/api/emergency/{event_id}/acknowledge", headers=headers)
    assert acknowledged.status_code == 200
    assert acknowledged.json()["emergency"]["acknowledged"] is True

    sent = client.post(
        f"/api/notifications/{event_id}/send",
        json={"channels": ["email"], "mode": "simulation", "message": "Operator note."},
        headers=headers,
    )
    assert sent.status_code == 200
    notification = sent.json()["notification"]
    assert notification["status"] == "simulated"
    assert notification["channels"][0]["channel"] == "email"
    assert sent.json()["emergency"]["notification_status"] == "simulated"

    test_send = client.post(
        "/api/notifications/test",
        json={"channels": ["email", "sms"], "mode": "simulation"},
        headers=headers,
    )
    assert test_send.status_code == 200
    assert test_send.json()["notification"]["status"] == "simulated"


def test_users_cannot_access_each_others_data(client, account, second_account, completed_job):
    _, _ = account
    other_headers, _ = second_account

    assert client.get(f"/api/jobs/{completed_job}", headers=other_headers).status_code == 404
    assert (
        client.get(f"/api/jobs/{completed_job}/result", headers=other_headers).status_code
        == 404
    )
    assert (
        client.get(f"/api/export/{completed_job}.csv", headers=other_headers).status_code
        == 404
    )
    assert (
        client.get(f"/api/emergency/by-job/{completed_job}", headers=other_headers).status_code
        == 404
    )
    assert client.delete(f"/api/history/{completed_job}", headers=other_headers).status_code == 404

    own_history = client.get("/api/history", headers=other_headers).json()
    assert own_history["total"] == 0


def test_recording_upload_and_rerun(client, account):
    headers, _ = account
    response = client.post(
        "/api/audio/record",
        files={"file": ("microphone.wav", wav_bytes(tone(440.0, 2.5)), "audio/wav")},
        data={"title": "Browser recording"},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["audio"]["source"] == "recording"
    audio_id = body["audio"]["id"]

    rerun = client.post("/api/jobs", json={"audio_id": audio_id}, headers=headers)
    assert rerun.status_code == 201
    job_id = rerun.json()["job"]["id"]

    import time

    deadline = time.time() + 60
    while time.time() < deadline:
        job = client.get(f"/api/jobs/{job_id}", headers=headers).json()["job"]
        if job["status"] in {"completed", "failed"}:
            break
        time.sleep(0.2)
    assert job["status"] == "completed", job

    report = client.get(f"/api/jobs/{job_id}/result", headers=headers).json()
    assert report["audio"]["source"] == "recording"
    assert report["audio"]["title"] == "Browser recording"


def test_upload_validation(client, account):
    headers, _ = account
    unsupported = client.post(
        "/api/audio/upload",
        files={"file": ("notes.txt", b"not audio", "text/plain")},
        headers=headers,
    )
    assert unsupported.status_code == 400

    empty = client.post(
        "/api/audio/upload",
        files={"file": ("empty.wav", b"", "audio/wav")},
        headers=headers,
    )
    assert empty.status_code == 400

    garbage = client.post(
        "/api/audio/upload",
        files={"file": ("garbage.wav", b"this is not a wave file", "audio/wav")},
        headers=headers,
    )
    assert garbage.status_code == 400


def test_delete_history_removes_the_job(client, account, completed_job):
    headers, _ = account
    response = client.delete(f"/api/history/{completed_job}", headers=headers)
    assert response.status_code == 200
    assert client.get(f"/api/jobs/{completed_job}", headers=headers).status_code == 404
    assert client.get("/api/history", headers=headers).json()["total"] == 0


def test_result_is_not_ready_for_an_unknown_job(client, account):
    headers, _ = account
    assert client.get("/api/jobs/9999", headers=headers).status_code == 404
    assert client.get("/api/jobs/9999/result", headers=headers).status_code == 404
    assert client.get("/api/jobs/9999/stems", headers=headers).status_code == 404


def test_siren_fixture_is_deterministic():
    first = siren_sequence()
    second = siren_sequence()
    assert first.shape == second.shape
    assert (first == second).all()
