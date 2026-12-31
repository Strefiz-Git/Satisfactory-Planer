"""Ponto de entrada da aplicação."""
import sys
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

if __package__ in (None, ""):  # permite "python app/main.py" e o PyInstaller
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import appearance, custom_themes, i18n  # noqa: E402
from app.data_loader import GameData  # noqa: E402
from app.ui import theme  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402
from app.ui.theme_actions import use  # noqa: E402


def _translate_qt(application) -> None:
    """Botões Sim/Não e janelas do próprio Qt na língua escolhida."""
    name = {"es": "qtbase_es"}.get(i18n.current)      # o Qt não traz pt_PT
    translator = QTranslator(application)
    if name and translator.load(name, QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        application.installTranslator(translator)


def main() -> int:
    application = QApplication(sys.argv)
    application.setStyle("Fusion")
    i18n.set_language(appearance.load_language())
    _translate_qt(application)
    custom_themes.load_all()
    theme.set_scale(appearance.load_scale())
    use(application, appearance.load())
    if getattr(sys, "frozen", False):
        icon_path = Path(sys._MEIPASS) / "app" / "resources" / "icon.png"
    else:
        icon_path = Path(__file__).resolve().parent / "resources" / "icon.png"
    if icon_path.is_file():
        application.setWindowIcon(QIcon(str(icon_path)))
    try:
        data = GameData()
    except (OSError, ValueError, KeyError) as error:
        QMessageBox.critical(None, i18n.tr("Dados em falta"),
                             i18n.tr("Não consegui ler a pasta data/ ao lado da aplicação.\n{error}",
                                     error=error))
        return 1
    window = MainWindow(data)
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
