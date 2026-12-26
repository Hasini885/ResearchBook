"""scripts/launcher.py: kiểm tra cổng trước khi khởi động (#199)."""

import importlib.util
import socket
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def launcher():
    spec = importlib.util.spec_from_file_location("rb_launcher", ROOT / "scripts" / "launcher.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("theirs", ["0.0.0.0", "127.0.0.1"])
@pytest.mark.parametrize("ours", ["0.0.0.0", "127.0.0.1", "localhost"])
def test_port_of_another_program_is_not_free(launcher, theirs, ours):
    # Windows cho mở 127.0.0.1:N dù chương trình khác đang nghe cổng N ở mọi địa chỉ.
    with socket.create_server((theirs, 0)) as srv:
        assert launcher.port_free(ours, srv.getsockname()[1]) is False


def test_port_is_free_right_after_the_server_stopped(launcher):
    with socket.create_server(("127.0.0.1", 0)) as srv:
        port = srv.getsockname()[1]
        with socket.create_connection(("127.0.0.1", port)) as client:
            conn, _ = srv.accept()
            conn.close()                      # máy chủ đóng trước: kết nối cũ của nó còn lại ở TIME_WAIT
            assert client.recv(1) == b""
    assert launcher.port_free("127.0.0.1", port) is True


def test_other_errors_are_shown_with_their_reason(launcher, capsys):
    with pytest.raises(SystemExit):
        launcher.port_free("192.0.2.1", 8000)   # địa chỉ dành cho tài liệu (RFC 5737): không máy nào có
    out = "".join(capsys.readouterr())
    assert "192.0.2.1" in out and "8000" in out
