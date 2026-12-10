# Build a piece

A piece is one folder in `pieces/`. The desk finds the folder when you reload the page.
A piece needs two files. Add a third file if it needs Python.

| File | Purpose |
| --- | --- |
| `piece.json` | Names the piece and sets its icon and window size. |
| `index.html` | Shows the window. Use HTML, CSS, and JavaScript. |
| `api.py` | Handles local requests with the Python standard library. This file is optional. |

## Add a window

Create the folder `pieces/print-count/`. Save this file as `piece.json` inside it.

```json
{
  "slug": "print-count",
  "name": "Print count",
  "icon": "notes",
  "summary": "Count the prints for one wall."
}
```

Use 1 to 64 lowercase letters, digits, or hyphens for the slug. Start with a letter or digit.
If you set the slug, it must match the folder name. If you omit it, the desk uses the folder name.
The desk requires a name, an icon, and a summary. Find the icon names in [icons.js](../station/icons.js).

| Optional field | Default | Effect |
| --- | --- | --- |
| `category` | `"Workspace"` | Groups the piece in My Computer. |
| `desktop` | `true` | Shows a desktop icon. |
| `pinned` | `false` | Adds the piece to the pinned list in Start. |
| `order` | `50` | Sets the list order. Lower numbers come first. |
| `width`, `height` | `780`, `540` | Set the starting window size in pixels. Phones use the full window. |

Save this page as `index.html` in the same folder.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Print count</title>
  <link rel="stylesheet" href="/station/kit.css">
</head>
<body>
  <main class="app-body">
    <button class="btn primary" id="count">Count prints</button>
    <output id="result" aria-live="polite"></output>
  </main>
  <script src="/station/kit.js"></script>
  <script>
    document.querySelector("#count").onclick = () => {
      document.querySelector("#result").textContent = "6 prints";
    };
  </script>
</body>
</html>
```

Run `python3 desk.py --demo` from the repository root. Open My Computer. Select **Print count**.
Press **Count prints**. The window shows **6 prints**. The shared kit applies the desk look.

## Add a local action

Save this code as `api.py` in the piece folder. The desk calls `handle(action, payload)` for each request.

```python
def handle(action, payload):
    if action != "count":
        raise ValueError("Unknown action.")
    rows = payload.get("rows")
    if type(rows) is not int or not 1 <= rows <= 20:
        raise ValueError("Use 1 to 20 rows.")
    return {"prints": rows * 3}
```

Replace the button handler in the page with this code.

```js
document.querySelector("#count").onclick = async () => {
  const result = document.querySelector("#result");
  try {
    const data = await DeskKit.api("/api/pieces/print-count/count", {
      method: "POST",
      body: JSON.stringify({rows: 2})
    });
    result.textContent = data.prints + " prints";
  } catch (error) {
    result.textContent = error.message;
  }
};
```

Send a JSON object to `/api/pieces/<slug>/<action>` with POST. Return a Python dictionary with JSON values.
Raise `ValueError` with a short message for bad input. The desk sends HTTP 400 with an `error` field.
Use `textContent` for text from users or files. A Python piece runs with your account permissions.
Install only pieces you trust.

## Check the piece

1. Reload the desk. Open the piece from My Computer.
2. Press the button. Check the result after you change the row count.
3. Open Display & Look. Choose a look. Check the open window again.
4. Open the desk at 390 pixels wide. Check that you can reach the button and read the result.

For a working example with storage, see [Notes](../pieces/notes/api.py).
Keep saved data under `core.store.data_dir()`. The demo uses a temporary folder for this data.
