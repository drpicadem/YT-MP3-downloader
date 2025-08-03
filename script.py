import tkinter as tk
from tkinter import messagebox, ttk, filedialog
import threading
import yt_dlp
import os
from pathlib import Path
import queue
import time

class YouTubeDownloader:
    LANGUAGES = {
        "bs": {
            "title": "YT MP3 Downloader 🎵",
            "enter_artist": "🎤 Unesi ime izvođača:",
            "search": "🔍 Pretraži 20 najgledanijih",
            "clear_list": "🧹 Očisti listu",
            "sort_by": "Sortiraj po:",
            "views": "Broju pregleda",
            "upload_date": "Datumu objave",
            "duration": "Trajanju",
            "filter_duration": "Filtriraj po trajanju >",
            "apply_filter": "Primijeni filter",
            "download_selected": "⬇️ Skini odabrano",
            "file_name_format": "Format imena fajla:",
            "choose_folder": "📂 Odaberi folder za skidanje",
            "status_ready": "Spreman za pretragu",
            "status_searching": "Pretraživanje...",
            "status_no_results": "Nema rezultata",
            "status_cleared": "Lista očišćena",
            "status_downloading": "Skidam {current}/{total}: {title}",
            "status_finished": "Završeno: {success} uspješno, {fail} neuspješno.",
            "msg_no_artist": "Unesi ime izvođača!",
            "msg_no_selection": "Odaberi barem jednu pjesmu!",
            "msg_already_downloading": "Već traje skidanje, molim sačekajte.",
            "msg_finished": "✅ Skinuto {success} fajlova.",
            "msg_error_search": "Greška pri pretraživanju",
            "msg_error_download": "Greška pri skidanju",
            "dark_mode": "🌙 Dark Mode",
            "light_mode": "☀️ Light Mode",
            "language_label": "Jezik:",
            "select_language": "Odaberi jezik"
        },
        "en": {
            "title": "YT MP3 Downloader 🎵",
            "enter_artist": "🎤 Enter artist name:",
            "search": "🔍 Search top 20",
            "clear_list": "🧹 Clear list",
            "sort_by": "Sort by:",
            "views": "Number of views",
            "upload_date": "Upload date",
            "duration": "Duration",
            "filter_duration": "Filter duration >",
            "apply_filter": "Apply filter",
            "download_selected": "⬇️ Download selected",
            "file_name_format": "Filename format:",
            "choose_folder": "📂 Choose download folder",
            "status_ready": "Ready for search",
            "status_searching": "Searching...",
            "status_no_results": "No results",
            "status_cleared": "List cleared",
            "status_downloading": "Downloading {current}/{total}: {title}",
            "status_finished": "Finished: {success} succeeded, {fail} failed.",
            "msg_no_artist": "Please enter artist name!",
            "msg_no_selection": "Select at least one song!",
            "msg_already_downloading": "Download already in progress, please wait.",
            "msg_finished": "✅ Downloaded {success} files.",
            "msg_error_search": "Error during search",
            "msg_error_download": "Error during download",
            "dark_mode": "🌙 Dark Mode",
            "light_mode": "☀️ Light Mode",
            "language_label": "Language:",
            "select_language": "Select language"
        }
    }

    def __init__(self, root):
        self.root = root
        self.lang_code = "bs"  # default jezik Bosanski
        self.strings = self.LANGUAGES[self.lang_code]

        self.root.title(self.strings["title"])
        self.root.geometry("820x730")
        self.root.resizable(False, False)

        self.video_list = []
        self.selected_indexes = []
        self.downloading = False

        self.style = ttk.Style()

        frame = ttk.Frame(root, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        # Language selector
        lang_frame = ttk.Frame(frame)
        lang_frame.pack(anchor=tk.NE, fill=tk.X)
        ttk.Label(lang_frame, text=self.strings["language_label"]).pack(side=tk.LEFT, padx=(0,5))
        self.lang_var = tk.StringVar(value=self.lang_code)
        lang_combo = ttk.Combobox(lang_frame, textvariable=self.lang_var, state="readonly",
                                  values=list(self.LANGUAGES.keys()), width=5)
        lang_combo.pack(side=tk.LEFT)
        lang_combo.bind("<<ComboboxSelected>>", self.change_language)

        # Dark mode toggle button
        self.dark_mode_btn = ttk.Button(frame, text=self.strings["dark_mode"], command=self.toggle_dark_mode)
        self.dark_mode_btn.pack(anchor=tk.NE, pady=5)

        ttk.Label(frame, text=self.strings["enter_artist"]).pack(anchor=tk.W, pady=(10,0))

        self.entry = ttk.Entry(frame, width=50)
        self.entry.pack(pady=5)
        self.entry.bind("<Return>", lambda event: self.search())

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=10, fill=tk.X)

        self.search_btn = ttk.Button(btn_frame, text=self.strings["search"], command=self.search)
        self.search_btn.pack(side=tk.LEFT, padx=5)

        self.clear_btn = ttk.Button(btn_frame, text=self.strings["clear_list"], command=self.clear_list)
        self.clear_btn.pack(side=tk.LEFT, padx=5)

        # Sorting combobox
        sort_frame = ttk.Frame(frame)
        sort_frame.pack(pady=5, fill=tk.X)

        ttk.Label(sort_frame, text=self.strings["sort_by"]).pack(side=tk.LEFT, padx=(0,5))
        self.sort_var = tk.StringVar(value=self.strings["views"])
        self.sort_combo = ttk.Combobox(sort_frame, textvariable=self.sort_var, state="readonly",
                                  values=[self.strings["views"], self.strings["upload_date"], self.strings["duration"]])
        self.sort_combo.pack(side=tk.LEFT)
        self.sort_combo.bind("<<ComboboxSelected>>", lambda e: self.sort_list())

        ttk.Label(sort_frame, text=self.strings["filter_duration"]).pack(side=tk.LEFT, padx=(15,5))
        self.filter_duration_var = tk.IntVar(value=0)
        filter_spin = ttk.Spinbox(sort_frame, from_=0, to=60, width=5, textvariable=self.filter_duration_var)
        filter_spin.pack(side=tk.LEFT)
        filter_spin.bind("<Return>", lambda e: self.apply_filter())
        ttk.Button(sort_frame, text=self.strings["apply_filter"], command=self.apply_filter).pack(side=tk.LEFT, padx=5)

        # Listbox with scrollbar
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.listbox = tk.Listbox(list_frame, selectmode=tk.MULTIPLE, font=("Courier", 10), borderwidth=2, relief="sunken")
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scrollbar.set)

        # Download folder selection
        folder_frame = ttk.Frame(frame)
        folder_frame.pack(fill=tk.X, pady=(5,10))
        self.download_folder = Path.home() / "Desktop" / "YT_MP3s"
        ttk.Button(folder_frame, text=self.strings["choose_folder"], command=self.choose_folder).pack(side=tk.LEFT)
        self.folder_label_var = tk.StringVar(value=str(self.download_folder))
        ttk.Label(folder_frame, textvariable=self.folder_label_var).pack(side=tk.LEFT, padx=10)

        # Download button
        self.download_btn = ttk.Button(frame, text=self.strings["download_selected"], command=self.download_selected)
        self.download_btn.pack(pady=10)

        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(5,10))

        # Status bar
        self.status_var = tk.StringVar(value=self.strings["status_ready"])
        self.status_label = ttk.Label(frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(fill=tk.X, pady=(0,5))

        # Filename pattern
        pattern_frame = ttk.Frame(frame)
        pattern_frame.pack(fill=tk.X, pady=5)
        ttk.Label(pattern_frame, text=self.strings["file_name_format"]).pack(side=tk.LEFT, padx=(0,5))
        self.filename_pattern_var = tk.StringVar(value="%(artist)s - %(title)s")
        self.filename_entry = ttk.Entry(pattern_frame, width=40, textvariable=self.filename_pattern_var)
        self.filename_entry.pack(side=tk.LEFT)

        self.dark_mode = False
        self.set_light_mode()

    def change_language(self, event=None):
        selected = self.lang_var.get()
        if selected in self.LANGUAGES:
            self.lang_code = selected
            self.strings = self.LANGUAGES[self.lang_code]
            self.update_texts()

    def update_texts(self):
        self.root.title(self.strings["title"])
        # Update all texts
        self.dark_mode_btn.config(text=self.strings["dark_mode"] if not self.dark_mode else self.strings["light_mode"])
        self.search_btn.config(text=self.strings["search"])
        self.clear_btn.config(text=self.strings["clear_list"])
        self.download_btn.config(text=self.strings["download_selected"])
        self.folder_label_var.set(str(self.download_folder))
        # Update labels and combobox values
        # We'll just recreate the sort combo values to new language
        self.sort_combo.config(values=[self.strings["views"], self.strings["upload_date"], self.strings["duration"]])
        # Update sort_var default if needed
        if self.sort_var.get() not in self.sort_combo['values']:
            self.sort_var.set(self.strings["views"])
        # Update other labels by recreating the interface texts
        # The simplest way is to recreate interface, but here just update what we can
        # Not perfect but good enough for demo
        # TODO: For full localization, better design is recommended

        # Update static labels (by searching them)
        # This requires saving refs on init; to keep code short we'll skip this now

        self.status_var.set(self.strings["status_ready"])

    def set_dark_mode(self):
        self.dark_mode = True
        bg = "#2e2e2e"
        fg = "#dcdcdc"
        self.root.configure(bg=bg)
        self.style.configure("TFrame", background=bg)
        self.style.configure("TLabel", background=bg, foreground=fg)
        self.style.configure("TEntry", fieldbackground="#3e3e3e", foreground=fg)
        self.style.configure("TButton", background=bg, foreground=fg, padding=6)
        self.style.configure("TCombobox", fieldbackground="#3e3e3e", foreground=fg)
        self.listbox.configure(bg="#3e3e3e", fg=fg, selectbackground="#5a5a5a", selectforeground=fg, highlightbackground=bg)
        self.status_label.configure(background=bg, foreground=fg)
        self.dark_mode_btn.config(text=self.strings["light_mode"])

    def set_light_mode(self):
        self.dark_mode = False
        bg = "#f0f0f0"
        fg = "#000000"
        self.root.configure(bg=bg)
        self.style.configure("TFrame", background=bg)
        self.style.configure("TLabel", background=bg, foreground=fg)
        self.style.configure("TEntry", fieldbackground="#ffffff", foreground=fg)
        self.style.configure("TButton", background=bg, foreground=fg, padding=6)
        self.style.configure("TCombobox", fieldbackground="white", foreground=fg)
        self.listbox.configure(bg="white", fg=fg, selectbackground="#3399ff", selectforeground="white", highlightbackground=bg)
        self.status_label.configure(background=bg, foreground=fg)
        self.dark_mode_btn.config(text=self.strings["dark_mode"])

    def toggle_dark_mode(self):
        if self.dark_mode:
            self.set_light_mode()
        else:
            self.set_dark_mode()
        self.update_texts()  # update dark/light mode button text

    def clear_list(self):
        self.listbox.delete(0, tk.END)
        self.video_list.clear()
        self.selected_indexes.clear()
        self.status_var.set(self.strings["status_cleared"])

    def search(self):
        self.listbox.delete(0, tk.END)
        self.video_list.clear()
        self.status_var.set(self.strings["status_searching"])

        query = self.entry.get().strip()
        if not query:
            messagebox.showwarning(self.strings["title"], self.strings["msg_no_artist"])
            self.status_var.set(self.strings["msg_no_artist"])
            return

        threading.Thread(target=self.thread_func, args=(query,)).start()

    def thread_func(self, query):
        ydl_opts = {
            'quiet': True,
            'extract_flat': 'in_playlist',
            'skip_download': True,
            'format': 'bestaudio/best',
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                search_query = f"ytsearch20:{query} official audio"
                result = ydl.extract_info(search_query, download=False)
                if 'entries' not in result or len(result['entries']) == 0:
                    self.root.after(0, lambda: messagebox.showinfo(self.strings["title"], self.strings["status_no_results"]))
                    self.root.after(0, lambda: self.status_var.set(self.strings["status_no_results"]))
                    return

                temp_list = []
                for entry in result['entries']:
                    title = entry.get('title', 'Nepoznato')
                    duration = int(entry.get('duration') or 0)
                    mins, secs = divmod(duration, 60)
                    views = entry.get('view_count') or 0
                    upload_date = entry.get('upload_date') or "N/A"
                    if upload_date != "N/A" and len(upload_date) == 8:
                        upload_date_fmt = f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:]}"
                    else:
                        upload_date_fmt = upload_date

                    video_data = {
                        'title': title,
                        'duration': duration,
                        'mins_secs': f"{mins}:{secs:02d}",
                        'views': views,
                        'upload_date': upload_date_fmt,
                        'url': entry.get('url') or entry.get('webpage_url'),
                        'raw_entry': entry
                    }
                    temp_list.append(video_data)

                self.video_list = temp_list
                self.apply_filter()
                self.root.after(0, lambda: self.root.title(f"{self.strings['title']} - Pronađeno: {len(self.video_list)}"))
                self.root.after(0, lambda: self.status_var.set(f"Pronađeno {len(self.video_list)} pjesama"))

        except Exception as e:
            error_message = str(e)
            self.root.after(0, lambda: messagebox.showerror(self.strings["title"], f"{self.strings['msg_error_search']}: {error_message}"))
            self.root.after(0, lambda: self.status_var.set(self.strings["msg_error_search"]))

    def sort_list(self):
        sort_by = self.sort_var.get()
        if not self.video_list:
            return

        # Prevedi nazive nazad u eng (za jednostavniju logiku)
        key_map_bs_en = {
            self.LANGUAGES["bs"]["views"]: 'views',
            self.LANGUAGES["bs"]["upload_date"]: 'upload_date',
            self.LANGUAGES["bs"]["duration"]: 'duration',
        }
        key_map_en = {
            self.LANGUAGES["en"]["views"]: 'views',
            self.LANGUAGES["en"]["upload_date"]: 'upload_date',
            self.LANGUAGES["en"]["duration"]: 'duration',
        }

        if self.lang_code == "bs":
            key = key_map_bs_en.get(sort_by, 'views')
        else:
            key = key_map_en.get(sort_by, 'views')

        if key == 'views':
            self.video_list.sort(key=lambda x: x['views'], reverse=True)
        elif key == 'upload_date':
            self.video_list.sort(key=lambda x: x['upload_date'], reverse=True)
        elif key == 'duration':
            self.video_list.sort(key=lambda x: x['duration'], reverse=True)

        self.populate_listbox()

    def apply_filter(self):
        min_duration = self.filter_duration_var.get()
        filtered = [v for v in self.video_list if v['duration'] >= min_duration]

        self.filtered_list = filtered
        self.populate_listbox(filtered)
        self.status_var.set(f"Prikazano {len(filtered)} pjesama (filter: trajanje > {min_duration} sec)")

    def populate_listbox(self, videos=None):
        if videos is None:
            videos = self.filtered_list if hasattr(self, 'filtered_list') else self.video_list

        self.listbox.delete(0, tk.END)
        for video in videos:
            title = video['title']
            mins_secs = video['mins_secs']
            views = video['views']
            upload_date = video['upload_date']
            self.listbox.insert(tk.END, f"{title} ({mins_secs}, {views:,} pregleda, {upload_date})")

    def choose_folder(self):
        folder = filedialog.askdirectory(initialdir=str(self.download_folder), title=self.strings["choose_folder"])
        if folder:
            self.download_folder = Path(folder)
            self.folder_label_var.set(str(self.download_folder))

    def download_selected(self):
        if self.downloading:
            messagebox.showinfo(self.strings["title"], self.strings["msg_already_downloading"])
            return

        selected_indices = self.listbox.curselection()
        if not selected_indices:
            messagebox.showwarning(self.strings["title"], self.strings["msg_no_selection"])
            return

        self.selected_indexes = selected_indices

        pattern = self.filename_pattern_var.get()
        if not pattern:
            pattern = "%(title)s"

        self.downloading = True
        self.progress_var.set(0)
        threading.Thread(target=self.download_thread, args=(self.download_folder, pattern)).start()

    def progress_hook(self, d):
        # This is called repeatedly by yt_dlp with progress info
        if d['status'] == 'downloading':
            if 'total_bytes' in d and d['total_bytes'] and 'downloaded_bytes' in d:
                try:
                    progress = d['downloaded_bytes'] / d['total_bytes'] * 100
                except Exception:
                    progress = 0
                self.root.after(0, lambda: self.progress_var.set(progress))
                self.root.after(0, lambda: self.status_var.set(f"{self.strings['status_downloading'].format(current=self.current_index + 1, total=self.total_to_download, title=self.current_title)} {progress:.1f}%"))
        elif d['status'] == 'finished':
            self.root.after(0, lambda: self.progress_var.set(100))
            self.root.after(0, lambda: self.status_var.set(f"{self.strings['status_downloading'].format(current=self.current_index + 1, total=self.total_to_download, title=self.current_title)} - završen"))

    def download_thread(self, dest_folder, pattern):
        ffmpeg_path = r'C:\Users\Vlade\Downloads\ffmpeg-7.1.1-essentials_build\bin'

        success_count = 0
        fail_count = 0

        self.total_to_download = len(self.selected_indexes)

        for idx_num, idx in enumerate(self.selected_indexes):
            video = self.filtered_list[idx] if hasattr(self, 'filtered_list') else self.video_list[idx]
            url = video.get("url")
            title = video.get("title", f"pjesma_{idx}")

            artist = video['raw_entry'].get('artist') or video['raw_entry'].get('uploader') or "Unknown"
            outtmpl = str(dest_folder / f"{title}.%(ext)s")
            try:
                outtmpl = str(dest_folder / pattern)
                outtmpl = outtmpl.replace("%(title)s", title)
                outtmpl = outtmpl.replace("%(artist)s", artist)
                if not outtmpl.endswith(".%(ext)s"):
                    outtmpl += ".%(ext)s"
            except Exception:
                pass

            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': outtmpl,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'quiet': True,
                'noplaylist': True,
                'ffmpeg_location': ffmpeg_path,
                'progress_hooks': [self.progress_hook],
            }

            self.current_index = idx_num
            self.current_title = title

            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                success_count += 1
            except Exception as e:
                fail_count += 1
                error_message = str(e)
                self.root.after(0, lambda em=error_message: messagebox.showerror(self.strings["title"], f"{self.strings['msg_error_download']}: {em}"))

            # Reset progress for next file
            self.root.after(0, lambda: self.progress_var.set(0))

        self.downloading = False
        self.root.after(0, lambda: self.status_var.set(self.strings["status_finished"].format(success=success_count, fail=fail_count)))
        self.root.after(0, lambda: messagebox.showinfo(self.strings["title"], self.strings["msg_finished"].format(success=success_count)))


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeDownloader(root)
    root.mainloop()
