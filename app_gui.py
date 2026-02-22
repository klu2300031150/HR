import tkinter as tk
from tkinter import scrolledtext, messagebox, filedialog
from tkinter import font as tkfont
import io
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from bias_detector import (
    detect_bias,
    calculate_bias_score,
    auto_correct_text,
    clean_text,
    read_uploaded_file,
)


class HRBiasDetectorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("HR Bias Detector")
        self.root.geometry("1200x800")
        self.root.config(bg="#f0f0f0")

        # Define fonts
        title_font = tkfont.Font(family="Arial", size=16, weight="bold")
        heading_font = tkfont.Font(family="Arial", size=12, weight="bold")
        text_font = tkfont.Font(family="Courier", size=10)

        # ===== LEFT FRAME (Input & Output) =====
        left_frame = tk.Frame(root, bg="#f0f0f0")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Title
        title_label = tk.Label(
            left_frame,
            text="HR Bias Detector",
            font=title_font,
            bg="#f0f0f0",
            fg="#333333",
        )
        title_label.pack(pady=10)

        # Input Section
        input_heading = tk.Label(
            left_frame,
            text="Job Description Input:",
            font=heading_font,
            bg="#f0f0f0",
        )
        input_heading.pack(anchor=tk.W, padx=5)

        self.input_text = scrolledtext.ScrolledText(
            left_frame, height=12, width=60, font=text_font, wrap=tk.WORD
        )
        self.input_text.pack(fill=tk.BOTH, expand=True, pady=5)

        # Load file button
        load_btn = tk.Button(
            left_frame,
            text="Load File...",
            command=self.load_file,
            bg="#2196F3",
            fg="white",
            font=heading_font,
            padx=10,
            pady=6,
        )
        load_btn.pack(pady=5)

        # Analyze Button
        analyze_btn = tk.Button(
            left_frame,
            text="Analyze",
            command=self.analyze,
            bg="#4CAF50",
            fg="white",
            font=heading_font,
            padx=20,
            pady=10,
        )
        analyze_btn.pack(pady=10)

        # Output Section
        output_heading = tk.Label(
            left_frame,
            text="Analysis Results:",
            font=heading_font,
            bg="#f0f0f0",
        )
        output_heading.pack(anchor=tk.W, padx=5)

        self.output_text = scrolledtext.ScrolledText(
            left_frame, height=12, width=60, font=text_font, wrap=tk.WORD
        )
        self.output_text.pack(fill=tk.BOTH, expand=True, pady=5)

        # ===== RIGHT FRAME (Graphs) =====
        right_frame = tk.Frame(root, bg="#ffffff")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        graph_heading = tk.Label(
            right_frame,
            text="Visual Analytics",
            font=heading_font,
            bg="#ffffff",
        )
        graph_heading.pack(pady=5)

        # Matplotlib figure for graphs
        self.fig = Figure(figsize=(5, 8), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def analyze(self):
        """Analyze job description for bias."""
        text = self.input_text.get("1.0", tk.END).strip()

        if not text:
            messagebox.showwarning("Warning", "Please enter a job description.")
            return

        # Detect bias
        detected = detect_bias(text)
        score = calculate_bias_score(text, detected)
        corrected = auto_correct_text(text, detected)

        # Determine bias level
        if score <= 2:
            level = "LOW"
        elif score <= 8:
            level = "MEDIUM"
        else:
            level = "HIGH"

        # Clear output
        self.output_text.delete("1.0", tk.END)

        # Build output
        output = f"Bias Score: {score}%\n"
        output += f"Bias Level: {level}\n"
        output += "=" * 60 + "\n\n"

        output += "Detected Biased Words:\n"
        if detected:
            for item in detected:
                output += f"  • {item['word']} → {item['suggestion']} (Count: {item['count']})\n"
        else:
            output += "  ✓ No biased words detected!\n"

        output += "\n" + "=" * 60 + "\n"
        output += "Auto-Corrected Text:\n"
        output += "-" * 60 + "\n"
        output += corrected

        self.output_text.insert("1.0", output)

        # Update graphs
        self.update_graphs(text, detected, score)

    def load_file(self):
        """Open file dialog, extract text from selected file and populate the input box."""
        file_path = filedialog.askopenfilename(
            title="Select a file",
            filetypes=[
                ("All Supported Files", "*.txt *.docx *.pdf"),
                ("Text Files", "*.txt"),
                ("Word Documents", "*.docx"),
                ("PDF Files", "*.pdf"),
            ],
        )
        if not file_path:
            return

        try:
            with open(file_path, "rb") as f:
                raw = f.read()

            fp = io.BytesIO(raw)
            # Provide a name attribute so read_uploaded_file can detect type
            fp.name = os.path.basename(file_path)

            text = read_uploaded_file(fp)
            if text:
                self.input_text.delete("1.0", tk.END)
                self.input_text.insert("1.0", text)
            else:
                messagebox.showinfo("No text found", "No extractable text was found in the file.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {e}")

    def update_graphs(self, text, detected, score):
        """Update visualization graphs."""
        self.fig.clear()

        # Calculate word counts
        cleaned = clean_text(text)
        words = cleaned.split()
        total_words = len(words)
        biased_count = sum(item.get("count", 0) for item in detected)
        neutral_count = total_words - biased_count

        # Subplot 1: Bias Score Bar
        ax1 = self.fig.add_subplot(2, 2, 1)
        colors = ["#4CAF50" if score <= 2 else "#FF9800" if score <= 8 else "#F44336"]
        ax1.bar(["Bias Score"], [score], color=colors, width=0.5)
        ax1.set_ylabel("Percentage (%)", fontsize=10)
        ax1.set_ylim(0, 100)
        ax1.set_title("Bias Score", fontsize=11, fontweight="bold")
        ax1.text(0, score + 2, f"{score}%", ha="center", fontsize=10, fontweight="bold")

        # Subplot 2: Biased vs Neutral Words
        ax2 = self.fig.add_subplot(2, 2, 2)
        if total_words > 0:
            ax2.pie(
                [biased_count, neutral_count],
                labels=["Biased", "Neutral"],
                colors=["#FF6B6B", "#4CAF50"],
                autopct="%1.1f%%",
                startangle=90,
            )
            ax2.set_title("Word Distribution", fontsize=11, fontweight="bold")
        else:
            ax2.text(0.5, 0.5, "No data", ha="center", va="center")

        # Subplot 3: Top Biased Words
        ax3 = self.fig.add_subplot(2, 2, 3)
        if detected:
            words_list = [item["word"] for item in detected[:5]]
            counts_list = [item["count"] for item in detected[:5]]
            ax3.barh(words_list, counts_list, color="#FF9800")
            ax3.set_xlabel("Occurrences", fontsize=9)
            ax3.set_title("Top Biased Words", fontsize=11, fontweight="bold")
            ax3.invert_yaxis()
        else:
            ax3.text(0.5, 0.5, "No biased words", ha="center", va="center")

        # Subplot 4: Statistics
        ax4 = self.fig.add_subplot(2, 2, 4)
        ax4.axis("off")
        stats_text = f"""
Total Words: {total_words}
Biased Words: {biased_count}
Neutral Words: {neutral_count}
Unique Biased: {len(detected)}
"""
        ax4.text(
            0.1,
            0.5,
            stats_text,
            fontsize=10,
            verticalalignment="center",
            fontfamily="monospace",
            bbox=dict(boxstyle="round", facecolor="#E8F5E9", alpha=0.8),
        )
        ax4.set_title("Statistics", fontsize=11, fontweight="bold")

        self.fig.tight_layout()
        self.canvas.draw()


if __name__ == "__main__":
    root = tk.Tk()
    app = HRBiasDetectorGUI(root)
    root.mainloop()
