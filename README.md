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

