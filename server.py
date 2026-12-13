import os
from pathlib import Path

import uvicorn

from src.env import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    os.environ.setdefault(
        "SESSION_STORE", str(Path(__file__).resolve().parent / "outputs" / "sessions")
    )
    from src.webapp import app

    uvicorn.run(app, host="0.0.0.0", port=8080, lifespan="off")
