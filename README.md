# FFmpeg 多功能工具箱 (v1.17)

這是一個使用 Python 和 Tkinter 製作的圖形化介面 (GUI)，用來包裝 `ffmpeg` 和 `yt-dlp` 的複雜指令，讓影音處理和下載變得簡單。


---

## 💡 功能特色

本工具箱包含了 7 個主要功能分頁：

1.  **影片壓縮**：可自訂 CRF (品質)、Preset (速度) 和音訊品質。
2.  **影片剪輯**：精確剪輯影片時間 (已修復損毀問題)。
3.  **音訊抽取**：將影片轉為 MP3, AAC 或 WAV。
4.  **格式轉換**：快速轉換容器 (如 MKV->MP4) 或製作 GIF。
5.  **合併影片**：將多個不同格式的影片合併為一個 (已修復影音不同步)。
6.  **加上浮水印**：在影片的四個角落壓上圖片浮水印。
7.  **影片下載**：支援 YouTube 等網站，可下載 MP4 (影片) 或 MP3 (僅音訊)。

## 🛠️ 安裝與執行

本專案為 Python 腳本，您需要準備以下環境。

### 1. 必備程式 (核心)

本工具**無法**獨立運作。您必須先下載以下三個必要的執行檔：

1.  **ffmpeg.exe**
2.  **ffprobe.exe** (用於讀取影片時長)
3.  **yt-dlp.exe** (用於影片下載)

**請將這 3 個 `.exe` 檔案，下載並放置於和 `.py` 腳本完全相同的資料夾中。**

* `ffmpeg` 和 `ffprobe` 下載點：[Gyan.dev](https://www.gyan.dev/ffmpeg/builds/) (請下載 `release-full` 版本)
* `yt-dlp` 下載點：[GitHub Releases](https://github.com/yt-dlp/yt-dlp/releases) (請下載 `yt-dlp.exe`)

### 2. Python 環境

本腳本在 Python 3.10+ 環境下測試通過。

### 3. 如何執行

1.  確保 `ffmpeg.exe`, `ffprobe.exe`, `yt-dlp.exe` 和 `your_script_name.py` 在同一個資料夾。
2.  開啟您的命令提示字元 (cmd) 或 PowerShell。
3.  執行：
    ```bash
    python your_script_name.py
    ```

📜 更新日誌 (Changelog)

v1.17 (最後修復) (2025-11-07)

修復 (合併影片)：徹底重寫合併邏輯。從 concat demuxer (會導致影音不同步) 更改為 concat filter (穩定但較慢)，100% 解決合併不同格式影片時的影音不同步 (A/V sync) 問題。

v1.16 (穩定性修復) (2025-11-07)

修復 (影片剪輯)：移除了 -c copy (複製編碼)，改為強制重新編碼。徹底解決了因剪輯點非關鍵影格 (Keyframe) 而導致的影片損毀、黑畫面或影音不同步問題。

升級 (剪輯進度條)：進度條現在會精確顯示「剪輯片段」的時長，而不是「整個影片」的時長。

v1.15 (進度條修復) (2025-11-07)

升級 (合併進度條)：run_ffmpeg_with_progress 函式升級，支援讀取多個檔案的總時長。

修復 (合併影片)：「合併影片」分頁現在會顯示精確的 0-100% 進度條，不再是「來回跑」的樣式。

v1.12 (進度條修復) (2025-11-07)

修復 (FFmpeg 進度條)：解決了 ffmpeg 進度條「一瞬間完成」的緩衝 (Buffering) 問題。原因在於 ffmpeg 使用 \r (歸位) 而非 \n (換行)。

升級 (核心)：run_ffmpeg_with_progress 重寫，改用 process.stderr.read(1) (一次讀 1 byte) 的方式，實現了真正即時的進度條。

v1.10 (錯誤處理) (2025-11-07)

修復 (編碼錯誤)：徹底修復了在繁體中文 Windows 上因 cp950 vs utf-8 編碼衝突而導致的 UnicodeDecodeError (例如 0xe8, 0xc1, 0xa7 錯誤)。

升級 (核心)：subprocess 現在會讀取原始位元組 (bytes)，並強制使用 errors='ignore' 來解碼，確保程式在遇到亂碼時不會崩潰。

v1.8 (功能升級) (2025-11-07)

升級 (下載進度條)：為「影片下載」分頁新增了兩段式進度條 (0-95% 為下載，95-100% 為彈跳式的「合併轉檔」)。

修復 (OPUS)：修復了 yt-dlp 下載的影片 (OPUS 音訊) 在舊播放器上沒有聲音的問題，強制轉檔為 AAC。

v1.0 - v1.7 (核心功能) (2025-11-06)

整合 yt-dlp.exe 並新增「影片下載」分頁 (v1.7)。

新增「加上浮水印」和「合併影片」分頁 (v1.5)。

建立 7 合 1 的 ttk.Notebook (分頁) 架構 (v1.0)。

修復 PySimpleGUI 授權問題，將專案遷移至 Tkinter (v1.0)。

v1.0 (專案啟動) (2025-11-05)

建立了 ffmpeg 的基本 Python GUI 腳本。