# 🪟 Script2Short — Windows Setup Guide for Non-Developers

*This guide is for Windows users who have never used Python or the command line before. Every step is explained clearly — just follow along!*

---

## What You're Building

Script2Short turns plain text scripts into TikTok/YouTube Shorts-style videos **automatically**. You write the script, and it handles the voiceover, stock footage, captions, and music.

---

## Step 1: Install Python

Python is the programming language that runs Script2Short. You need to install it first.

1. **Open your web browser** and go to:
   [https://www.python.org/downloads/](https://www.python.org/downloads/)

2. **Click the big yellow button** that says **"Download Python 3.12.x"** (or newer)

3. **Run the downloaded file** (it's called something like `python-3.12.x-amd64.exe`)

4. **IMPORTANT!** In the installer window:
   - ✅ **Check the box** at the bottom that says **"Add Python to PATH"**
   - Then click **"Install Now"**

5. Wait for the installation to finish, then click **"Close"**

> **Why this matters:** Python needs to be on your system PATH so Script2Short can find it. The checkbox does this automatically.

### Verify Python Installed

1. Press the **Windows key** on your keyboard
2. Type `cmd` and press **Enter** — this opens the Command Prompt
3. In the black window that appears, type:
   ```
   python --version
   ```
4. Press **Enter**. You should see something like `Python 3.12.x`

> If you see an error like `'python' is not recognized`, Python wasn't added to PATH. Just re-run the installer and make sure to check the box this time.

---

## Step 2: Get the Script2Short Files

You'll receive a folder called `script2short` (either as a `.zip` file you download, or copied from a shared drive).

1. **Extract the folder** to your Desktop (or anywhere easy to find):
   - Right-click the `.zip` file
   - Select **"Extract All..."**
   - Choose your Desktop as the destination

2. You should now have a folder at:
   ```
   C:\Users\YourName\Desktop\script2short
   ```

> Throughout this guide, whenever you see `script2short\`, it means the folder you just extracted.

---

## Step 3: Install FFmpeg

FFmpeg is a video/audio tool that Script2Short needs to process videos.

### Option A: Automatic (Easiest)

1. Open **Command Prompt** (Windows key → type `cmd` → Enter)
2. Type this and press Enter:
   ```
   winget install ffmpeg
   ```
3. If it asks for permission, type **Y** and press Enter

### Option B: Manual (If Option A doesn't work)

1. Go to: [https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip](https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip)
2. Download the zip file
3. Extract it to `C:\ffmpeg`
4. Add FFmpeg to your PATH:
   - Press **Windows key**, type **"environment variables"**, and select **"Edit the system environment variables"**
   - Click **"Environment Variables"**
   - Under **"System variables"**, find and select **"Path"**, then click **"Edit"**
   - Click **"New"** and type: `C:\ffmpeg\bin`
   - Click **OK** on all windows

### Verify FFmpeg

In Command Prompt, type:
```
ffmpeg -version
```
You should see version information (not an error).

---

## Step 4: Get Your API Keys

Script2Short needs two free API keys to work. These allow it to generate voiceovers and find stock videos.

### Get an ElevenLabs API Key (for voiceover)

1. Go to: [https://elevenlabs.io/app/sign-up](https://elevenlabs.io/app/sign-up)
2. Create a free account (email + password is fine)
3. Once logged in, go to: [https://elevenlabs.io/app/api-keys](https://elevenlabs.io/app/api-keys)
4. Click **"Create API Key"**
5. Copy the key that appears (it looks like a long string of letters and numbers)

### Get a Pexels API Key (for stock footage)

1. Go to: [https://www.pexels.com/join/](https://www.pexels.com/join/)
2. Create a free account
3. Go to: [https://www.pexels.com/api/](https://www.pexels.com/api/)
4. Click **"Generate API Key"**
5. Copy the key that appears

---

## Step 5: Configure Your API Keys

1. **In File Explorer**, navigate to your `script2short` folder
2. **Find the file called** `.env.template` — this is a template for your settings
3. **Right-click** the file and select **"Copy"**
4. **Right-click** in an empty area and select **"Paste"** — this creates a copy called `Copy of .env.template`
5. **Rename it** to `.env` (just `.env`, nothing before or after)
6. **Right-click** your new `.env` file and select **"Open with"** → **"Notepad"**

You'll see something like:
```
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
PEXELS_API_KEY=your_pexels_api_key_here
```

7. **Replace** `your_elevenlabs_api_key_here` with the ElevenLabs key you copied (keep the `=` sign, just change the text after it)
8. **Replace** `your_pexels_api_key_here` with the Pexels key you copied
9. **Save the file** (Ctrl+S) and close Notepad

> ✅ **Done!** Script2Short now has permission to generate voiceovers and find stock footage.

---

## Step 6: Set Up the Virtual Environment

A virtual environment is like a clean sandbox for Script2Short's software packages.

1. Open **Command Prompt** (Windows key → type `cmd` → Enter)

2. **Navigate to your script2short folder** by typing:
   ```
   cd Desktop\script2short
   ```
   (If you put the folder somewhere else, type that path instead)

3. **Create the virtual environment** — type this and press Enter:
   ```
   python -m venv venv
   ```
   Wait for it to finish (it takes about 10 seconds)

4. **Activate the virtual environment** — type:
   ```
   venv\Scripts\activate
   ```

   You'll know it worked when you see `(venv)` appear at the beginning of the command line, like:
   ```
   (venv) C:\Users\YourName\Desktop\script2short>
   ```

5. **Install the required packages** — type:
   ```
   pip install -r requirements.txt
   ```
   This will download and install everything Script2Short needs. It may take 1-2 minutes.

> ⚠️ **Important:** Every time you open a new Command Prompt to use Script2Short, you need to run step 4 again (`venv\Scripts\activate`) to activate the environment.

---

## Step 7: Create a Script

1. **Open Notepad** (Windows key → type `notepad` → Enter)
2. **Type your script** — use `---` (three dashes) on their own line to separate scenes:

   ```
   Did you know that honey never spoils?
   Archaeologists have found edible honey in ancient Egyptian tombs, over 3,000 years old.
   ---
   Modern business owners are catching on to this timeless principle.
   They are building companies that last for generations.
   ---
   Here is the real secret: focus on quality, not speed.
   Create something that outlasts you.
   ```

3. **Save the file** (Ctrl+S):
   - Navigate to your `script2short` folder
   - Name it `my_script.txt`
   - Click **Save**

> Each `---` section is a "beat" that gets its own video clip. You can have as many beats as you want.

---

## Step 8: Run the Pipeline (CLI)

This is the moment of truth! You'll run Script2Short to create your video.

1. **Open Command Prompt** (if it's not already open)

2. **Navigate** to your script2short folder:
   ```
   cd Desktop\script2short
   ```

3. **Activate the virtual environment** (you must do this every time):
   ```
   venv\Scripts\activate
   ```

4. **Run the pipeline**:
   ```
   python run.py --script my_script.txt
   ```

5. **Wait** — Script2Short will:
   - Parse your script into beats
   - Generate voiceover audio (this calls ElevenLabs)
   - Download matching stock footage (this calls Pexels)
   - Assemble the final video with captions
   
   This may take 1-5 minutes depending on your internet speed.

6. **Find your video** at:
   ```
   Desktop\script2short\output\my_script_20250525_123456.mp4
   ```
   (The numbers will be today's date and time)

### Optional: Add Background Music

Want background music? Place an MP3 file in your `script2short` folder and run:
```
python run.py --script my_script.txt --music my_song.mp3
```

To control the music volume:
```
python run.py --script my_script.txt --music my_song.mp3 --music-volume 0.05
```
(`0.05` = 5% volume, `0.08` = 8% default, `0.15` = 15% louder)

---

## Step 9: Run the Web UI (Easier!)

If you prefer clicking buttons over typing commands, use the Web UI instead.

1. **Open Command Prompt** (Windows key → type `cmd` → Enter)

2. **Navigate** to your script2short folder:
   ```
   cd Desktop\script2short
   ```

3. **Activate the virtual environment** (required every time):
   ```
   venv\Scripts\activate
   ```

4. **Start the Web UI**:
   ```
   python web\app.py
   ```

5. **Open your browser** and go to:
   ```
   http://localhost:5050
   ```

   A page will load with a dark theme and a text box.

### How to Use the Web UI

1. **Paste your script** into the big text box (use `---` to separate scenes just like before)
2. **Or click an example** — try "Honey Fact" to test it out
3. **Click "Generate Video"** — you'll see live progress updates as the pipeline runs:
   - ✅ **Parse** — script analyzed
   - 🔊 **Voiceover** — audio being generated
   - 🎬 **Visuals** — stock footage downloading
   - 🎞️ **Assemble** — video being rendered
   - ✅ **Complete** — done!
4. **Watch or download** your video right in the browser

> ⚠️ **Important:** Keep the Command Prompt window open while using the Web UI. Closing it will stop the server.
>
> To stop the server later, press **Ctrl+C** in the Command Prompt window.

### Troubleshooting the Web UI

- **"Browser can't reach localhost:5050"** — Make sure the Command Prompt shows the server is running (you should see `Running on http://0.0.0.0:5050`)
- **"Flask not found"** — You forgot to activate the virtual environment. Run `venv\Scripts\activate` first.
- **Generation seems stuck** — The pipeline needs API keys set in `.env`. Check Step 5 again.
- **Video doesn't play** — Make sure you have a modern browser (Chrome, Edge, or Firefox).

---

## Common Problems & Solutions

### `'python' is not recognized`
You didn't check **"Add Python to PATH"** during installation. Re-run the Python installer and make sure that box is checked.

### `pip install` fails with a red error
- Make sure you activated the virtual environment first (`venv\Scripts\activate`)
- Try running: `python -m pip install --upgrade pip` then run `pip install -r requirements.txt` again

### `ffmpeg not found` error
FFmpeg isn't installed or isn't on your PATH. Follow **Step 3** above carefully. After installing, close and re-open Command Prompt.

### `API key not set` error
Your `.env` file is missing or still has placeholder text. Open `.env` in Notepad and make sure the keys are filled in (not `your_elevenlabs_api_key_here`).

### Video looks black / empty
Some stock clips may not download perfectly. Try running with `--no-cache` to force fresh downloads:
```
python run.py --script my_script.txt --no-cache
```

### The command prompt says `(venv)` but commands don't work
Make sure you're in the right folder. Type `dir` to see if `run.py` and `venv` are listed. If not, navigate to the correct folder with `cd`.

---

## All CLI Options

```
python run.py --script script.txt              # Input script file
python run.py --script script.txt --quiet      # Less output text
python run.py --script script.txt --no-cache   # Force fresh downloads
python run.py --script script.txt --music bg.mp3  # Add background music
python run.py --script script.txt --help       # Show all options
```

---

## Need Help?

- Make sure you have an internet connection (API calls require it)
- Check that your API keys are correct and you're logged into ElevenLabs/Pexels
- The project's `README.md` has additional technical details

---

*Built for creators who'd rather write than edit. 🎬*/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
