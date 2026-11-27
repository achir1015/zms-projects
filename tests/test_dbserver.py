"""內建資料庫：同一個資料夾絕不能同時開兩個 mariadbd。"""
import os

import pytest

from zp.dbserver import LocalDatabaseServer, datadir_server_pids
from zp.settings import Settings


def test_detects_running_server_by_pid_file(server):
    """測試資料庫正在跑：它的資料夾會被判定為「使用中」。"""
    assert datadir_server_pids(server.datadir)


def test_ignores_stale_and_foreign_pid_files(tmp_path):
    (tmp_path / "dead.pid").write_text("999999")                  # 已經不存在的程式
    (tmp_path / "me.pid").write_text(str(os.getpid()))            # 存在但不是 mariadbd
    (tmp_path / "junk.pid").write_text("abc")
    assert datadir_server_pids(str(tmp_path)) == []


def test_second_server_waits_instead_of_using_another_port(server, monkeypatch):
    """資料夾已被使用、而且登不進去（例如上一個視窗正在關閉）時，不可以換連接埠另開一份。"""
    st = Settings(port=server.port, password="wrong-password", database=server.database,
                  mariadb_bin=server.mariadb_bin, datadir=server.datadir)
    monkeypatch.setattr(Settings, "save", lambda self: None)
    srv = LocalDatabaseServer(st)
    monkeypatch.setattr(srv, "_wait_datadir_free", lambda seconds: False)
    with pytest.raises(RuntimeError, match="還在執行中"):
        srv.start()
    assert st.port == server.port and srv.proc is None
