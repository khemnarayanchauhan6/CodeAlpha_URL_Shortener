# Linkly — Simple URL Shortener

A beginner-friendly URL shortener built with Flask and SQLite. Enter a long HTTP or HTTPS URL to create a shareable seven-character link. The app remembers each URL, so shortening the same URL again reuses its existing code.

## Features

- Shortens valid HTTP and HTTPS URLs.
- Generates unique, seven-character alphanumeric codes.
- Saves links in a local SQLite database.
- Reuses the existing code when the same URL is submitted again.
- Redirects short links to their original destinations.
- Responsive interface with loading, success, and error states.
- Copies the shortened URL to the clipboard.
- Returns a clear 404 page for unknown short codes.

## Technologies

- Python 3
- Flask
- SQLite (included with Python)
- HTML, CSS, and JavaScript

## Installation and run in VS Code on Windows

1. Open the `url-shortener` folder in VS Code.
2. Open **Terminal → New Terminal**.
3. Create and activate a virtual environment in PowerShell:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run this once in the current terminal and activate again:

   ```powershell
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
   .\.venv\Scripts\Activate.ps1
   ```

4. Install the dependency:

   ```powershell
   python -m pip install -r requirements.txt
   ```

5. Start the server:

   ```powershell
   python app.py
   ```

6. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. Keep the terminal open while using the app; press **Ctrl+C** to stop the server.

The `urls.db` database file is created automatically next to `app.py` the first time the app starts. The development server runs with Flask debug mode enabled; do not use it as a production server.

## API

### `POST /api/shorten`

Accepts a JSON object with a `url` string. `original_url` is also accepted as an alias.

Request:

```json
{
  "url": "https://example.com/a/long/page"
}
```

Successful response (`201 Created`):

```json
{
  "original_url": "https://example.com/a/long/page",
  "short_code": "aB3dE7x",
  "shortened_url": "http://127.0.0.1:5000/aB3dE7x"
}
```

Invalid or missing URLs return `400 Bad Request` with a JSON `error` message. A database failure returns `500 Internal Server Error`.

PowerShell example:

```powershell
$body = @{ url = "https://example.com/a/long/page" } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/shorten -Method Post -ContentType "application/json" -Body $body
```

### `GET /<short_code>`

Redirects to the saved original URL. Unknown or malformed codes return `404 Not Found`.

## Database

The `urls.db` SQLite database contains a `urls` table:

| Column | Type | Description |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Internal row identifier |
| `short_code` | TEXT UNIQUE NOT NULL | Seven-character short code |
| `original_url` | TEXT NOT NULL | Destination URL |

Queries use SQLite parameters rather than string interpolation. The database is local to this project and is created automatically.

## Tests

From the `url-shortener` folder, activate the virtual environment if needed, then run:

```powershell
python -m unittest discover -s tests -v
```

The tests cover valid and invalid submissions, missing input, duplicate URLs, redirects, and unknown or malformed codes. To verify the copy button manually, create a link in the browser, click **Copy**, and paste it into a text field.
