import importlib
import os
import sys
import types
from unittest.mock import patch


def _ensure_ipywidgets():
    try:
        importlib.import_module('ipywidgets')
    except ModuleNotFoundError:
        iw = types.ModuleType('ipywidgets')

        class Layout:
            def __init__(self, **kwargs):
                self.display = kwargs.get('display', None)
                self.children = []
                self.grid_template_areas = kwargs.get('grid_template_areas', '')
                for key, val in kwargs.items():
                    setattr(self, key, val)

        class Widget:
            def __init__(self, *args, **kwargs):
                self.layout = kwargs.get('layout', Layout())
                if 'value' in kwargs:
                    self.value = kwargs['value']
                else:
                    self._value = None
                self.options = kwargs.get('options', [])
                self.disabled = kwargs.get('disabled', False)
                self.description = kwargs.get('description', '')
                self.rows = kwargs.get('rows', 0)
                self.children = kwargs.get('children', [])

            def observe(self, handler, names=None):
                pass

            def unobserve(self, handler, names=None):
                pass

            def on_click(self, handler):
                pass

        class ValueWidget:
            pass

        for name in ('Dropdown', 'Text', 'Select', 'Button', 'HTML', 'GridBox', 'Box', 'HBox', 'VBox'):
            setattr(iw, name, Widget)
        iw.ValueWidget = ValueWidget
        iw.Layout = Layout
        sys.modules['ipywidgets'] = iw


def _load_ipyfilechooser():
    _ensure_ipywidgets()
    from ipyfilechooser import FileChooser
    from ipyfilechooser.utils import get_drive_letters, normalize_path
    return FileChooser, get_drive_letters, normalize_path


def test_normalize_path_does_not_call_realpath(tmp_path):
    _, _, normalize_path = _load_ipyfilechooser()
    with patch('os.path.realpath', side_effect=PermissionError('Access is denied')):
        assert normalize_path(str(tmp_path)) == os.path.abspath(str(tmp_path))


def test_normalize_path_resolves_parent_segments(tmp_path):
    _, _, normalize_path = _load_ipyfilechooser()
    subdir = tmp_path / 'sub'
    subdir.mkdir()
    assert normalize_path(os.path.join(str(subdir), os.pardir)) == os.path.abspath(str(tmp_path))


def test_get_drive_letters_does_not_call_realpath():
    _, get_drive_letters, _ = _load_ipyfilechooser()

    def fake_exists(path):
        return path in ('C:', 'Z:')

    with patch('sys.platform', 'win32'), patch('os.path.exists', side_effect=fake_exists):
        with patch('os.path.realpath', side_effect=PermissionError('Access is denied')):
            assert get_drive_letters() == [os.path.abspath('C:\\'), os.path.abspath('Z:\\')]


def test_filechooser_navigation_does_not_call_realpath(tmp_path):
    FileChooser, _, _ = _load_ipyfilechooser()
    subdir = tmp_path / 'sub'
    subdir.mkdir()

    with patch('os.path.realpath', side_effect=PermissionError('Access is denied')):
        fc = FileChooser(str(tmp_path))
        fc._show_dialog()
        fc._on_dircontent_select({'new': fc._map_name_to_disp['sub']})
        assert fc._pathlist.value == os.path.abspath(str(subdir))
        fc._on_dircontent_select({'new': fc._map_name_to_disp[os.pardir]})
        assert fc._pathlist.value == os.path.abspath(str(tmp_path))
