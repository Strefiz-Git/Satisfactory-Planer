"""Janela do F1: a lista dos atalhos que existem."""
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHeaderView, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout)

from ..i18n import tr
from . import theme

SHORTCUTS = (
    ("Ctrl+N", "Novo projeto (modo Produtos)"),
    ("Ctrl+O", "Abrir projeto (modo Produtos)"),
    ("Ctrl+S", "Guardar projeto (modo Produtos)"),
    ("Ctrl+Enter", "Calcular no modo ativo"),
    ("F1", "Mostrar esta lista"),
    ("Ctrl+K", "Abrir o Codex"),
    ("Alt+← / Alt+→", "Voltar ou avançar no Codex"),
    ("Shift+F10", "Abrir no Codex o item com o foco"),
    ("Tab / Shift+Tab", "Passar ao campo seguinte ou anterior"),
    ("Space / Enter", "Carregar no botão com o foco"),
    ("Esc", "Fechar a ajuda ou a janela aberta"),
    ("+ / -", "Aproximar ou afastar o Grafo e a Planta"),
    ("0", "Ajustar o Grafo e a Planta à janela"),
    ("← ↑ → ↓", "Deslocar o Grafo, a Planta ou o texto"),
)


class ShortcutsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Atalhos de teclado"))
        self.list = QTreeWidget(rootIsDecorated=False)
        self.list.setHeaderLabels([tr("Tecla"), tr("O que faz")])
        self.list.setAccessibleName(tr("Atalhos de teclado"))
        for key, action in SHORTCUTS:
            QTreeWidgetItem(self.list, [key, tr(action)])
        self.list.header().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.list.setCurrentItem(self.list.topLevelItem(0))
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.button(QDialogButtonBox.Close).setText(tr("Fechar"))
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.list)
        layout.addWidget(buttons)
        area = self.screen().availableGeometry()
        self.resize(min(theme.px(480), area.width() - 32), min(theme.px(420), area.height() - 48))
