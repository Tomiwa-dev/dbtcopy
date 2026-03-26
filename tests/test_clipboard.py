from unittest.mock import patch, MagicMock

from dbtcopy.clipboard import copy_to_clipboard, detect_clipboard_tool


class TestDetectClipboardTool:
    def test_detects_pbcopy(self):
        with patch("dbtcopy.clipboard.shutil.which") as mock_which:
            mock_which.side_effect = lambda name: "/usr/bin/pbcopy" if name == "pbcopy" else None
            result = detect_clipboard_tool()
            assert result == ["pbcopy"]

    def test_detects_xclip(self):
        with patch("dbtcopy.clipboard.shutil.which") as mock_which:
            mock_which.side_effect = lambda name: "/usr/bin/xclip" if name == "xclip" else None
            result = detect_clipboard_tool()
            assert result == ["xclip", "-selection", "clipboard"]

    def test_detects_wl_copy(self):
        with patch("dbtcopy.clipboard.shutil.which") as mock_which:
            mock_which.side_effect = lambda name: "/usr/bin/wl-copy" if name == "wl-copy" else None
            result = detect_clipboard_tool()
            assert result == ["wl-copy"]

    def test_detects_clip_exe(self):
        with patch("dbtcopy.clipboard.shutil.which") as mock_which:
            mock_which.side_effect = lambda name: "/mnt/c/Windows/system32/clip.exe" if name == "clip.exe" else None
            result = detect_clipboard_tool()
            assert result == ["clip.exe"]

    def test_returns_none_when_no_tool(self):
        with patch("dbtcopy.clipboard.shutil.which", return_value=None):
            result = detect_clipboard_tool()
            assert result is None

    def test_priority_order(self):
        """pbcopy should be detected first even if other tools exist."""
        with patch("dbtcopy.clipboard.shutil.which") as mock_which:
            mock_which.side_effect = lambda name: f"/usr/bin/{name}"
            result = detect_clipboard_tool()
            assert result == ["pbcopy"]


class TestCopyToClipboard:
    def test_copies_text_successfully(self):
        with patch("dbtcopy.clipboard.detect_clipboard_tool", return_value=["pbcopy"]):
            with patch("dbtcopy.clipboard.subprocess.run") as mock_run:
                result = copy_to_clipboard("SELECT 1")
                assert result is True
                mock_run.assert_called_once_with(
                    ["pbcopy"],
                    input=b"SELECT 1",
                    check=True,
                )

    def test_falls_back_to_stdout_when_no_tool(self, capsys):
        with patch("dbtcopy.clipboard.detect_clipboard_tool", return_value=None):
            result = copy_to_clipboard("SELECT 1")
            assert result is False
            captured = capsys.readouterr()
            assert "SELECT 1" in captured.out
            assert "Warning" in captured.err
