"""Ponto de entrada da aplicação."""
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

if __package__ in (None, ""):  # permite "python app/main.py" e o PyInstaller
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import appearance  # noqa: E402
from app.data_loader import GameData  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402
from app.ui.theme_actions import use  # noqa: E402


def main() -> int:
    application = QApplication(sys.argv)
    application.setStyle("Fusion")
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
        QMessageBox.critical(None, "Dados em falta",
                             f"Não consegui ler a pasta data/ ao lado da aplicação.\n{error}")
        return 1
    window = MainWindow(data)
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
