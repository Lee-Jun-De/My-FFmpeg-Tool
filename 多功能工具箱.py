import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk
import subprocess
import os
import threading
import sys
import re
import queue 
import locale 

# --- PyInstaller 資源路徑函式 ---
def resource_path(relative_path):
    """ 獲取資源的絕對路徑，適用於開發和 PyInstaller 打包 """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- 定義 .exe 的路徑 ---
FFMPEG_PATH = resource_path("ffmpeg.exe")
FFPROBE_PATH = resource_path("ffprobe.exe") 
YTDLP_PATH = resource_path("yt-dlp.exe")

# --- 獲取系統預設編碼 ---
SYSTEM_ENCODING = locale.getpreferredencoding()

# --- 中文/英文 對照表 ---
PRESET_MAP = {
    "最快 (ultrafast) - 檔案最大": "ultrafast", "超快 (superfast)": "superfast",
    "極快 (veryfast)": "veryfast", "較快 (faster)": "faster",
    "快速 (fast) - 推薦": "fast", "中等 (medium) - 預設": "medium",
    "慢速 (slow) - 檔案小": "slow", "較慢 (slower)": "slower",
    "極慢 (veryslow) - 檔案最小": "veryslow"
}
AUDIO_MAP = {
    "64k (低音質)": "64k", "96k (中音質)": "96k",
    "128k (中高音質) - 推薦": "128k", "192k (高音質)": "192k",
    "直接複製 (copy) - 不重編音訊": "copy"
}
WATERMARK_POS_MAP = {
    "左上角": "10:10", "右上角": "main_w-overlay_w-10:10",
    "左下角": "10:main_h-overlay_h-10", "右下角": "main_w-overlay_w-10:main_h-overlay_h-10"
}

# --- 通用功能函式 ---

def select_file(entry_widget):
    filepath = filedialog.askopenfilename(title="請選擇影片檔案", filetypes=(("所有影片檔案", "*.mkv *.mp4 *.mov *.avi *.flv"), ("所有檔案", "*.*")))
    if filepath:
        entry_widget.delete(0, tk.END); entry_widget.insert(0, filepath)

def select_image_file(entry_widget):
    filepath = filedialog.askopenfilename(title="請選擇浮水印圖片", filetypes=(("圖片檔案", "*.png *.jpg *.jpeg"), ("所有檔案", "*.*")))
    if filepath:
        entry_widget.delete(0, tk.END); entry_widget.insert(0, filepath)

# --- 時間轉換 ---
def parse_time_to_seconds(time_str):
    try:
        if ':' not in time_str:
            return float(time_str)
        parts = time_str.split(':')
        if len(parts) == 2:
            hours = 0; minutes = int(parts[0]); seconds = float(parts[1])
        elif len(parts) == 3:
            hours = int(parts[0]); minutes = int(parts[1]); seconds = float(parts[2])
        else:
            return 0 
        return (hours * 3600) + (minutes * 60) + seconds
    except:
        return 0 

def run_ffmpeg_with_progress(cmd_list, status_label, action_button, progress_var, progress_bar, input_files_for_duration=None, force_duration=None):
    try:
        status_label.config(text="準備中...")
        action_button.config(state="disabled")
        progress_var.set(0)
        total_duration = 0

        # --- 階段一：獲取總長度 ---
        if force_duration is not None and force_duration > 0:
            total_duration = force_duration
            progress_bar.config(mode="determinate")
        elif input_files_for_duration:
            if isinstance(input_files_for_duration, str): input_list = [input_files_for_duration]
            elif isinstance(input_files_for_duration, (list, tuple)): input_list = input_files_for_duration
            else: input_list = []
            if input_list:
                try:
                    startupinfo_probe = subprocess.STARTUPINFO(); startupinfo_probe.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    for file_path in input_list:
                        probe_cmd = [
                            FFPROBE_PATH, "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=noprint_wrappers=1:nokey=1", file_path
                        ]
                        result = subprocess.run(
                            probe_cmd, capture_output=True, text=True,
                            encoding='utf-8', errors='ignore',
                            startupinfo=startupinfo_probe, check=True
                        )
                        total_duration += float(result.stdout.strip())
                    progress_bar.config(mode="determinate") 
                except Exception as e:
                    total_duration = 0 
            if total_duration == 0:
                progress_bar.config(mode="indeterminate")
                progress_bar.start(10)
        else:
            progress_bar.config(mode="indeterminate")
            progress_bar.start(10)

        # --- 階段二：執行 FFMPEG ---
        status_label.config(text="處理中... 請稍候 ...")
        
        cmd_string = subprocess.list2cmdline(cmd_list)
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        process = subprocess.Popen(
            cmd_string, shell=True,
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=False, 
            startupinfo=startupinfo
        )

        time_regex = re.compile(rb"time=(\d{2}:\d{2}:\d{2}\.\d{2})")
        line_buffer = bytearray() 
        stderr_output = bytearray() 

        while True:
            byte = process.stderr.read(1) 
            if not byte:
                break 
            line_buffer.extend(byte)
            stderr_output.extend(byte) 
            if byte == b'\r' or byte == b'\n':
                if total_duration > 0:
                    match = time_regex.search(line_buffer)
                    if match:
                        current_time_str = match.group(1).decode() 
                        current_seconds = parse_time_to_seconds(current_time_str)
                        percentage = (current_seconds / total_duration) * 100
                        if percentage <= 100:
                            progress_var.set(percentage)
                line_buffer.clear()
        process.wait()
        
        # --- 階段三：結束 ---
        progress_bar.stop()
        progress_bar.config(mode="determinate")
        if process.returncode == 0:
            status_label.config(text="成功！")
            progress_var.set(100)
            output_file_display = cmd_list[-1] 
            messagebox.showinfo("處理完成", f"處理完成！\n已儲存為：\n{output_file_display}")
        else:
            error_message = stderr_output.decode('utf-8', errors='ignore')
            status_label.config(text="錯誤：處理失敗。")
            progress_var.set(0)
            messagebox.showerror("FFmpeg 失敗", f"FFmpeg 處理失敗：\n{error_message[-1000:]}") 

    except FileNotFoundError as e:
        missing_tool = e.filename
        status_label.config(text=f"錯誤：找不到 {missing_tool}！"); messagebox.showerror("錯誤", f"找不到必要的程式： {missing_tool}！")
    except Exception as e:
        status_label.config(text=f"發生未知錯誤: {e}")
    finally:
        progress_bar.stop()
        progress_bar.config(mode="determinate")
        action_button.config(state="normal")


# --- YT-DLP 執行函式 (有進度條, bufsize=1) ---
def run_job_with_progress(cmd_list, status_label, action_button, progress_var, progress_bar):
    try:
        status_label.config(text="開始下載... 請稍候 ...")
        action_button.config(state="disabled")
        progress_var.set(0)
        progress_bar.config(mode="determinate")

        cmd_string = subprocess.list2cmdline(cmd_list)
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        process = subprocess.Popen(
            cmd_string, shell=True, 
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, 
            text=True, 
            encoding=SYSTEM_ENCODING,
            errors='ignore',
            bufsize=1, 
            startupinfo=startupinfo
        )

        progress_regex = re.compile(r"\[download\]\s+([0-9\.]+)%") 
        stdout_output = "" 

        while True:
            line = process.stdout.readline() 
            if not line:
                break 
            stdout_output += line 
            match = progress_regex.search(line)
            if match:
                percentage = float(match.group(1)) * 0.95 
                progress_var.set(percentage)
            
        status_label.config(text="下載完成，正在合併/轉檔 (ffmpeg)...")
        progress_bar.config(mode="indeterminate")
        progress_bar.start(10)
        process.wait() 
        progress_bar.stop()
        progress_bar.config(mode="determinate")

        if process.returncode == 0:
            status_label.config(text="成功！")
            progress_var.set(100) 
            messagebox.showinfo("處理完成", "任務已成功執行！\n請檢查您的資料夾。")
        else:
            status_label.config(text="錯誤：處理失敗。")
            progress_var.set(0)
            messagebox.showerror("執行失敗", f"指令處理失敗 (Code: {process.returncode})：\n{stdout_output[-1000:]}")

    except FileNotFoundError as e:
        missing_tool = e.filename
        status_label.config(text=f"錯誤：找不到 {missing_tool}！"); messagebox.showerror("錯誤", f"找不到必要的程式： {missing_tool}！")
    except Exception as e:
        status_label.config(text=f"發生未知錯誤: {e}")
    finally:
        progress_bar.stop()
        progress_bar.config(mode="determinate")
        action_button.config(state="normal") 

# --- 1. 壓縮分頁 ---
def start_compression_job():
    input_file = entry_filepath_compress.get()
    if not input_file: return messagebox.showerror("錯誤", "請先選擇一個檔案！")
    try:
        crf_value = str(int(crf_var.get())); preset_value = PRESET_MAP[combo_preset.get()]; audio_value = AUDIO_MAP[combo_audio.get()]
        file_path, file_name = os.path.split(input_file); file_name_without_ext = os.path.splitext(file_name)[0]
        output_file = os.path.join(file_path, f"{file_name_without_ext}_crf{crf_value}_{preset_value}.mp4")
        cmd_list = [FFMPEG_PATH, "-n", "-i", input_file, "-c:v", "libx264", "-crf", crf_value, "-preset", preset_value]
        if audio_value == "copy": cmd_list.extend(["-c:a", "copy"])
        else: cmd_list.extend(["-c:a", "aac", "-b:a", audio_value])
        cmd_list.append(output_file)
        threading.Thread(target=run_ffmpeg_with_progress, args=(cmd_list, label_status_compress, button_convert, progress_var_compress, progressbar_compress, input_file, None), daemon=True).start()
    except Exception as e: messagebox.showerror("準備錯誤", f"發生未知錯誤: {e}")

# --- 2. 剪輯分頁 (v2.16 已修復) ---
def start_clipping_job():
    input_file, start_time, end_time = entry_filepath_clip.get(), entry_start_time.get(), entry_end_time.get()
    if not input_file: return messagebox.showerror("錯誤", "請先選擇一個檔案！")
    if not start_time or not end_time: return messagebox.showerror("錯誤", "請輸入開始和結束時間！")
    try:
        start_seconds = parse_time_to_seconds(start_time)
        end_seconds = parse_time_to_seconds(end_time)
        clip_duration = end_seconds - start_seconds
        if clip_duration <= 0: return messagebox.showerror("錯誤", "結束時間必須晚於開始時間！")
        file_path, file_name = os.path.split(input_file); file_name_without_ext, file_ext = os.path.splitext(file_name)
        output_file = os.path.join(file_path, f"{file_name_without_ext}_clipped{file_ext}")
        cmd_list = [
            FFMPEG_PATH, "-n", "-i", input_file, "-ss", start_time, "-to", end_time,
            "-c:v", "libx264", "-preset", "fast", "-c:a", "aac", "-b:a", "192k",
            output_file
        ]
        threading.Thread(target=run_ffmpeg_with_progress, args=(cmd_list, label_status_clip, button_clip, progress_var_clip, progressbar_clip, None, clip_duration), daemon=True).start()
    except Exception as e: messagebox.showerror("準備錯誤", f"發生未知錯誤: {e}")

# --- 3. 音訊抽取 ---
def start_audio_extract_job():
    input_file, format_key = entry_filepath_audio.get(), combo_audio_format.get()
    if not input_file: return messagebox.showerror("錯誤", "請先選擇一個檔案！")
    try:
        file_path, file_name = os.path.split(input_file); file_name_without_ext = os.path.splitext(file_name)[0]
        cmd_list = [FFMPEG_PATH, "-n", "-i", input_file, "-vn"]
        if format_key == "MP3 (VBR 高品質)":
            output_file = os.path.join(file_path, f"{file_name_without_ext}.mp3"); cmd_list.extend(["-c:a", "libmp3lame", "-q:a", "2"])
        elif format_key == "AAC (192k)":
            output_file = os.path.join(file_path, f"{file_name_without_ext}.aac"); cmd_list.extend(["-c:a", "aac", "-b:a", "192k"])
        elif format_key == "WAV (無損)":
            output_file = os.path.join(file_path, f"{file_name_without_ext}.wav"); cmd_list.extend(["-c:a", "pcm_s16le"])
        cmd_list.append(output_file)
        threading.Thread(target=run_ffmpeg_with_progress, args=(cmd_list, label_status_audio, button_audio, progress_var_audio, progressbar_audio, input_file, None), daemon=True).start()
    except Exception as e: messagebox.showerror("準備錯誤", f"發生未知錯誤: {e}")

# --- 4. 格式轉換 ---
def start_convert_job():
    input_file, format_key = entry_filepath_convert.get(), combo_convert_format.get()
    if not input_file: return messagebox.showerror("錯誤", "請先選擇一個檔案！")
    try:
        file_path, file_name = os.path.split(input_file); file_name_without_ext = os.path.splitext(file_name)[0]
        cmd_list = [FFMPEG_PATH, "-n", "-i", input_file]
        input_for_duration = input_file
        if format_key == "轉為 MP4 (僅改容器)":
            output_file = os.path.join(file_path, f"{file_name_without_ext}_new.mp4"); cmd_list.extend(["-c", "copy"]); input_for_duration = None
        elif format_key == "轉為 MKV (僅改容器)":
            output_file = os.path.join(file_path, f"{file_name_without_ext}_new.mkv"); cmd_list.extend(["-c", "copy"]); input_for_duration = None
        elif format_key == "轉為 MOV (僅改容器)":
            output_file = os.path.join(file_path, f"{file_name_without_ext}_new.mov"); cmd_list.extend(["-c", "copy"]); input_for_duration = None
        elif format_key == "製作 GIF 動圖 (會重編)":
            output_file = os.path.join(file_path, f"{file_name_without_ext}.gif"); cmd_list.extend(["-vf", "fps=10,scale=480:-1:flags=lanczos"]); input_for_duration = input_file
        cmd_list.append(output_file)
        threading.Thread(target=run_ffmpeg_with_progress, args=(cmd_list, label_status_convert, button_convert_action, progress_var_convert, progressbar_convert, input_for_duration, None), daemon=True).start()
    except Exception as e: messagebox.showerror("準備錯誤", f"發生未知錯誤: {e}")

# --- 5. 合併影片 ---
def add_files_to_merge_list():
    filepaths = filedialog.askopenfilenames(title="請選擇要合併的影片 (可多選)", filetypes=(("所有影片檔案", "*.mkv *.mp4 *.mov *.avi *.flv"), ("所有檔案", "*.*")))
    for f in filepaths: listbox_merge.insert(tk.END, f)
def remove_selected_from_merge_list():
    try: listbox_merge.delete(listbox_merge.curselection()[0])
    except IndexError: pass
def clear_merge_list(): listbox_merge.delete(0, tk.END)
def start_merge_job():
    file_list = listbox_merge.get(0, tk.END)
    if len(file_list) < 2: return messagebox.showerror("錯誤", "請至少新增 2 個影片！")
    output_dir = os.path.dirname(file_list[0])
    output_file = os.path.join(output_dir, "merged_output.mp4")
    
    try:
        cmd_list = [FFMPEG_PATH, "-n"]
        filter_complex_string = ""
        
        # 1. 動態加入所有 -i "file.mp4"
        for i, file_path in enumerate(file_list):
            cmd_list.extend(["-i", file_path])
            # 2. 動態建立 [0:v][0:a][1:v][1:a]...
            filter_complex_string += f"[{i}:v:0][{i}:a:0?]" # '?' = 忽略缺少的音訊
            
        # 3. 加上 concat 濾鏡本身
        file_count = len(file_list)
        # asr=48000 = 強制所有音訊統一為 48kHz
        filter_complex_string += f"concat=n={file_count}:v=1:a=1[v_out][a_out]; [a_out]aresample=async=1:first_pts=0[a_final]"
        
        cmd_list.extend([
            "-filter_complex", filter_complex_string,
            "-map", "[v_out]",
            "-map", "[a_final]",
            "-c:v", "libx264", "-crf", "23", "-preset", "fast",
            "-c:a", "aac", "-b:a", "192k",
            output_file
        ])
        
        # 傳入 file_list (檔案列表)，讓 ffprobe 去加總時長
        threading.Thread(target=run_ffmpeg_with_progress, args=(cmd_list, label_status_merge, button_merge, progress_var_merge, progressbar_merge, file_list, None), daemon=True).start()
    except Exception as e: messagebox.showerror("準備錯誤", f"發生未知錯誤: {e}")

# --- 6. 加上浮水印 ---
def start_watermark_job():
    video_file, image_file, position_key = entry_filepath_watermark_video.get(), entry_filepath_watermark_image.get(), combo_watermark_pos.get()
    if not video_file or not image_file: return messagebox.showerror("錯誤", "請同時選擇影片和浮水印圖片！")
    try:
        position_value = WATERMARK_POS_MAP[position_key]
        file_path, file_name = os.path.split(video_file); file_name_without_ext, file_ext = os.path.splitext(file_name)
        output_file = os.path.join(file_path, f"{file_name_without_ext}_watermarked{file_ext}")
        cmd_list = [FFMPEG_PATH, "-n", "-i", video_file, "-i", image_file, "-filter_complex", f"[0:v][1:v] overlay={position_value}[v_out]", "-map", "[v_out]", "-map", "0:a?", "-c:a", "copy", output_file]
        threading.Thread(target=run_ffmpeg_with_progress, args=(cmd_list, label_status_watermark, button_watermark, progress_var_watermark, progressbar_watermark, video_file, None), daemon=True).start()
    except Exception as e: messagebox.showerror("準備錯誤", f"發生未知錯誤: {e}")

# --- 7. 影片下載 ---
def start_download_job():
    url = entry_url_download.get()
    format_choice = combo_download_format.get()
    if not url: return messagebox.showerror("錯誤", "請輸入要下載的影片網址！")
    try:
        cmd_list = []
        if format_choice == "MP4 (影片+聲音)":
            cmd_list = [YTDLP_PATH, "-f", "bestvideo+bestaudio", "--merge-output-format", "mp4", "--ppa", "ffmpeg:-c:a aac -b:a 192k", "-o", "%(title)s.%(ext)s", "--newline", url]
        elif format_choice == "MP3 (僅聲音)":
            cmd_list = [YTDLP_PATH, "-f", "bestaudio", "-x", "--audio-format", "mp3", "--audio-quality", "2", "-o", "%(title)s.%(ext)s", "--newline", url]
        threading.Thread(target=run_job_with_progress, args=(cmd_list, label_status_download, button_download, progress_var_download, progressbar_download), daemon=True).start()
    except Exception as e: messagebox.showerror("準備錯誤", f"發生未知錯誤: {e}")

# --- GUI 介面佈局 ---
root = tk.Tk()
root.title("多功能工具箱")
root.geometry("600x700") 
notebook = ttk.Notebook(root); notebook.pack(pady=10, padx=10, fill="both", expand=True)

# --- 分頁一：影片壓縮 ---
compress_tab=ttk.Frame(notebook, padding="10"); notebook.add(compress_tab, text="影片壓縮")
label_file_compress=ttk.Label(compress_tab, text="請選擇要壓縮的影片："); label_file_compress.pack(anchor="w"); entry_filepath_compress=ttk.Entry(compress_tab, width=60); entry_filepath_compress.pack(fill="x", expand=True, pady=2)
button_browse_compress=ttk.Button(compress_tab, text="瀏覽...", command=lambda: select_file(entry_filepath_compress)); button_browse_compress.pack(pady=5)
ttk.Separator(compress_tab, orient='horizontal').pack(fill='x', pady=10); label_crf=ttk.Label(compress_tab, text="壓縮品質 (CRF) - 數字越小，畫質越好，檔案越大"); label_crf.pack(anchor="w")
crf_var=tk.DoubleVar(value=28); scale_crf=ttk.Scale(compress_tab, from_=18, to_=35, orient="horizontal", variable=crf_var, command=lambda v: label_crf_value.config(text=f"目前: {int(float(v))}")); scale_crf.pack(fill="x", expand=True, pady=2)
label_crf_value=ttk.Label(compress_tab, text=f"目前: {crf_var.get():.0f}"); label_crf_value.pack()
label_preset=ttk.Label(compress_tab, text="壓縮速度 - 越慢，壓縮效果越好"); label_preset.pack(anchor="w", pady=(10, 0)); combo_preset=ttk.Combobox(compress_tab, values=list(PRESET_MAP.keys()), state="readonly"); combo_preset.set('快速 (fast) - 推薦'); combo_preset.pack(fill="x", expand=True, pady=2)
label_audio=ttk.Label(compress_tab, text="音訊品質"); label_audio.pack(anchor="w", pady=(10, 0)); combo_audio=ttk.Combobox(compress_tab, values=list(AUDIO_MAP.keys()), state="readonly"); combo_audio.set('128k (中高音質) - 推薦'); combo_audio.pack(fill="x", expand=True, pady=2)
ttk.Separator(compress_tab, orient='horizontal').pack(fill='x', pady=15)
progress_var_compress = tk.DoubleVar(); progressbar_compress = ttk.Progressbar(compress_tab, orient="horizontal", length=400, mode="determinate", variable=progress_var_compress); progressbar_compress.pack(pady=5)
button_convert=ttk.Button(compress_tab, text="開始壓縮", command=start_compression_job); button_convert.pack(pady=10)
label_status_compress=ttk.Label(compress_tab, text="尚未選擇檔案"); label_status_compress.pack(anchor="w")

# --- 分頁二：影片剪輯 ---
clip_tab=ttk.Frame(notebook, padding="10"); notebook.add(clip_tab, text="影片剪輯")
label_file_clip=ttk.Label(clip_tab, text="請選擇要剪輯的影片："); label_file_clip.pack(anchor="w"); entry_filepath_clip=ttk.Entry(clip_tab, width=60); entry_filepath_clip.pack(fill="x", expand=True, pady=2)
button_browse_clip=ttk.Button(clip_tab, text="瀏覽...", command=lambda: select_file(entry_filepath_clip)); button_browse_clip.pack(pady=5)
ttk.Separator(clip_tab, orient='horizontal').pack(fill='x', pady=10); label_start_time=ttk.Label(clip_tab, text="開始時間 (格式: 00:00:10 或 10.5)"); label_start_time.pack(anchor="w", pady=(5,0)); entry_start_time=ttk.Entry(clip_tab, width=20); entry_start_time.pack(anchor="w", pady=2)
label_end_time=ttk.Label(clip_tab, text="結束時間 (格式: 00:01:30 或 90)"); label_end_time.pack(anchor="w", pady=(5,0)); entry_end_time=ttk.Entry(clip_tab, width=20); entry_end_time.pack(anchor="w", pady=2)
ttk.Separator(clip_tab, orient='horizontal').pack(fill='x', pady=15) 
progress_var_clip = tk.DoubleVar(); progressbar_clip = ttk.Progressbar(clip_tab, orient="horizontal", length=400, mode="determinate", variable=progress_var_clip); progressbar_clip.pack(pady=5)
button_clip=ttk.Button(clip_tab, text="開始剪輯", command=start_clipping_job); button_clip.pack(pady=10); label_status_clip=ttk.Label(clip_tab, text="尚未選擇檔案"); label_status_clip.pack(anchor="w")

# --- 分頁三：音訊抽取 ---
audio_tab=ttk.Frame(notebook, padding="10"); notebook.add(audio_tab, text="音訊抽取")
label_file_audio=ttk.Label(audio_tab, text="請選擇要抽取音訊的影片："); label_file_audio.pack(anchor="w"); entry_filepath_audio=ttk.Entry(audio_tab, width=60); entry_filepath_audio.pack(fill="x", expand=True, pady=2)
button_browse_audio=ttk.Button(audio_tab, text="瀏覽...", command=lambda: select_file(entry_filepath_audio)); button_browse_audio.pack(pady=5)
ttk.Separator(audio_tab, orient='horizontal').pack(fill='x', pady=10); label_audio_format=ttk.Label(audio_tab, text="選擇要輸出的音訊格式："); label_audio_format.pack(anchor="w", pady=(5,0)); combo_audio_format=ttk.Combobox(audio_tab, values=["MP3 (VBR 高品質)", "AAC (192k)", "WAV (無損)"], state="readonly"); combo_audio_format.set("MP3 (VBR 高品質)"); combo_audio_format.pack(fill="x", expand=True, pady=2)
ttk.Separator(audio_tab, orient='horizontal').pack(fill='x', pady=15)
progress_var_audio = tk.DoubleVar(); progressbar_audio = ttk.Progressbar(audio_tab, orient="horizontal", length=400, mode="determinate", variable=progress_var_audio); progressbar_audio.pack(pady=5)
button_audio=ttk.Button(audio_tab, text="開始抽取", command=start_audio_extract_job); button_audio.pack(pady=10); label_status_audio=ttk.Label(audio_tab, text="尚未選擇檔案"); label_status_audio.pack(anchor="w")

# --- 分頁四：格式轉換 ---
convert_tab=ttk.Frame(notebook, padding="10"); notebook.add(convert_tab, text="格式轉換")
label_file_convert=ttk.Label(convert_tab, text="請選擇要轉換格式的影片："); label_file_convert.pack(anchor="w"); entry_filepath_convert=ttk.Entry(convert_tab, width=60); entry_filepath_convert.pack(fill="x", expand=True, pady=2)
button_browse_convert=ttk.Button(convert_tab, text="瀏覽...", command=lambda: select_file(entry_filepath_convert)); button_browse_convert.pack(pady=5)
ttk.Separator(convert_tab, orient='horizontal').pack(fill='x', pady=10); label_convert_format=ttk.Label(convert_tab, text="選擇要輸出的格式："); label_convert_format.pack(anchor="w", pady=(5,0)); combo_convert_format=ttk.Combobox(convert_tab, values=["轉為 MP4 (僅改容器)", "轉為 MKV (僅改容器)", "轉為 MOV (僅改容器)", "製作 GIF 動圖 (會重編)"], state="readonly"); combo_convert_format.set("轉為 MP4 (僅改容器)"); combo_convert_format.pack(fill="x", expand=True, pady=2)
ttk.Separator(convert_tab, orient='horizontal').pack(fill='x', pady=15)
progress_var_convert = tk.DoubleVar(); progressbar_convert = ttk.Progressbar(convert_tab, orient="horizontal", length=400, mode="determinate", variable=progress_var_convert); progressbar_convert.pack(pady=5)
button_convert_action=ttk.Button(convert_tab, text="開始轉換", command=start_convert_job); button_convert_action.pack(pady=10); label_status_convert=ttk.Label(convert_tab, text="尚未選擇檔案"); label_status_convert.pack(anchor="w")

# --- 分頁五：合併影片 ---
merge_tab=ttk.Frame(notebook, padding="10"); notebook.add(merge_tab, text="合併影片")
label_merge_info = ttk.Label(merge_tab, text="請依序新增要合併的影片 (將重新編碼)："); label_merge_info.pack(anchor="w"); listbox_merge = tk.Listbox(merge_tab, height=10); listbox_merge.pack(fill="both", expand=True, pady=5)
merge_button_frame = ttk.Frame(merge_tab); merge_button_frame.pack(fill="x")
button_add_merge = ttk.Button(merge_button_frame, text="新增影片", command=add_files_to_merge_list); button_add_merge.pack(side="left", padx=5)
button_remove_merge = ttk.Button(merge_button_frame, text="移除選取", command=remove_selected_from_merge_list); button_remove_merge.pack(side="left", padx=5)
button_clear_merge = ttk.Button(merge_button_frame, text="清空列表", command=clear_merge_list); button_clear_merge.pack(side="left", padx=5)
ttk.Separator(merge_tab, orient='horizontal').pack(fill='x', pady=15)
progress_var_merge = tk.DoubleVar(); progressbar_merge = ttk.Progressbar(merge_tab, orient="horizontal", length=400, mode="determinate", variable=progress_var_merge); progressbar_merge.pack(pady=5)
button_merge = ttk.Button(merge_tab, text="開始合併", command=start_merge_job); button_merge.pack(pady=10); label_status_merge = ttk.Label(merge_tab, text="尚未新增檔案"); label_status_merge.pack(anchor="w")

# --- 分頁六：加上浮水印 ---
watermark_tab=ttk.Frame(notebook, padding="10"); notebook.add(watermark_tab, text="加上浮水印")
label_watermark_video = ttk.Label(watermark_tab, text="1. 請選擇主要影片："); label_watermark_video.pack(anchor="w"); entry_filepath_watermark_video = ttk.Entry(watermark_tab, width=60); entry_filepath_watermark_video.pack(fill="x", expand=True, pady=2)
button_browse_watermark_video = ttk.Button(watermark_tab, text="瀏覽...", command=lambda: select_file(entry_filepath_watermark_video)); button_browse_watermark_video.pack(pady=5)
label_watermark_image = ttk.Label(watermark_tab, text="2. 請選擇浮水印圖片 (PNG 或 JPG)："); label_watermark_image.pack(anchor="w", pady=(10,0)); entry_filepath_watermark_image = ttk.Entry(watermark_tab, width=60); entry_filepath_watermark_image.pack(fill="x", expand=True, pady=2)
button_browse_watermark_image = ttk.Button(watermark_tab, text="瀏覽...", command=lambda: select_image_file(entry_filepath_watermark_image)); button_browse_watermark_image.pack(pady=5)
ttk.Separator(watermark_tab, orient='horizontal').pack(fill='x', pady=10); label_watermark_pos = ttk.Label(watermark_tab, text="3. 選擇浮水印位置："); label_watermark_pos.pack(anchor="w", pady=(5,0)); combo_watermark_pos = ttk.Combobox(watermark_tab, values=list(WATERMARK_POS_MAP.keys()), state="readonly"); combo_watermark_pos.set("右下角"); combo_watermark_pos.pack(fill="x", expand=True, pady=2)
ttk.Separator(watermark_tab, orient='horizontal').pack(fill='x', pady=15)
progress_var_watermark = tk.DoubleVar(); progressbar_watermark = ttk.Progressbar(watermark_tab, orient="horizontal", length=400, mode="determinate", variable=progress_var_watermark); progressbar_watermark.pack(pady=5)
button_watermark = ttk.Button(watermark_tab, text="開始加上浮水印", command=start_watermark_job); button_watermark.pack(pady=10); label_status_watermark = ttk.Label(watermark_tab, text="尚未選擇檔案"); label_status_watermark.pack(anchor="w")

# --- 分頁七：影片下載 ---
download_tab = ttk.Frame(notebook, padding="10")
notebook.add(download_tab, text="影片下載")
label_url_info = ttk.Label(download_tab, text="1. 請貼上要下載的影片網址 (例如 YouTube)："); label_url_info.pack(anchor="w")
entry_url_download = ttk.Entry(download_tab, width=60); entry_url_download.pack(fill="x", expand=True, pady=5)
label_download_format = ttk.Label(download_tab, text="2. 選擇要下載的格式："); label_download_format.pack(anchor="w", pady=(10,0))
combo_download_format = ttk.Combobox(
    download_tab, 
    values=["MP4 (影片+聲音)", "MP3 (僅聲音)"], state="readonly"
)
combo_download_format.set("MP4 (影片+聲音)")
combo_download_format.pack(fill="x", expand=True, pady=2)
ttk.Separator(download_tab, orient='horizontal').pack(fill='x', pady=15) 
progress_var_download = tk.DoubleVar() 
progressbar_download = ttk.Progressbar(
    download_tab, orient="horizontal", length=400,
    mode="determinate", variable=progress_var_download
)
progressbar_download.pack(pady=5)
button_download = ttk.Button(download_tab, text="開始下載", command=start_download_job); button_download.pack(pady=10)
label_status_download = ttk.Label(download_tab, text="尚未輸入網址"); label_status_download.pack(anchor="w")

# --- (所有分頁結束) ---
# --- 作者資訊 ---
author_separator = ttk.Separator(root, orient='horizontal'); author_separator.pack(fill='x', padx=10, side="bottom") 
author_label = ttk.Label(root, text="工具作者：李俊德  (Tool v1.17)"); author_label.pack(side="bottom", pady=5) 
# --- 啟動 GUI ---
root.mainloop()