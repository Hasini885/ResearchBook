"""Tệp báo lỗi: đủ thông tin để chẩn đoán, không lộ key / mật khẩu / nội dung tài liệu."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from app.services import autotitle, report


def test_redact_known_key_shapes_and_values():
    secrets = ["my-custom-gateway-key-123"]
    text = ("Authorization: Bearer abcdef1234567890 sk-proj-AAAAAAAAAAAAAAAAAAAAAAAA AIzaSyA1234567890123456789012345678 "
            "xai-ABCDEFGHIJKLMNOPQRSTUVWX gsk_ABCDEFGHIJKLMNOPQRSTUVWX api_key=hunter2hunter2 password: 'p@ssw0rd!!' "
            "gọi cổng my-custom-gateway-key-123 bởi ban@example.com")
    out = report.redact(text, secrets)
    for leaked in ("abcdef1234567890", "sk-proj-AAAA", "AIzaSyA", "xai-ABCD", "gsk_ABCD", "hunter2", "p@ssw0rd",
                   "my-custom-gateway-key-123", "ban@example.com"):
        assert leaked not in out, leaked
    assert "api_key=" in out and "[email]" in out and report.REDACTED in out


def test_redacts_home_folder_and_real_env_values(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "zz-weird-format-secret-value")
    out = report.redact(f"đọc {Path.home() / 'Documents'} với zz-weird-format-secret-value")
    assert str(Path.home()) not in out and "~" in out and "zz-weird-format-secret-value" not in out


def test_report_has_sections_but_no_document_content(client):
    nid = client.post("/api/notebooks", json={"title": "Bí mật quốc gia"}).json()["id"]
    try:
        client.post(f"/api/notebooks/{nid}/sources/text", json={"title": "Hồ sơ mật", "text": "Nội dung tuyệt mật XYZ " * 20})
        os.environ["XAI_API_KEY"] = "xai-TESTSECRETVALUE12345678"
        logging.getLogger("researchbook.test").warning("gọi API với key xai-TESTSECRETVALUE12345678")
        r = client.get("/api/system/report")
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/plain")
        assert "attachment" in r.headers["content-disposition"] and ".txt" in r.headers["content-disposition"]
        body = r.text
        for section in ("== Phiên bản ==", "== Hãng AI ==", "== Bộ cài ==", "== Dữ liệu ==", "== Nhật ký gần đây =="):
            assert section in body
        assert "gọi API với key" in body                       # nhật ký gần đây có mặt
        for private in ("TESTSECRETVALUE", "Bí mật quốc gia", "Hồ sơ mật", "tuyệt mật"):
            assert private not in body, private
    finally:
        os.environ["XAI_API_KEY"] = ""
        client.delete(f"/api/notebooks/{nid}")


def test_report_leaves_out_automatic_notebook_names(client, monkeypatch, tmp_path):
    async def fake_title(*_args):
        return "Bệnh án Nguyễn Văn Mẫu"

    # Dòng nhật ký của bản cũ: tên có dấu nháy đơn thì repr() đổi sang dấu nháy kép.
    old_log = tmp_path / "logs" / "researchbook.log"
    old_log.parent.mkdir()
    old_log.write_text(
        "2026-12-20 10:00:00 INFO researchbook.autotitle: Đã tự đặt tên notebook nb1 -> 'Hồ sơ vay của Trần Văn Cũ'\n"
        "2026-12-20 10:00:01 INFO researchbook.autotitle: Đã tự đặt tên notebook nb2 -> \"John Sample's divorce\"\n"
        "2026-12-20 10:00:02 INFO researchbook.test: dòng sau vẫn còn\n", encoding="utf-8")
    monkeypatch.setattr(report, "HOME_DIR", tmp_path)
    monkeypatch.setattr(autotitle, "_generate_title_async", fake_title)
    nid = client.post("/api/notebooks", json={"title": autotitle.UNTITLED_NOTEBOOK}).json()["id"]
    try:
        autotitle._worker(nid, "benh-an.pdf", "Nội dung")
        assert client.get(f"/api/notebooks/{nid}").json()["title"] == "Bệnh án Nguyễn Văn Mẫu"
        body = client.get("/api/system/report").text
        for name in ("Nguyễn Văn Mẫu", "Trần Văn Cũ", "John Sample"):
            assert name not in body, name
        for kept in (f"Đã tự đặt tên notebook {nid}", "Đã tự đặt tên notebook nb1", "Đã tự đặt tên notebook nb2",
                     "dòng sau vẫn còn"):
            assert kept in body, kept
    finally:
        client.delete(f"/api/notebooks/{nid}")
