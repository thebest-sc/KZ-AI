import tkinter as tk
from tkinter import messagebox, filedialog
import urllib.request
import urllib.parse
import json
import threading
import os
import sys
import uuid
import time
import zipfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

# ==================================================
# KZ AI v11 - LIGHTWEIGHT FILE READER
# ==================================================

MODEL = "qwen2.5:7b"
OLLAMA_URL = "http://localhost:11434/api/chat"

SYSTEM_PROMPT = """
Sen KZ AI adlı bir yapay zekasın.
Kullanıcıyla doğal, samimi ve anlaşılır Türkçe konuş.
Dil bilgisi kurallarına dikkat et.
Gereksiz uzun cevaplar verme.
Kullanıcıya yardımcı ol.
İnternetten gelen bilgileri kaynak bağlantılarıyla belirt.
"""

# ---------------- RENKLER ----------------

BG = "#17191e"
SIDEBAR = "#20232a"
PANEL = "#252a33"
INPUT_BG = "#2b303a"
BLUE = "#1685e8"
BLUE_HOVER = "#2998ff"
TEXT = "#f4f6fa"
MUTED = "#a3adbb"
GREEN = "#39c978"
RED = "#ff6262"

# ---------------- DOSYA SİSTEMİ ----------------

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CHAT_DIR = os.path.join(BASE_DIR, "chats")
os.makedirs(CHAT_DIR, exist_ok=True)

chats = {}
current_chat = None
online = False
busy = False

selected_file = None
selected_file_text = ""

streaming_message = None
streaming_chat_id = None


# ---------------- SOHBET SİSTEMİ ----------------

def chat_file(chat_id):
    return os.path.join(CHAT_DIR, chat_id + ".json")


def save_chat(chat_id):
    if chat_id not in chats:
        return

    try:
        with open(
            chat_file(chat_id),
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                chats[chat_id],
                file,
                ensure_ascii=False,
                indent=4
            )
    except Exception as error:
        print("Sohbet kaydedilemedi:", error)


def load_chats():
    for filename in os.listdir(CHAT_DIR):
        if not filename.endswith(".json"):
            continue

        try:
            path = os.path.join(CHAT_DIR, filename)

            with open(
                path,
                "r",
                encoding="utf-8"
            ) as file:
                data = json.load(file)

            if "messages" not in data:
                data["messages"] = []

            chats[filename[:-5]] = data

        except Exception:
            pass


def refresh_chat_list():
    for widget in chat_list_frame.winfo_children():
        widget.destroy()

    for chat_id, data in reversed(list(chats.items())):
        title = data.get("title", "Yeni sohbet")
        selected = chat_id == current_chat

        button = tk.Button(
            chat_list_frame,
            text="  " + title[:25],
            anchor="w",
            bg="#343b48" if selected else SIDEBAR,
            fg=TEXT,
            activebackground="#343b48",
            activeforeground=TEXT,
            relief="flat",
            bd=0,
            font=("Segoe UI", 10),
            padx=10,
            pady=10,
            cursor="hand2",
            command=lambda cid=chat_id: select_chat(cid)
        )

        button.pack(
            fill="x",
            padx=8,
            pady=2
        )


def new_chat():
    global current_chat

    if busy:
        return

    chat_id = str(uuid.uuid4())

    chats[chat_id] = {
        "title": "Yeni sohbet",
        "messages": []
    }

    current_chat = chat_id

    save_chat(chat_id)
    refresh_chat_list()
    show_chat()


def select_chat(chat_id):
    global current_chat

    if busy:
        return

    current_chat = chat_id

    refresh_chat_list()
    show_chat()


def delete_chat():
    global current_chat

    if current_chat is None or busy:
        return

    answer = messagebox.askyesno(
        "KZ AI",
        "Bu sohbeti silmek istiyor musun?"
    )

    if not answer:
        return

    path = chat_file(current_chat)

    if os.path.exists(path):
        os.remove(path)

    del chats[current_chat]
    current_chat = None

    if chats:
        current_chat = list(chats.keys())[-1]
        refresh_chat_list()
        show_chat()
    else:
        new_chat()


# ---------------- MESAJ GÖRÜNÜMÜ ----------------

def clear_messages():
    for widget in messages_frame.winfo_children():
        widget.destroy()


def show_chat():
    global streaming_message, streaming_chat_id

    clear_messages()

    streaming_message = None
    streaming_chat_id = None

    if current_chat not in chats:
        return

    messages = chats[current_chat]["messages"]

    if not messages:
        welcome = tk.Frame(
            messages_frame,
            bg=BG
        )

        welcome.pack(
            fill="both",
            expand=True,
            pady=100
        )

        tk.Label(
            welcome,
            text="Merhaba!",
            font=("Segoe UI", 28, "bold"),
            bg=BG,
            fg=TEXT
        ).pack()

        tk.Label(
            welcome,
            text="Sohbet et veya bir dosya ekleyip içeriğini sor.",
            font=("Segoe UI", 12),
            bg=BG,
            fg=MUTED
        ).pack(pady=10)

    for msg in messages:
        create_message(
            msg["role"],
            msg.get("display", msg["content"])
        )

    root.after(100, scroll_bottom)


def copy_text_to_clipboard(text):
    try:
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()

        status_label.config(
            text="● KOPYALANDI",
            fg=GREEN
        )

        root.after(1800, update_status)

    except tk.TclError:
        messagebox.showerror(
            "Kopyalama",
            "Metin panoya kopyalanamadı."
        )


def update_message_height(body):
    """
    Mesajın gerçek satır sayısını hesaplar.
    Uzun mesajların tek satırda kalmasını engeller.
    """

    try:
        body.configure(state="normal")
        body.update_idletasks()

        result = body.count(
            "1.0",
            "end-1c",
            "-displaylines"
        )

        if result:
            lines = max(1, int(result[0]))
        else:
            lines = 1

        body.configure(
            height=lines,
            state="disabled"
        )

    except tk.TclError:
        pass


def create_message(role, content):
    global streaming_message, streaming_chat_id

    is_user = role == "user"

    outer = tk.Frame(
        messages_frame,
        bg=BG
    )

    outer.pack(
        fill="x",
        padx=25,
        pady=9
    )

    bubble = tk.Frame(
        outer,
        bg="#174d80" if is_user else PANEL,
        padx=15,
        pady=10
    )

    bubble.pack(
        side="right" if is_user else "left",
        anchor="e" if is_user else "w"
    )

    name = "Sen" if is_user else "KZ AI"

    tk.Label(
        bubble,
        text=name,
        font=("Segoe UI", 9, "bold"),
        bg=bubble["bg"],
        fg="#75baff" if is_user else "#62b5ff"
    ).pack(anchor="w")

    # Mesaj metni
    body = tk.Text(
        bubble,
        height=1,
        width=65,
        wrap="word",
        bg=bubble["bg"],
        fg=TEXT,
        font=("Segoe UI", 11),
        relief="flat",
        bd=0,
        highlightthickness=0,
        padx=0,
        pady=5,
        cursor="xterm",
        exportselection=False
    )

    body.insert("1.0", content)

    body.pack(
        fill="x",
        anchor="w"
    )

    # Mesaj yüksekliğini doğru hesapla
    root.after(
        20,
        lambda widget=body: update_message_height(widget)
    )

    # Ctrl+C ile seçili metni kopyala
    def copy_selection(event=None):
        try:
            selected = body.get(
                "sel.first",
                "sel.last"
            )
        except tk.TclError:
            return "break"

        copy_text_to_clipboard(selected)
        return "break"

    body.bind("<Control-c>", copy_selection)
    body.bind("<Control-C>", copy_selection)

    # Sağ tık menüsü
    menu = tk.Menu(
        body,
        tearoff=0
    )

    menu.add_command(
        label="Kopyala",
        command=lambda: copy_text_to_clipboard(
            body.get("sel.first", "sel.last")
            if body.tag_ranges("sel")
            else body.get("1.0", "end-1c")
        )
    )

    menu.add_command(
        label="Tümünü seç",
        command=lambda: (
            body.configure(state="normal"),
            body.tag_add("sel", "1.0", "end-1c"),
            body.configure(state="disabled")
        )
    )

    body.bind(
        "<Button-3>",
        lambda event: menu.tk_popup(
            event.x_root,
            event.y_root
        )
    )

    # Kopyala düğmesi
    copy_button = tk.Button(
        bubble,
        text="⧉ Kopyala",
        command=lambda widget=body:
            copy_text_to_clipboard(
                widget.get("1.0", "end-1c")
            ),
        bg=bubble["bg"],
        fg=MUTED,
        activebackground=bubble["bg"],
        activeforeground=TEXT,
        relief="flat",
        bd=0,
        font=("Segoe UI", 9),
        cursor="hand2"
    )

    copy_button.pack(
        anchor="e",
        pady=(3, 0)
    )

    return body


def scroll_bottom():
    canvas.update_idletasks()
    canvas.yview_moveto(1.0)


# ---------------- İNTERNET KONTROLÜ ----------------

def check_internet():
    addresses = [
        "https://www.google.com",
        "https://www.cloudflare.com",
        "https://example.com"
    ]

    for address in addresses:
        try:
            request = urllib.request.Request(
                address,
                headers={"User-Agent": "KZ-AI/11.0"}
            )

            with urllib.request.urlopen(
                request,
                timeout=5
            ):
                return True

        except Exception:
            continue

    return False


def connection_worker():
    global online

    while True:
        online = check_internet()

        try:
            root.after(0, update_status)
        except RuntimeError:
            break

        time.sleep(15)


def update_status():
    if online:
        status_label.config(
            text="● ONLINE",
            fg=GREEN
        )

        search_check.config(state="normal")

    else:
        status_label.config(
            text="● OFFLINE",
            fg=RED
        )

        search_check.config(state="disabled")
        search_var.set(False)


# ---------------- WEB ARAMASI ----------------

class SearchParser(HTMLParser):
    def __init__(self):
        super().__init__()

        self.results = []
        self.current = None
        self.capture = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "")

        if "result__a" in classes:
            self.current = {
                "title": "",
                "url": attrs.get("href", ""),
                "snippet": ""
            }

            self.capture = "title"

        elif "result__snippet" in classes and self.current:
            self.capture = "snippet"

    def handle_data(self, data):
        if self.current and self.capture:
            self.current[self.capture] += data

    def handle_endtag(self, tag):
        if self.capture == "title" and self.current:
            self.capture = None

        elif self.capture == "snippet" and self.current:
            self.results.append(self.current)
            self.current = None
            self.capture = None


def web_search(query):
    url = (
        "https://html.duckduckgo.com/html/?q="
        + urllib.parse.quote(query)
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(
        request,
        timeout=10
    ) as response:

        html = response.read().decode(
            "utf-8",
            errors="ignore"
        )

    parser = SearchParser()
    parser.feed(html)

    results = []

    for item in parser.results[:5]:
        if item.get("title") and item.get("url"):
            results.append(
                f"Başlık: {item['title']}\n"
                f"Özet: {item.get('snippet', '')}\n"
                f"Bağlantı: {item['url']}"
            )

    return "\n\n".join(results)


# ---------------- DOSYA OKUMA ----------------

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_TEXT_CHARS = 60000


def read_selected_file(path):
    extension = os.path.splitext(path)[1].lower()
    size = os.path.getsize(path)

    if size > MAX_FILE_BYTES:
        raise ValueError("Dosya 8 MB sınırını aşıyor.")

    if extension == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise RuntimeError(
                "PDF okumak için terminalde şu komutu çalıştır:\n"
                "python -m pip install pypdf"
            )

        reader = PdfReader(path)
        pages = []

        for page in reader.pages:
            pages.append(page.extract_text() or "")

        content = "\n\n".join(pages)

    elif extension == ".docx":
        with zipfile.ZipFile(path, "r") as archive:
            xml_data = archive.read("word/document.xml")

        root_xml = ET.fromstring(xml_data)

        ns = {
            "w": "http://schemas.openxmlformats.org/"
                 "wordprocessingml/2006/main"
        }

        paragraphs = []

        for paragraph in root_xml.findall(".//w:p", ns):
            parts = [
                node.text or ""
                for node in paragraph.findall(".//w:t", ns)
            ]

            paragraphs.append("".join(parts))

        content = "\n".join(paragraphs)

    elif extension in {
        ".txt", ".md", ".py", ".cpp", ".c", ".h", ".hpp",
        ".json", ".csv", ".html", ".htm", ".css", ".js",
        ".xml", ".yaml", ".yml", ".ini", ".log", ".sql",
        ".bat", ".ps1"
    }:
        with open(
            path,
            "r",
            encoding="utf-8-sig",
            errors="replace"
        ) as file:
            content = file.read()

    else:
        raise ValueError(
            "Bu dosya türü desteklenmiyor.\n"
            "TXT, PDF, DOCX, Python, C++, JSON, CSV ve "
            "benzeri metin dosyaları seç."
        )

    content = content.strip()

    if not content:
        raise ValueError(
            "Dosyadan okunabilir metin çıkarılamadı."
        )

    if len(content) > MAX_TEXT_CHARS:
        content = (
            content[:MAX_TEXT_CHARS]
            + "\n\n[Dosya metni 60.000 karakterde sınırlandı.]"
        )

    return content


def attach_file():
    global selected_file, selected_file_text

    path = filedialog.askopenfilename(
        title="KZ AI'ya dosya ekle",
        filetypes=[
            (
                "Desteklenen dosyalar",
                "*.txt *.pdf *.docx *.md *.py *.cpp *.c *.h *.hpp "
                "*.json *.csv *.html *.css *.js *.xml *.yaml *.yml "
                "*.ini *.log *.sql *.bat *.ps1"
            ),
            ("Tüm dosyalar", "*.*")
        ]
    )

    if not path:
        return

    try:
        content = read_selected_file(path)

        selected_file = path
        selected_file_text = content

        attachment_label.config(
            text="📎 " + os.path.basename(path),
            fg="#75baff"
        )

    except Exception as error:
        selected_file = None
        selected_file_text = ""

        attachment_label.config(
            text="Dosya eklenmedi",
            fg=MUTED
        )

        messagebox.showerror(
            "Dosya okunamadı",
            str(error)
        )


def remove_attachment():
    global selected_file, selected_file_text

    selected_file = None
    selected_file_text = ""

    attachment_label.config(
        text="Dosya eklenmedi",
        fg=MUTED
    )


# ---------------- MESAJ GÖNDERME ----------------

def send_message(event=None):
    global busy, selected_file, selected_file_text

    if busy or current_chat is None:
        return "break"

    text = input_box.get(
        "1.0",
        tk.END
    ).strip()

    if not text:
        return "break"

    use_search = search_var.get()

    if use_search and not online:
        messagebox.showwarning(
            "KZ AI",
            "Web araması için internet bağlantısı gerekli."
        )

        return "break"

    input_box.delete(
        "1.0",
        tk.END
    )

    chat = chats[current_chat]

    if not chat["messages"]:
        chat["title"] = text[:25]
        refresh_chat_list()

    display_text = text
    model_text = text

    if selected_file and selected_file_text:
        filename = os.path.basename(selected_file)

        display_text += f"\n\n📎 Dosya: {filename}"

        model_text += (
            f"\n\n[Eklenen dosya: {filename}]\n"
            "Aşağıdaki dosya içeriğini, kullanıcının isteği "
            "doğrultusunda incele.\n\n"
            + selected_file_text
        )

        remove_attachment()

    chat["messages"].append({
        "role": "user",
        "content": model_text,
        "display": display_text
    })

    save_chat(current_chat)
    show_chat()

    busy = True

    send_button.config(
        state="disabled",
        text="Bekle..."
    )

    threading.Thread(
        target=generate_response,
        args=(current_chat, text, use_search),
        daemon=True
    ).start()

    return "break"


# ---------------- YAPAY ZEKA CEVABI ----------------

def generate_response(chat_id, user_text, use_search):
    global busy

    try:
        extra_context = ""

        if use_search:
            root.after(
                0,
                lambda: status_label.config(
                    text="● ARANIYOR...",
                    fg="#ffaa33"
                )
            )

            try:
                results = web_search(user_text)

                if results:
                    extra_context = (
                        "\n\nİnternet arama sonuçları:\n"
                        + results
                    )
                else:
                    extra_context = (
                        "\n\nAramada sonuç bulunamadı."
                    )

            except Exception as error:
                extra_context = (
                    "\n\nWeb araması başarısız oldu: "
                    + str(error)
                )

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT + extra_context
            }
        ]

        for msg in chats[chat_id]["messages"]:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })

        payload = {
            "model": MODEL,
            "messages": messages,
            "stream": True
        }

        request = urllib.request.Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json"
            }
        )

        response_text = ""

        with urllib.request.urlopen(
            request,
            timeout=300
        ) as response:

            for line in response:
                if not line.strip():
                    continue

                data = json.loads(line)

                part = data.get(
                    "message", {}
                ).get("content", "")

                if part:
                    response_text += part

                    root.after(
                        0,
                        lambda p=part, cid=chat_id:
                            stream_response(p, cid)
                    )

        chats[chat_id]["messages"].append({
            "role": "assistant",
            "content": response_text
        })

        save_chat(chat_id)

    except Exception as error:
        error_text = "\n\nHata: " + str(error)

        chats[chat_id]["messages"].append({
            "role": "assistant",
            "content": error_text
        })

        save_chat(chat_id)

        root.after(
            0,
            lambda: show_chat()
            if current_chat == chat_id else None
        )

    finally:
        busy = False

        root.after(
            0,
            finish_response
        )


def stream_response(part, chat_id):
    global streaming_message, streaming_chat_id

    if current_chat != chat_id:
        return

    if streaming_message is None:
        streaming_chat_id = chat_id

        streaming_message = create_message(
            "assistant",
            ""
        )

    try:
        streaming_message.configure(
            state="normal"
        )

        streaming_message.insert(
            "end",
            part
        )

        update_message_height(
            streaming_message
        )

        streaming_message.configure(
            state="disabled"
        )

        scroll_bottom()

    except tk.TclError:
        pass


def finish_response():
    global streaming_message, streaming_chat_id

    streaming_message = None
    streaming_chat_id = None

    send_button.config(
        state="normal",
        text="Gönder"
    )

    update_status()


# ---------------- ARAYÜZ ----------------

root = tk.Tk()

root.title("KZ AI")
root.geometry("1050x700")
root.minsize(700, 500)
root.configure(bg=BG)

try:
    root.iconbitmap(
        os.path.join(BASE_DIR, "kz_ai.ico")
    )
except Exception:
    pass


# ---------------- SOL MENÜ ----------------

main = tk.Frame(
    root,
    bg=BG
)

main.pack(
    fill="both",
    expand=True
)

sidebar = tk.Frame(
    main,
    bg=SIDEBAR,
    width=245
)

sidebar.pack(
    side="left",
    fill="y"
)

sidebar.pack_propagate(False)


# Logo

logo_frame = tk.Frame(
    sidebar,
    bg=SIDEBAR
)

logo_frame.pack(
    fill="x",
    padx=17,
    pady=22
)

tk.Label(
    logo_frame,
    text="KZ",
    bg=BLUE,
    fg="white",
    font=("Segoe UI", 17, "bold"),
    width=3,
    pady=5
).pack(side="left")

tk.Label(
    logo_frame,
    text="KZ AI",
    bg=SIDEBAR,
    fg=TEXT,
    font=("Segoe UI", 19, "bold")
).pack(
    side="left",
    padx=10
)


# Yeni sohbet

new_button = tk.Button(
    sidebar,
    text="＋   Yeni sohbet",
    command=new_chat,
    bg=BLUE,
    fg="white",
    activebackground=BLUE_HOVER,
    activeforeground="white",
    relief="flat",
    bd=0,
    font=("Segoe UI", 11, "bold"),
    cursor="hand2",
    pady=12
)

new_button.pack(
    fill="x",
    padx=12,
    pady=(5, 15)
)


# Sohbet geçmişi

tk.Label(
    sidebar,
    text="SOHBET GEÇMİŞİ",
    bg=SIDEBAR,
    fg=MUTED,
    font=("Segoe UI", 9, "bold")
).pack(
    anchor="w",
    padx=18,
    pady=(5, 8)
)

chat_list_frame = tk.Frame(
    sidebar,
    bg=SIDEBAR
)

chat_list_frame.pack(
    fill="both",
    expand=True
)


# Sohbet silme

delete_button = tk.Button(
    sidebar,
    text="⌫   Sohbeti sil",
    command=delete_chat,
    bg=SIDEBAR,
    fg=MUTED,
    activebackground=PANEL,
    activeforeground=TEXT,
    relief="flat",
    bd=0,
    font=("Segoe UI", 10),
    cursor="hand2",
    pady=12
)

delete_button.pack(
    fill="x",
    padx=12,
    pady=10
)


# ---------------- SAĞ ALAN ----------------

right = tk.Frame(
    main,
    bg=BG
)

right.pack(
    side="right",
    fill="both",
    expand=True
)


# Üst başlık

top_bar = tk.Frame(
    right,
    bg=PANEL,
    height=58
)

top_bar.pack(fill="x")
top_bar.pack_propagate(False)

tk.Label(
    top_bar,
    text="Sohbet",
    bg=PANEL,
    fg=TEXT,
    font=("Segoe UI", 13, "bold")
).pack(
    side="left",
    padx=20
)

status_label = tk.Label(
    top_bar,
    text="● BAĞLANIYOR...",
    bg=PANEL,
    fg="#ffaa33",
    font=("Segoe UI", 10, "bold")
)

status_label.pack(
    side="right",
    padx=20
)


# ---------------- MESAJ KANVASI ----------------

chat_container = tk.Frame(
    right,
    bg=BG
)

chat_container.pack(
    fill="both",
    expand=True,
    padx=8,
    pady=8
)

canvas = tk.Canvas(
    chat_container,
    bg=BG,
    highlightthickness=0
)

scrollbar = tk.Scrollbar(
    chat_container,
    orient="vertical",
    command=canvas.yview
)

messages_frame = tk.Frame(
    canvas,
    bg=BG
)

window_id = canvas.create_window(
    (0, 0),
    window=messages_frame,
    anchor="nw"
)


def update_scroll_region(event=None):
    canvas.configure(
        scrollregion=canvas.bbox("all")
    )


def resize_messages(event):
    canvas.itemconfigure(
        window_id,
        width=event.width
    )


messages_frame.bind(
    "<Configure>",
    update_scroll_region
)

canvas.bind(
    "<Configure>",
    resize_messages
)

canvas.configure(
    yscrollcommand=scrollbar.set
)

canvas.pack(
    side="left",
    fill="both",
    expand=True
)

scrollbar.pack(
    side="right",
    fill="y"
)


# ---------------- MESAJ YAZMA ALANI ----------------

bottom = tk.Frame(
    right,
    bg=BG
)

bottom.pack(
    fill="x",
    padx=18,
    pady=(5, 18)
)

input_panel = tk.Frame(
    bottom,
    bg=INPUT_BG,
    padx=10,
    pady=9
)

input_panel.pack(fill="x")


# Dosya ekleme satırı

attachment_row = tk.Frame(
    bottom,
    bg=BG
)

attachment_row.pack(
    fill="x",
    pady=(6, 0)
)

attach_button = tk.Button(
    attachment_row,
    text="📎 Dosya ekle",
    command=attach_file,
    bg=PANEL,
    fg=TEXT,
    activebackground="#343b48",
    activeforeground=TEXT,
    relief="flat",
    bd=0,
    font=("Segoe UI", 9),
    cursor="hand2",
    padx=10,
    pady=6
)

attach_button.pack(side="left")

remove_file_button = tk.Button(
    attachment_row,
    text="Kaldır",
    command=remove_attachment,
    bg=BG,
    fg=MUTED,
    activebackground=BG,
    activeforeground=TEXT,
    relief="flat",
    bd=0,
    font=("Segoe UI", 9),
    cursor="hand2"
)

remove_file_button.pack(
    side="left",
    padx=5
)

attachment_label = tk.Label(
    attachment_row,
    text="Dosya eklenmedi",
    bg=BG,
    fg=MUTED,
    font=("Segoe UI", 9),
    anchor="w"
)

attachment_label.pack(
    side="left",
    padx=8
)


# Web araması

search_var = tk.BooleanVar(value=False)

search_check = tk.Checkbutton(
    bottom,
    text="Bu mesaj için internette ara",
    variable=search_var,
    bg=BG,
    fg=MUTED,
    selectcolor=PANEL,
    activebackground=BG,
    activeforeground=TEXT,
    font=("Segoe UI", 9)
)

search_check.pack(
    anchor="w",
    pady=(5, 8)
)


# Mesaj kutusu

input_box = tk.Text(
    input_panel,
    height=3,
    bg=INPUT_BG,
    fg=TEXT,
    insertbackground="white",
    font=("Segoe UI", 11),
    wrap="word",
    relief="flat",
    bd=0
)

input_box.pack(
    side="left",
    fill="both",
    expand=True,
    padx=5,
    pady=5
)


# Gönder düğmesi

send_button = tk.Button(
    input_panel,
    text="➤",
    command=send_message,
    bg=BLUE,
    fg="white",
    activebackground=BLUE_HOVER,
    activeforeground="white",
    relief="flat",
    bd=0,
    font=("Segoe UI", 17, "bold"),
    cursor="hand2",
    width=3,
    height=1
)

send_button.pack(
    side="right",
    padx=5
)

input_box.bind(
    "<Return>",
    send_message
)


# ---------------- BAŞLAT ----------------

load_chats()

if chats:
    current_chat = list(chats.keys())[-1]
    refresh_chat_list()
    show_chat()
else:
    new_chat()

threading.Thread(
    target=connection_worker,
    daemon=True
).start()

root.mainloop()
