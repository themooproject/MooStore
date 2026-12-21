#!/usr/bin/env python3
"""MooStore: loja de Flatpaks do Flathub com tema de vaca."""
import json, math, random, re, shlex, shutil, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

from PyQt5 import sip
from PyQt5.QtCore import Qt, QProcess, QPointF, QObject, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QPainter, QPainterPath, QColor, QPixmap, QPen
from PyQt5.QtWidgets import *

API = "https://flathub.org/api/v2"
REPO = "https://dl.flathub.org/repo/flathub.flatpakrepo"

CATEGORIAS = {
    "🎮 Jogos": ("game", {"Ação": "ActionGame", "Aventura": "AdventureGame", "Arcade": "ArcadeGame",
                         "Quebra-cabeça": "LogicGame", "Estratégia": "StrategyGame", "Emuladores": "Emulator"}),
    "🌐 Internet": ("network", {"Navegadores": "WebBrowser", "Chat": "Chat", "E-mail": "Email"}),
    "🎵 Áudio e vídeo": ("audiovideo", {"Players": "Player", "Música": "Music", "Gravadores": "Recorder"}),
    "🎨 Gráficos": ("graphics", {"Fotografia": "Photography", "Desenho 2D": "2DGraphics", "3D": "3DGraphics"}),
    "💻 Desenvolvimento": ("development", {"IDEs": "IDE", "Depuradores": "Debugger"}),
    "📝 Escritório": ("office", {"Editores de texto": "WordProcessor", "Planilhas": "Spreadsheet"}),
    "🎓 Educação": ("education", {}),
    "🔬 Ciência": ("science", {}),
    "⚙️ Sistema": ("system", {}),
    "🧰 Utilitários": ("utility", {}),
}

ESTILO = """
QWidget { background: #ffffff; color: #1c1a1a; font-size: 14px; }
QLabel { background: transparent; }
QTreeWidget { border: none; border-right: 3px solid #1c1a1a; padding: 12px 8px; font-size: 15px; outline: 0; }
QTreeWidget::item { padding: 8px 4px; }
QTreeWidget::item:hover { background: #ffeef1; }
QTreeWidget::item:selected { background: #1c1a1a; color: white; }
QLineEdit { background: white; border: 4px solid #1c1a1a; border-radius: 27px; padding: 11px 26px; font-size: 18px; }
QLineEdit:focus { border-color: #f27a96; }
QPushButton { background: #ffd23f; border: 2px solid #1c1a1a; border-bottom-width: 5px; border-radius: 12px; padding: 7px 16px; font-weight: bold; }
QPushButton:hover { background: #ffdf74; }
QPushButton:pressed { border-bottom-width: 2px; }
QPushButton:disabled { background: #eeeeee; color: #777777; }
QPushButton#leve { background: white; }
QFrame#card { border: 2px solid #1c1a1a; border-bottom-width: 6px; border-radius: 20px; }
QFrame#card:hover { border-color: #f27a96; }
QProgressBar { border: 2px solid #1c1a1a; border-radius: 9px; height: 16px; text-align: center; }
QProgressBar::chunk { background: #ff9fb3; border-radius: 7px; }
QScrollArea { border: none; }
"""


class Vaca(QWidget):
    """Couro de vaca: manchas irregulares desenhadas por código."""
    def __init__(self, semente):
        super().__init__()
        self.semente = semente

    def paintEvent(self, _):
        r = random.Random(self.semente)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), Qt.white)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1c1a1a"))
        for i, x in enumerate(range(0, self.width() + 150, 150)):
            cx = x + r.randint(-30, 30)
            cy = (0 if i % 2 else self.height()) + r.randint(-20, 20)
            pts = []
            for n in range(10):
                raio = r.randint(28, 68)
                ang = n * math.tau / 10
                pts.append(QPointF(cx + raio * 1.3 * math.cos(ang), cy + raio * math.sin(ang)))
            meios = [(pts[n] + pts[(n + 1) % 10]) / 2 for n in range(10)]
            caminho = QPainterPath(meios[-1])
            for n in range(10):
                caminho.quadTo(pts[n], meios[n])
            p.drawPath(caminho)
        p.fillRect(0, self.height() - 4, self.width(), 4, QColor("#1c1a1a"))


class Logo(QWidget):
    """Cabeça de vaca + nome, numa plaquinha branca."""
    def __init__(self):
        super().__init__()
        self.setFixedSize(270, 76)
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        tinta = QPen(QColor("#1c1a1a"), 3)

        def forma(cor, x, y, w, h):
            p.setPen(tinta)
            p.setBrush(QColor(cor))
            p.drawEllipse(x, y, w, h)

        p.setPen(tinta)
        p.setBrush(Qt.white)
        p.drawRoundedRect(2, 2, 266, 72, 36, 36)
        forma("#1c1a1a", 12, 18, 22, 14)   # orelhas
        forma("#1c1a1a", 56, 18, 22, 14)
        forma("#ffffff", 22, 10, 46, 56)   # cabeça
        forma("#ffb3c3", 25, 42, 40, 24)   # focinho
        for x in (32, 52):
            forma("#1c1a1a", x, 28, 5, 6)  # olhos
            forma("#c4546e", x + 2, 50, 4, 7)
        p.setPen(QColor("#1c1a1a"))
        fonte = p.font()
        fonte.setPixelSize(32)
        fonte.setWeight(87)
        p.setFont(fonte)
        p.drawText(88, 50, "MooStore")


class Rede(QObject):
    """Baixa em segundo plano usando o HTTPS do Python (o do Qt falha em alguns sistemas)."""
    terminou = pyqtSignal(object, object, object)

    def __init__(self, parent):
        super().__init__(parent)
        self.fila = ThreadPoolExecutor(max_workers=8)
        self.terminou.connect(self.entregar)

    def pedir(self, url, funcao, dados=None):
        def trabalho():
            try:
                cabecalhos = {"User-Agent": "MooStore/1.0", "Content-Type": "application/json"}
                pedido = urllib.request.Request(url, data=dados, headers=cabecalhos)
                with urllib.request.urlopen(pedido, timeout=20) as r:
                    self.terminou.emit(funcao, r.read(), None)
            except Exception as erro:
                self.terminou.emit(funcao, None, str(erro))
        self.fila.submit(trabalho)

    @pyqtSlot(object, object, object)
    def entregar(self, funcao, conteudo, erro):
        funcao(conteudo, erro)


class MooStore(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MooStore 🐮")
        self.resize(1100, 720)
        self.net = Rede(self)
        self.tarefas, self.fila, self.atual, self.instalados = {}, [], None, set()
        self.barra, self.rota = None, None
        self.apps, self.pagina, self.busca_atual, self.pedido = [], 1, None, 0

        raiz = QWidget()
        tudo = QVBoxLayout(raiz)
        tudo.setContentsMargins(0, 0, 0, 0)
        tudo.setSpacing(0)

        header = Vaca(12)
        header.setFixedHeight(118)
        h = QHBoxLayout(header)
        h.setContentsMargins(24, 0, 40, 4)
        h.setSpacing(24)
        h.addWidget(Logo())
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Muuuu... que app tu procura? (aperte Enter)")
        self.busca.returnPressed.connect(self.pesquisar)
        h.addWidget(self.busca, 1)
        tudo.addWidget(header)

        corpo = QHBoxLayout()
        self.menu = QTreeWidget()
        self.menu.setHeaderHidden(True)
        self.menu.setFixedWidth(240)
        self.item("⭐ Populares", "/collection/popular")
        for nome, (cat, subs) in CATEGORIAS.items():
            pai = self.item(nome, f"/collection/category/{cat}")
            for sub, chave in subs.items():
                self.item(sub, f"/collection/category/{cat}/subcategories?subcategory={chave}", pai)
        self.item("📦 Instalados", "instalados")
        self.item_downloads = self.item("⬇️ Downloads", "downloads")
        self.menu.itemClicked.connect(self.escolher)
        corpo.addWidget(self.menu)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        corpo.addWidget(self.scroll)
        tudo.addLayout(corpo)
        self.setCentralWidget(raiz)

        if not shutil.which("flatpak"):
            QMessageBox.warning(self, "MooStore", "O flatpak não está instalado no sistema.")
            self.atualizar_instalados()
        else:
            QProcess.execute("flatpak", ["remote-add", "--user", "--if-not-exists", "flathub", REPO])
            self.atualizar_instalados()
        self.escolher(self.menu.topLevelItem(0))

    def item(self, texto, rota, pai=None):
        it = QTreeWidgetItem([texto])
        it.setData(0, Qt.UserRole, rota)
        if pai:
            pai.addChild(it)
        else:
            self.menu.addTopLevelItem(it)
        return it

    def atualizar_instalados(self):
        p = QProcess()
        p.start("flatpak", ["list", "--app", "--columns=application"])
        p.waitForFinished()
        self.instalados = set(bytes(p.readAllStandardOutput()).decode().split())

    # ---------- Flathub ----------
    def escolher(self, it, _=0):
        it.setExpanded(True)
        rota = it.data(0, Qt.UserRole)
        self.apps, self.pagina, self.busca_atual = [], 1, None
        if rota == "downloads":
            self.pedido += 1
            self.rota = rota
            self.mostrar()
        elif rota == "instalados":
            self.pedido += 1
            self.rota = None
            self.atualizar_instalados()
            self.apps = [{"app_id": a, "name": a.split(".")[-1], "summary": a} for a in sorted(self.instalados)]
            self.mostrar()
        else:
            self.rota = rota
            self.carregar()

    def pesquisar(self):
        texto = self.busca.text().strip()
        if texto:
            self.apps, self.busca_atual, self.rota = [], texto, None
            self.menu.clearSelection()
            self.carregar()

    def carregar(self):
        self.pedido += 1
        numero = self.pedido
        self.aviso("Ordenhando o Flathub... 🥛")
        chegou = lambda conteudo, erro: self.chegou(conteudo, erro, numero)
        if self.busca_atual:
            corpo = json.dumps({"query": self.busca_atual}).encode()
            self.net.pedir(API + "/search", chegou, corpo)
        else:
            junta = "&" if "?" in self.rota else "?"
            self.net.pedir(f"{API}{self.rota}{junta}page={self.pagina}&per_page=30", chegou)

    def chegou(self, conteudo, erro, numero):
        if numero != self.pedido:  # o usuário já clicou em outra coisa
            return
        try:
            if erro:
                raise ValueError(erro)
            self.apps += json.loads(conteudo)["hits"]
        except (ValueError, KeyError, TypeError) as falha:
            self.aviso(f"Não consegui falar com o Flathub.\n{falha}")
            return
        self.mostrar()

    # ---------- Tela ----------
    def aviso(self, texto):
        rotulo = QLabel(texto)
        rotulo.setWordWrap(True)
        rotulo.setAlignment(Qt.AlignCenter)
        self.scroll.setWidget(rotulo)

    def mostrar(self):
        if self.rota != "downloads" and not self.apps:
            return self.aviso("Nenhum app nesse pasto. 🌱")
        posicao = self.scroll.verticalScrollBar().value()
        tela = QWidget()
        grade = QGridLayout(tela)
        grade.setContentsMargins(20, 20, 20, 20)
        grade.setSpacing(16)
        if self.rota == "downloads":
            linhas = [self.linha_download(a, t) for a, t in reversed(list(self.tarefas.items()))]
            for i, w in enumerate(linhas or [QLabel("Nenhum download ainda. O curral está calmo. 🌾")]):
                grade.addWidget(w, i, 0, 1, 2)
        else:
            for i, app in enumerate(self.apps):
                grade.addWidget(self.card(app), i // 2, i % 2)
            if self.rota and len(self.apps) >= 30 * self.pagina:
                mais = QPushButton("Carregar mais")
                mais.clicked.connect(self.mais)
                grade.addWidget(mais, grade.rowCount(), 0, 1, 2)
        grade.setColumnStretch(0, 1)
        grade.setColumnStretch(1, 1)
        grade.setRowStretch(grade.rowCount(), 1)
        self.scroll.setWidget(tela)
        self.scroll.verticalScrollBar().setValue(posicao)

    def mais(self):
        self.pagina += 1
        self.carregar()

    def card(self, app):
        appid = app.get("app_id") or app.get("id", "")
        nome = app.get("name", appid)
        card = QFrame(objectName="card")
        v = QVBoxLayout(card)
        v.setContentsMargins(14, 14, 14, 12)
        topo = QHBoxLayout()
        icone = QLabel("🐄")
        icone.setFixedSize(64, 64)
        icone.setAlignment(Qt.AlignCenter)
        topo.addWidget(icone, 0, Qt.AlignTop)
        if app.get("icon"):
            self.baixar_icone(app["icon"], icone)
        textos = QVBoxLayout()
        for texto, estilo in ((nome, "font-size: 17px; font-weight: 800;"), (app.get("summary", ""), "color: #555;")):
            r = QLabel(texto)
            r.setTextFormat(Qt.PlainText)
            r.setWordWrap(True)
            r.setStyleSheet(estilo)
            textos.addWidget(r)
        textos.addStretch()
        topo.addLayout(textos, 1)
        v.addLayout(topo)

        botoes = QHBoxLayout()
        botoes.addStretch()

        def botao(rotulo, funcao=None, leve=False):
            b = QPushButton(rotulo)
            if leve:
                b.setObjectName("leve")
            if funcao:
                b.clicked.connect(lambda: funcao())
            else:
                b.setEnabled(False)
            botoes.addWidget(b)

        estado = self.tarefas.get(appid, {}).get("estado")
        if estado in ("Na fila", "Baixando", "Removendo"):
            botao(estado + "...")
        elif appid in self.instalados:
            botao("Remover", lambda: self.enfileirar(appid, nome, "uninstall"), leve=True)
            botao("Abrir", lambda: QProcess.startDetached("flatpak", ["run", appid]))
        else:
            botao("Instalar", lambda: self.enfileirar(appid, nome, "install"))
        v.addLayout(botoes)
        return card

    def linha_download(self, appid, t):
        caixa = QFrame(objectName="card")
        h = QHBoxLayout(caixa)
        h.setContentsMargins(16, 12, 16, 12)
        rotulo = QLabel(f"{t['nome']}\n{t['estado']}")
        rotulo.setTextFormat(Qt.PlainText)
        h.addWidget(rotulo, 1)
        if t["estado"] in ("Baixando", "Removendo"):
            self.barra = QProgressBar()
            self.atualizar_barra(t)
            h.addWidget(self.barra, 2)
        if t["estado"] in ("Na fila", "Baixando"):
            cancelar = QPushButton("Cancelar", objectName="leve")
            cancelar.clicked.connect(lambda: self.cancelar(appid))
            h.addWidget(cancelar)
        return caixa

    def baixar_icone(self, url, rotulo):
        def pronto(conteudo, erro):
            pix = QPixmap()
            # o card pode já ter sumido da tela
            if not sip.isdeleted(rotulo) and not erro and pix.loadFromData(conteudo):
                rotulo.setPixmap(pix.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        self.net.pedir(url, pronto)

    # ---------- fila de downloads ----------
    def enfileirar(self, appid, nome, acao):
        self.tarefas.pop(appid, None)
        self.tarefas[appid] = {"nome": nome, "acao": acao, "estado": "Na fila", "pct": None}
        self.fila.append(appid)
        self.proximo()

    def proximo(self):
        if not self.atual and self.fila:
            appid = self.fila.pop(0)
            t = self.tarefas[appid]
            if t["acao"] == "install":
                t["estado"] = "Baixando"
                args = ["install", "--user", "-y", "flathub", appid]
            else:
                t["estado"] = "Removendo"
                args = ["uninstall", "-y", appid]
            p = QProcess(self)
            p.setProcessChannelMode(QProcess.MergedChannels)
            self.atual, saida = (appid, p), []

            def ler():
                saida.append(bytes(p.readAll()).decode(errors="replace"))
                achados = re.findall(r"(\d{1,3})%", saida[-1])
                if achados:
                    t["pct"] = min(int(achados[-1]), 100)
                    self.atualizar_barra(t)

            def fim(codigo, status):
                ler()
                if t["estado"] != "Cancelado":
                    ok = codigo == 0 and status == QProcess.NormalExit
                    t["estado"] = "Concluído" if ok else "Deu erro"
                    if not ok:
                        limpo = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", "".join(saida))
                        QMessageBox.warning(self, "Muu... deu erro", limpo[-1200:])
                self.atual = None
                self.atualizar_instalados()
                self.proximo()

            p.readyRead.connect(ler)
            p.finished.connect(fim)
            if shutil.which("script"):
                # o flatpak só mostra porcentagem num terminal; o "script" simula um
                comando = "stty cols 120; flatpak " + " ".join(map(shlex.quote, args))
                p.start("script", ["-qfec", comando, "/dev/null"])
            else:
                p.start("flatpak", args)
        self.atualizar_contador()
        if self.apps or self.rota == "downloads":
            self.mostrar()

    def atualizar_barra(self, t):
        if self.barra and not sip.isdeleted(self.barra):
            self.barra.setRange(0, 0 if t["pct"] is None else 100)
            if t["pct"] is not None:
                self.barra.setValue(t["pct"])

    def atualizar_contador(self):
        n = len(self.fila) + bool(self.atual)
        self.item_downloads.setText(0, f"⬇️ Downloads ({n})" if n else "⬇️ Downloads")

    def cancelar(self, appid):
        self.tarefas[appid]["estado"] = "Cancelado"
        if appid in self.fila:
            self.fila.remove(appid)
            self.atualizar_contador()
            self.mostrar()
        elif self.atual and self.atual[0] == appid:
            self.atual[1].terminate()

    def closeEvent(self, evento):
        if self.atual:
            pergunta = "Tem download em andamento. Fechar vai interromper. Fechar mesmo?"
            if QMessageBox.question(self, "MooStore", pergunta) != QMessageBox.Yes:
                return evento.ignore()
        evento.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(ESTILO)
    janela = MooStore()
    janela.show()
    sys.exit(app.exec_())
