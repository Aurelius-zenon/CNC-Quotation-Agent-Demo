import uvicorn

from src.env import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    from src.runtime import app

    uvicorn.run(app, host="0.0.0.0", port=8080, lifespan="off")
