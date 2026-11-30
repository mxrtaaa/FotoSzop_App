## 🛠️ Setup

To run the project locally, follow the steps below. We recommend using a virtual environment to avoid version conflicts.

**1. Clone the repository:**

```bash
git clone https://github.com/mxrtaaa/fotoszop_app.git
cd fotoszop_app
```

**2. Create a virtual environment:**

To avoid conflicts with other projects, create a virtual environment (`venv`) in the main application folder:
```bash
python -m venv venv
```

**3. Activate the environment:**

Before downloading dependencies and running the application, activate the virtual environment.

* **Windows (PowerShell):**
  ```bash
  .\venv\Scripts\activate
  ```
* **Linux / macOS:**
  ```bash
  source venv/bin/activate
  ```
*(Once activated correctly, `(venv)` will appear at the beginning of your terminal prompt).*

**4. Install dependencies:**

With the environment active, install all necessary packages with a single command:
```bash
pip install -r requirements.txt
```
**Google Gemini API Key**

To use the AI detection features, you must generate a free API key and set it in your environment.

1. Generate your API key at [Google AI Studio](https://aistudio.google.com/).
2. Set the key as an environment variable in your terminal before running the scripts.

**How to set the API key in VS Code:**

Open your integrated terminal in VS Code and run the following command (replace the placeholder with your actual key):

```powershell
$env:GEMINI_API_KEY="YOUR_API_KEY_HERE"
```
_Note: This variable is session-based. You will need to run this command again if you close and reopen the terminal._

**5. Run the application:**

Once the libraries are installed, launch the main GUI application:
```bash
python frontend/main_window.py
```




## ⌨️ Keyboard shortcuts

### File and history

| Shortcut | Action |
|---|---|
| `Ctrl+O` | Open image |
| `Ctrl+S` | Save result |
| `Ctrl+Z` | Undo (while a Live-Wire contour is open: remove the last point) |
| `Ctrl+Y` / `Ctrl+Shift+Z` | Redo |

### View

| Shortcut | Action |
|---|---|
| Mouse wheel | Zoom at cursor |
| `Ctrl++` / `Ctrl+=` | Zoom in |
| `Ctrl+-` | Zoom out |
| `Ctrl+0` | Fit to window |
| `Ctrl+1` | 100% |
| Middle button + drag | Pan |
| `Space` + left button + drag | Pan |
| Hold `\` | Show the original image (same as the Compare button) |
| `H` | Show / hide the selection fill (the outline stays visible) |

### Tools and selection

| Shortcut | Action |
|---|---|
| `B` | Brush |
| `W` | Magic Wand |
| `L` | Live-Wire |
| `[` / `]` | Decrease / increase brush size or wand tolerance (step ≈ 10% of the value) |
| `Ctrl+D` | Clear selection |
| `Alt` + brush stroke | Erase from selection |
| Wand click | Add an area to the selection |
| `Alt` + wand click | Subtract an area from the selection |

### Live-Wire (while a contour is open)

| Shortcut | Action |
|---|---|
| Click | Add a point |
| Click the first point / double-click / `Enter` | Close the contour |
| `Alt` while closing | Subtract the contour from the selection |
| `Backspace` / `Delete` / `Ctrl+Z` | Remove the last point |
| `Esc` | Cancel the contour |

### While the algorithm is running (Criminisi)

| Shortcut | Action |
|---|---|
| `Esc` | Stop the algorithm |

Only view shortcuts (zoom, pan, `H`) work during this time. Editing, switching tools and saving are disabled.

### Other

- Dropping an image file onto the canvas opens it.
- `Space`, `Enter`, `Backspace` and `Esc` for Live-Wire work while the cursor is over the canvas.
