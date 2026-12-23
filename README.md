# 🐮 MooStore

Uma loja de apps Flatpak do [Flathub](https://flathub.org) com tema de vaca, feita em Python e PyQt5.

## O que ela faz

- 🔎 Pesquisa apps no Flathub
- 🗂️ Navega por populares, categorias e subcategorias
- 📥 Instala, abre e remove Flatpaks
- ⬇️ Gerencia downloads com fila, barra de progresso e cancelamento
- 📦 Lista os apps instalados
- 🐄 Header com couro de vaca desenhado por código

## Requisitos

- Linux
- Python 3
- PyQt5
- [Flatpak](https://flatpak.org/setup/)
- `script` (pacote util-linux), opcional, para mostrar a porcentagem dos downloads

Para instalar as dependências:

```bash
# Debian, Ubuntu, Mint
sudo apt install python3-pyqt5 flatpak

# Fedora
sudo dnf install python3-qt5 flatpak

# Arch
sudo pacman -S python-pyqt5 flatpak
```

## Como rodar

```bash
git clone https://github.com/themooproject/MooStore.git
cd MooStore
python3 main.py
```

Ao abrir, a MooStore adiciona o repositório Flathub para o seu usuário, caso ainda não exista. Os apps são instalados no modo `--user`.

## Como usar

1. Escolha uma categoria na esquerda ou digite na barra de pesquisa e aperte **Enter**.
2. Clique em **Instalar** no app que quiser.
3. Acompanhe o progresso em **⬇️ Downloads**.
4. Depois, use **Abrir** ou **Remover** no card do app.

## Licença

Veja o arquivo [LICENSE](LICENSE).
