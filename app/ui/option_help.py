"""Botão redondo «i» e a explicação de cada campo do separador Options."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QToolButton, QWidget

from ..i18n import help_text, tr

HELP = {
    "tier": "Último tier de Milestones que já desbloqueaste (0 a 9). Só são usadas as receitas "
            "dos milestones até este tier. Também recebes um aviso se o belt ou o miner "
            "escolhido ainda não estiver desbloqueado.",
    "shards": "Power Shards que aceitas pôr em cada máquina (0 a 3). Cada um permite mais 50% "
              "de clock, até 250% com 3: menos máquinas, mas mais energia.\n\nNão tem efeito "
              "com «Sem overclock» ligado (está ligado por omissão).",
    "sloops": "Somersloops por máquina (0 a 4, limitado aos espaços de cada máquina). Aumentam "
              "a produção sem gastar mais ingredientes; com todos os espaços cheios duplica, "
              "e a energia fica 4 vezes maior.",
    "floor_size": "Tamanho máximo de cada andar da Planta, em foundations (8 m cada).\n\n"
                  "Largura: «Automática» deixa a app escolher.\nComprimento: 12 por omissão, "
                  "no mínimo 4. Menor dá mais andares. «Automática» (0) prefere andares "
                  "com lados até 1,5 para 1 e, entre esses, menos andares.\n\nSe não couber, a app mostra o mais pequeno "
                  "que conseguiu e avisa.",
    "max_floors": "Número máximo de andares da Planta; 1 põe tudo no mesmo andar. Se não "
                  "couber com o comprimento escolhido, os andares ficam mais compridos e "
                  "aparece um aviso. «Sem limite» deixa o comprimento mandar.",
    "belt": "O melhor conveyor belt que vais usar. Nenhuma ligação passa do seu caudal; se "
            "for preciso, há mais máquinas ou mais belts.",
    "pipe": "A melhor pipeline que vais usar: Mk1 leva 300 m³/min e Mk2 leva 600 m³/min.",
    "optimise": "O que o cálculo tenta poupar quando há várias receitas possíveis.\n\n"
                "Recursos: menos matéria-prima.\nMáquinas: menos máquinas.\nEnergia: menos MW."
                "\nMenos splitters: compara as três anteriores e escolhe a que tem menos "
                "junções.\n\nSem receitas alternativas, o resultado costuma ser o mesmo.",
    "layout": "Manifold: splitters em linha. Ocupa pouco, mas demora a encher e a "
              "estabilizar.\n\nBalancer exato: divide por igual desde o início, com muito "
              "mais splitters. Os fluidos não têm balancer, e em casos demasiado grandes é "
              "usado um manifold (aparece um aviso).\n\nMuda a rede calculada: peças, "
              "ligações e checklist.",
    "cost_multiplier": "A definição do teu jogo que multiplica os ingredientes das receitas. "
                       "1 é o normal. Aceita decimais (1,5). Tem de ser maior que 0.",
    "energy_multiplier": "A definição do teu jogo que multiplica o consumo de energia. 1 é o "
                         "normal. Só muda os MW. Tem de ser maior que 0.",
    "mam": "Liga se já fizeste as pesquisas no MAM, para o cálculo poder usar as receitas que "
           "elas desbloqueiam. Sem isto, alguns itens não podem ser produzidos.",
    "smart_splitter": "Liga se já tens o Smart Splitter. No manifold, quando sobra um material "
                      "sólido, é usado para enviar o excesso (overflow) para a saída de sobras.",
    "no_overclock": "Mantém todas as máquinas a 100% de clock, no máximo. Ignora os Power "
                    "Shards.",
    "integer_outputs": "Tenta escolher os clocks para cada máquina produzir um número inteiro "
                       "por minuto. Pode precisar de mais máquinas.",
    "alternates": "Marca as receitas alternativas que já desbloqueaste nos Hard Drives. O "
                  "cálculo só usa as marcadas, e só quando ajudam o objetivo de «Otimizar por».",
    "import": "Atualiza os dados da app a partir do ficheiro en-US.json da tua instalação do "
              "jogo (pasta CommunityResources/Docs). Útil depois de uma atualização do jogo.",
}


def info(name: str, title: str) -> QToolButton:
    button = QToolButton(text="i")
    button.setObjectName(f"info_{name}")
    button.setFixedSize(18, 18)
    button.setCursor(Qt.PointingHandCursor)
    button.setToolTip(tr("O que é «{title}»?", title=title))
    button.setProperty("info", True)             # o estilo vem do tema
    button.clicked.connect(lambda: QMessageBox.information(button.window(), title,
                                                          help_text(name, HELP[name])))
    return button


def with_info(name: str, title: str, widget=None) -> QWidget:
    """«i» seguido do título ou do próprio widget."""
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(info(name, title))
    layout.addWidget(widget or QLabel(title, wordWrap=True), 1)
    return row
