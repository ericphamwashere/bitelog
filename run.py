"""Start BiteLog locally:  python run.py   ->  http://localhost:5000"""

import os

from bitelog import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    # Bound to localhost only; this is a local development server.
    app.run(host="127.0.0.1", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
