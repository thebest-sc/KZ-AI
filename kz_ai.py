
import tkinter as tk
from tkinter import messagebox
import urllib.request
import urllib.parse
import json
import threading
import os
import sys
import uuid
import time
from html.parser import HTMLParser

# ==================================================
# KZ AI v10 - WINDOWS EDITION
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

# ---------------- SOHBET SİSTEMİ ----------------

def chat_file(chat_id):
    return os.path.join(CHAT_DIR, chat_id + ".json")


def save_chat(chat_id):
    if chat_id not in chats:
        return

    with open(chat_file(chat_id), "w", encoding="utf-8") as f:
        json.dump(
            chats[chat_id],
            f,
            ensure_ascii=False,
            indent=4
        )


def load_chats():
    for filename in os.listdir(CHAT_DIR):
        if not filename.endswith(".json"):
            continue

        try:
            path = os.path.join(CHAT_DIR, filename)

            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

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

        button.pack(fill="x", padx=8, pady=2)


def new_chat():
    global current_chat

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

    if current_chat is None:
        return

    if not messagebox.askyesno(
        "KZ AI",
        "Bu sohbeti silmek istiyor musun?"
    ):
        return

    path = chat_file(current_chat)

    if os.path.exists(path):
        os.remove(path)

    del chats[current_chat]
    current_chat = None

    if chats:
        current_chat = list(chats.keys())[-1]
        show_chat()
        refresh_chat_list()
    else:
        new_chat()


# ---------------- SOHBET GÖRÜNÜMÜ ----------------

def clear_messages():
    for widget in messages_frame.winfo_children():
        widget.destroy()


def show_chat():
    clear_messages()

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
            text="KZ AI ile sohbete başlayabilirsin.",
            font=("Segoe UI", 12),
            bg=BG,
            fg=MUTED
        ).pack(pady=10)

    for msg in messages:
        create_message(msg["role"], msg["content"])

    root.after(100, scroll_bottom)


def create_message(role, content):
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

    if is_user:
        bubble = tk.Frame(
            outer,
            bg="#174d80",
            padx=15,
            pady=12
        )

        bubble.pack(
            side="right",
            anchor="e"
        )

        name = "Sen"

    else:
        bubble = tk.Frame(
            outer,
            bg=PANEL,
            padx=15,
            pady=12
        )

        bubble.pack(
            side="left",
            anchor="w"
        )

        name = "KZ AI"

    tk.Label(
        bubble,
        text=name,
        font=("Segoe UI", 9, "bold"),
        bg=bubble["bg"],
        fg="#75baff" if is_user else "#62b5ff"
    ).pack(anchor="w")

    text = tk.Label(
        bubble,
        text=content,
        font=("Segoe UI", 11),
        bg=bubble["bg"],
        fg=TEXT,
        justify="left",
        anchor="w",
        wraplength=600
    )

    text.pack(
        anchor="w",
        pady=(5, 0)
    )

    return text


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
                headers={"User-Agent": "KZ-AI/10.0"}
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
        result = check_internet()
        online = result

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
                "url": attrs.get("href", "")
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


# ---------------- MESAJ GÖNDERME ----------------

def send_message(event=None):
    global busy

    if busy or current_chat is None:
        return "break"

    text = input_box.get("1.0", tk.END).strip()

    if not text:
        return "break"

    use_search = search_var.get()

    if use_search and not online:
        messagebox.showwarning(
            "KZ AI",
            "Web araması için internet bağlantısı gerekli."
        )
        return "break"

    input_box.delete("1.0", tk.END)

    chat = chats[current_chat]

    if not chat["messages"]:
        chat["title"] = text[:25]
        refresh_chat_list()

    chat["messages"].append({
        "role": "user",
        "content": text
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

            except Exception as e:
                extra_context = (
                    "\n\nWeb araması başarısız oldu: "
                    + str(e)
                )

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT + extra_context
            }
        ]

        for msg in chats[chat_id]["messages"]:
            messages.append(msg)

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

    except Exception as e:
        error_text = "\n\nHata: " + str(e)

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

        root.after(0, finish_response)


def stream_response(part, chat_id):
    if current_chat != chat_id:
        return

    # İlk yanıt parçasında boş sohbet alanını temizle
    if not getattr(stream_response, "started", False):
        stream_response.started = True
        show_chat()

    if not getattr(stream_response, "label", None):
        stream_response.label = create_message(
            "assistant",
            ""
        )

    old = stream_response.label.cget("text")

    stream_response.label.config(
        text=old + part
    )

    root.after(30, scroll_bottom)


def finish_response():
    stream_response.started = False
    stream_response.label = None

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
).pack(side="left", padx=10)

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

# Geçmiş başlığı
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

# Alt menü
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
