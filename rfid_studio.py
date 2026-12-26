import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import serial
import serial.tools.list_ports


BAUD_RATE = 115200
MAX_TEXT_LENGTH = 16


class RFIDApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("RFID Studio")
        self.root.geometry("760x620")
        self.root.minsize(720, 580)

        self.serial_connection: serial.Serial | None = None
        self.listener_running = False

        self.configure_styles()
        self.build_ui()
        self.refresh_ports()

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    def configure_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background="#111827")
        style.configure("Card.TFrame", background="#1F2937")
        style.configure(
            "Title.TLabel",
            background="#111827",
            foreground="#F9FAFB",
            font=("Segoe UI", 24, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background="#111827",
            foreground="#9CA3AF",
            font=("Segoe UI", 10),
        )
        style.configure(
            "CardTitle.TLabel",
            background="#1F2937",
            foreground="#F9FAFB",
            font=("Segoe UI", 13, "bold"),
        )
        style.configure(
            "CardText.TLabel",
            background="#1F2937",
            foreground="#D1D5DB",
            font=("Segoe UI", 10),
        )
        style.configure(
            "Status.TLabel",
            background="#1F2937",
            foreground="#93C5FD",
            font=("Segoe UI", 11, "bold"),
        )
        style.configure(
            "Primary.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 10),
        )
        style.configure(
            "Secondary.TButton",
            font=("Segoe UI", 10),
            padding=(12, 9),
        )
        style.configure(
            "TCombobox",
            padding=7,
        )
        style.configure(
            "TEntry",
            padding=9,
        )

    def build_ui(self) -> None:
        self.root.configure(bg="#111827")

        outer = ttk.Frame(self.root)
        outer.pack(fill="both", expand=True, padx=24, pady=20)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 18))

        ttk.Label(
            header,
            text="RFID Studio",
            style="Title.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            header,
            text="Read and write MIFARE Classic cards using ESP32 + RC522",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        connection_card = ttk.Frame(outer, style="Card.TFrame", padding=16)
        connection_card.pack(fill="x", pady=(0, 14))

        ttk.Label(
            connection_card,
            text="Connection",
            style="CardTitle.TLabel",
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))

        ttk.Label(
            connection_card,
            text="COM Port",
            style="CardText.TLabel",
        ).grid(row=1, column=0, sticky="w", padx=(0, 8))

        self.port_box = ttk.Combobox(
            connection_card,
            state="readonly",
            width=18,
        )
        self.port_box.grid(row=1, column=1, sticky="ew", padx=(0, 8))

        ttk.Button(
            connection_card,
            text="Refresh",
            style="Secondary.TButton",
            command=self.refresh_ports,
        ).grid(row=1, column=2, padx=(0, 8))

        self.connect_button = ttk.Button(
            connection_card,
            text="Connect",
            style="Primary.TButton",
            command=self.toggle_connection,
        )
        self.connect_button.grid(row=1, column=3)

        self.connection_status = ttk.Label(
            connection_card,
            text="? Disconnected",
            style="Status.TLabel",
        )
        self.connection_status.grid(
            row=2,
            column=0,
            columnspan=4,
            sticky="w",
            pady=(12, 0),
        )

        connection_card.columnconfigure(1, weight=1)

        content = ttk.Frame(outer)
        content.pack(fill="both", expand=True)

        left = ttk.Frame(content)
        left.pack(side="left", fill="both", expand=True, padx=(0, 7))

        right = ttk.Frame(content)
        right.pack(side="right", fill="both", expand=True, padx=(7, 0))

        write_card = ttk.Frame(left, style="Card.TFrame", padding=16)
        write_card.pack(fill="x", pady=(0, 14))

        ttk.Label(
            write_card,
            text="Write Text",
            style="CardTitle.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            write_card,
            text="Maximum 16 ASCII characters",
            style="CardText.TLabel",
        ).pack(anchor="w", pady=(4, 10))

        self.text_entry = ttk.Entry(
            write_card,
            font=("Segoe UI", 14),
        )
        self.text_entry.pack(fill="x")
        self.text_entry.bind("<KeyRelease>", self.update_counter)

        self.counter_label = ttk.Label(
            write_card,
            text="0 / 16",
            style="CardText.TLabel",
        )
        self.counter_label.pack(anchor="e", pady=(6, 10))

        ttk.Button(
            write_card,
            text="Write to Card",
            style="Primary.TButton",
            command=self.write_card,
        ).pack(fill="x")

        read_card = ttk.Frame(left, style="Card.TFrame", padding=16)
        read_card.pack(fill="x")

        ttk.Label(
            read_card,
            text="Read Card",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        ttk.Button(
            read_card,
            text="Read Saved Text",
            style="Primary.TButton",
            command=self.read_text,
        ).pack(fill="x", pady=(0, 8))

        ttk.Button(
            read_card,
            text="Read UID",
            style="Secondary.TButton",
            command=self.read_uid,
        ).pack(fill="x")

        result_card = ttk.Frame(right, style="Card.TFrame", padding=16)
        result_card.pack(fill="x", pady=(0, 14))

        ttk.Label(
            result_card,
            text="Result",
            style="CardTitle.TLabel",
        ).pack(anchor="w")

        self.result_value = tk.Label(
            result_card,
            text="Connect your ESP32 to begin.",
            bg="#1F2937",
            fg="#F9FAFB",
            font=("Segoe UI", 15, "bold"),
            wraplength=330,
            justify="left",
        )
        self.result_value.pack(anchor="w", pady=(14, 4))

        self.help_value = tk.Label(
            result_card,
            text="Arduino Serial Monitor must remain closed.",
            bg="#1F2937",
            fg="#9CA3AF",
            font=("Segoe UI", 9),
            wraplength=330,
            justify="left",
        )
        self.help_value.pack(anchor="w")

        log_card = ttk.Frame(right, style="Card.TFrame", padding=16)
        log_card.pack(fill="both", expand=True)

        top_log = ttk.Frame(log_card, style="Card.TFrame")
        top_log.pack(fill="x")

        ttk.Label(
            top_log,
            text="Activity Log",
            style="CardTitle.TLabel",
        ).pack(side="left")

        ttk.Button(
            top_log,
            text="Clear",
            style="Secondary.TButton",
            command=self.clear_log,
        ).pack(side="right")

        self.log_box = tk.Text(
            log_card,
            height=15,
            bg="#0F172A",
            fg="#D1D5DB",
            insertbackground="#F9FAFB",
            relief="flat",
            font=("Consolas", 9),
            state="disabled",
            padx=10,
            pady=10,
        )
        self.log_box.pack(fill="both", expand=True, pady=(12, 0))

    def refresh_ports(self) -> None:
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_box["values"] = ports

        if ports:
            current = self.port_box.get()
            if current not in ports:
                self.port_box.current(0)
        else:
            self.port_box.set("")

        self.add_log("Ports refreshed.")

    def toggle_connection(self) -> None:
        if self.serial_connection and self.serial_connection.is_open:
            self.disconnect()
        else:
            self.connect()

    def connect(self) -> None:
        port = self.port_box.get()

        if not port:
            messagebox.showwarning(
                "No COM port",
                "Connect the ESP32 and select its COM port.",
            )
            return

        try:
            self.serial_connection = serial.Serial(
                port=port,
                baudrate=BAUD_RATE,
                timeout=0.3,
                write_timeout=1,
            )

            time.sleep(2)
            self.serial_connection.reset_input_buffer()

            self.listener_running = True
            threading.Thread(
                target=self.listen_loop,
                daemon=True,
            ).start()

            self.connection_status.config(text=f"? Connected to {port}")
            self.connect_button.config(text="Disconnect")
            self.result_value.config(text="Connected and ready.")
            self.help_value.config(text="Choose Read UID, Read Saved Text, or Write.")
            self.add_log(f"Connected to {port}.")

            self.send_command("PING")

        except serial.SerialException as error:
            messagebox.showerror(
                "Connection failed",
                f"Could not open {port}.\n\n{error}\n\n"
                "Close Arduino Serial Monitor and try again.",
            )

    def disconnect(self) -> None:
        self.listener_running = False

        if self.serial_connection:
            try:
                self.serial_connection.close()
            except serial.SerialException:
                pass

        self.serial_connection = None
        self.connection_status.config(text="? Disconnected")
        self.connect_button.config(text="Connect")
        self.result_value.config(text="Disconnected.")
        self.help_value.config(text="Connect the ESP32 to continue.")
        self.add_log("Disconnected.")

    def send_command(self, command: str) -> bool:
        if not self.serial_connection or not self.serial_connection.is_open:
            messagebox.showwarning(
                "Not connected",
                "Connect the ESP32 first.",
            )
            return False

        try:
            self.serial_connection.reset_input_buffer()
            self.serial_connection.write(f"{command}\n".encode("utf-8"))
            self.serial_connection.flush()
            self.add_log(f"> {command}")
            return True

        except serial.SerialException as error:
            messagebox.showerror("Serial error", str(error))
            return False

    def write_card(self) -> None:
        text = self.text_entry.get().strip()

        if not text:
            messagebox.showwarning("No text", "Enter text before writing.")
            return

        if len(text) > MAX_TEXT_LENGTH:
            messagebox.showerror(
                "Text too long",
                "Use 16 characters or fewer.",
            )
            return

        if not text.isascii():
            messagebox.showerror(
                "Unsupported text",
                "Use normal English letters, numbers, and symbols only.",
            )
            return

        if self.send_command(f"WRITE:{text}"):
            self.show_waiting("Place the card on the reader and hold it still.")

    def read_text(self) -> None:
        if self.send_command("READ"):
            self.show_waiting("Place the written card on the reader.")

    def read_uid(self) -> None:
        if self.send_command("UID"):
            self.show_waiting("Place any compatible RFID card on the reader.")

    def show_waiting(self, text: str) -> None:
        self.result_value.config(text="Waiting for card.")
        self.help_value.config(text=text)

    def update_counter(self, _event=None) -> None:
        length = len(self.text_entry.get())
        self.counter_label.config(text=f"{length} / {MAX_TEXT_LENGTH}")

    def listen_loop(self) -> None:
        while self.listener_running:
            try:
                if self.serial_connection and self.serial_connection.in_waiting:
                    line = (
                        self.serial_connection.readline()
                        .decode("utf-8", errors="replace")
                        .strip()
                    )

                    if line:
                        self.root.after(0, self.process_response, line)

            except serial.SerialException:
                self.root.after(0, self.connection_lost)
                break

            time.sleep(0.03)

    def process_response(self, response: str) -> None:
        self.add_log(response)

        if response == "READY":
            self.result_value.config(text="ESP32 is ready.")
            self.help_value.config(text="Choose an action.")

        elif response == "PONG":
            self.result_value.config(text="Connection verified.")
            self.help_value.config(text="ESP32 and software are communicating.")

        elif response == "PLACE_CARD":
            self.result_value.config(text="Place card now.")
            self.help_value.config(text="Hold it flat on the RC522 antenna.")

        elif response == "WRITE_SUCCESS":
            self.result_value.config(text="Write successful.")
            self.help_value.config(text="Remove the card before reading again.")
            messagebox.showinfo("Success", "Text was written and verified.")

        elif response.startswith("DATA:"):
            text = response[5:]
            self.result_value.config(text=text if text else "(Blank)")
            self.help_value.config(text="Saved text read from block 4.")

        elif response.startswith("UID:"):
            uid = response[4:]
            self.result_value.config(text=uid)
            self.help_value.config(text="Card UID read successfully.")

        elif response == "REMOVE_CARD":
            self.help_value.config(text="Remove the card before the next action.")

        elif response.startswith("ERROR:"):
            friendly = self.friendly_error(response)
            self.result_value.config(text="Operation failed.")
            self.help_value.config(text=friendly)
            messagebox.showerror("RFID error", friendly)

    def friendly_error(self, response: str) -> str:
        error = response.replace("ERROR:", "", 1)

        messages = {
            "CARD_TIMEOUT": "No card was detected within 15 seconds.",
            "TEXT_TOO_LONG": "The text is longer than 16 characters.",
            "EMPTY_TEXT": "Enter some text before writing.",
            "NOT_MIFARE_CLASSIC": "This card is not a MIFARE Classic card.",
            "VERIFY_FAILED": "Writing finished, but verification failed.",
            "UNKNOWN_COMMAND": "The ESP32 received an unknown command.",
        }

        for key, message in messages.items():
            if error.startswith(key):
                return message

        return error.replace("_", " ").title()

    def connection_lost(self) -> None:
        self.listener_running = False
        self.serial_connection = None
        self.connection_status.config(text="? Connection lost")
        self.connect_button.config(text="Connect")
        self.result_value.config(text="Connection lost.")
        self.help_value.config(text="Reconnect the ESP32.")
        self.add_log("Connection lost.")

    def add_log(self, message: str) -> None:
        self.log_box.config(state="normal")
        timestamp = time.strftime("%H:%M:%S")
        self.log_box.insert("end", f"[{timestamp}] {message}\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    def clear_log(self) -> None:
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")

    def close_app(self) -> None:
        self.disconnect()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    RFIDApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()